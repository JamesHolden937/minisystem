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
    # Eve
    m('EveCoverage', SVC + 'Eve/EveCoverage.dds', MID, 'bc4', ['Eve']),
    m('PerlinPillars', SVC + 'Eve/PerlinPillars.dds', MID, 'bc4', ['Eve', 'Jool']),
    m('EveNoise', 'SPVE/PluginData/Noise.dds', SML, 'bc4', ['Eve']),
    m('EveNoise2', 'SPVE/PluginData/Noise2.dds', SML, 'bc4', ['Eve']),
    m('EveClouds1', 'TPR/PluginData/Eve_Clouds1.png', COL, 'png', ['Eve']),
    m('EveClouds2', 'TPR/PluginData/Eve_Clouds2.png', COL, 'png', ['Eve']),
    m('EveClouds2C', 'TPR/PluginData/Eve_Clouds2C.png', COL, 'png', ['Eve']),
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
    # Duna
    m('DunaDustScattered', SVC + 'Duna/DustScatteredCoverage.dds', MID, 'bc4', ['Duna']),
    m('DunaStormCoverage', SVC + 'Duna/DunaDuststormBigCoverage.dds', BIG, 'wx_storm', ['Duna']),
    m('DunaStormType', SVC + 'Duna/DunaDuststormBigCloudType.dds', BIG, 'wx_storm', ['Duna']),
    m('DunaCirrus', SVC + 'Duna/DunaCirrus.dds', BIG, 'wx_cirrus', ['Duna']),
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
    m('DunaDust', 'SPVE/PluginData/Duna_Dust.dds', SML, 'wx_cov', ['Duna']),
])
# Eve's TPR colour maps are named differently from the suffix rule
MAPS['EveClouds1']['suffix'] = 'Eve_Clouds1'; MAPS['EveClouds2']['suffix'] = 'Eve_Clouds2'; MAPS['EveClouds2C']['suffix'] = 'Eve_Clouds2C'
MAPS['LaytheRain3']['suffix'] = 'PluginData/Laythe_Rain3'; MAPS['LaytheRain3Type']['suffix'] = 'PluginData/Laythe_Rain3_Type'
# SPVE layers without painter tiles: patchwork of the stock map at its km scale (cloudBomb); rain type rides on the rain patches
MAPS['LaytheRain3']['bomb'] = dict(spacing=350); MAPS['LaytheRain3Type']['bomb'] = dict(spacing=350, steer='LaytheRain3')
MAPS['LaytheFog']['bomb'] = dict(spacing=350)
MAPS['LaytheFog']['suffix'] = 'PluginData/Laythe_Fog'; MAPS['DunaDust']['suffix'] = 'PluginData/Duna_Dust'
MAPS['EveNoise']['suffix'] = 'PluginData/Noise'; MAPS['EveNoise2']['suffix'] = 'PluginData/Noise2'
for k in ('KerbinBaseCoverage', 'KerbinBaseType', 'KerbinBaseScaled', 'KerbinTopCoverage', 'KerbinTopType', 'KerbinTopScaled'):
    pass
NODES = ['settings/_MainTex', 'settings/_DetailTex_NOT', 'layerRaymarchedVolumeV5/coverageMap', 'layerRaymarchedVolumeV5/cloudTypeMap', 'layerRaymarchedVolumeV5/cloudColorMap']
NODES = [n for n in NODES if 'NOT' not in n]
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
                a, b = path.split('/')
                lines += ['\t\t@%s' % a, '\t\t{', '\t\t\t@%s:HAS[#value[*%s]]' % (b, mp['suffix']), '\t\t\t{', '\t\t\t\t@value = %s' % new, '\t\t\t}', '\t\t}']
            lines += ['\t}']
    for lay in BUMP_OFF:
        if want and not any(lay.replace('TPR', '').startswith(b) for b in want):
            continue
        lines += ['\t@OBJECT:HAS[#name[%s]]' % lay, '\t{', '\t\t@settings', '\t\t{', '\t\t\t%_BumpScale = 0', '\t\t}', '\t}']
    lines += ['}']
    open(out or os.path.join(OUT, 'MiniSystemClouds.cfg'), 'w').write('\n'.join(lines) + '\n')
