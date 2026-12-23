"""Which cloud maps procClouds.py regenerates and which layers they replace (the global, noise-like maps; geographic masks
(oceans, land, poles), flow maps, painter tiles and single localised storms are left alone)."""
import os
OUT = os.path.join(os.path.dirname(__file__), '..', 'GameData', 'MiniSystem')
SVC = 'StockVolumetricClouds/Clouds/Textures/PluginData/'
BIG, MID, SML = (16384, 8192), (10240, 5120), (5120, 2560)     # BC4 output sizes for 8192 / 4096 / 2048 stock maps
COL = (8192, 4096)                                                # colour (2D, far view) maps, PNG


def m(name, src, size, kind, bodies, suffix=None):
    return name, dict(src=src, size=size, kind=kind, bodies=bodies, suffix=suffix or src.split('PluginData/')[-1].rsplit('.', 1)[0])


MAPS = dict([
    # Eve (PerlinPillars is also Jool's underworld type map: a map at 1/SIZE of the stock angular scale suits every body)
    m('EveCoverage', SVC + 'Eve/EveCoverage.dds', MID, 'bc4', ['Eve']),
    m('EvePerlinPillars', SVC + 'Eve/PerlinPillars.dds', MID, 'bc4', ['Eve', 'Jool']),
    m('EveNoise', 'SPVE/PluginData/Noise.dds', SML, 'bc4', ['Eve']),
    m('EveNoise2', 'SPVE/PluginData/Noise2.dds', SML, 'bc4', ['Eve']),
    m('EveClouds1', 'TPR/PluginData/Eve_Clouds1.png', COL, 'bomb', ['Eve']),
    m('EveClouds2', 'TPR/PluginData/Eve_Clouds2.png', COL, 'bomb', ['Eve']),
    m('EveFlow', 'TPR/PluginData/Eve_Flow.png', COL, 'bomb', ['Eve']),
    # Jool: only the cloud-type noise; its colour bands, vortices and flow are planet-scale and stay stock (so does
    # Jool_Layer1Type, a grey copy of the colour map that must line up with it)
    m('JoolLayer0Type', SVC + 'Jool/Layer0Type.dds', BIG, 'bc4', ['Jool']),
    # Kerbin (its base maps are also used by the Duna / Laythe cirrus)
    m('KerbinBaseCoverage', SVC + 'Kerbin/base/coverage.dds', BIG, 'wx_cov', ['Kerbin', 'Duna', 'Laythe']),
    m('KerbinBaseType', SVC + 'Kerbin/base/type.dds', BIG, 'wx_type', ['Kerbin', 'Duna']),
    m('KerbinBaseScaled', SVC + 'Kerbin/base/scaled.dds', COL, 'wxpng', ['Kerbin', 'Duna', 'Laythe']),
    m('KerbinTopCoverage', SVC + 'Kerbin/top/coverage.dds', BIG, 'wx_top', ['Kerbin']),
    m('KerbinTopType', SVC + 'Kerbin/top/type.dds', BIG, 'wx_type', ['Kerbin']),
    m('KerbinTopScaled', SVC + 'Kerbin/top/scaled.dds', COL, 'wxpng', ['Kerbin']),
    m('KerbinWeather1Coverage', SVC + 'Kerbin/Weather1Coverage.dds', SML, 'wx_cell', ['Kerbin']),
    m('KerbinWeather1Type', SVC + 'Kerbin/Weather1Type.dds', SML, 'wx_cell', ['Kerbin']),
    m('KerbinWeather2Coverage', SVC + 'Kerbin/Weather2Coverage.dds', SML, 'wx_cell', ['Kerbin']),
    m('KerbinWeather2Type', SVC + 'Kerbin/Weather2Type.dds', SML, 'wx_cell', ['Kerbin']),
    m('KerbinSnow1Coverage', SVC + 'Kerbin/Snow1Coverage.dds', SML, 'bc4', ['Kerbin']),
    m('KerbinSnow2Coverage', SVC + 'Kerbin/Snow2Coverage.dds', SML, 'bc4', ['Kerbin']),
    # Duna (Duna_Dust's equatorial haze belt and the polar fog are planet-scale: stock)
    # not stock's spots but Mars-like local storms, painted by dustStorms.py
    m('DunaDustScattered', SVC + 'Duna/DustScatteredCoverage.dds', MID, 'wx_dust', ['Duna']),
    m('DunaStormCoverage', SVC + 'Duna/DunaDuststormBigCoverage.dds', BIG, 'wx_pyro', ['Duna']),
    m('DunaStormType', SVC + 'Duna/DunaDuststormBigCloudType.dds', BIG, 'wx_pyro', ['Duna']),
    m('DunaCirrus', SVC + 'Duna/DunaCirrus.dds', BIG, 'bc4', ['Duna']),
    # Laythe
    m('LaytheBaseCoverage', SVC + 'Laythe/base/coverage.dds', BIG, 'wx_cov', ['Laythe']),
    m('LaytheBaseType', SVC + 'Laythe/base/type.dds', BIG, 'wx_type', ['Laythe']),
    m('LaytheBaseScaled', SVC + 'Laythe/base/scaled.dds', COL, 'wxpng', ['Laythe']),
    m('LaythePyroCoverage', SVC + 'Laythe/pyro/coverage.dds', BIG, 'wx_pyro', ['Laythe']),
    m('LaythePyroType', SVC + 'Laythe/pyro/type.dds', BIG, 'wx_pyro', ['Laythe']),
    m('LaythePyroScaled', SVC + 'Laythe/pyro/scaled.dds', COL, 'wx_pyro', ['Laythe']),
    m('LaytheWeather1Coverage', SVC + 'Laythe/Weather1Coverage.dds', SML, 'wx_cell', ['Laythe']),
    m('LaytheWeather1Type', SVC + 'Laythe/Weather1Type.dds', SML, 'wx_cell', ['Laythe']),
    m('LaytheWeather2Coverage', SVC + 'Laythe/Weather2Coverage.dds', SML, 'wx_cell', ['Laythe']),
    m('LaytheWeather2Type', SVC + 'Laythe/Weather2Type.dds', SML, 'wx_cell', ['Laythe']),
    # SPVE storm layers (the reason Laythe is stormy): rain cells / fog / dust haze, global maps
    m('LaytheRain3', 'SPVE/PluginData/Laythe_Rain3.dds', BIG, 'wx_storm', ['Laythe']),
    m('LaytheRain3Type', 'SPVE/PluginData/Laythe_Rain3_Type.dds', SML, 'wx_storm', ['Laythe']),
    m('LaytheFog', 'SPVE/PluginData/Laythe_Fog.dds', MID, 'wx_fog', ['Laythe']),
])
# Eve's TPR colour maps are named differently from the suffix rule
MAPS['EveClouds1']['suffix'] = 'Eve_Clouds1'; MAPS['EveClouds2']['suffix'] = 'Eve_Clouds2'
MAPS['LaytheRain3']['suffix'] = 'PluginData/Laythe_Rain3'; MAPS['LaytheRain3Type']['suffix'] = 'PluginData/Laythe_Rain3_Type'
# SPVE layers without painter tiles: patchwork of the stock map at its km scale (cloudBomb); rain type rides on the rain patches
MAPS['LaytheRain3']['bomb'] = dict(spacing=350); MAPS['LaytheRain3Type']['bomb'] = dict(spacing=350, steer='LaytheRain3')
MAPS['LaytheFog']['bomb'] = dict(spacing=350)
MAPS['LaytheFog']['suffix'] = 'PluginData/Laythe_Fog'
MAPS['EveNoise']['suffix'] = 'PluginData/Noise'; MAPS['EveNoise2']['suffix'] = 'PluginData/Noise2'
# Duna, Eve, Jool: spacing ~1/10 of the stock circumference; `self` = steered by the stock map's own stretched large scale
for k, sp in (('DunaCirrus', 250), ('EveCoverage', 440), ('EvePerlinPillars', 440), ('EveNoise', 440),
              ('EveNoise2', 440), ('JoolLayer0Type', 3770)):
    MAPS[k]['bomb'] = dict(spacing=sp, self=True)
