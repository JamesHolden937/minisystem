"""Random patterns that belong to the planet, not to a map or a square: the same place gets the same value in every square and on every grid (gradient noise in space, on the sphere)."""
import cupy as cp
import numpy as np

R = 1500.                                # km
_K = cp.ElementwiseKernel("float32 x, float32 y, float32 z, int32 seed", "float32 o", """
    int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z); float a = x - X, b = y - Y, c = z - Z, s = 0;
    float u = a * a * a * (a * (a * 6 - 15) + 10), v = b * b * b * (b * (b * 6 - 15) + 10), w = c * c * c * (c * (c * 6 - 15) + 10);
    for (int q = 0; q < 8; q++) { int I = q & 1, J = q >> 1 & 1, K = q >> 2;
        unsigned h = (unsigned)(X + I) * 374761393u + (unsigned)(Y + J) * 668265263u + (unsigned)(Z + K) * 2147483647u + (unsigned)seed * 1274126177u; h ^= h >> 15; h *= 2246822519u; h ^= h >> 13; h *= 3266489917u; h ^= h >> 16;
        float t = (h & 0xffff) * 9.58738e-5f, r = (h >> 16) * 3.05185e-5f - 1, m = sqrtf(fmaxf(0, 1 - r * r));                    // a random direction
        s += (cosf(t) * m * (a - I) + sinf(t) * m * (b - J) + r * (c - K)) * (I ? u : 1 - u) * (J ? v : 1 - v) * (K ? w : 1 - w); }
    o = s;
""", "planet_noise")


def noise(p, L, seed, octaves=1, gain=.5):
    """p: unit vectors (three arrays). Features about L km wide, spread about .65, seldom over 1.6."""
    out, a, norm = 0, 1., 0.
    for o in range(octaves):
        g = np.random.default_rng(seed * 101 + o).uniform(-900, 900, 3).astype(np.float32); f = np.float32(R / L * .65)
        out = out + a * _K(p[0] * f + g[0], p[1] * f + g[1], p[2] * f + g[2], np.int32(seed * 7919 + o))
        norm += a * a; a *= gain; L /= 2
    return out * np.float32(3.4 / norm ** .5)
