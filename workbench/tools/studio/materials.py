"""Material library: scanned CC0 surfaces and layered paint with edge wear and grime from the geometry."""
import os
import bpy

LIB = os.path.abspath(os.path.dirname(__file__) + '/../../../assets/polyhaven')
_cache = {}


def _new(name, tile=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m['tile'] = tile
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']


def _node(N, kind, **values):
    n = N.new(kind)
    for k, v in values.items():
        setattr(n, k, v)
    return n


def _mix(N, L, a, b, fac, blend='MIX'):
    n = _node(N, 'ShaderNodeMix', data_type='RGBA', blend_type=blend)
    for key, value in ((0, fac), (6, a), (7, b)):
        if hasattr(value, 'node'):
            L.new(value, n.inputs[key])
        else:
            n.inputs[key].default_value = value if key == 0 else (*value, 1)
    return n.outputs[2]


def _ramp(N, L, src, lo, hi, a=0.0, b=1.0):
    n = N.new('ShaderNodeMapRange')
    n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
    n.inputs[3].default_value, n.inputs[4].default_value = a, b
    n.clamp = True
    L.new(src, n.inputs[0])
    return n.outputs[0]


def _math(N, L, op, a, b):
    n = _node(N, 'ShaderNodeMath', operation=op)
    for i, v in enumerate((a, b)):
        if hasattr(v, 'node'):
            L.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def _noise(N, L, scale, detail=6, rough=.6):
    tc = N.new('ShaderNodeTexCoord')
    n = N.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = scale, detail, rough
    L.new(tc.outputs['Object'], n.inputs['Vector'])
    return n.outputs['Fac']


def _image(N, path, data=False):
    n = N.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(path, check_existing=True)
    if data:
        n.image.colorspace_settings.name = 'Non-Color'
    return n


def scanned(asset, tile=1.0, tint=None, metallic=0.0, rough=(0.0, 1.0), bump=1.0, value=1.0, saturation=1.0):
    key = (asset, tile, str(tint), metallic, rough, bump, value, saturation)
    if key in _cache:
        return _cache[key]
    m, N, L, P = _new(f'{asset}_{len(_cache)}', tile)
    col = _image(N, f'{LIB}/{asset}/color.jpg').outputs[0]
    if saturation != 1.0:
        hsv = N.new('ShaderNodeHueSaturation')
        hsv.inputs['Saturation'].default_value = saturation
        L.new(col, hsv.inputs['Color'])
        col = hsv.outputs['Color']
    if value != 1.0:
        col = _mix(N, L, col, (value, value, value), 1.0, 'MULTIPLY')
    if tint:
        col = _mix(N, L, col, tint, 1.0, 'MULTIPLY')
    asset_tint = [value * (tint[i] if tint else 1) for i in range(3)]
    m['web_scan'], m['web_values'] = asset, (*asset_tint, sum(rough) / 2, metallic, saturation)
    L.new(col, P.inputs['Base Color'])
    r = _image(N, f'{LIB}/{asset}/rough.jpg', True).outputs[0]
    L.new(_ramp(N, L, r, 0, 1, *rough), P.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = bump
    L.new(_image(N, f'{LIB}/{asset}/normal.jpg', True).outputs[0], nm.inputs['Color'])
    L.new(nm.outputs[0], P.inputs['Normal'])
    P.inputs['Metallic'].default_value = metallic
    _cache[key] = m
    return m


def paint(name, colour, rough=.38, wear=1.0, grime=1.0, coat=.25):
    """Powder-coated casting: orange-peel bump, chips to primer and steel on edges, dirt in corners."""
    if name in _cache:
        return _cache[name]
    m, N, L, P = _new(name, .5)
    m['web'] = (*colour, rough, 0.0)              # flat stand-in used by the web export
    bevel = N.new('ShaderNodeBevel')
    bevel.inputs['Radius'].default_value = .006
    geom = N.new('ShaderNodeNewGeometry')
    dot = _node(N, 'ShaderNodeVectorMath', operation='DOT_PRODUCT')
    L.new(bevel.outputs[0], dot.inputs[0])
    L.new(geom.outputs['Normal'], dot.inputs[1])
    edge = _ramp(N, L, dot.outputs['Value'], .999, .93)
    chips = _math(N, L, 'MULTIPLY', edge, _ramp(N, L, _noise(N, L, 55, 8, .7), .52, .62))
    chips = _math(N, L, 'MULTIPLY', chips, wear)
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = .05
    dirt = _math(N, L, 'MULTIPLY', _ramp(N, L, ao.outputs['AO'], .95, .35), _ramp(N, L, _noise(N, L, 9, 7, .65), .35, .75))
    dirt = _math(N, L, 'MULTIPLY', dirt, grime)
    shade = _mix(N, L, tuple(c * .86 for c in colour), colour, _ramp(N, L, _noise(N, L, 2.2, 4), .35, .65))
    col = _mix(N, L, shade, (.045, .036, .027), dirt)
    col = _mix(N, L, col, (.33, .31, .29), _ramp(N, L, chips, .05, .4))
    L.new(col, P.inputs['Base Color'])
    r = _ramp(N, L, _noise(N, L, 14, 8, .7), .3, .75, rough * .8, rough * 1.35)
    r = _math(N, L, 'ADD', r, _math(N, L, 'MULTIPLY', dirt, .3))
    L.new(r, P.inputs['Roughness'])
    L.new(_ramp(N, L, chips, .2, .6), P.inputs['Metallic'])
    P.inputs['Coat Weight'].default_value = coat
    P.inputs['Coat Roughness'].default_value = .18
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .12, .0015
    L.new(_noise(N, L, 420, 2), b.inputs['Height'])
    L.new(b.outputs[0], P.inputs['Normal'])
    _cache[name] = m
    return m


def metal(name, colour, rough=.35, brushed=1.0, grime=.6):
    if name in _cache:
        return _cache[name]
    m, N, L, P = _new(name, .3)
    m['web'] = (*colour, rough, 1.0)
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value = .03
    dirt = _math(N, L, 'MULTIPLY', _ramp(N, L, ao.outputs['AO'], .95, .3), grime)
    L.new(_mix(N, L, colour, (.03, .025, .02), dirt), P.inputs['Base Color'])
    r = _ramp(N, L, _noise(N, L, 30, 8, .75), .3, .7, rough * .65, rough * 1.5)
    L.new(r, P.inputs['Roughness'])
    P.inputs['Metallic'].default_value = 1
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .05 * brushed, .001
    L.new(_noise(N, L, 220, 3), b.inputs['Height'])
    L.new(b.outputs[0], P.inputs['Normal'])
    _cache[name] = m
    return m


def stain(name, colour, alpha, rough):
    """Ragged-edged floor mark."""
    m, N, L, P = _new(name, .35)
    P.inputs['Base Color'].default_value = (*colour, 1)
    P.inputs['Roughness'].default_value = rough
    L.new(_math(N, L, 'MULTIPLY', _ramp(N, L, _noise(N, L, 7, 8, .75), .45, .68), alpha), P.inputs['Alpha'])
    m['web'] = (*colour, rough, 0.0)
    return m


def plain(name, colour, rough=.5, metallic=0.0, emit=None, strength=0.0, alpha=1.0, transmission=0.0):
    if name in _cache:
        return _cache[name]
    m, N, L, P = _new(name)
    P.inputs['Base Color'].default_value = (*colour, 1)
    P.inputs['Roughness'].default_value = rough
    P.inputs['Metallic'].default_value = metallic
    P.inputs['Alpha'].default_value = alpha
    P.inputs['Transmission Weight'].default_value = transmission
    if emit:
        P.inputs['Emission Color'].default_value = (*emit, 1)
        P.inputs['Emission Strength'].default_value = strength
    _cache[name] = m
    return m