# Eve's colour / coverage / flow: the chevron band stays stock-stretched, detail under 150 km is patched at its km size;
# Clouds2, its coverage and the flow share the patches
MAPS['EveClouds1']['bomb'] = dict(spacing=600, self=True, detail=150, rgba=True)
# Clouds2's coverage map (Eve_Clouds2C, R) is solid except planet-scale polar clearings: stock. Colour under them is filled.
for k in ('EveClouds2', 'EveFlow'):
    MAPS[k]['bomb'] = dict(spacing=600, self=True, detail=150, rgba=True, steer='EveClouds2')
MAPS['EveClouds2']['bomb']['fill'] = ('TPR/PluginData/Eve_Clouds2C.png', 128)
MAPS['EveFlow']['suffix'] = 'Eve_Flow'
MAPS['JoolLayer0Type']['suffix'] = 'Jool/Layer0Type'
# Duna's big dust storm (and its small neighbours): kept where stock has it, at its stock km size (like Laythe's pyro)
MAPS['DunaStormCoverage']['stamp'] = MAPS['DunaStormType']['stamp'] = 'DunaStormCoverage'
# raymarched with a signed-distance map: a new one is written for the new coverage
MAPS['DunaDustScattered']['sdf'] = 'DustScatteredSDF'; MAPS['DunaCirrus']['sdf'] = 'DunaCirrusSDF'
MAPS['DunaStormCoverage']['sdf'] = 'DunaDuststormBigSDF'
NODES = ['settings/_MainTex', 'layerRaymarchedVolumeV5/coverageMap', 'layerRaymarchedVolumeV5/cloudTypeMap',
         'layerRaymarchedVolumeV5/cloudColorMap', 'settings/_FlowMap/texture', 'layerRaymarchedVolumeV5/flowMap/texture']
