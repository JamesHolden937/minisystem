// Kerbin's clouds, rain, snow and mist out of a live simulation (../weather.h, notes/weather.md). The simulation runs on a thread of its own, a little ahead of the game's clock; the graphics card draws EVE's cloud maps
// from it, in slices over many frames; EVE's layers named in MiniSystemWeather.cfg then show those maps instead of their files. Nothing is swapped before the first set is ready, so without it the painted maps stay.
using System; using System.Collections.Generic; using System.IO; using System.IO.Compression; using System.Linq; using System.Runtime.InteropServices; using System.Threading; using System.Threading.Tasks;
using Atmosphere; using HarmonyLib; using UnityEngine; using UnityEngine.Experimental.Rendering; using UnityEngine.Rendering;

namespace MiniSystem
{
    // ---- the simulation's thread. Its clock T is the universal time shifted so that the sun stands where the simulation has it --------------------------------------------------------------------
    unsafe class WeatherThread
    {
        public class Step { public double T; public byte[] Air, Wind; public float[] U, V, Tall, Base, Top; }        // the pictures; wind and towers once more as numbers; heights of the clouds' base and of the storms' tops, m above the sea
        [DllImport("kernel32", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr LoadLibraryW(string path);
        [DllImport("kernel32", CharSet = CharSet.Ansi, SetLastError = true)] static extern IntPtr GetProcAddress(IntPtr library, string name);
        delegate long NeedFn(void* a); delegate int OpenFn(void* a, long n, void* m); delegate void ResetFn(uint s, double t); delegate int StepFn(float dt); delegate double TimeFn(); delegate long PackedFn(); delegate void PackFn(void* a); delegate int UnpackFn(void* a, long n); delegate void OutFn(void* a, void* b); delegate void HeightsFn(float* a, float* b); delegate void ClockFn(double t); delegate void PaceFn(float p);
        NeedFn need; OpenFn open; ResetFn reset; StepFn step; TimeFn time; PackedFn packed; PackFn pack; UnpackFn unpack; OutFn put; ClockFn clock; HeightsFn heights; PaceFn setPace; readonly float pace;
        public readonly int W, H; public volatile bool Quit; public string Error; public double StepMs; public int Broken; public long Count; public string Said = "", Saved = "";
        readonly object gate = new object(); readonly AutoResetEvent wake = new AutoResetEvent(false); readonly Queue<Step> done = new Queue<Step>(), pool = new Queue<Step>(); double want = double.MinValue, start = double.NaN, keep; string folder, save; readonly byte[] input;

        public WeatherThread(string dir, float pace)
        {
            input = File.ReadAllBytes(Path.Combine(dir, "sim.bin")); W = BitConverter.ToInt32(input, 0); H = BitConverter.ToInt32(input, 4);
            IntPtr lib = LoadLibraryW(Path.GetFullPath(Path.Combine(dir, "weather.dll"))); if (lib == IntPtr.Zero) throw new Exception("weather.dll does not load, error " + Marshal.GetLastWin32Error());
            T Get<T>(string n) where T : Delegate => Marshal.GetDelegateForFunctionPointer<T>(GetProcAddress(lib, n));
            need = Get<NeedFn>("wxNeed"); open = Get<OpenFn>("wxOpen"); reset = Get<ResetFn>("wxReset"); step = Get<StepFn>("wxStep"); time = Get<TimeFn>("wxTime"); packed = Get<PackedFn>("wxPacked"); pack = Get<PackFn>("wxPack"); unpack = Get<UnpackFn>("wxUnpack"); put = Get<OutFn>("wxOut"); clock = Get<ClockFn>("wxClock"); heights = Get<HeightsFn>("wxHeights"); setPace = Get<PaceFn>("wxPace"); this.pace = pace;
            new Thread(Run) { IsBackground = true, Priority = System.Threading.ThreadPriority.BelowNormal, Name = "MiniSystem weather" }.Start();
        }
        public void Begin(double t, string saves) { lock (gate) { start = t; folder = saves; want = t; while (done.Count > 0) pool.Enqueue(done.Dequeue()); } wake.Set(); }        // another game, or a jump in time
        public void Want(double t) { lock (gate) want = t; wake.Set(); }                             // steps up to t, and one beyond
        public void Save(string saves) { lock (gate) save = saves; wake.Set(); }
        public Step Next() { lock (gate) return double.IsNaN(start) && done.Count > 0 ? done.Dequeue() : null; }
        public void Return(Step s) { lock (gate) pool.Enqueue(s); }

        void Run()
        {
            try
            {
                fixed (byte* p = input)
                {
                    long n = need(p); byte* m = (byte*)Marshal.AllocHGlobal((IntPtr)(n + 64)); m += (64 - (long)m % 64) % 64; for (long i = 0; i < n / 8; i++) ((long*)m)[i] = 0; if (open(p, input.Length, m) != 1) throw new Exception("sim.bin is damaged"); setPace(pace);       // after open, which sets every knob anew
                }
                var watch = new System.Diagnostics.Stopwatch(); bool ready = false; double last = double.MinValue;
                while (!Quit)
                {
                    double go, to; string f, s; lock (gate) { go = start; f = folder; s = save; save = null; to = want; }
                    if (!double.IsNaN(go)) { Begin2(go, f, ready); ready = true; last = double.MinValue; lock (gate) if (start == go) start = double.NaN; continue; }
                    if (s != null && ready) Write(s);
                    if (!ready || last >= to) { wake.WaitOne(200); continue; }
                    if (to - time() > 6 * 86400) clock(Math.Floor((to - 86400) / 1800) * 1800);                       // left far behind: go on from here with the clock put forward
                    float dt = to - time() > 40000 ? 1800 : 900; watch.Restart(); if (step(dt) != 0) Broken++; StepMs = StepMs == 0 ? watch.Elapsed.TotalMilliseconds : StepMs * .95 + watch.Elapsed.TotalMilliseconds * .05; Count++; Publish(); last = time();
                }
            }
            catch (Exception e) { Error = e.ToString(); }
        }
        static float Half(ushort h) { int e = (h >> 10) & 31; if (e == 0) return 0; int i = ((h & 0x8000) << 16) | ((e + 112) << 23) | ((h & 1023) << 13); return *(float*)&i; }
        void Publish()
        {
            Step o; lock (gate) o = pool.Count > 0 ? pool.Dequeue() : done.Count > 8 ? done.Dequeue() : new Step { Air = new byte[W * H * 8], Wind = new byte[W * H * 8], U = new float[W * H], V = new float[W * H], Tall = new float[W * H], Base = new float[W * H], Top = new float[W * H] };
            fixed (byte* a = o.Air, b = o.Wind) { put(a, b); ushort* x = (ushort*)a, y = (ushort*)b; for (int i = 0; i < W * H; i++) { o.Tall[i] = Half(x[4 * i + 1]); o.U[i] = Half(y[4 * i]); o.V[i] = Half(y[4 * i + 1]); } } fixed (float* a = o.Base, b = o.Top) heights(a, b); o.T = time(); lock (gate) done.Enqueue(o);
        }
        // the state nearest in time: the one at hand, a saved one, or a fresh start 8 days earlier (some 3 s of work)
        void Begin2(double t, string f, bool ready)
        {
            double grid = Math.Floor(t / 900) * 900; if (ready && f == current && Math.Abs(time() - t) < 3 * 3600) { clock(grid); Said = "went on with the weather at hand"; Publish(); return; }
            current = f; var near = new List<KeyValuePair<double, string>>();
            if (Directory.Exists(f)) foreach (string file in Directory.GetFiles(f, "*.wx")) if (double.TryParse(Path.GetFileNameWithoutExtension(file), out double at) && Math.Abs(at - t) < 5 * 86400) near.Add(new KeyValuePair<double, string>(Math.Abs(at - t), file));
            foreach (var best in near.OrderBy(x => x.Key)) try
            {
                var raw = new byte[packed()]; using (var z = new GZipStream(File.OpenRead(best.Value), CompressionMode.Decompress)) { int n = 0, k; while (n < raw.Length && (k = z.Read(raw, n, raw.Length - n)) > 0) n += k; if (n < raw.Length || z.ReadByte() >= 0) continue; }      // of another version: its weather lacks something
                fixed (byte* p = raw) if (unpack(p, raw.Length) == 1) { clock(grid - 900); step(900); Said = "loaded " + Path.GetFileName(best.Value) + ", " + (best.Key / 3600).ToString("F1") + " h off"; Publish(); return; }
            } catch (Exception e) { Error = "saved weather: " + e.Message; }
            reset((uint)(Math.Abs(t) / 86400) + 1, Math.Floor(t / 1800) * 1800 - 8 * 86400); var w = System.Diagnostics.Stopwatch.StartNew(); while (time() < grid - 1 && !Quit) step(time() + 1800 <= grid ? 1800 : 900); Said = "made 8 days of weather in " + w.ElapsedMilliseconds + " ms"; Publish();
        }
        string current;
        void Write(string f)
        {
            try
            {
                Directory.CreateDirectory(f); string file = Path.Combine(f, ((long)time()).ToString() + ".wx"); if (File.Exists(file)) return; var raw = new byte[packed()]; fixed (byte* p = raw) pack(p); using (var z = new GZipStream(File.Create(file + ".new"), System.IO.Compression.CompressionLevel.Fastest)) z.Write(raw, 0, raw.Length);
                File.Move(file + ".new", file); foreach (var old in new DirectoryInfo(f).GetFiles("*.wx").OrderByDescending(x => x.LastWriteTimeUtc).Skip(12)) old.Delete(); Saved = Path.GetFileName(file);
            } catch (Exception e) { Error = "saving weather: " + e.Message; }
        }
        public void Wake() => wake.Set();
    }

    // ---- where the wind has carried every patch of cloud and every tower. Each is born at a place of its own (a jittered lattice), moves with the wind at its middle, and after its life is born again. Two sets, half a life apart ----
    class Tracks
    {
        const double R = 1.5e6; const double LIFE = 14400, TLIFE = 9000; const float CELL = 160e3f, TCELL = 46e3f;
        class Lattice
        {
            public readonly int N, Salt; public readonly double Life; readonly int[] row, col, count; public readonly Vector3[] At; public readonly long[] Born; readonly double spacing, jitter; public double T = double.NaN;
            public Lattice(double cell, double life, double jit, int salt)
            {
                spacing = cell / R; Life = life; jitter = jit; Salt = salt; var r = new List<int>(); var c = new List<int>(); var n = new List<int>();
                for (int i = 0; (i + .5) * spacing < Math.PI; i++) { int k = Math.Max(3, (int)Math.Round(2 * Math.PI * Math.Sin((i + .5) * spacing) / spacing)); for (int j = 0; j < k; j++) { r.Add(i); c.Add(j); n.Add(k); } }
                row = r.ToArray(); col = c.ToArray(); count = n.ToArray(); N = row.Length; At = new Vector3[2 * N]; Born = new long[2 * N]; for (int i = 0; i < 2 * N; i++) Born[i] = long.MinValue;
            }
            public Vector4 Dice(int i, long born, int k) { uint a = (uint)(i + Salt), b = (uint)born * 2 + (uint)(i >= N ? 1 : 0), c = (uint)k; for (int r = 0; r < 2; r++) { a = a * 1664525u + 1013904223u; b = b * 1664525u + 1013904223u; c = c * 1664525u + 1013904223u; a += b * c; b += c * a; c += a * b; a ^= a >> 16; b ^= b >> 16; c ^= c >> 16; } a += b * c; b += c * a; c += a * b; uint d = (a ^ b) * 2654435769u; return new Vector4(a >> 8, b >> 8, c >> 8, d >> 8) / 16777216f; }
            public Vector3 Home(int i, long born) { var h = Dice(i, born, 7); int k = i % N; double la = Math.PI / 2 - (row[k] + .5 + (h.x - .5) * jitter) * spacing, lo = ((col[k] + .5 + (h.y - .5) * jitter) / count[k] - .5) * 2 * Math.PI; la = Math.Max(-1.55, Math.Min(1.55, la)); return new Vector3((float)(Math.Cos(la) * Math.Cos(lo)), (float)Math.Sin(la), (float)(Math.Cos(la) * Math.Sin(lo))); }
            public void Phase(int set, double t, out long born, out double age) { double x = t / Life + set * .5; born = (long)Math.Floor(x); age = x - born; }
        }
        readonly Lattice low = new Lattice(CELL, LIFE, .5, 0), high = new Lattice(TCELL, TLIFE, .8, 500000); readonly int W, H; WeatherThread.Step a, b; float share;
        public struct Patch { public Vector3 at; public float life; public Vector4 h, h2; public float mood; } public struct Tower { public Vector3 at; public float life, there, size; public Vector2 dir; public Vector4 h; }
        public Patch[] Patches; public Tower[] Towers = new Tower[0]; public int TowerCount; public uint[] PatchCells = new uint[128 * 64 * 2], TowerCells = new uint[512 * 256 * 2]; public uint[] PatchList = new uint[1 << 17], TowerList = new uint[1 << 18]; public int PatchN, TowerN; public double Ms;
        public Tracks(int w, int h) { W = w; H = h; Patches = new Patch[2 * low.N]; }
        // more cloud or less over some hundred km, as the simulation's cells are too even for: swirling noise where and when a patch was born, so that neighbours share it and the wind carries it; about -2 to 2
        static float Hash(int x, int y, int z) { uint a = (uint)x * 1664525u + 1013904223u, b = (uint)y * 1664525u + 1013904223u, c = (uint)z * 1664525u + 1013904223u; a += b * c; b += c * a; c += a * b; a ^= a >> 16; b ^= b >> 16; c ^= c >> 16; a += b * c; b += c * a; return ((a ^ b) >> 8) / 8388608f - 1; }
        static float Noise(Vector3 p)
        {
            int x = Mathf.FloorToInt(p.x), y = Mathf.FloorToInt(p.y), z = Mathf.FloorToInt(p.z); float u = p.x - x, v = p.y - y, w = p.z - z; u *= u * (3 - 2 * u); v *= v * (3 - 2 * v); w *= w * (3 - 2 * w);
            float L(int j, int k) => Mathf.Lerp(Hash(x, y + j, z + k), Hash(x + 1, y + j, z + k), u); return Mathf.Lerp(Mathf.Lerp(L(0, 0), L(1, 0), v), Mathf.Lerp(L(0, 1), L(1, 1), v), w);
        }
        static float Mood(Vector3 g, double t)
        {
            float o = (float)(t * 5 / R % 4096); var s = new Vector3(o, o * .7f, -o * .4f); var q = g * 1.6f + s; var warp = new Vector3(Noise(q + Vector3.one * 17), Noise(q + Vector3.one * 41), Noise(q + Vector3.one * 73)) * .55f;
            float m = 0, f = 2, k = 1; for (int i = 0; i < 3; i++) { m += k * Noise((g + warp) * f + s * (1 + i) + Vector3.one * (100 + 31 * i)); f *= 2.1f; k *= .8f; } return m * 2.1f;
        }
        public void Forget() { low.T = high.T = double.NaN; }

        Vector3 Look(Vector3 g)                                                            // wind east, north, towers
        {
            float x = (Mathf.Atan2(g.z, g.x) * .159154943f + .5f) * W - .5f, y = Mathf.Clamp(Mathf.Acos(Mathf.Clamp(g.y, -1, 1)) * .318309886f * H - .5f, 0, H - 1.001f); int i = x < 0 ? -1 : (int)x, j = (int)y; x -= i; y -= j; int i1 = i + 1 >= W ? 0 : i + 1; if (i < 0) i = W - 1;
            int p = j * W + i, q = j * W + i1; float k0 = (1 - x) * (1 - y), k1 = x * (1 - y), k2 = (1 - x) * y, k3 = x * y, s = share; Vector3 o;
            float F(float[] f) => f[p] * k0 + f[q] * k1 + f[p + W] * k2 + f[q + W] * k3; o.x = F(a.U) * (1 - s) + F(b.U) * s; o.y = F(a.V) * (1 - s) + F(b.V) * s; o.z = F(a.Tall) * (1 - s) + F(b.Tall) * s; return o;
        }
        static Vector3 Move(Vector3 g, float e, float n) { float c = Mathf.Max(Mathf.Sqrt(g.x * g.x + g.z * g.z), 1e-4f); return (g + new Vector3(-g.z * e / c - g.y * g.x / c * n, c * n, g.x * e / c - g.y * g.z / c * n) / (float)R).normalized; }

        // everything to time t, between the simulation's steps a and b; runs on a thread of the pool
        public void Go(WeatherThread.Step a, WeatherThread.Step b, double t)
        {
            var watch = System.Diagnostics.Stopwatch.StartNew(); this.a = a; this.b = b; share = Mathf.Clamp01((float)((t - a.T) / (b.T - a.T))); foreach (var l in new[] { low, high }) Advance(l, t);
            pairs = 0;
            for (int i = 0; i < 2 * low.N; i++) { low.Phase(i / low.N, t, out long born, out double age); Patches[i] = new Patch { at = low.At[i], life = Mathf.Sin((float)(age * Math.PI)), h = low.Dice(i, born, 1), h2 = low.Dice(i, born, 2), mood = Mood(low.Home(i, born), born * LIFE) }; Put(128, low.At[i], 1.19f * CELL / (float)R, (uint)i); }
            Flat(PatchCells, ref PatchList, out PatchN); pairs = 0; TowerCount = 0;
            for (int i = 0; i < 2 * high.N; i++)
            {
                var g = high.At[i]; var w = Look(g); if (w.z < .03f) continue; high.Phase(i / high.N, t, out long born, out double age); var h = high.Dice(i, born, 1); float x = Mathf.Clamp01((w.z * .8f - h.z * .95f - .02f) / .18f), there = x * x * (3 - 2 * x), life = Mathf.Clamp01(Mathf.Sin((float)(age * Math.PI)) * 1.6f); if (there * life < .02f) continue;
                if (TowerCount == Towers.Length) Array.Resize(ref Towers, Math.Max(256, 2 * TowerCount)); float size = Mathf.Lerp(7e3f, 21e3f, h.w * h.w) * (.55f + .45f * there); var d = new Vector2(w.x, w.y); Towers[TowerCount] = new Tower { at = g, life = life, there = there, size = size, dir = d / (d.magnitude + .01f), h = h }; Put(512, g, 3 * size / (float)R, (uint)TowerCount++);
            }
            Flat(TowerCells, ref TowerList, out TowerN); Ms = watch.Elapsed.TotalMilliseconds;
        }
        void Advance(Lattice l, double t)
        {
            for (int i = 0; i < 2 * l.N; i++)
            {
                l.Phase(i / l.N, t, out long born, out double age); double left = age * l.Life, since = t - l.T; if (l.Born[i] != born || !(since >= 0 && since < left)) { l.At[i] = l.Home(i, born); l.Born[i] = born; } else left = since;
                if (left <= 0) continue; int n = 1 + (int)(left / 1800); float dt = (float)(left / n); var g = l.At[i]; for (int k = 0; k < n; k++) { var w = Look(g); g = Move(g, w.x * dt, w.y * dt); } l.At[i] = g;
            }
            l.T = t;
        }
        int pairs; int[] where = new int[1 << 17]; uint[] which = new uint[1 << 17];      // reused: a fresh list for every cell was garbage enough for a hitch
        void Put(int w, Vector3 g, float reach, uint what)       // into every cell it may touch
        {
            int h = w / 2; float cell = Mathf.PI / h, la = Mathf.Acos(Mathf.Clamp(g.y, -1, 1)), lo = (Mathf.Atan2(g.z, g.x) * .159154943f + .5f) * w; reach += .02f * cell;
            for (int j = Math.Max(0, (int)((la - reach) / cell)); j <= Math.Min(h - 1, (int)((la + reach) / cell)); j++)
            {
                float s = Mathf.Min(Mathf.Sin(j * cell), Mathf.Sin((j + 1) * cell)), x = Mathf.Sin(reach / 2) / Mathf.Sqrt(Mathf.Max(s * Mathf.Sin(la), 1e-9f)); int from = 0, to = w - 1; if (x < .95f) { float d = 2 * Mathf.Asin(x) * .159154943f * w; from = Mathf.FloorToInt(lo - d); to = Mathf.Min(Mathf.FloorToInt(lo + d), from + w - 1); }
                for (int i = from; i <= to; i++) { if (pairs == where.Length) { Array.Resize(ref where, 2 * pairs); Array.Resize(ref which, 2 * pairs); } where[pairs] = j * w + ((i % w) + w) % w; which[pairs++] = what; }
            }
        }
        void Flat(uint[] cells, ref uint[] list, out int n)                                 // sorted by cell: first entry and count of each
        {
            n = pairs; if (list.Length < n) list = new uint[2 * n]; Array.Clear(cells, 0, cells.Length); for (int i = 0; i < n; i++) cells[2 * where[i] + 1]++; uint at = 0; for (int i = 0; i < cells.Length; i += 2) { cells[i] = at; at += cells[i + 1]; cells[i + 1] = 0; }
            for (int i = 0; i < n; i++) { int c = 2 * where[i]; list[cells[c] + cells[c + 1]++] = which[i]; }
        }
    }

    [KSPAddon(KSPAddon.Startup.MainMenu, true)]
    public class Weather : MonoBehaviour
    {
        const double SOLAR = 32324.138; const string TAG = "[MiniSystem weather] ";
        public static Weather Me; WeatherThread sim; Material mat; CelestialBody body; readonly Dictionary<string, int> role = new Dictionary<string, int>();    // layer -> 0 low clouds, 1 towers, 2 rain, 3 mist, 4 falling snow, 5 high cloud
        int width = 8192; float cover = 1, soft = 1, mountains = 1, tallness = 1; Vector4 shape = new Vector4(.6f, .95f, .95f, .75f), sky = new Vector4(.85f, 1.6f, .92f, .7f); float mood = .6f, shield = .8f, levels = 1; Vector2 roll = new Vector2(2, 12);
        Texture2DArray tiles; Texture2D ground; readonly Texture2D[] air = new Texture2D[2], wind = new Texture2D[2]; readonly WeatherThread.Step[] at = new WeatherThread.Step[2]; readonly List<WeatherThread.Step> steps = new List<WeatherThread.Step>();
        class Moment { public RenderTexture Low, Towers, Air, Wind; public double T; public readonly Vector4[] Turn = new Vector4[3]; } Moment older, newer, coming;      // patterns and weather of one moment
        readonly RenderTexture[] map = new RenderTexture[5], far = new RenderTexture[4]; Tracks tracks; Task work; WeatherThread.Step wa, wb; readonly ComputeBuffer[] buf = new ComputeBuffer[6]; RenderTexture small, smallRain; bool shown; CommandBuffer cb; static readonly int[] LAYER = { 0, 1 };
        public bool Ready => shown && on; bool on = true;

        static readonly AccessTools.FieldRef<CloudsPQS, Vector3d> Period = AccessTools.FieldRefAccess<CloudsPQS, Vector3d>("mainPeriod"); static readonly AccessTools.FieldRef<CloudsPQS, PQS> Sphere = AccessTools.FieldRefAccess<CloudsPQS, PQS>("sphere");
        static readonly AccessTools.FieldRef<CloudsPQS, Clouds2D> Flat = AccessTools.FieldRefAccess<CloudsPQS, Clouds2D>("layer2D"); static readonly AccessTools.FieldRef<CloudsPQS, CloudsRaymarchedVolume> Volume = AccessTools.FieldRefAccess<CloudsPQS, CloudsRaymarchedVolume>("layerRaymarchedVolume");
        static readonly AccessTools.FieldRef<Clouds2D, Projector> Shade = AccessTools.FieldRefAccess<Clouds2D, Projector>("ScaledShadowProjector"); static readonly AccessTools.FieldRef<CloudsRaymarchedVolume, Texture2D> Curves = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, Texture2D>("curvesTexture");
        static readonly AccessTools.FieldRef<CloudsRaymarchedVolume, float> Inner = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, float>("innerSphereRadius"), Outer = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, float>("outerSphereRadius");
        static readonly AccessTools.FieldRef<CloudsRaymarchedVolume, WetSurfaces> Wet = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, WetSurfaces>("wetSurfaces");
        readonly Dictionary<CloudsPQS, int> layers = new Dictionary<CloudsPQS, int>(); readonly Dictionary<CloudsRaymarchedVolume, int> volumes = new Dictionary<CloudsRaymarchedVolume, int>();

        void Start()
        {
            try
            {
                var c = GameDatabase.Instance.GetConfigNodes("MINISYSTEM_WEATHER").FirstOrDefault(); if (c == null || c.GetValue("enabled") == "false") { Destroy(this); return; }
                void Num(string k, ref float v) { if (c.HasValue(k)) v = float.Parse(c.GetValue(k), System.Globalization.CultureInfo.InvariantCulture); } float w = width; Num("mapWidth", ref w); width = Mathf.Clamp((int)w, 2048, 16384); Num("cover", ref cover); Num("pace", ref pace); pace = Mathf.Clamp(pace, 1, 30); Num("softness", ref soft); Num("fairWeather", ref sky.x); Num("groups", ref mood); Num("highCloud", ref shield); Num("mountains", ref mountains); Num("height", ref tallness); Num("levels", ref levels); Num("rollCalm", ref roll.x); Num("rollGale", ref roll.y);
                string[] names = { "low", "towers", "rain", "mist", "snow", "high" }; for (int i = 0; i < 6; i++) foreach (string v in c.GetValues(names[i])) role["EVE Clouds: " + v] = i;
                body = FlightGlobals.Bodies.First(b => b.name == (c.GetValue("body") ?? "Kerbin")); string dir = Path.Combine(KSPUtil.ApplicationRootPath, "GameData/MiniSystem/PluginData/Weather");
                var bundle = AssetBundle.LoadFromFile(Path.Combine(dir, "weather.bundle")); var shader = bundle.LoadAllAssets<Shader>().First(); bundle.Unload(false); if (!shader.isSupported) throw new Exception("the shader does not run here"); mat = new Material(shader);
                tiles = new Texture2DArray(1024, 1024, 9, TextureFormat.RG16, true, true) { wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 1 }; var raw = File.ReadAllBytes(Path.Combine(dir, "tiles.bin")); const int one = 1024 * 1024 * 2; for (int i = 0; i < 9; i++) tiles.SetPixelData(raw, 0, i, i * one); tiles.Apply(true, true);
                ground = Tex(4096, 2048, TextureFormat.RGHalf, true); ground.SetPixelData(File.ReadAllBytes(Path.Combine(dir, "ground.bin")), 0); ground.Apply(true, true);
                sim = new WeatherThread(dir, pace); for (int i = 0; i < 2; i++) { air[i] = Tex(sim.W, sim.H, TextureFormat.RGBAHalf, false); wind[i] = Tex(sim.W, sim.H, TextureFormat.RGBAHalf, false); }
                small = RT("small", 1024, 512, GraphicsFormat.R8G8B8A8_UNorm); smallRain = RT("small rain", 1024, 512, GraphicsFormat.R8G8B8A8_UNorm);
                Moment One(string n) => new Moment { Low = RT(n + " low", width, width / 2, GraphicsFormat.R8G8_UNorm), Towers = RT(n + " towers", 4096, 2048, GraphicsFormat.R8G8_UNorm), Air = RT(n + " air", 1024, 512, GraphicsFormat.R16G16B16A16_SFloat), Wind = RT(n + " wind", 1024, 512, GraphicsFormat.R16G16B16A16_SFloat) };
                older = One("set 1"); newer = One("set 2"); coming = One("set 3"); map[0] = RT("low", width, width / 2, GraphicsFormat.R8G8_UNorm); map[1] = RT("towers", width, width / 2, GraphicsFormat.R8G8_UNorm); map[2] = RT("rain", 2048, 1024, GraphicsFormat.R8G8B8A8_UNorm); map[3] = RT("mist", 4096, 2048, GraphicsFormat.R8G8_UNorm); map[4] = RT("high", 4096, 2048, GraphicsFormat.R8G8_UNorm);
                RenderTexture Kinds(int i, RenderTexture like) { var t = RT("kinds", like.width, like.height, GraphicsFormat.R16_UNorm); t.filterMode = i == 1 || i == 2 ? FilterMode.Bilinear : FilterMode.Point; return t; } for (int i = 0; i < 3; i++) kind[i] = Kinds(i, map[i]); kind[5] = Kinds(5, map[4]); rise = Tex(sim.W, sim.H, TextureFormat.RGFloat, false);
                far[0] = Far3("far low", width, GraphicsFormat.R8G8B8A8_UNorm); far[1] = Far3("far towers", 4096, GraphicsFormat.R8G8B8A8_UNorm); far[2] = Far3("tops", 4096, GraphicsFormat.R8_UNorm); far[3] = Far3("far high", 4096, GraphicsFormat.R8G8B8A8_UNorm); tracks = new Tracks(sim.W, sim.H);
                mat.SetTexture("_Tiles", tiles); mat.SetTexture("_Ground", ground); cb = new CommandBuffer { name = "MiniSystem weather" }; Me = this; DontDestroyOnLoad(gameObject);
                var h = new Harmony("MiniSystem.Weather"); HarmonyMethod M(string n) => new HarmonyMethod(typeof(Weather), n);
                h.Patch(AccessTools.Method(typeof(CloudsPQS), "Update"), M(nameof(BeforeUpdate)), M(nameof(AfterUpdate))); h.Patch(AccessTools.Method(typeof(CloudsPQS), "GetMainRotationAtUT"), M(nameof(Rotation)));
                h.Patch(AccessTools.Method(typeof(CloudsRaymarchedVolume), "SampleCoverage"), M(nameof(Sample))); h.Patch(AccessTools.Method(typeof(CloudsRaymarchedVolume), "UpdateShaderParams"), M(nameof(BeforeRoll)), M(nameof(AfterRoll))); var sharp = AccessTools.PropertyGetter("KSP.Retooled.Rendering.AA.UpscaleMipBias:Current"); if (sharp != null) Bias = (Func<float>)Delegate.CreateDelegate(typeof(Func<float>), sharp); var origin = AccessTools.Method("KSP.Retooled.Rendering.AA.TemporalInputs:WorldOrigin"); if (origin != null) h.Patch(origin, M(nameof(Origin))); GameEvents.onGameStateSave.Add(OnSave); Debug.Log(TAG + "ready, map " + width + ", layers " + string.Join(", ", role.Keys));
#if TUNE
                var all = AppDomain.CurrentDomain.GetData("FarmAgent.commands") as Dictionary<string, Func<Dictionary<string, string>, string>>; if (all == null) AppDomain.CurrentDomain.SetData("FarmAgent.commands", all = new Dictionary<string, Func<Dictionary<string, string>, string>>()); all["Weather.state"] = a => State(); all["Weather.set"] = Set; all["Weather.shader"] = a => { var b = AssetBundle.LoadFromFile("Z:" + a["file"]); mat.shader = b.LoadAllAssets<Shader>().First(); b.Unload(false); drawn = double.NaN; return "shader=" + mat.shader.isSupported; }; all["Weather.kind"] = Kind; all["Weather.dump"] = Dump; all["Weather.time"] = a => { if (timing == 0) { timing = 1; StartCoroutine(Timing(float.Parse(a["seconds"]))); return null; } if (timing == 1) return null; timing = 0; return timed; }; all["Weather.film"] = a => { if (filming == 0) { filming = 1; StartCoroutine(Filming(a["file"], int.Parse(a["frames"]))); return null; } if (filming == 1) return null; filming = 0; return "done"; }; all["Weather.trace"] = a => string.Join("\n", trace);
#endif
            }
            catch (Exception e) { Debug.LogError(TAG + "off: " + e); Me = null; if (sim != null) sim.Quit = true; }
        }
        static Texture2D Tex(int w, int h, TextureFormat f, bool mips) => new Texture2D(w, h, f, mips, true) { wrapModeU = TextureWrapMode.Repeat, wrapModeV = TextureWrapMode.Clamp, filterMode = mips ? FilterMode.Trilinear : FilterMode.Bilinear };
        static RenderTexture Far3(string n, int w, GraphicsFormat f) { var t = new RenderTexture(w, w / 2, 0, f) { name = "MiniSystem weather " + n, wrapModeU = TextureWrapMode.Repeat, wrapModeV = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear, useMipMap = true, autoGenerateMips = false, anisoLevel = 8 }; t.Create(); return t; }      // with smaller copies: without them it glitters from afar, and DLSS smears that
        static RenderTexture RT(string n, int w, int h, GraphicsFormat f) { var t = new RenderTexture(w, h, 0, f, 0) { name = "MiniSystem weather " + n, wrapModeU = TextureWrapMode.Repeat, wrapModeV = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, useMipMap = false }; t.Create(); return t; }
        void OnDestroy() { foreach (var b in buf) b?.Release(); if (sim != null) { sim.Quit = true; sim.Wake(); } if (Me == this) Me = null; }
        static string Folder => Path.Combine(KSPUtil.ApplicationRootPath, "saves", HighLogic.SaveFolder ?? "default", "MiniSystemWeather");
        void OnSave(ConfigNode n) { if (begun) sim.Save(Folder); }

        // ---- the frame the clouds live in: it turns with the wind at the camera, so that EVE's fine noise, which is fixed to it, moves with the clouds there ------------------------------------------
        QuaternionD turn = QuaternionD.identity; Vector3d omega; double ut = double.NaN, shift; int frame = -1; bool begun; string game; double rate = 1, perFrame, warp = 1; float pace = 1;       // pace: weather seconds for each of the game's; every T is in the weather's
        static bool Live => HighLogic.LoadedScene == GameScenes.FLIGHT || HighLogic.LoadedScene == GameScenes.SPACECENTER || HighLogic.LoadedScene == GameScenes.TRACKSTATION;
        static QuaternionD Spin(Vector3d w, double dt) { double a = w.magnitude * dt; return a == 0 ? QuaternionD.identity : QuaternionD.AngleAxis(a * 180 / Math.PI, w.normalized); }

        void Frame(CloudsPQS any)
        {
            if (Time.frameCount == frame) return; frame = Time.frameCount; double t = Planetarium.GetUniversalTime();
            if (sim.Error != null) { Debug.LogError(TAG + sim.Error); sim.Error = null; }
            if (!begun || game != HighLogic.SaveFolder || t < ut - 1 || t - ut > Math.Max(600, Time.unscaledDeltaTime * 4 * Math.Max(TimeWarp.CurrentRate, warp)))        // another save is a jump, too, when it is only hours later: taken for time warp it sent the simulation days ahead, and it cannot go back
            {
                double lon = body.GetLongitude(Planetarium.fetch.Sun.position); shift = (((-lon / 360 * SOLAR - t) % SOLAR) + SOLAR) % SOLAR; begun = true; game = HighLogic.SaveFolder; foreach (var s in steps) sim.Return(s); steps.Clear(); at[0] = at[1] = null; if (work != null) { try { work.Wait(); } catch { } work = null; } tracks.Forget(); stage = -1;  ut = t; sim.Begin((t + shift) * pace, Folder);
            }
            warp = TimeWarp.CurrentRate; double dt = t - ut; ut = t; perFrame = dt == 0 || dt > perFrame * 3 || dt < perFrame / 3 ? dt : perFrame + (dt - perFrame) * .1; rate = perFrame / Math.Max(Time.deltaTime, .001f) * Math.Max(Time.timeScale, .01f);
            Tr = Sphere(any).transform.worldToLocalMatrix; Axes(); omega = Vector3d.Lerp(omega, Wanted(), 1 - Math.Exp(-Time.unscaledDeltaTime / 1.5)); turn = Spin(omega, dt * pace) * turn;
            for (WeatherThread.Step s; (s = sim.Next()) != null;) { steps.Add(s); while (steps.Count > 6) { var o = steps.FirstOrDefault(x => x != at[0] && x != at[1] && x != wa && x != wb); steps.Remove(o); sim.Return(o); } } Draw();
        }
        Matrix4x4 Tr; Vector3d ax, ay, az;                            // geographic axes (lat 0 lon 0, the north pole, lat 0 lon 90) in the planet's frame
        void Axes() { ax = ((Vector3d)Tr.MultiplyVector(body.GetSurfaceNVector(0, 0))).normalized; ay = ((Vector3d)Tr.MultiplyVector(body.GetSurfaceNVector(90, 0))).normalized; az = ((Vector3d)Tr.MultiplyVector(body.GetSurfaceNVector(0, 90))).normalized; }
        Vector3d Wanted()
        {
            var cam = HighLogic.LoadedSceneIsFlight && FlightCamera.fetch != null ? FlightCamera.fetch.mainCamera : HighLogic.LoadedScene == GameScenes.TRACKSTATION ? null : Camera.main; Vector3d w = cam != null ? (Vector3d)cam.transform.position : body.position; high = 1e9; if (FlightGlobals.currentMainBody != body && HighLogic.LoadedSceneIsFlight) return Vector3d.zero;
            Vector3d p = w - body.position; high = p.magnitude - body.Radius; eye = ((Vector3d)Tr.MultiplyVector(p)).normalized; if (steps.Count == 0) return omega; if (high < -5000 || high > 180000 || MapView.MapIsEnabled) return Vector3d.zero; body.GetLatLonAlt(w, out double lat, out double lon, out _); lon = ((lon + 180) % 360 + 360) % 360;
            Vector2 u = WindAt(lat, lon); double la = lat * Math.PI / 180, lo = (lon - 180) * Math.PI / 180; Vector3d g = ax * (Math.Cos(la) * Math.Cos(lo)) + ay * Math.Sin(la) + az * (Math.Cos(la) * Math.Sin(lo)), e = az * Math.Cos(lo) - ax * Math.Sin(lo), n = ay * Math.Cos(la) - (ax * Math.Cos(lo) + az * Math.Sin(lo)) * Math.Sin(la);
            return Vector3d.Cross(g, e * u.x + n * u.y) / body.Radius * (1 - Mathf.Clamp01((float)(high - 90000) / 90000));
        }
        WeatherThread.Step Nearest() { WeatherThread.Step n = steps[0]; foreach (var s in steps) if (Math.Abs(s.T - (ut + shift) * pace) < Math.Abs(n.T - (ut + shift) * pace)) n = s; return n; }
        public Vector2 WindAt(double lat, double lon360)
        {
            var s = Nearest(); float x = (float)(lon360 / 360 * sim.W - .5), y = Mathf.Clamp((float)((90 - lat) / 180 * sim.H - .5), 0, sim.H - 1.001f); int i = Mathf.FloorToInt(x), j = (int)y; x -= i; y -= j;
            float V(int a, int b, int c) => Mathf.HalfToFloat(BitConverter.ToUInt16(s.Wind, ((b * sim.W + (a + sim.W) % sim.W) * 4 + c) * 2)); float L(int c) => Mathf.Lerp(Mathf.Lerp(V(i, j, c), V(i + 1, j, c), x), Mathf.Lerp(V(i, j + 1, c), V(i + 1, j + 1, c), x), y); return new Vector2(L(0), L(1));
        }

        // ---- how high the clouds stand. EVE gives a layer one height for the whole planet. Here every cloud has that of its own place: the kind map says which column of a table to use, the table (shader, "Table") holds
        // clouds of every base, top and shape, and the layer reaches from the lowest to the highest cloud in view
        const float BASE = 1750, TOP = 11450;                         // of EVE's low clouds and towers, m above the sea
        static readonly int[] KINDS = { 64 * 256, 256, 64 * 2, 0, 0, 128 * 32 }, MAIN_KIND = { 1, 2, 1, 0, 0, 0 };      // columns of the table; the kind whose noise the layer takes
        float baseNow = BASE, topNow = TOP, seenLow = BASE, seenHigh = BASE, seenTop = TOP; Texture2D rise; readonly RenderTexture[] kind = new RenderTexture[6];
        class Table { public RenderTexture Curve, Sums; public Vector2 Shell, One; public Vector4[] Kinds; public float[] White; public Texture From; } readonly Dictionary<CloudsRaymarchedVolume, Table> tables = new Dictionary<CloudsRaymarchedVolume, Table>();
        class Rises { public float[] Field; public float Base, Top, Low, High, Tops; } Rises rises;
        // on a thread of the pool: heights at time t, 0 at levels = 0 the same everywhere; at the camera; the lowest and highest in view
        Rises Heights(WeatherThread.Step a, WeatherThread.Step b, double t, Vector3 g, double height)
        {
            int W = sim.W, H = sim.H; var o = new Rises { Field = new float[W * H * 2], Low = 1e9f }; float s = Mathf.Clamp01((float)((t - a.T) / (b.T - a.T))); for (int c = 0; c < W * H; c++) { o.Field[2 * c] = Mathf.Lerp(BASE, Mathf.Lerp(a.Base[c], b.Base[c], s), levels); o.Field[2 * c + 1] = Mathf.Lerp(TOP, Mathf.Lerp(a.Top[c], b.Top[c], s), levels); }
            double r = body.Radius, reach = Math.Min(Math.Acos(r / (r + Math.Max(height, 0))) + Math.Acos(r / (r + 13000)) + .1, Math.PI); float most = Mathf.Cos((float)reach);
            for (int j = 0; j < H; j++) { float la = Mathf.PI * (j + .5f) / H, y = Mathf.Cos(la), q = Mathf.Sin(la); for (int i = 0; i < W; i++) { float lo = 2 * Mathf.PI * ((i + .5f) / W - .5f), d = g.y * y + q * (g.x * Mathf.Cos(lo) + g.z * Mathf.Sin(lo)); if (d < most) continue; float x = o.Field[2 * (j * W + i)], z = o.Field[2 * (j * W + i) + 1]; if (x < o.Low) o.Low = x; if (x > o.High) o.High = x; if (z > o.Tops) o.Tops = z; } }
            { float x = (Mathf.Atan2(g.z, g.x) / (2 * Mathf.PI) + .5f) * W - .5f, y = Mathf.Clamp(Mathf.Acos(Mathf.Clamp(g.y, -1, 1)) / Mathf.PI * H - .5f, 0, H - 1.001f); int i = Mathf.FloorToInt(x), j = (int)y; x -= i; y -= j; float V(int p, int q, int c) => o.Field[2 * (q * W + (p + W) % W) + c]; float At(int c) => Mathf.Lerp(Mathf.Lerp(V(i, j, c), V(i + 1, j, c), x), Mathf.Lerp(V(i, j + 1, c), V(i + 1, j + 1, c), x), y); o.Base = At(0); o.Top = At(1); }
            return o;
        }
        void Raise() { var o = rises; rises = null; if (o == null) return; rise.SetPixelData(o.Field, 0); rise.Apply(false); mat.SetTexture("_Rise", rise); baseNow = o.Base; topNow = o.Top; seenLow = o.Low; seenHigh = o.High; seenTop = o.Tops; }
        // the heights as the shader has them (span()), of the layer at one place
        static Vector2 Span(int r, float low, float top) => r == 0 ? new Vector2(low, low + 5700) : r == 1 ? new Vector2(low, Mathf.Max(top, low + 3000)) : r == 5 ? new Vector2(top - 1450, top + 50) : new Vector2(-20, low + 400);
        static readonly int INNER = Shader.PropertyToID("innerSphereRadius"), OUTER = Shader.PropertyToID("outerSphereRadius"), THICK = Shader.PropertyToID("layerHeight"), THIN = Shader.PropertyToID("invLayerHeight"), CURVE = Shader.PropertyToID("DensityCurve"), SUMS = Shader.PropertyToID("AccumulatedVerticalCoverageTexture"), PROPS = Shader.PropertyToID("cloudTypeProperties0"), WHITE = Shader.PropertyToID("multipleScatteringBrightnessArray");
        static readonly AccessTools.FieldRef<CloudsRaymarchedVolume, Lightning> Bolts = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, Lightning>("lightning"); static readonly AccessTools.FieldRef<Lightning, float> Strike = AccessTools.FieldRefAccess<Lightning, float>("spawnDistanceFromParent"); static readonly AccessTools.FieldRef<CloudsRaymarchedVolume, Texture2D> SumsOf = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, Texture2D>("accumulatedVerticalCoverageTexture");
        void Place(CloudsRaymarchedVolume v, int r, Material shadow)
        {
            if (r == 3) return; float R = (float)body.Radius; Vector2 one = new Vector2(Mathf.Round(baseNow / 100) * 100, Mathf.Round(topNow / 100) * 100), z = Span(r, baseNow, topNow); if (r != 4) { z.x = r == 1 ? one.x : Span(r, seenLow - 70, topNow).x; if (r == 5) z.x = 3400; z.y = Span(r, r == 1 ? one.x : seenHigh + 70, seenTop + 210).y; z.x = Mathf.Floor(z.x / 200) * 200; z.y = Mathf.Ceil(z.y / 200) * 200; }
            var bolts = Bolts(v); if (bolts != null) Strike(bolts) = R + baseNow + 250;           // inside the layer of rain, or EVE makes none
            Inner(v) = R + z.x; Outer(v) = R + z.y; Table t = null; if (r != 4) t = Draw(v, r, z, r == 1 ? new Vector2(one.x, 0) : Vector2.zero);
            foreach (var m in new[] { v.RaymarchedCloudMaterial, v.ReflectionProbeRaymarchedCloudMaterial, shadow }) if (m != null)
            {
                m.SetFloat(INNER, R + z.x); m.SetFloat(OUTER, R + z.y); m.SetFloat(THICK, z.y - z.x); m.SetFloat(THIN, 1 / (z.y - z.x)); if (t == null) continue;
                m.SetTexture(KIND, kind[r]); m.SetVector(M2, new Vector4(1, 0, 0, 0)); m.SetFloat(U2, 1); m.SetTexture(CURVE, t.Curve); m.SetTexture(SUMS, t.Sums); m.SetVectorArray(PROPS, t.Kinds); m.SetFloatArray(WHITE, t.White);
            }
        }
        // ---- rolling: EVE moves a layer's noise upwards at one speed. The towers get that of the wind at the camera. The low clouds get two noises, one rolling slowly and one fast, and the shader of the kind map shares them out
        // by the wind at each place (code()). EVE's shader mixes the noise of two neighbouring kinds, each at its own offset, so the layer is given two kinds, all else alike
        static readonly AccessTools.FieldRef<CloudsRaymarchedVolume, float> Up = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, float>("upwardsCloudSpeed"); static readonly AccessTools.FieldRef<CloudsRaymarchedVolume, Transform> Holder = AccessTools.FieldRefAccess<CloudsRaymarchedVolume, Transform>("parentTransform");
        static readonly int OFFSETS = Shader.PropertyToID("baseNoiseOffsets"), KINDCOUNT = Shader.PropertyToID("numberOfCloudTypes");
        Vector3d slow, fast; int rolled = -1; float blow;
        static void BeforeRoll(CloudsRaymarchedVolume __instance)
        {
            var me = Me; if (me == null || !me.Ready || !Live || !me.volumes.TryGetValue(__instance, out int r) || r > 1) return;
            if (me.rolled != Time.frameCount) me.blow = Mathf.SmoothStep(0, 1, ((float)(me.omega.magnitude * me.body.Radius) - 4) / 7);      // omega: the wind at the camera, already smoothed
            Up(__instance) = Mathf.Lerp(me.roll.x, me.roll.y, me.blow);
        }
        static void AfterRoll(CloudsRaymarchedVolume __instance)
        {
            var me = Me; if (me == null || !me.Ready || !Live || !me.volumes.TryGetValue(__instance, out int r) || r != 0 || Holder(__instance) == null) return;
            Vector3d dir = (Vector3)__instance.CloudRotationMatrix.MultiplyVector(Holder(__instance).position.normalized); double dt = Utils.Tools.GetDeltaTime();
            if (me.rolled != Time.frameCount) { me.rolled = Time.frameCount; me.slow += dir * (dt * me.roll.x); me.fast += dir * (dt * me.roll.y); }
            var c = __instance.CloudTypes; double tiling = c[Math.Min(MAIN_KIND[0], c.Count - 1)].BaseNoiseTiling; Vector4 Wrap(Vector3d v) { v /= tiling; return new Vector4((float)(v.x - Math.Truncate(v.x)), (float)(v.y - Math.Truncate(v.y)), (float)(v.z - Math.Truncate(v.z))); }
            var a = Enumerable.Repeat(Wrap(me.fast), c.Count).ToArray(); a[0] = Wrap(me.slow);
            foreach (var m in new[] { __instance.RaymarchedCloudMaterial, __instance.ReflectionProbeRaymarchedCloudMaterial }) if (m != null) { m.SetVectorArray(OFFSETS, a); TwoNoises(m); }        // not the shadows' material: with two noises its shadows all but vanished
        }
        static void TwoNoises(Material m)
        {
            m.SetInt(KINDCOUNT, 2); foreach (string k in m.shaderKeywords) if (k.EndsWith("_SINGLE_NOISE_SCALE_ON")) { m.DisableKeyword(k); m.EnableKeyword(k.Substring(0, k.Length - 2) + "OFF"); }
        }
        Table Draw(CloudsRaymarchedVolume v, int r, Vector2 z, Vector2 one)
        {
            if (!tables.TryGetValue(v, out var t))
            {
                if (tables.Count > 20) { foreach (var x in tables.Values) { x.Curve.Release(); x.Sums.Release(); } tables.Clear(); }
                tables[v] = t = new Table { Curve = RT("table", KINDS[r], 512, GraphicsFormat.R16G16_SFloat), Sums = RT("sums", KINDS[r], 128, GraphicsFormat.R16_SFloat) }; t.Curve.wrapModeU = t.Sums.wrapModeU = TextureWrapMode.Clamp;
            }
            if (t.From == Curves(v) && t.Shell == z && t.One == one) return t; if (t.One != one) t.From = null; mat.SetVector("_One", one); var old = RenderTexture.active; var c = v.CloudTypes; float most = c.Max(x => x.Density); var main = c[Math.Min(MAIN_KIND[r], c.Count - 1)]; var dense = new float[12]; for (int i = 0; i < 12; i++) dense[i] = c[Math.Min(i, c.Count - 1)].Density;
            t.Kinds = Enumerable.Repeat(new Vector4(most, 1 / main.BaseNoiseTiling, Mathf.Clamp(1 - main.NoiseEdgeHardness, 1e-10f, 1), main.CurlNoiseStrength), c.Count).ToArray(); t.White = Enumerable.Repeat(main.MultipleScatteringBrightness, c.Count).ToArray();
            mat.SetTexture("_Curve", Curves(v)); mat.SetFloatArray("_Dense", dense); mat.SetInt("_Layer", r); mat.SetVector("_Shell", new Vector4(z.x, z.y, c.Count, most)); Pass(14, t.Curve);
            if (t.From != Curves(v)) { mat.SetTexture("_Sums", SumsOf(v)); mat.SetVector("_Shell", new Vector4(0, 0, c.Max(x => x.MaxAltitude) - c.Min(x => x.MinAltitude), 1)); Pass(15, t.Sums); }
            t.From = Curves(v); t.Shell = z; t.One = one; RenderTexture.active = old; return t;
        }

        // ---- drawing: one set of maps for a moment a little ahead, a slice each frame, shown when that moment has come ----------------------------------------------------------------------------------
        int stage = -1, slices; double goal, drawn = double.NaN, began, cycle; public int Sets;
        void Pass(int p, RenderTexture to, params Rect[] parts)                                     // parts in texels
        {
            mat.SetVector("_Size", new Vector4(1f / to.width, 1f / to.height, (float)(2 * Math.PI * body.Radius / to.width))); cb.Clear(); int two = Array.IndexOf(map, to); two = two < 0 ? -1 : two == 4 ? 5 : two; if (two >= 0 && kind[two] != null) cb.SetRenderTarget(new RenderTargetIdentifier[] { to, kind[two] }, to.depthBuffer); else cb.SetRenderTarget(to);
            if (parts.Length == 0) cb.DrawProcedural(Matrix4x4.identity, mat, p, MeshTopology.Triangles, 3); foreach (var r in parts) { cb.EnableScissorRect(r); cb.DrawProcedural(Matrix4x4.identity, mat, p, MeshTopology.Triangles, 3); } if (parts.Length > 0) cb.DisableScissorRect(); Graphics.ExecuteCommandBuffer(cb);
        }
        static Rect Slice(RenderTexture t, int i, int of) { int a = t.height * i / of; return new Rect(0, a, t.width, t.height * (i + 1) / of - a); }
        void Buffer(int i, string name, Array data, int n, int size) { n = Math.Max(n, 1); if (buf[i] == null || buf[i].count < n) { buf[i]?.Release(); buf[i] = new ComputeBuffer(Math.Max(n * 5 / 4, 64), size); } if (data.Length > 0) buf[i].SetData(data, 0, 0, Math.Min(name.EndsWith("Cells") ? 2 * n : n, data.Length));        // counts elements of the array: a cell is two of them 
            mat.SetBuffer(name, buf[i]);
        }
        void Axis(QuaternionD q, Vector4[] to) { q = QuaternionD.Inverse(q); for (int i = 0; i < 3; i++) { Vector3d v = q * (i == 0 ? ax : i == 1 ? ay : az); to[i] = new Vector4((float)v.x, (float)v.y, (float)v.z); } }
        void Draw()
        {
            var old = RenderTexture.active; double T = (ut + shift) * pace; int low = rate < 20 ? 32 : rate < 200 ? 16 : rate < 2000 ? 8 : 4, top = Math.Max(2, low / 4);
            if (stage < 0 && work == null)
            {
                double ahead = perFrame * pace * (low + top + 7); goal = T + ahead; sim.Want(goal + Math.Max(900, 2 * ahead)); if (shown && Math.Abs(goal - drawn) < .05) goto present;
                WeatherThread.Step a = null, b = null; foreach (var s in steps.OrderBy(x => x.T)) if (s.T <= goal) a = s; else { b = s; break; }
                if (b == null && a != null && rate * pace > 500) { b = a; a = steps.Where(x => x.T < b.T).OrderByDescending(x => x.T).FirstOrDefault(); goal = Math.Min(goal, b.T); }                                      // the simulation is behind in time warp: show the newest it has
                if (a != null && b != null && rate * pace < 500 && b.T - a.T > 7200) { begun = false; Debug.LogWarning(TAG + "the simulation is " + ((b.T - T) / 3600).ToString("F0") + " h ahead: started again"); goto present; }
                if (a == null || b == null) goto present; slices = low; wa = a; wb = b; double t = goal, up = high; var g = new Vector3((float)Vector3d.Dot(eye, ax), (float)Vector3d.Dot(eye, ay), (float)Vector3d.Dot(eye, az)); work = Task.Run(() => { tracks.Go(a, b, t); rises = Heights(a, b, t, g, up); }); began = Time.realtimeSinceStartup;
            }
            else if (stage < 0 && work.IsCompleted)
            {
                if (work.IsFaulted) { Debug.LogError(TAG + work.Exception); work = null; return; } work = null; Raise(); Load(0, wa); Load(1, wb); stage = 0;
                Buffer(0, "_Patches", tracks.Patches, tracks.Patches.Length, 52); Buffer(1, "_Towers", tracks.Towers, tracks.TowerCount, 48); Buffer(2, "_PatchCells", tracks.PatchCells, tracks.PatchCells.Length / 2, 8); Buffer(3, "_TowerCells", tracks.TowerCells, tracks.TowerCells.Length / 2, 8); Buffer(4, "_PatchList", tracks.PatchList, tracks.PatchN, 4); Buffer(5, "_TowerList", tracks.TowerList, tracks.TowerN, 4);
                Axis(Spin(omega, goal - T) * turn, coming.Turn); coming.T = goal; mat.SetVector("_Step", new Vector4((float)(goal - wa.T), (float)(wb.T - goal), (float)((goal - wa.T) / (wb.T - wa.T)))); mat.SetVector("_Shape", shape); mat.SetVector("_Sky", sky); mat.SetFloat("_Mood", mood); mat.SetFloat("_Shield", shield); mat.SetVector("_Look", new Vector4(cover, soft, mountains, tallness));
            }
            if (stage >= 0)
            {
                int k = stage++; mat.SetVectorArray("_Turn", coming.Turn); mat.SetTexture("_Air", coming.Air); mat.SetTexture("_Wind", coming.Wind);
                if (k == 0) { mat.SetTexture("_Air0", air[0]); mat.SetTexture("_Wind0", wind[0]); mat.SetTexture("_Air1", air[1]); mat.SetTexture("_Wind1", wind[1]); mat.SetVector("_Size", new Vector4(1f / coming.Air.width, 1f / coming.Air.height, 0)); cb.Clear(); cb.SetRenderTarget(new RenderTargetIdentifier[] { coming.Air, coming.Wind }, coming.Air.depthBuffer); cb.DrawProcedural(Matrix4x4.identity, mat, 0, MeshTopology.Triangles, 3); Graphics.ExecuteCommandBuffer(cb); }
                else if (k <= slices) Pass(1, coming.Low, Slice(coming.Low, k - 1, slices));
                else if (k <= slices + top) Pass(2, coming.Towers, Slice(coming.Towers, k - slices - 1, top));
                else if (k < slices + top + 14 && goal > T + perFrame * pace / 2) { }                      // early: wait for the moment the set is for
                else
                {
                    var o = older; older = newer; newer = coming; coming = o; stage = -1; drawn = goal; cycle = Time.realtimeSinceStartup - began; whole = !shown; shown = true; fresh = true; if (Sets++ == 0) Debug.Log(TAG + "first maps shown; " + sim.Said);
#if TUNE
                    trace.Add($"{Time.frameCount} T={T:F0} goal={goal:F0} a={wa.T:F0} omega={omega.magnitude * body.Radius:F2} tracks={tracks.Ms:F1}ms towers={tracks.TowerCount} lists={tracks.PatchN}/{tracks.TowerN}"); if (trace.Count > 40) trace.RemoveAt(0);
#endif
                }
            }
        present:
            if (shown)
            {
                // this moment, one set back, from the last two sets
                double gap = newer.T - older.T; var from = Sets > 1 && gap > 0 && gap < 40000 ? older : newer; if (from == newer) gap = 0; double x = gap > 0 ? Math.Max(0, Math.Min(1.5, (T - newer.T) / gap)) : 1; Axis(turn, turns); mat.SetVectorArray("_Turn", turns); mat.SetVectorArray("_TurnA", from.Turn); mat.SetVectorArray("_TurnB", newer.Turn);
                mat.SetTexture("_LowA", from.Low); mat.SetTexture("_TowersA", from.Towers); mat.SetTexture("_AirA", from.Air); mat.SetTexture("_WindA", from.Wind); mat.SetTexture("_LowB", newer.Low); mat.SetTexture("_TowersB", newer.Towers); mat.SetTexture("_AirB", newer.Air); mat.SetTexture("_WindB", newer.Wind);
                mat.SetVector("_Slide", new Vector4((float)(x * gap), (float)((1 - x) * gap), Mathf.Clamp01((float)x), white));
                if (!Far || high < 300000) for (int i = 0; i < 5; i++) { var r = View(map[i]); if (whole || r.Length > 0) Pass(i < 4 ? 3 + i : 12, map[i], whole ? new Rect[0] : r); } whole = false;
                Afar();
                if (fresh)
                {
                    mat.SetTexture("_Src", map[0]); mat.SetTexture("_Src2", map[1]); Pass(10, small); Graphics.Blit(map[2], smallRain); mat.SetTexture("_Src", map[2]); foreach (var v in volumes) if (v.Value == 2) { var t = Wet(v.Key)?.AccumulationTexture; if (t != null) Pass(9, t); }
                    if (SystemInfo.supportsAsyncGPUReadback) { AsyncGPUReadback.Request(small, 0, r => { if (!r.hasError) Copy(r, ref clouds); }); AsyncGPUReadback.Request(smallRain, 0, r => { if (!r.hasError) Copy(r, ref rains); }); } fresh = false;
                }
            }
            RenderTexture.active = old;
        }
        // the maps for orbit and map view: a band each frame, all at once when the clouds move by more than a fraction of a texel meanwhile
        static readonly int[] SEEN = { 0, 1, 3 }; int band; bool wasFar; float white = .5f; Vector4 light = new Vector4(.6f, 2.5f, 2, .15f);
        void Afar()
        {
            float bias = Bias == null ? 0 : Mathf.Min(0, Bias() + 1); foreach (int i in SEEN) if (far[i].mipMapBias != bias) far[i].mipMapBias = bias;       // as sharp as the picture DLSS makes, not sharper: that glitters
            bool now = Far; int of = !now ? 32 : !wasFar ? 1 : Mathf.Clamp((int)(300 / Math.Max(30 * Math.Abs(perFrame), 1e-3)), 1, 16); wasFar = now; if (band >= of) band = 0;
            Vector3d s = ((Vector3d)Tr.MultiplyVector(Planetarium.fetch.Sun.position - body.position)).normalized; mat.SetVector("_Sun", new Vector4((float)Vector3d.Dot(s, ax), (float)Vector3d.Dot(s, ay), (float)Vector3d.Dot(s, az))); mat.SetVector("_Light", light);
            if (band == 0) { Pass(11, far[2]); far[2].GenerateMips(); } mat.SetTexture("_Tops", far[2]);
            foreach (int i in SEEN) { int p = i < 2 ? 7 + i : 13; if (of == 1) Pass(p, far[i]); else Pass(p, far[i], Slice(far[i], band, of)); if (now || band == of - 1) far[i].GenerateMips(); } band = (band + 1) % of;
        }
        // Retooled tells DLSS that whatever stands still in the map's own space drifts with the planet's way round the Sun. But the map moves along with the planet: without this DLSS smears a planet that stands still on the screen
        static bool Origin(ref Vector3d __result) { if (!steady || !MapView.MapIsEnabled && HighLogic.LoadedScene != GameScenes.TRACKSTATION) return true; __result = Vector3d.zero; return false; }
        static bool steady = true; static Func<float> Bias;      // what Retooled gives all textures: 1 sharper than that
        bool whole, fresh; Vector3d eye; double high = 1e9;      // the camera, in the planet's frame
        // the texels of a map that the camera can see: a cap round the place below it, as one or two rectangles
        Rect[] View(RenderTexture t)
        {
            if (high > 300000) return new Rect[0]; double r = body.Radius, reach = Math.Acos(r / (r + Math.Max(high, 0))) + Math.Acos(r / (r + 13000)) + .02; Vector3d d = (QuaternionD.Inverse(turn) * eye).normalized; double la = Math.Acos(Math.Max(-1, Math.Min(1, d.y))), lo = (.5 + Math.Atan2(d.x, d.z) / (2 * Math.PI)) * t.width;
            int y0 = Math.Max(0, (int)((la - reach) / Math.PI * t.height) - 1), y1 = Math.Min(t.height, (int)((la + reach) / Math.PI * t.height) + 2); double x = la - reach <= 0 || la + reach >= Math.PI ? 1 : Math.Sin(reach) / Math.Sin(la); if (x >= 1) return new[] { new Rect(0, y0, t.width, y1 - y0) };
            double w = Math.Asin(x) / (2 * Math.PI) * t.width + 2; int a = (int)Math.Floor(lo - w), b = (int)Math.Ceiling(lo + w); if (b - a >= t.width) return new[] { new Rect(0, y0, t.width, y1 - y0) };
            if (a < 0) return new[] { new Rect(0, y0, b, y1 - y0), new Rect(a + t.width, y0, -a, y1 - y0) }; if (b > t.width) return new[] { new Rect(a, y0, t.width - a, y1 - y0), new Rect(0, y0, b - t.width, y1 - y0) }; return new[] { new Rect(a, y0, b - a, y1 - y0) };
        }
        readonly List<string> trace = new List<string>();
        bool Far => MapView.MapIsEnabled || HighLogic.LoadedScene == GameScenes.TRACKSTATION || HighLogic.LoadedSceneIsFlight && (FlightGlobals.currentMainBody != body || FlightGlobals.ship_altitude > 120000);
        readonly Vector4[] turns = new Vector4[3];
        void Load(int i, WeatherThread.Step s) { if (at[i] == s) return; int o = 1 - i; if (at[o] == s) { var t = air[0]; air[0] = air[1]; air[1] = t; t = wind[0]; wind[0] = wind[1]; wind[1] = t; var x = at[0]; at[0] = at[1]; at[1] = x; return; } air[i].SetPixelData(s.Air, 0); air[i].Apply(false); wind[i].SetPixelData(s.Wind, 0); wind[i].Apply(false); at[i] = s; }

        // ---- EVE ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
        static int Role(CloudsPQS c) { var me = Me; if (me == null) return -1; if (!me.layers.TryGetValue(c, out int r)) { r = me.role.TryGetValue(c.gameObject.name, out int x) ? x : -1; if (me.layers.Count > 200) me.layers.Clear(); me.layers[c] = r; } return r; }
        static void BeforeUpdate(CloudsPQS __instance)
        {
            int r = Role(__instance); if (r < 0 || !Live || Sphere(__instance) == null || !Me.on) return; Me.Frame(__instance); if (!Me.Ready) return; Period(__instance) = Me.omega * Me.pace / (2 * Math.PI); var v = Volume(__instance);
            if (v != null) { if (Me.volumes.Count > 100) Me.volumes.Clear(); Me.volumes[v] = r; }
        }
        static bool Rotation(CloudsPQS __instance, ref QuaternionD mainRotationQ, ref Matrix4x4 mainRotationMatrix)
        {
            if (Role(__instance) < 0 || !Live || Me == null || !Me.Ready) return true; mainRotationQ = Me.turn; mainRotationMatrix = Matrix4x4.TRS(Vector3.zero, Me.turn, Vector3.one).inverse; return false;
        }
        static readonly int COVER = Shader.PropertyToID("CloudCoverage"), KIND = Shader.PropertyToID("CloudType"), M1 = Shader.PropertyToID("alphaMask1"), M2 = Shader.PropertyToID("alphaMask2"), U1 = Shader.PropertyToID("useAlphaMask1"), U2 = Shader.PropertyToID("useAlphaMask2"), MAIN = Shader.PropertyToID("_MainTex");
        static void Bind(Material m, Texture t, bool snow) { if (m == null) return; m.SetTexture(COVER, t); m.SetVector(M1, snow ? new Vector4(0, 0, 1, 0) : new Vector4(1, 0, 0, 0)); m.SetFloat(U1, 1); if (snow) return; m.SetTexture(KIND, t); m.SetVector(M2, new Vector4(0, 1, 0, 0)); m.SetFloat(U2, 1); }
        static void AfterUpdate(CloudsPQS __instance)
        {
            int r = Role(__instance); if (r < 0 || !Live) return; var v = Volume(__instance); var f = Flat(__instance);
#if TUNE
            if (Me.shown) foreach (var m in new[] { v?.RaymarchedCloudMaterial, v?.ReflectionProbeRaymarchedCloudMaterial, f?.ScreenSpaceShadowMaterial, f?.CloudRenderingMaterial, f == null ? null : Shade(f)?.material }) if (m != null) { if (!Me.painted.TryGetValue(m, out var old)) Me.painted[m] = old = new Material(m); if (!Me.on) foreach (int id in new[] { COVER, KIND, MAIN }) if (old.HasProperty(id)) m.SetTexture(id, old.GetTexture(id)); if (!Me.on && old.HasProperty(U1) && old.HasProperty(U2)) { m.SetVector(M1, old.GetVector(M1)); m.SetVector(M2, old.GetVector(M2)); m.SetFloat(U1, old.GetFloat(U1)); m.SetFloat(U2, old.GetFloat(U2)); } }
#endif
            if (!Me.Ready) return; var t = Me.map[r == 4 ? 2 : r == 5 ? 4 : r];
            if (v != null) { Bind(v.RaymarchedCloudMaterial, t, r == 4); Bind(v.ReflectionProbeRaymarchedCloudMaterial, t, r == 4); Me.Place(v, r, f?.ScreenSpaceShadowMaterial); }
            if (f != null && (r < 2 || r == 5)) { Bind(f.ScreenSpaceShadowMaterial, t, false); var o = Me.far[r == 5 ? 3 : r]; if (f.CloudRenderingMaterial != null) f.CloudRenderingMaterial.SetTexture(MAIN, o); var s = Shade(f); if (s != null && s.material != null) s.material.SetTexture(MAIN, o); }
        }
        Color32[] clouds, rains; static void Copy(AsyncGPUReadbackRequest r, ref Color32[] to) { var d = r.GetData<Color32>(); if (to == null || to.Length != d.Length) to = new Color32[d.Length]; d.CopyTo(to); }
        static Vector4 Look(Color32[] a, Vector3 d)
        {
            float x = (.5f + Mathf.Atan2(d.x, d.z) / (2 * Mathf.PI)) * 1024 - .5f, y = Mathf.Clamp(Mathf.Acos(Mathf.Clamp(d.y, -1, 1)) / Mathf.PI * 512 - .5f, 0, 510.99f); int i = Mathf.FloorToInt(x), j = (int)y; x -= i; y -= j; Vector4 V(int p, int q) { var c = a[q * 1024 + ((p % 1024) + 1024) % 1024]; return new Vector4(c.r, c.g, c.b, c.a) / 255; }
            return Vector4.Lerp(Vector4.Lerp(V(i, j), V(i + 1, j), x), Vector4.Lerp(V(i, j + 1), V(i + 1, j + 1), x), y);
        }
        // what rain, drops, wet ground, sounds and lightning ask EVE for: how much of this layer is at a point
        static bool Sample(CloudsRaymarchedVolume __instance, Vector3 worldPosition, ref float cloudType, bool planetRadiusCheck, ref float __result)
        {
            var me = Me; if (me == null || !me.Ready || !me.volumes.TryGetValue(__instance, out int r)) return true; var a = r < 2 ? me.clouds : me.rains; cloudType = 0; __result = 0; if (a == null || r == 3 || r == 5) return false;
            Vector3 d = __instance.CloudRotationMatrix.MultiplyPoint(worldPosition); float m = d.magnitude; if (planetRadiusCheck && m < me.body.Radius) return false; var z = Span(r, me.baseNow, me.topNow); float h = (m - (float)me.body.Radius - z.x) / (z.y - z.x); if (h > 1 || h < 0) return false;
            var c = Look(a, d / m); float cov = r == 0 || r == 2 ? c.x : c.z; cloudType = r == 0 || r == 2 ? c.y : r == 1 ? c.w : 0; __result = cov * Curves(__instance).GetPixelBilinear(cloudType, h).r * __instance.CurrentTimeFadeCoverage * __instance.CurrentTimeFadeDensity; return false;
        }
#if TUNE
        readonly Dictionary<Material, Material> painted = new Dictionary<Material, Material>();        // the painted maps, for comparison: Weather.set on=0
        string State() { var s = steps.Count > 0 ? steps[steps.Count - 1] : null; return $"ready={Ready} sets={Sets} cycle={cycle:F2}s steps={sim.Count} stepMs={sim.StepMs:F1} broken={sim.Broken} ut={ut:F0} T={(ut + shift) * pace:F0} drawn={drawn:F0} newest={s?.T:F0} rate={rate:F1} omega={omega.magnitude * body.Radius:F1}m/s layers={layers.Count(x => x.Value >= 0)} base={baseNow:F0} top={topNow:F0} seen={seenLow:F0}..{seenHigh:F0},{seenTop:F0} bolts={AccessTools.Field(typeof(Lightning), "currentCount").GetValue(volumes.Where(x => x.Value == 2).Select(x => Bolts(x.Key)).FirstOrDefault())} bias={far[0].mipMapBias:F2} said={sim.Said} saved={sim.Saved}"; }
        string Set(Dictionary<string, string> a) { float N(string k, float v) => a.TryGetValue(k, out string s) ? float.Parse(s, System.Globalization.CultureInfo.InvariantCulture) : v; cover = N("cover", cover); soft = N("softness", soft); mountains = N("mountains", mountains); tallness = N("height", tallness); levels = N("levels", levels); roll = new Vector2(N("rollCalm", roll.x), N("rollGale", roll.y)); on = N("on", on ? 1 : 0) > 0; steady = N("steady", steady ? 1 : 0) > 0; light = new Vector4(N("shadow", light.x), N("relief", light.y), N("tall", light.z), N("veil", light.w)); white = N("white", white); shape = new Vector4(N("anvil", shape.x), N("column", shape.y), N("most", shape.z), N("wide", shape.w)); sky = new Vector4(N("fair", sky.x), N("full", sky.y), N("thin", sky.z), N("clumps", sky.w)); mood = N("groups", mood); shield = N("high", shield); drawn = double.NaN; return $"cover={cover} softness={soft} mountains={mountains} height={tallness} on={on}"; }
        // changes one of the towers' kinds of cloud while the game runs: Weather.kind of=core density=.003 baseNoiseTiling=4000 noiseEdgeHardness=.9 curve=height:value:in:out;...   what is found goes into MiniSystemWeather.cfg
        string Kind(Dictionary<string, string> a)
        {
            var c = System.Globalization.CultureInfo.InvariantCulture; var v = volumes.First(x => x.Value == (a.TryGetValue("layer", out string l) ? int.Parse(l) : 1)).Key; var t = v.CloudTypes.First(x => x.TypeName == a["of"]);
            foreach (string k in new[] { "density", "baseNoiseTiling", "noiseEdgeHardness" }) if (a.TryGetValue(k, out string s)) AccessTools.Field(typeof(CloudType), k).SetValue(t, float.Parse(s, c));
            if (a.TryGetValue("curve", out string q)) { var f = new FloatCurve(); foreach (string k in q.Split(';')) { var n = k.Split(':').Select(x => float.Parse(x, c)).ToArray(); f.Add(n[0], n[1], n[2], n[3]); } AccessTools.Field(typeof(CloudType), "coverageCurve").SetValue(t, f); }
            if (a.TryGetValue("step", out string e)) { v.RaymarchedCloudMaterial.SetFloat("baseStepSize", float.Parse(e, c)); } if (a.TryGetValue("most", out e)) v.RaymarchedCloudMaterial.SetFloat("maxStepSize", float.Parse(e, c)); if (a.TryGetValue("sky", out e)) v.RaymarchedCloudMaterial.SetFloat("skylightMultiplier", float.Parse(e, c));
            AccessTools.Method(typeof(CloudsRaymarchedVolume), "ProcessCloudTypes").Invoke(v, null); foreach (var x in tables.Values) x.From = null; var put = AccessTools.Method(typeof(CloudsRaymarchedVolume), "SetCloudTypesShaderParams"); foreach (var m in new[] { v.RaymarchedCloudMaterial, v.ReflectionProbeRaymarchedCloudMaterial }) if (m != null) put.Invoke(v, new object[] { m, false });
            return $"{t.TypeName} density={t.Density} tiling={t.BaseNoiseTiling}";
        }
        int timing; string timed; System.Collections.IEnumerator Timing(float seconds)         // frame times without a cap
        {
            int v = QualitySettings.vSyncCount, r = Application.targetFrameRate; QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; for (int i = 0; i < 60; i++) yield return null; var t = new List<float>(); float end = Time.realtimeSinceStartup + seconds; while (Time.realtimeSinceStartup < end) { yield return null; t.Add(Time.unscaledDeltaTime * 1000); }
            QualitySettings.vSyncCount = v; Application.targetFrameRate = r; t.Sort(); timed = $"mean={t.Average():F2}ms median={t[t.Count / 2]:F2} p99={t[t.Count * 99 / 100]:F2} worst={t[t.Count - 1]:F1}"; timing = 2;
        }
        int filming; System.Collections.IEnumerator Filming(string file, int frames)          // the far maps, fixed to the planet, 2048 x 1024, low clouds and towers over each other
        {
            Time.captureFramerate = 60; var t = RT("film", 2048, 1024, GraphicsFormat.R8G8B8A8_UNorm); var p = new Texture2D(2048, 1024, TextureFormat.RGBA32, false, true); for (int i = 0; i < 20; i++) yield return null;
            using (var f = File.Create("Z:" + file)) for (int i = 0; i < frames; i++) { yield return new WaitForEndOfFrame(); var old = RenderTexture.active; foreach (var m in new[] { far[0], far[1] }) { Graphics.Blit(m, t); RenderTexture.active = t; p.ReadPixels(new Rect(0, 0, 2048, 1024), 0, 0); var raw = p.GetRawTextureData(); f.Write(raw, 0, raw.Length); } RenderTexture.active = old; }
            Time.captureFramerate = 0; Destroy(p); t.Release(); filming = 2;
        }
        string Dump(Dictionary<string, string> a)
        {
            var o = new List<string>(); string dir = a["dir"]; mat.SetVectorArray("_Turn", turns); for (int i = 0; i < 4; i++) Pass(3 + i, map[i]); foreach (var p in new[] { ("low", map[0]), ("towers", map[1]), ("rain", map[2]), ("mist", map[3]), ("air", newer.Air), ("wind", newer.Wind) })
            { var t = p.Item2; var old = RenderTexture.active; RenderTexture.active = t; bool half = p.Item1 == "air" || p.Item1 == "wind"; var x = new Texture2D(t.width, t.height, half ? TextureFormat.RGBAHalf : TextureFormat.RGBA32, false, true); x.ReadPixels(new Rect(0, 0, t.width, t.height), 0, 0); RenderTexture.active = old; File.WriteAllBytes("Z:" + dir + "/" + p.Item1 + ".raw", x.GetRawTextureData()); Destroy(x); o.Add(p.Item1 + "=" + t.width + "x" + t.height); }
            var q = QuaternionD.Inverse(turn); o.Add($"turn={string.Join(",", new[] { q * ax, q * ay, q * az }.Select(v => $"{v.x:F6},{v.y:F6},{v.z:F6}"))}"); return string.Join(" ", o);
        }
#endif
    }
}