# layers whose bump map no longer fits the new colour map: bump off
BUMP_OFF = ['TPRKerbin-base-layer', 'TPRKerbin-cumulonimbus-layer', 'TPRLaythe-base-layer', 'TPRLaythe-pyrocumulus-layer', 'Kerbin-supercell', 'Kerbin-supercell-flank', 'Laythe-rain-layer-1']


def write_cfg(want=(), out=None):
    lines = ['// generated by tools/procClouds.py: procedural cloud maps for the x2.5 system', '@EVE_CLOUDS:LAST[MiniSystem]', '{']
    for name, mp in MAPS.items():
        if want and not (set(want) & set(mp['bodies'])):
            continue
        new = 'MiniSystem/PluginData/Clouds/' + name
        for body in mp['bodies']:
            if want and body not in want:
                continue
            lines += ['\t@OBJECT:HAS[#body[%s]]' % body, '\t{']
            for path in NODES:
                parts = path.split('/'); t = '\t\t'
                for a in parts[:-1]:
                    lines += [t + '@' + a, t + '{']; t += '\t'
                lines += [t + '@%s:HAS[#value[*%s]]' % (parts[-1], mp['suffix']), t + '{', t + '\t@value = %s' % new, t + '}']
                for a in parts[:-1][::-1]:
                    t = t[:-1]; lines += [t + '}']
            if mp.get('sdf'):
                lines += ['\t\t@layerRaymarchedVolumeV5:HAS[#sdfMap[*%s]]' % mp['sdf'], '\t\t{', '\t\t\t@sdfMap = %sSDF' % new, '\t\t}']
            lines += ['\t}']
    for lay in BUMP_OFF:
        if want and not any(lay.replace('TPR', '').startswith(b) for b in want):
            continue
        lines += ['\t@OBJECT:HAS[#name[%s]]' % lay, '\t{', '\t\t@settings', '\t\t{', '\t\t\t%_BumpScale = 0', '\t\t}', '\t}']
    lines += ['}']
    open(out or os.path.join(OUT, 'MiniSystemClouds.cfg'), 'w').write('\n'.join(lines) + '\n')
