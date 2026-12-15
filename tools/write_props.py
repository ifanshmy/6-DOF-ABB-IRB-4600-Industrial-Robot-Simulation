"""Writes the smaller prop PROTOs of the cell (fence, signs, cabinet, hall...).

Run:  py -3 tools/write_props.py      -> protos/*.proto
Each PROTO is self-contained (Webots PROTO files cannot share JavaScript), so the
same small template helpers are written into each one.
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'protos')

HELP = r"""
    const defined = {};
    function app(name, body) {
      if (defined[name]) return 'USE ' + name;
      defined[name] = true;
      return 'DEF ' + name + ' PBRAppearance { ' + body + ' }';
    }
    const box = (x, y, z, a, b, c, n, ab) =>
      'Pose { translation ' + x + ' ' + y + ' ' + z + ' children [ Shape { appearance ' + app(n, ab) +
      ' geometry Box { size ' + a + ' ' + b + ' ' + c + ' } } ] }';
    const cyl = (x, y, z, r, h, rot, n, ab) =>
      'Pose { translation ' + x + ' ' + y + ' ' + z + ' rotation ' + rot + ' children [ Shape { appearance ' + app(n, ab) +
      ' geometry Cylinder { radius ' + r + ' height ' + h + ' subdivision 20 } } ] }';
    const tex = (x, y, z, rot, w, h, url, emissive) =>
      'Pose { translation ' + x + ' ' + y + ' ' + z + ' rotation ' + rot + ' children [ Shape { appearance PBRAppearance { baseColorMap ImageTexture { url [ "' + url + '" ] filtering 4 } ' +
      (emissive ? 'emissiveColorMap ImageTexture { url [ "' + url + '" ] filtering 4 } emissiveIntensity ' + emissive + ' ' : '') +
      'metalness 0 roughness 0.55 } geometry Plane { size ' + w + ' ' + h + ' } } ] }';
    // Plane orientations: face towards +x / -x / +y / -y with the image upright
    const FACE_PX = '0.5773503 0.5773503 0.5773503 2.0943951';
    const FACE_NX = '0.5773503 -0.5773503 -0.5773503 2.0943951';
    const FACE_PY = '0 0.7071068 0.7071068 3.1415927';
    const FACE_NY = '1 0 0 1.5707963';
"""

HEADER = """#VRML_SIM R2025a utf8
# license: Apache License 2.0
# tags: static
# keywords: industrial
"""

PROTOS = {}

PROTOS['SignBoard'] = r"""# Safety / information sign on a backing plate. The printed face looks
# towards +x. mount: "post" (two posts to the floor), "wall" (flat),
# "fence" (four clamps that grip the fence mesh 0.026 m behind the origin),
# "gantry" (free-standing steel frame: two posts and a top beam) or "hang"
# (two chains up to hangLength). Origin: floor point below the sign centre
# for "post" and "gantry", sign centre otherwise.
# template language: javascript

PROTO SignBoard [
  field SFVec3f    translation  0 0 0
  field SFRotation rotation     0 0 1 0
  field SFString   name         "sign"
  field MFString   url          "textures/sign_danger_robot.png"
  field SFVec2f    size         0.4 0.5
  field SFString{"post", "wall", "fence", "gantry", "hang"} mount "wall"
  field SFFloat    centerHeight 1.6        # used by "post" and "gantry"
  field SFFloat    hangLength   2.0        # used by "hang"
  field SFBool     doubleSided  FALSE
  field SFFloat    glow         0.0        # emissive intensity (backlit signs)
]
{
  %<""" + HELP + r"""
    const w = fields.size.value.x, h = fields.size.value.y;
    const m = fields.mount.value;
    const zc = (m === 'post' || m === 'gantry') ? fields.centerHeight.value : 0;
    const url = fields.url.value[0];
    const g = fields.glow.value;
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(-0.006, 0, zc, 0.01, w + 0.02, h + 0.02, 'BACK', 'baseColor 0.75 0.76 0.78 metalness 0.8 roughness 0.4') >%
      %<= tex(0.0005, 0, zc, FACE_PX, w, h, url, g) >%
      %< if (fields.doubleSided.value) { >%
      %<= tex(-0.0115, 0, zc, FACE_NX, w, h, url, g) >%
      %< } >%
      %< if (m === 'post') { for (const s of [-1, 1]) { >%
      %<= box(-0.03, s * (w / 2 - 0.05), (zc - h / 2) / 2 + 0.05, 0.04, 0.04, zc - h / 2 + 0.1, 'POST', 'baseColor 0.3 0.31 0.33 metalness 0.8 roughness 0.4') >%
      %<= box(-0.03, s * (w / 2 - 0.05), 0.005, 0.16, 0.16, 0.01, 'POST', '') >%
      %< } } >%
      %< if (m === 'fence') { for (const sy of [-1, 1]) { for (const sz of [-1, 1]) { >%
      %<= box(-0.019, sy * (w / 2 - 0.03), zc + sz * (h / 2 - 0.03), 0.016, 0.03, 0.03, 'CLAMP', 'baseColor 0.08 0.08 0.08 metalness 0.4 roughness 0.5') >%
      %< } } } >%
      %< if (m === 'gantry') { const pt = zc + h / 2 + 0.16; for (const s of [-1, 1]) { >%
      %<= box(-0.06, s * (w / 2 + 0.10), pt / 2, 0.12, 0.12, pt, 'GANTRY', 'baseColor 0.14 0.28 0.48 metalness 0.35 roughness 0.42') >%
      %<= box(-0.06, s * (w / 2 + 0.10), 0.015, 0.36, 0.36, 0.03, 'FOOTPLATE', 'baseColor 0.25 0.26 0.28 metalness 0.75 roughness 0.4') >%
      Pose { translation -0.06 %<= s * (w / 2 + 0.10) >% 0.35 children [ Shape {
        appearance %<= defined['G_GUARD'] ? 'USE G_GUARD' : (defined['G_GUARD'] = true, 'DEF G_GUARD PBRAppearance { baseColorMap ImageTexture { url [ "textures/hazard_stripes.png" ] filtering 4 } metalness 0.1 roughness 0.45 textureTransform TextureTransform { scale 1 2 } }') >%
        geometry Box { size 0.16 0.16 0.65 } } ] }
      %< for (const z of [zc - h / 2 + 0.1, zc + h / 2 - 0.1]) { >%
      %<= box(-0.03, s * (w / 2 + 0.03), z, 0.05, 0.14, 0.06, 'GANTRY', '') >%
      %< } } >%
      %<= box(-0.06, 0, zc + h / 2 + 0.12, 0.12, w + 0.32, 0.10, 'GANTRY', '') >%
      %<= box(-0.06, 0, zc + h / 2 + 0.34, 0.10, w + 0.32, 0.06, 'GANTRY', '') >%
      %< for (let y = -w / 2; y <= w / 2 + 0.01; y += w / 6) { >%
      %<= box(-0.06, y, zc + h / 2 + 0.23, 0.06, 0.05, 0.20, 'GANTRY', '') >%
      %< } } >%
      %< if (m === 'hang') { for (const s of [-1, 1]) { >%
      %<= cyl(-0.006, s * (w / 2 - 0.06), h / 2 + fields.hangLength.value / 2, 0.004, fields.hangLength.value, '0 0 1 0', 'CHAIN', 'baseColor 0.5 0.5 0.52 metalness 1 roughness 0.4') >%
      %< } } >%
    ]
  }
}
"""

PROTOS['SafetyFence'] = r"""# Machine guarding fence (ISO 14120 / ISO 13857): yellow posts, black welded
# mesh panels with a 100 mm floor gap, height 2.2 m. Runs from x = 0 to x =
# length. gate = TRUE turns the last panel into a hinged access door with a
# handle and a safety interlock switch (red/yellow).
# template language: javascript

PROTO SafetyFence [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "safety fence"
  field SFFloat    length      4.0
  field SFFloat    height      2.2
  field SFFloat    maxPanel    1.5
  field SFBool     gate        FALSE
  field SFColor    postColor   0.98 0.72 0.0
]
{
  %<""" + HELP + r"""
    const L = fields.length.value, H = fields.height.value;
    const n = Math.max(1, Math.ceil(L / fields.maxPanel.value));
    const pw = L / n;
    const gap = 0.1;
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (let i = 0; i <= n; ++i) { const x = i * pw; >%
      Pose { translation %<= x >% 0 %<= H / 2 >% children [ Shape {
        appearance %<= defined['POST'] ? 'USE POST' : (defined['POST'] = true, 'DEF POST PBRAppearance { baseColor IS postColor metalness 0.2 roughness 0.45 }') >%
        geometry Box { size 0.06 0.06 %<= H >% } } ] }
      %<= box(x, 0, 0.005, 0.16, 0.16, 0.01, 'FOOT', 'baseColor 0.2 0.2 0.2 metalness 0.6 roughness 0.5') >%
      %< } >%
      %< for (let i = 0; i < n; ++i) { const xc = (i + 0.5) * pw; const isGate = fields.gate.value && i === n - 1; >%
      # panel frame
      %<= box(xc, 0, gap + 0.015, pw - 0.08, 0.03, 0.03, 'FRAME', 'baseColor 0.08 0.08 0.08 metalness 0.3 roughness 0.6') >%
      %<= box(xc, 0, H - 0.04, pw - 0.08, 0.03, 0.03, 'FRAME', '') >%
      %<= box(xc - pw / 2 + 0.055, 0, (H + gap) / 2, 0.02, 0.03, H - gap - 0.05, 'FRAME', '') >%
      %<= box(xc + pw / 2 - 0.055, 0, (H + gap) / 2, 0.02, 0.03, H - gap - 0.05, 'FRAME', '') >%
      Pose { translation %<= xc >% 0 %<= (H + gap) / 2 >% children [ Shape {
        appearance %<= defined['MESH'] ? 'USE MESH' : (defined['MESH'] = true, 'DEF MESH PBRAppearance { baseColor 1 1 1 baseColorMap ImageTexture { url [ "textures/fence_mesh.png" ] filtering 4 } metalness 0.2 roughness 0.6 textureTransform TextureTransform { scale ' + ((pw - 0.1) / 0.25) + ' ' + ((H - gap) / 0.25) + ' } }') >%
        geometry Box { size %<= pw - 0.1 >% 0.003 %<= H - gap - 0.05 >% } } ] }
      %< if (isGate) { >%
      %<= box(xc + pw / 2 - 0.15, 0.03, 1.05, 0.03, 0.03, 0.2, 'HANDLE', 'baseColor 0.85 0.85 0.85 metalness 1 roughness 0.3') >%
      %<= box(xc + pw / 2 - 0.07, -0.04, 1.25, 0.05, 0.04, 0.12, 'INTERLOCK', 'baseColor 0.95 0.75 0.0 metalness 0.1 roughness 0.5') >%
      %<= box(xc + pw / 2 - 0.07, -0.062, 1.27, 0.03, 0.004, 0.03, 'INTERLOCK_RED', 'baseColor 0.85 0.05 0.05 metalness 0 roughness 0.4') >%
      %< for (const z of [0.4, 1.8]) { >%
      %<= cyl(xc - pw / 2 + 0.05, 0, z, 0.015, 0.1, '0 0 1 0', 'HANDLE', '') >%
      %< } } } >%
    ]
  }
}
"""

PROTOS['LightCurtain'] = r"""# Safety light curtain (type 4, muted for pallets) guarding a conveyor
# opening: emitter and receiver columns facing each other across `width`
# (along y), yellow housings with black optical windows and red beam LEDs.
# template language: javascript

PROTO LightCurtain [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "light curtain"
  field SFFloat    width       1.4
  field SFFloat    height      1.5
  field SFColor    beamColor   0.9 0.05 0.02
]
{
  %<""" + HELP + r"""
    const W = fields.width.value, H = fields.height.value;
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (const s of [0, 1]) { const y = s * W; const face = s ? -1 : 1; >%
      %<= box(0, y, H / 2 + 0.25, 0.05, 0.05, H, 'HOUSING', 'baseColor 0.96 0.75 0.05 metalness 0.1 roughness 0.45') >%
      %<= box(0, y + face * 0.0255, H / 2 + 0.25, 0.03, 0.001, H - 0.06, 'WINDOW', 'baseColor 0.02 0.02 0.02 metalness 0.2 roughness 0.1') >%
      %<= box(0, y, 0.125, 0.04, 0.04, 0.25, 'STAND', 'baseColor 0.2 0.2 0.22 metalness 0.6 roughness 0.4') >%
      %<= box(0, y, 0.005, 0.2, 0.2, 0.01, 'STAND', '') >%
      %< for (let z = 0.33; z < H + 0.2; z += 0.09) { >%
      Pose { translation 0 %<= y + face * 0.0262 >% %<= z >% children [ Shape {
        appearance %<= defined['LED'] ? 'USE LED' : (defined['LED'] = true, 'DEF LED PBRAppearance { baseColor 0.2 0 0 emissiveColor IS beamColor emissiveIntensity 2 metalness 0 roughness 0.3 }') >%
        geometry Box { size 0.008 0.0005 0.008 } } ] }
      %< } } >%
    ]
  }
}
"""

PROTOS['StackLight'] = r"""# Andon signal tower (stack light): green = automatic run, amber = waiting /
# blocked, red = fault / emergency stop, blue = operator call. The
# controller sets the emissive colour fields.
# template language: javascript

PROTO StackLight [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "stack light"
  field SFColor    red         0.15 0 0
  field SFColor    amber       0.15 0.08 0
  field SFColor    green       0 0.15 0
  field SFColor    blue        0 0 0.15
  field SFFloat    poleHeight  0.25
]
{
  %<""" + HELP + r"""
    const P = fields.poleHeight.value;
    const seg = [['green', 'GREEN'], ['amber', 'AMBER'], ['red', 'RED'], ['blue', 'BLUE']];
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= cyl(0, 0, 0.01, 0.05, 0.02, '0 0 1 0', 'BLACK', 'baseColor 0.05 0.05 0.05 metalness 0.2 roughness 0.5') >%
      %<= cyl(0, 0, P / 2, 0.012, P, '0 0 1 0', 'POLE', 'baseColor 0.75 0.76 0.78 metalness 1 roughness 0.3') >%
      %<= cyl(0, 0, P + 0.015, 0.035, 0.03, '0 0 1 0', 'BLACK', '') >%
      %< seg.forEach((s, i) => { >%
      Pose { translation 0 0 %<= P + 0.03 + 0.04 + i * 0.082 >% children [ Shape {
        appearance PBRAppearance { baseColor 0.9 0.9 0.9 emissiveColor IS %<= s[0] >% emissiveIntensity 4 transparency 0.15 metalness 0 roughness 0.2 }
        geometry Cylinder { radius 0.035 height 0.078 subdivision 24 } } ] }
      %< }); >%
      %<= cyl(0, 0, P + 0.03 + 4 * 0.082 + 0.012, 0.035, 0.02, '0 0 1 0', 'BLACK', '') >%
    ]
  }
}
"""

PROTOS['ControlCabinet'] = r"""# Robot controller / station PLC cabinet, RAL 7035 light grey, two doors with
# handles, main isolator switch, filter fans, cable entry plinth and labels.
# Front face looks towards +x. Origin at floor centre.
# template language: javascript

PROTO ControlCabinet [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "control cabinet"
  field SFVec3f    size        0.6 1.2 2.0
  field MFString   labelUrl    "textures/label_controller.png"
]
{
  %<""" + HELP + r"""
    const D = fields.size.value.x, W = fields.size.value.y, H = fields.size.value.z;
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0, 0, 0.05, D - 0.02, W - 0.02, 0.1, 'PLINTH', 'baseColor 0.08 0.08 0.08 metalness 0.2 roughness 0.7') >%
      %<= box(0, 0, 0.1 + (H - 0.1) / 2, D, W, H - 0.1, 'RAL7035', 'baseColor 0.78 0.79 0.78 metalness 0.12 roughness 0.42') >%
      # top cable-entry hood & orange ABB-style controller accent stripe
      %<= box(0, 0, H + 0.04, D - 0.06, W - 0.08, 0.08, 'PLINTH', '') >%
      %<= box(D / 2 + 0.002, 0, H - 0.08, 0.004, W - 0.04, 0.035, 'ACCENT', 'baseColor 0.95 0.42 0.02 metalness 0.15 roughness 0.4') >%
      %<= box(D / 2 + 0.0006, 0, 0.1 + (H - 0.1) / 2, 0.001, 0.004, H - 0.16, 'SEAM', 'baseColor 0.2 0.2 0.2 metalness 0 roughness 0.8') >%
      # status pilot lights (Power white, Auto green, Fault red)
      %<= cyl(D / 2 + 0.006, -W / 4 - 0.10, 1.78, 0.012, 0.012, '0 1 0 1.5708', 'PILOT_W', 'baseColor 0.9 0.95 1 emissiveColor 0.85 0.92 1 emissiveIntensity 2 metalness 0 roughness 0.2') >%
      %<= cyl(D / 2 + 0.006, -W / 4, 1.78, 0.012, 0.012, '0 1 0 1.5708', 'PILOT_G', 'baseColor 0.1 0.8 0.2 emissiveColor 0.1 0.95 0.3 emissiveIntensity 2.5 metalness 0 roughness 0.2') >%
      %<= cyl(D / 2 + 0.006, -W / 4 + 0.10, 1.78, 0.012, 0.012, '0 1 0 1.5708', 'PILOT_R', 'baseColor 0.35 0.05 0.05 metalness 0 roughness 0.3') >%
      %< for (const s of [-1, 1]) { >%
      %<= box(D / 2 + 0.02, s * 0.06, 1.05, 0.03, 0.025, 0.18, 'HANDLE', 'baseColor 0.1 0.1 0.1 metalness 0.3 roughness 0.5') >%
      %<= box(D / 2 + 0.004, s * W / 4, 0.4, 0.008, 0.2, 0.2, 'FAN', 'baseColor 0.6 0.61 0.62 metalness 0.2 roughness 0.6') >%
      %< for (let z = 0.32; z < 0.49; z += 0.03) { >%
      %<= box(D / 2 + 0.0085, s * W / 4, z, 0.001, 0.17, 0.008, 'SLOT', 'baseColor 0.15 0.15 0.15 metalness 0 roughness 0.8') >%
      %< } } >%
      # side-mounted FlexPendant teach pendant in holster (-y side)
      %<= box(0.05, -W / 2 - 0.025, 1.25, 0.22, 0.05, 0.16, 'PLINTH', '') >%
      %<= box(0.05, -W / 2 - 0.055, 1.28, 0.24, 0.04, 0.18, 'PENDANT', 'baseColor 0.2 0.21 0.23 metalness 0.2 roughness 0.5') >%
      %<= box(0.05, -W / 2 - 0.077, 1.28, 0.17, 0.002, 0.12, 'PSCR', 'baseColor 0.05 0.12 0.22 emissiveColor 0.15 0.45 0.75 emissiveIntensity 1.2 metalness 0 roughness 0.2') >%
      %<= cyl(0.15, -W / 2 - 0.076, 1.34, 0.016, 0.014, '1 0 0 1.5708', 'RED', 'baseColor 0.8 0.05 0.05 metalness 0 roughness 0.4') >%
      %<= cyl(0.05, -W / 2 - 0.04, 0.92, 0.009, 0.56, '0 0 1 0', 'HANDLE', '') >%
      # main isolator (red handle on yellow plate)
      %<= box(D / 2 + 0.004, W / 4, 1.45, 0.008, 0.16, 0.16, 'YELLOW', 'baseColor 0.98 0.78 0.0 metalness 0 roughness 0.5') >%
      %<= cyl(D / 2 + 0.02, W / 4, 1.45, 0.05, 0.03, '0 1 0 1.5708', 'RED', '') >%
      %<= box(D / 2 + 0.04, W / 4, 1.45, 0.02, 0.025, 0.12, 'RED', '') >%
      %<= tex(D / 2 + 0.001, -W / 4, 1.55, FACE_PX, 0.4, 0.15, fields.labelUrl.value[0], 0) >%
    ]
  }
}
"""

PROTOS['HMIPanel'] = r"""# Operator panel on a pedestal: 15" touch HMI (backlit), emergency stop
# (red mushroom on yellow), start / stop / reset push buttons and key switch.
# The operator stands on the +x side.
# template language: javascript

PROTO HMIPanel [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "HMI panel"
  field MFString   screenUrl   "textures/hmi_screen.png"
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0, 0, 0.01, 0.4, 0.4, 0.02, 'DARKGREY', 'baseColor 0.25 0.26 0.28 metalness 0.5 roughness 0.5') >%
      %<= box(0, 0, 0.6, 0.1, 0.1, 1.16, 'RAL7035', 'baseColor 0.78 0.79 0.78 metalness 0.1 roughness 0.45') >%
      Pose {
        translation 0.02 0 1.28
        rotation 0 1 0 -0.45
        children [
          %<= box(0, 0, 0, 0.1, 0.52, 0.38, 'RAL7035', '') >%
          %<= box(0.0503, 0, 0.03, 0.0006, 0.43, 0.28, 'BEZEL', 'baseColor 0.05 0.05 0.05 metalness 0 roughness 0.3') >%
          %<= tex(0.0512, 0, 0.03, FACE_PX, 0.40, 0.25, fields.screenUrl.value[0], 0.8) >%
          %< [[-0.17, 'GREEN', '0 0.6 0.15'], [-0.09, 'REDB', '0.75 0.05 0.05'], [-0.01, 'BLUEB', '0.1 0.3 0.8']].forEach(b => { >%
          %<= cyl(0.055, b[0], -0.145, 0.016, 0.012, '0 1 0 1.5708', b[1], 'baseColor ' + b[2] + ' metalness 0 roughness 0.3') >%
          %< }); >%
          %<= cyl(0.052, 0.16, -0.145, 0.038, 0.006, '0 1 0 1.5708', 'YELLOW', 'baseColor 0.98 0.78 0.0 metalness 0 roughness 0.5') >%
          %<= cyl(0.07, 0.16, -0.145, 0.028, 0.03, '0 1 0 1.5708', 'ESTOP', 'baseColor 0.85 0.03 0.03 metalness 0 roughness 0.35') >%
          %<= cyl(0.055, 0.08, -0.145, 0.012, 0.012, '0 1 0 1.5708', 'KEY', 'baseColor 0.7 0.7 0.72 metalness 1 roughness 0.3') >%
        ]
      }
    ]
  }
}
"""

PROTOS['EmergencyStopPillar'] = r"""# Emergency stop pillar (yellow post with red mushroom head), placed at the
# cell exits and conveyor openings.
# template language: javascript

PROTO EmergencyStopPillar [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "e-stop pillar"
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0, 0, 0.005, 0.2, 0.2, 0.01, 'DARK', 'baseColor 0.2 0.2 0.22 metalness 0.5 roughness 0.5') >%
      %<= box(0, 0, 0.55, 0.08, 0.08, 1.1, 'YELLOW', 'baseColor 0.98 0.75 0.0 metalness 0.1 roughness 0.45') >%
      %<= box(0, 0, 1.16, 0.11, 0.11, 0.12, 'YELLOW', '') >%
      %<= cyl(0, 0, 1.24, 0.035, 0.04, '0 0 1 0', 'RED', 'baseColor 0.85 0.03 0.03 metalness 0 roughness 0.35') >%
      %<= tex(0.056, 0, 1.13, FACE_PX, 0.1, 0.035, 'textures/label_estop.png', 0) >%
    ]
  }
}
"""

PROTOS['FloorMarking'] = r"""# Floor marking tape / painted area (2 mm thick) with a plain colour or a
# tiled texture (hazard stripes, walkway). Origin at the centre.
# template language: javascript

PROTO FloorMarking [
  field SFVec3f    translation 0 0 0.001
  field SFRotation rotation    0 0 1 0
  field SFString   name        "floor marking"
  field SFVec2f    size        1 0.08
  field SFColor    color       0.98 0.78 0.0
  field MFString   url         []
  field SFVec2f    textureScale 1 1
]
{
  %<
    const u = fields.url.value;
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [ Shape {
      appearance PBRAppearance {
        %< if (u.length > 0) { >%
        baseColor 1 1 1
        baseColorMap ImageTexture { url [ "%<= u[0] >%" ] filtering 4 }
        textureTransform TextureTransform { scale IS textureScale }
        %< } else { >%
        baseColor IS color
        %< } >%
        metalness 0 roughness 0.42
      }
      geometry Plane { size IS size }
    } ]
  }
}
"""

PROTOS['FireExtinguisherStation'] = r"""# Wall-mounted fire point: lithium-battery (AVD) extinguisher on a bracket, CO2
# extinguisher, fire blanket bag and the sign above. Backboard faces +x.
# template language: javascript

PROTO FireExtinguisherStation [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "fire point"
]
{
  %<""" + HELP + r"""
    const unit = (y, body, label) =>
      cyl(0.11, y, 0.95, 0.085, 0.55, '0 0 1 0', body, label) +
      cyl(0.11, y, 1.25, 0.05, 0.05, '0 0 1 0', 'HEAD', 'baseColor 0.1 0.1 0.1 metalness 0.5 roughness 0.4') +
      box(0.11, y + 0.05, 1.28, 0.08, 0.02, 0.02, 'HEAD', '') +
      cyl(0.195, y, 0.95, 0.008, 0.45, '0 0 1 0', 'HEAD', '');
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0.005, 0, 1.25, 0.01, 0.9, 1.9, 'BOARD', 'baseColor 0.8 0.05 0.08 metalness 0 roughness 0.5') >%
      # free-standing frame: two posts behind the board and a floor base
      %< for (const y of [-0.38, 0.38]) { >%
      %<= box(-0.03, y, 1.1, 0.05, 0.05, 2.2, 'FRAME', 'baseColor 0.2 0.2 0.22 metalness 0.6 roughness 0.45') >%
      %< } >%
      %<= box(0.05, 0, 0.02, 0.45, 0.95, 0.04, 'FRAME', '') >%
      %<= unit(-0.22, 'EXT_RED', 'baseColor 0.8 0.05 0.05 metalness 0.3 roughness 0.35') >%
      %<= unit(0.0, 'EXT_RED', '') >%
      %<= box(0.11, 0, 0.88, 0.172, 0.172, 0.12, 'BAND', 'baseColor 0.1 0.55 0.2 metalness 0.2 roughness 0.4') >%
      %<= box(0.06, 0.25, 1.05, 0.1, 0.25, 0.32, 'BLANKET', 'baseColor 0.85 0.1 0.1 metalness 0 roughness 0.8') >%
      %<= box(0.112, 0.25, 1.1, 0.002, 0.16, 0.08, 'WHITE', 'baseColor 0.95 0.95 0.95 metalness 0 roughness 0.6') >%
      %<= tex(0.0105, 0, 1.85, FACE_PX, 0.5, 0.625, 'textures/sign_fire_lithium.png', 0) >%
    ]
  }
}
"""

PROTOS['QuarantineContainer'] = r"""# Battery quarantine container for damaged / overheating modules: red steel
# box with a hinged lid, sand-filled, on castor-less skids, with its sign.
# The sign faces +x.
# template language: javascript

PROTO QuarantineContainer [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "quarantine container"
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (const y of [-0.4, 0.4]) { >%
      %<= box(0, y, 0.04, 1.0, 0.08, 0.08, 'SKID', 'baseColor 0.15 0.15 0.15 metalness 0.5 roughness 0.5') >%
      %< } >%
      %<= box(0, 0, 0.5, 1.0, 1.0, 0.84, 'RED', 'baseColor 0.75 0.06 0.06 metalness 0.3 roughness 0.4') >%
      %<= box(0, 0, 0.94, 1.04, 1.04, 0.04, 'LID', 'baseColor 0.6 0.04 0.04 metalness 0.3 roughness 0.4') >%
      %<= box(0.53, 0, 0.9, 0.03, 0.3, 0.03, 'HANDLE', 'baseColor 0.1 0.1 0.1 metalness 0.5 roughness 0.4') >%
      %<= tex(0.5015, 0, 0.55, FACE_PX, 0.72, 0.4, 'textures/sign_quarantine.png', 0) >%
    ]
  }
}
"""

PROTOS['ModuleCrate'] = r"""# Returnable module transport box (large load carrier) on a plastic pallet,
# closed lid, Class 9 (UN3480) lithium battery labels. Holds 4 modules.
# template language: javascript

PROTO ModuleCrate [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "module crate"
  field SFColor    color       0.2 0.3 0.45
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (const x of [-0.5, 0, 0.5]) { >%
      %<= box(x, 0, 0.06, 0.12, 0.8, 0.12, 'PALLET', 'baseColor 0.12 0.12 0.13 metalness 0 roughness 0.8') >%
      %< } >%
      %<= box(0, 0, 0.135, 1.2, 0.8, 0.03, 'PALLET', '') >%
      Pose { translation 0 0 0.45 children [ Shape {
        appearance PBRAppearance { baseColor IS color metalness 0 roughness 0.6 }
        geometry Box { size 1.2 0.8 0.6 } } ] }
      %<= box(0, 0, 0.765, 1.22, 0.82, 0.03, 'LID', 'baseColor 0.15 0.22 0.33 metalness 0 roughness 0.6') >%
      %<= tex(0.6005, 0.15, 0.45, FACE_PX, 0.2, 0.2, 'textures/label_class9.png', 0) >%
      %<= tex(0, -0.4005, 0.45, FACE_NY, 0.2, 0.2, 'textures/label_class9.png', 0) >%
    ]
  }
}
"""

PROTOS['RobotPedestal'] = r"""# 200 mm welded steel riser for the IRB 4600 with a 1.2 m floor plate,
# chemical anchor bolts and cable entry. Top surface at z = 0.20.
# template language: javascript

PROTO RobotPedestal [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "robot pedestal"
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0, 0, 0.015, 1.2, 1.2, 0.03, 'PLATE', 'baseColor 0.3 0.31 0.33 metalness 0.7 roughness 0.45') >%
      %<= box(0, 0, 0.11, 0.9, 0.9, 0.16, 'RISER', 'baseColor 0.95 0.45 0.0 metalness 0.2 roughness 0.45') >%
      %<= box(0, 0, 0.195, 0.95, 0.95, 0.01, 'PLATE', '') >%
      %< for (const x of [-0.52, 0.52]) { for (const y of [-0.52, 0, 0.52]) { >%
      %<= cyl(x, y, 0.04, 0.02, 0.02, '0 0 1 0', 'BOLT', 'baseColor 0.75 0.76 0.78 metalness 1 roughness 0.3') >%
      %< } } >%
      %<= box(-0.46, 0, 0.11, 0.03, 0.3, 0.12, 'ENTRY', 'baseColor 0.1 0.1 0.1 metalness 0.2 roughness 0.6') >%
    ]
  }
}
"""

PROTOS['FactoryHall'] = r"""# Production hall shell: epoxy-coated concrete floor, insulated steel
# cladding walls, painted steel columns on a grid, roof trusses, dark roof
# deck and rows of high-bay LED luminaires (the luminaires only glow; the
# light comes from the light nodes of the world). Origin at floor centre.
# template language: javascript

PROTO FactoryHall [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "factory hall"
  field SFVec2f    size        36 28
  field SFFloat    height      9.0
  field SFFloat    columnGrid  9.0
]
{
  %<""" + HELP + r"""
    const X = fields.size.value.x, Y = fields.size.value.y, H = fields.height.value;
    const g = fields.columnGrid.value;
    const cols = [];
    for (let x = -X / 2 + g; x < X / 2 - 0.1; x += g) cols.push(x);
    const rows = [-Y / 2 + 0.3, Y / 2 - 0.3];
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      # floor
      Shape {
        appearance PBRAppearance {
          baseColorMap ImageTexture { url [ "textures/floor_epoxy.png" ] filtering 4 }
          metalness 0 roughness 0.35
          textureTransform TextureTransform { scale %<= X / 4 >% %<= Y / 4 >% }
        }
        geometry Plane { size %<= X >% %<= Y >% }
      }
      # walls (cladding outside the floor area, with a 1.2 m concrete plinth)
      %< [[0, Y / 2 + 0.1, X + 0.4, 0.2], [0, -Y / 2 - 0.1, X + 0.4, 0.2], [X / 2 + 0.1, 0, 0.2, Y], [-X / 2 - 0.1, 0, 0.2, Y]].forEach(w => { >%
      Pose { translation %<= w[0] >% %<= w[1] >% %<= H / 2 >% children [ Shape {
        appearance %<= defined['CLAD'] ? 'USE CLAD' : (defined['CLAD'] = true, 'DEF CLAD PBRAppearance { baseColorMap ImageTexture { url [ "textures/wall_cladding.png" ] filtering 4 } metalness 0.3 roughness 0.5 textureTransform TextureTransform { scale 12 3 } }') >%
        geometry Box { size %<= w[2] >% %<= w[3] >% %<= H >% } } ] }
      %<= box(w[0], w[1], 0.6, w[2] + 0.02, w[3] + 0.02, 1.2, 'PLINTH', 'baseColor 0.55 0.56 0.57 metalness 0 roughness 0.8') >%
      %< }); >%
      # roof deck
      %<= box(0, 0, H + 0.1, X + 0.4, Y + 0.4, 0.2, 'ROOF', 'baseColor 0.30 0.31 0.34 metalness 0.3 roughness 0.6') >%
      # translucent clerestory daylight window bands along north & south walls
      %< for (const wy of [-Y / 2 + 0.01, Y / 2 - 0.01]) { for (let wx = -X / 2 + 3.5; wx < X / 2 - 2; wx += 4.5) { >%
      %<= box(wx, wy, H - 1.65, 3.6, 0.04, 1.1, 'WINDOW_FR', 'baseColor 0.22 0.24 0.28 metalness 0.5 roughness 0.4') >%
      %<= box(wx, wy + (wy > 0 ? -0.025 : 0.025), H - 1.65, 3.45, 0.01, 0.96, 'CLERESTORY', 'baseColor 0.85 0.92 0.98 emissiveColor 0.72 0.84 0.96 emissiveIntensity 1.4 metalness 0 roughness 0.15') >%
      %< } } >%
      # overhead utility runs along north & south walls (blue compressed-air header + galvanized cable tray)
      %< for (const wy of [-Y / 2 + 0.38, Y / 2 - 0.38]) { >%
      %<= cyl(0, wy, 5.4, 0.045, X - 0.6, '0 1 0 1.5708', 'AIR_PIPE', 'baseColor 0.06 0.42 0.82 metalness 0.4 roughness 0.35') >%
      %<= box(0, wy, 5.85, X - 0.6, 0.32, 0.06, 'CABLE_TRAY', 'baseColor 0.68 0.70 0.72 metalness 0.75 roughness 0.38') >%
      %<= box(0, wy, 6.25, X - 0.6, 0.12, 0.12, 'BUSBAR', 'baseColor 0.92 0.72 0.08 metalness 0.2 roughness 0.42') >%
      %< } >%
      # columns (HEB 300 look) and roof trusses
      %< for (const x of cols) { for (const y of rows) { >%
      %<= box(x, y, H / 2, 0.3, 0.02, H, 'STEEL', 'baseColor 0.16 0.33 0.55 metalness 0.3 roughness 0.45') >%
      %<= box(x, y - 0.14, H / 2, 0.02, 0.02, H, 'STEEL', '') >%
      %<= box(x, y + 0.14, H / 2, 0.3, 0.02, H, 'STEEL', '') >%
      %<= box(x, y, H / 2, 0.02, 0.3, H, 'STEEL', '') >%
      Pose { translation %<= x >% %<= y >% 0.6 children [ Shape {
        appearance %<= defined['GUARD'] ? 'USE GUARD' : (defined['GUARD'] = true, 'DEF GUARD PBRAppearance { baseColorMap ImageTexture { url [ "textures/hazard_stripes.png" ] filtering 4 } metalness 0 roughness 0.5 textureTransform TextureTransform { scale 2 4 } }') >%
        geometry Box { size 0.42 0.42 1.2 } } ] }
      %< } >%
      %<= box(x, 0, H - 0.25, 0.25, Y, 0.06, 'TRUSS', 'baseColor 0.75 0.76 0.78 metalness 0.6 roughness 0.4') >%
      %<= box(x, 0, H - 1.25, 0.25, Y, 0.06, 'TRUSS', '') >%
      %< for (let y = -Y / 2 + 1; y < Y / 2; y += 2.0) { >%
      %<= box(x, y, H - 0.75, 0.05, 0.05, 1.0, 'TRUSS', '') >%
      %< } } >%
      # high-bay LED luminaires
      %< for (let x = -X / 2 + 4.5; x < X / 2 - 2; x += 6) { for (let y = -Y / 2 + 4; y < Y / 2 - 2; y += 5) { >%
      %<= box(x, y, H - 1.6, 1.2, 0.35, 0.08, 'LUM_BODY', 'baseColor 0.85 0.86 0.88 metalness 0.5 roughness 0.4') >%
      Pose { translation %<= x >% %<= y >% %<= H - 1.645 >% children [ Shape {
        appearance %<= defined['LUM'] ? 'USE LUM' : (defined['LUM'] = true, 'DEF LUM PBRAppearance { baseColor 1 1 1 emissiveColor 1 0.98 0.92 emissiveIntensity 3 metalness 0 roughness 0.2 }') >%
        geometry Box { size 1.15 0.3 0.01 } } ] }
      %<= cyl(x, y, H - 0.8, 0.004, 1.5, '0 0 1 0', 'WIRE', 'baseColor 0.5 0.5 0.5 metalness 1 roughness 0.3') >%
      %< } } >%
    ]
  }
}
"""

PROTOS['ElectricForklift'] = r"""# Electric counterbalance forklift, 2.5 t, 4 wheels, generic design:
# chassis with battery hood, cast counterweight, overhead guard with roof
# slats, seat, steering wheel and hydraulic levers, duplex mast with lift
# cylinder and chains, fork carriage with load backrest, two forks, work
# lights, amber beacon and the blue "pedestrian warning" spot on the floor.
# Origin: floor, between the axles; forks point towards +x.
# forkHeight = height of the underside of the forks above the floor.
# template language: javascript

PROTO ElectricForklift [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "forklift"
  field SFFloat    forkHeight  0.10
  field SFColor    bodyColor   0.96 0.66 0.05
  field SFBool     blueSpot    TRUE
]
{
  %<""" + HELP + r"""
    const fh = fields.forkHeight.value;
    const BODY = 'baseColor IS bodyColor metalness 0.2 roughness 0.4';
    const DARK = 'baseColor 0.16 0.16 0.17 metalness 0.4 roughness 0.5';
    const BLACK = 'baseColor 0.04 0.04 0.04 metalness 0 roughness 0.85';
    const MAST = 'baseColor 0.2 0.2 0.22 metalness 0.5 roughness 0.45';
    const wheel = (x, y, r, w) =>
      cyl(x, y, r, r, w, '1 0 0 1.5708', 'TYRE', BLACK) +
      cyl(x, y + (y > 0 ? 0.005 : -0.005), r, r * 0.55, w + 0.004, '1 0 0 1.5708', 'RIM', 'baseColor 0.75 0.75 0.77 metalness 0.8 roughness 0.35') +
      cyl(x, y + (y > 0 ? 0.008 : -0.008), r, r * 0.18, w + 0.01, '1 0 0 1.5708', 'HUB', DARK);
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    model "electric counterbalance forklift 2.5 t"
    children [
      # wheels: front drive (large), rear steer
      %< for (const y of [-0.47, 0.47]) { >%
      %<= wheel(0.45, y, 0.33, 0.22) >%
      %< } for (const y of [-0.40, 0.40]) { >%
      %<= wheel(-0.80, y, 0.23, 0.18) >%
      %< } >%
      # chassis, fenders, steps
      %<= box(-0.10, 0, 0.42, 1.30, 0.70, 0.42, 'BODY', BODY) >%
      %< for (const y of [-0.47, 0.47]) { >%
      %<= box(0.47, y, 0.70, 0.62, 0.27, 0.04, 'BODY', '') >%
      %<= box(0.10, y * 1.05, 0.40, 0.25, 0.08, 0.04, 'STEP', 'baseColor 0.3 0.3 0.32 metalness 0.8 roughness 0.6') >%
      %< } >%
      %< for (const y of [-0.43, 0.43]) { >%
      %<= box(-0.27, y, 0.52, 0.66, 0.16, 0.42, 'BODY', '') >%
      %< } >%
      # counterweight (cast, dark) with rear lights and towing pin
      %<= box(-0.98, 0, 0.60, 0.56, 1.10, 0.76, 'CWEIGHT', DARK) >%
      %<= box(-0.98, 0, 1.0, 0.50, 1.04, 0.05, 'CWEIGHT', '') >%
      %< for (const y of [-0.42, 0.42]) { >%
      %<= box(-1.262, y, 0.86, 0.006, 0.10, 0.05, 'TAIL', 'baseColor 0.6 0 0 emissiveColor 0.8 0 0 metalness 0 roughness 0.3') >%
      %< } >%
      %<= cyl(-1.27, 0, 0.35, 0.03, 0.08, '0 1 0 1.5708', 'PIN', 'baseColor 0.75 0.75 0.77 metalness 1 roughness 0.3') >%
      # battery hood, seat, armrest
      %<= box(-0.24, 0, 0.77, 0.72, 0.92, 0.30, 'BODY', '') >%
      %<= box(-0.26, 0, 0.95, 0.42, 0.50, 0.08, 'SEAT', BLACK) >%
      Pose { translation -0.50 0 1.22 rotation 0 1 0 -0.15 children [ Shape { appearance USE SEAT geometry Box { size 0.08 0.48 0.50 } } ] }
      %<= box(-0.26, 0.27, 1.08, 0.36, 0.06, 0.05, 'SEAT', '') >%
      # operator floor and cowl with display
      %<= box(0.36, 0, 0.64, 0.30, 0.80, 0.02, 'FLOORMAT', 'baseColor 0.1 0.1 0.1 metalness 0 roughness 0.9') >%
      %<= box(0.56, 0, 0.84, 0.14, 0.86, 0.40, 'BODY', '') >%
      %<= box(0.488, 0, 1.0, 0.002, 0.16, 0.08, 'DISPLAY', 'baseColor 0 0.1 0.15 emissiveColor 0.1 0.6 0.9 metalness 0 roughness 0.2') >%
      # steering column and wheel (tilted towards the driver)
      Pose { translation 0.44 0 1.05 rotation 0 1 0 -0.55 children [
        Pose { translation 0 0 0.10 children [ Shape { appearance %<= app('COLUMN', DARK) >% geometry Cylinder { radius 0.03 height 0.22 } } ] }
        Pose { translation 0 0 0.22 children [ Shape { appearance %<= app('WHEELRIM', BLACK) >% geometry Cylinder { radius 0.17 height 0.03 subdivision 28 } } ] }
        Pose { translation 0.12 0 0.25 children [ Shape { appearance USE WHEELRIM geometry Cylinder { radius 0.018 height 0.06 } } ] }
      ] }
      # hydraulic levers with knobs
      %< [0.18, 0.24, 0.30].forEach((y, i) => { >%
      %<= cyl(0.50, y, 1.10, 0.008, 0.16, '0 1 0 -0.3', 'LEVER', DARK) >%
      %<= cyl(0.475, y, 1.18, 0.02, 0.03, '0 0 1 0', i === 0 ? 'KNOB_R' : 'KNOB_B', i === 0 ? 'baseColor 0.8 0.05 0.05 metalness 0 roughness 0.4' : BLACK) >%
      %< }); >%
      # overhead guard: rear posts, inclined front posts, roof with slats
      %< for (const y of [-0.48, 0.48]) { >%
      %<= box(-0.64, y, 1.58, 0.06, 0.06, 1.16, 'GUARD', DARK) >%
      Pose { translation 0.53 %<= y >% 1.43 rotation 0 1 0 -0.069 children [ Shape { appearance USE GUARD geometry Box { size 0.06 0.06 1.46 } } ] }
      %<= box(-0.06, y, 2.17, 1.26, 0.06, 0.06, 'GUARD', '') >%
      %< } >%
      %< for (let x = -0.62; x <= 0.5; x += 0.14) { >%
      %<= box(x, 0, 2.17, 0.04, 0.96, 0.03, 'GUARD', '') >%
      %< } >%
      %<= box(-0.64, 0.51, 1.35, 0.03, 0.03, 0.5, 'HANDLE', 'baseColor 0.96 0.66 0.05 metalness 0.2 roughness 0.4') >%
      # amber beacon, work lights, mirror, capacity labels
      %<= cyl(-0.55, 0.40, 2.25, 0.05, 0.10, '0 0 1 0', 'BEACON', 'baseColor 1 0.6 0 emissiveColor 1 0.55 0 emissiveIntensity 2 transparency 0.2 metalness 0 roughness 0.2') >%
      %< for (const y of [-0.48, 0.48]) { >%
      %<= box(0.52, y, 2.08, 0.06, 0.10, 0.07, 'LAMPBODY', DARK) >%
      %<= box(0.551, y, 2.08, 0.002, 0.08, 0.05, 'LAMP', 'baseColor 1 1 1 emissiveColor 1 1 0.9 emissiveIntensity 2 metalness 0 roughness 0.1') >%
      %< } >%
      %<= box(0.50, -0.56, 1.85, 0.01, 0.12, 0.16, 'MIRROR', 'baseColor 0.8 0.85 0.9 metalness 1 roughness 0.05') >%
      %<= tex(-0.24, -0.4605, 0.80, FACE_NY, 0.28, 0.14, 'textures/label_forklift.png', 0) >%
      %<= tex(-0.24, 0.4605, 0.80, FACE_PY, 0.28, 0.14, 'textures/label_forklift.png', 0) >%
      # mast: outer and inner rails, cross members, lift cylinder, chains
      %< for (const y of [-0.36, 0.36]) { >%
      %<= box(0.82, y, 1.22, 0.07, 0.10, 2.20, 'MAST', MAST) >%
      %<= box(0.88, y * 0.85, 1.22 + fh * 0.5, 0.05, 0.08, 2.20, 'MAST', '') >%
      %<= box(0.80, y * 0.5, 1.2 + fh, 0.01, 0.025, 2.0, 'CHAIN', 'baseColor 0.3 0.3 0.3 metalness 0.9 roughness 0.4') >%
      %<= box(0.74, y, 0.55, 0.12, 0.06, 0.10, 'MAST', '') >%
      %< } >%
      %<= box(0.82, 0, 2.30, 0.08, 0.80, 0.08, 'MAST', '') >%
      %<= box(0.82, 0, 0.30, 0.08, 0.80, 0.08, 'MAST', '') >%
      %<= cyl(0.80, 0, 1.15, 0.045, 1.7, '0 0 1 0', 'CYL', 'baseColor 0.85 0.86 0.88 metalness 1 roughness 0.2') >%
      # fork carriage, load backrest, forks
      %<= box(0.93, 0, fh + 0.25, 0.05, 1.00, 0.40, 'MAST', '') >%
      %< for (let y = -0.48; y <= 0.49; y += 0.12) { >%
      %<= box(0.925, y, fh + 0.95, 0.03, 0.025, 0.95, 'MAST', '') >%
      %< } >%
      %<= box(0.925, 0, fh + 1.42, 0.03, 1.00, 0.04, 'MAST', '') >%
      %< for (const y of [-0.30, 0.30]) { >%
      %<= box(0.975, y, fh + 0.27, 0.045, 0.12, 0.50, 'FORK', 'baseColor 0.12 0.12 0.12 metalness 0.6 roughness 0.45') >%
      %<= box(1.55, y, fh + 0.0225, 1.15, 0.12, 0.045, 'FORK', '') >%
      %< } >%
      # blue warning spot projected 3 m ahead of the truck
      %< if (fields.blueSpot.value) { >%
      Pose { translation 3.2 0 0.003 children [ Shape {
        appearance PBRAppearance { baseColor 0 0.2 1 emissiveColor 0.1 0.35 1 emissiveIntensity 2 transparency 0.35 metalness 0 roughness 0.3 }
        geometry Cylinder { radius 0.22 height 0.002 subdivision 32 } } ] }
      %< } >%
    ]
  }
}
"""

PROTOS['PalletRack'] = r"""# Selective adjustable pallet racking (EN 15512 style): blue upright frames
# with bracing and base plates, orange step beams, mesh decks, column
# guards, end protector and load notice. Bays along +x, the loading face
# looks towards -y. Each bay holds 3 pallets per level (1200 x 800 mm,
# 800 mm facing the aisle); loads are varied pseudo-randomly.
# template language: javascript

PROTO PalletRack [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "pallet rack"
  field SFInt32    bays        4
  field MFFloat    levels      [0.0 1.6 3.2]     # beam heights (0 = floor storage)
  field SFFloat    height      4.8
  field SFInt32    seed        7
  field SFFloat    fill        0.8
]
{
  %<""" + HELP + r"""
    const nb = fields.bays.value, H = fields.height.value, D = 1.1, BW = 2.7;
    const lv = fields.levels.value;
    let seed = fields.seed.value;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed % 10000) / 10000; };
    const UP = 'baseColor 0.06 0.25 0.6 metalness 0.3 roughness 0.45';
    const BEAM = 'baseColor 0.95 0.42 0.05 metalness 0.2 roughness 0.45';
    const xs = [];
    for (let i = 0; i <= nb; ++i) xs.push(i * (BW + 0.09));
    const loads = [
      ['CARTON', 'baseColor 1 1 1 baseColorMap ImageTexture { url [ "textures/rack_carton.png" ] filtering 4 } metalness 0 roughness 0.82', 0.95],
      ['WRAP', 'baseColor 1 1 1 baseColorMap ImageTexture { url [ "textures/rack_wrap.png" ] filtering 4 } metalness 0.05 roughness 0.22', 1.08],
      ['CRATE', 'baseColor 0.18 0.28 0.44 metalness 0.08 roughness 0.52', 0.75],
      ['CRATE_G', 'baseColor 0.24 0.25 0.28 metalness 0.08 roughness 0.55', 0.62]];
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (const x of xs) { for (const y of [-D / 2, D / 2]) { >%
      %<= box(x, y, H / 2, 0.09, 0.07, H, 'UPRIGHT', UP) >%
      %<= box(x, y, 0.005, 0.15, 0.15, 0.01, 'BASEPLATE', 'baseColor 0.35 0.36 0.38 metalness 0.8 roughness 0.4') >%
      %< } >%
      %< for (let z = 0.15; z < H; z += 0.9) { >%
      %<= box(x, 0, z, 0.03, D, 0.03, 'UPRIGHT', '') >%
      %< if (z + 0.9 < H) { >%
      Pose { translation %<= x >% 0 %<= z + 0.45 >% rotation 1 0 0 %<= Math.atan2(0.9, D) >% children [ Shape { appearance USE UPRIGHT geometry Box { size 0.025 %<= Math.hypot(D, 0.9) >% 0.025 } } ] }
      %< } } >%
      %<= box(x, -D / 2 - 0.08, 0.2, 0.22, 0.12, 0.4, 'COLGUARD', 'baseColor 0.98 0.78 0.0 metalness 0.2 roughness 0.45') >%
      %< } >%
      %< for (let b = 0; b < nb; ++b) { const xc = (xs[b] + xs[b + 1]) / 2; >%
      %< for (const z of lv) { >%
      %< if (z > 0) { for (const y of [-D / 2, D / 2]) { >%
      %<= box(xc, y, z - 0.06, BW, 0.05, 0.12, 'BEAM', BEAM) >%
      %< } >%
      Pose { translation %<= xc >% 0 %<= z - 0.002 >% children [ Shape {
        appearance %<= defined['DECK'] ? 'USE DECK' : (defined['DECK'] = true, 'DEF DECK PBRAppearance { baseColor 0.8 0.8 0.82 baseColorMap ImageTexture { url [ "textures/fence_mesh.png" ] filtering 4 } metalness 0.6 roughness 0.4 textureTransform TextureTransform { scale 10 4 } }') >%
        geometry Box { size %<= BW - 0.02 >% %<= D >% 0.004 } } ] }
      %< } >%
      %< for (let p = 0; p < 3; ++p) { if (rnd() > fields.fill.value) continue; const px = xc + (p - 1) * 0.88; const L = loads[Math.floor(rnd() * loads.length)]; const hgt = L[2] * (0.8 + 0.3 * rnd()); >%
      # Euro-pallet: 3 runners + top deck
      %< for (const rx of [-0.33, 0, 0.33]) { >%
      %<= box(px + rx, 0, z + 0.055, 0.10, 1.18, 0.11, 'PALLET', 'baseColor 0.60 0.44 0.26 metalness 0 roughness 0.88') >%
      %< } >%
      %<= box(px, 0, z + 0.127, 0.80, 1.20, 0.034, 'PALLET', '') >%
      %<= box(px, 0, z + 0.144 + hgt / 2, 0.76, 1.12, hgt, L[0], L[1]) >%
      %< } } } >%
      %<= box(-0.15, 0, 0.2, 0.08, D + 0.3, 0.4, 'COLGUARD', '') >%
      %<= tex(-0.046, -D / 2 - 0.0005, 2.2, FACE_NY, 0.4, 0.5, 'textures/sign_rack_load.png', 0) >%
    ]
  }
}
"""

PROTOS['HandPalletTruck'] = r"""# Manual hand pallet truck (pallet jack), 2.5 t: red steel forks with load
# rollers, hydraulic pump unit, polyurethane steer wheels and tiller handle.
# Forks point towards +x. Origin at floor below the pump.
# template language: javascript

PROTO HandPalletTruck [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "hand pallet truck"
  field SFFloat    handleAngle 0.35
]
{
  %<""" + HELP + r"""
    const RED = 'baseColor 0.75 0.08 0.06 metalness 0.3 roughness 0.45';
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (const y of [-0.27, 0.27]) { >%
      %<= box(0.62, y, 0.065, 1.15, 0.16, 0.05, 'FORK', RED) >%
      %<= cyl(1.12, y, 0.04, 0.04, 0.10, '1 0 0 1.5708', 'ROLLER', 'baseColor 0.9 0.8 0.2 metalness 0 roughness 0.5') >%
      %< } >%
      %<= box(0.06, 0, 0.12, 0.14, 0.70, 0.12, 'FORK', '') >%
      %<= cyl(0.0, 0, 0.30, 0.06, 0.30, '0 0 1 0', 'PUMP', RED) >%
      %<= cyl(0.0, 0, 0.46, 0.03, 0.04, '0 0 1 0', 'CHROME', 'baseColor 0.85 0.86 0.88 metalness 1 roughness 0.2') >%
      %< for (const y of [-0.08, 0.08]) { >%
      %<= cyl(-0.06, y, 0.09, 0.09, 0.05, '1 0 0 1.5708', 'WHEEL', 'baseColor 0.85 0.6 0.1 metalness 0 roughness 0.6') >%
      %< } >%
      Pose { translation 0 0 0.46 rotation 0 1 0 %<= -fields.handleAngle.value >% children [
        Pose { translation 0 0 0.55 children [ Shape { appearance %<= app('HANDLE', RED) >% geometry Cylinder { radius 0.02 height 1.1 } } ] }
        Pose { translation 0 0 1.12 rotation 1 0 0 1.5708 children [ Shape { appearance %<= app('GRIP', 'baseColor 0.05 0.05 0.05 metalness 0 roughness 0.8') >% geometry Cylinder { radius 0.022 height 0.36 } } ] }
      ] }
    ]
  }
}
"""

PROTOS['ReworkBench'] = r"""# Module rework / MRB bench: steel frame workbench with ESD mat, upper
# shelf with perforated tool board and tools, monitor, LED task light,
# drawer cabinet, ESD grounding point and an operator chair. The operator
# side looks towards -y.
# template language: javascript

PROTO ReworkBench [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "rework bench"
]
{
  %<""" + HELP + r"""
    const FR = 'baseColor 0.55 0.57 0.6 metalness 0.6 roughness 0.45';
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (const x of [-0.95, 0.95]) { for (const y of [-0.35, 0.35]) { >%
      %<= box(x, y, 0.44, 0.05, 0.05, 0.88, 'FRAME', FR) >%
      %< } } >%
      %<= box(0, 0, 0.88, 2.0, 0.8, 0.04, 'TOP', 'baseColor 0.25 0.26 0.28 metalness 0.4 roughness 0.5') >%
      %<= box(0, 0, 0.902, 1.96, 0.76, 0.004, 'ESDMAT', 'baseColor 0.1 0.45 0.35 metalness 0 roughness 0.8') >%
      %<= box(0, 0.05, 0.15, 1.9, 0.7, 0.03, 'TOP', '') >%
      %< for (const x of [-0.95, 0.95]) { >%
      %<= box(x, 0.37, 1.45, 0.05, 0.05, 1.1, 'FRAME', '') >%
      %< } >%
      # perforated steel pegboard
      %<= box(0, 0.39, 1.40, 1.9, 0.02, 0.85, 'BOARD', 'baseColor 0.45 0.47 0.50 metalness 0.5 roughness 0.5') >%
      %<= tex(0, 0.379, 1.40, FACE_NY, 1.86, 0.81, 'textures/rework_pegboard.png', 0) >%
      %<= box(0, 0.25, 1.95, 2.0, 0.30, 0.03, 'TOP', '') >%
      # insulated screwdrivers (red/yellow handles + metallic shafts)
      %< [[-0.72, 0.12, 0.14], [-0.58, 0.11, 0.18], [-0.44, 0.10, 0.12]].forEach(t => { >%
      %<= cyl(t[0], 0.365, 1.50, 0.015, t[1], '0 0 1 0', 'TOOL_H', 'baseColor 0.85 0.12 0.08 metalness 0.1 roughness 0.45') >%
      %<= cyl(t[0], 0.365, 1.50 - t[1] / 2 - t[2] / 2, 0.004, t[2], '0 0 1 0', 'TOOL_S', 'baseColor 0.85 0.86 0.88 metalness 1 roughness 0.2') >%
      %< }); >%
      # torque wrench & HV caliper on pegboard
      %<= box(0.0, 0.368, 1.56, 0.40, 0.016, 0.026, 'TOOL_S', '') >%
      %<= box(-0.18, 0.368, 1.56, 0.10, 0.022, 0.034, 'TOOL2', 'baseColor 0.12 0.12 0.14 metalness 0.3 roughness 0.6') >%
      %<= box(0.50, 0.368, 1.50, 0.24, 0.012, 0.022, 'TOOL_S', '') >%
      %<= box(0.40, 0.368, 1.47, 0.02, 0.012, 0.07, 'TOOL_S', '') >%
      %<= box(0.46, 0.368, 1.47, 0.02, 0.012, 0.07, 'TOOL_S', '') >%
      # QC diagnostic monitor with live-style BMS UI texture
      %<= box(0.55, 0.15, 1.14, 0.58, 0.03, 0.34, 'MON', 'baseColor 0.05 0.05 0.06 metalness 0.2 roughness 0.4') >%
      %<= tex(0.55, 0.134, 1.14, FACE_NY, 0.54, 0.30, 'textures/rework_monitor.png', 0.85) >%
      %<= box(0.55, 0.17, 0.95, 0.05, 0.05, 0.12, 'MON', '') >%
      %<= box(0.55, 0.15, 0.908, 0.22, 0.16, 0.012, 'MON', '') >%
      # keyboard, mouse, yellow multimeter & barcode scanner on ESD mat
      %<= box(0.48, -0.10, 0.912, 0.42, 0.14, 0.016, 'MON', '') >%
      %<= box(0.76, -0.10, 0.914, 0.065, 0.105, 0.022, 'MON', '') >%
      %<= box(0.06, -0.12, 0.922, 0.10, 0.18, 0.035, 'METER', 'baseColor 0.96 0.76 0.02 metalness 0.1 roughness 0.45') >%
      %<= box(0.06, -0.09, 0.941, 0.075, 0.065, 0.002, 'MLCD', 'baseColor 0.18 0.24 0.20 metalness 0 roughness 0.3') >%
      %<= box(0.84, 0.12, 0.935, 0.06, 0.08, 0.06, 'MON', '') >%
      %<= box(0.84, 0.10, 1.00, 0.045, 0.05, 0.11, 'TOOL_H', '') >%
      %<= box(-0.3, 0.05, 1.82, 0.8, 0.12, 0.04, 'LAMP', 'baseColor 0.9 0.9 0.9 metalness 0.3 roughness 0.4') >%
      %<= box(-0.3, 0.05, 1.799, 0.76, 0.1, 0.002, 'LAMPLIGHT', 'baseColor 1 1 1 emissiveColor 1 1 0.95 emissiveIntensity 2 metalness 0 roughness 0.2') >%
      %<= box(-0.65, 0.0, 0.43, 0.5, 0.65, 0.66, 'DRAWER', 'baseColor 0.1 0.3 0.6 metalness 0.3 roughness 0.45') >%
      %< for (let z = 0.2; z < 0.75; z += 0.16) { >%
      %<= box(-0.65, -0.33, z, 0.3, 0.02, 0.02, 'HANDLE', 'baseColor 0.8 0.8 0.82 metalness 1 roughness 0.3') >%
      %< } >%
      %<= box(0.9, -0.405, 0.8, 0.06, 0.01, 0.06, 'ESD', 'baseColor 0.98 0.78 0 metalness 0 roughness 0.5') >%
      # 5-star caster chair
      %< for (let i = 0; i < 5; ++i) { const a = i * 1.2566; >%
      Pose { translation %<= 0.1 + 0.14 * Math.cos(a) >% %<= -0.75 + 0.14 * Math.sin(a) >% 0.06 rotation 0 0 1 %<= a >% children [ Shape { appearance %<= app('CHAIR', 'baseColor 0.08 0.08 0.09 metalness 0.25 roughness 0.55') >% geometry Box { size 0.28 0.035 0.03 } } ] }
      %<= cyl(0.1 + 0.26 * Math.cos(a), -0.75 + 0.26 * Math.sin(a), 0.025, 0.025, 0.03, '1 0 0 1.5708', 'CHAIR', '') >%
      %< } >%
      %<= cyl(0.1, -0.75, 0.31, 0.028, 0.48, '0 0 1 0', 'TOOL_S', '') >%
      %<= box(0.1, -0.75, 0.57, 0.46, 0.44, 0.065, 'CHAIR', '') >%
      %<= box(0.1, -0.96, 0.84, 0.42, 0.055, 0.44, 'CHAIR', '') >%
    ]
  }
}
"""

PROTOS['SafetyBarrier'] = r"""# Polymer traffic barrier (pedestrian / forklift segregation): yellow posts
# on base plates every <= 1.5 m with two black rails at 0.45 m and 1.0 m.
# Runs from x = 0 to x = length.
# template language: javascript

PROTO SafetyBarrier [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "safety barrier"
  field SFFloat    length      3.0
]
{
  %<""" + HELP + r"""
    const L = fields.length.value;
    const n = Math.max(1, Math.ceil(L / 1.5));
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (let i = 0; i <= n; ++i) { const x = i * L / n; >%
      %<= cyl(x, 0, 0.55, 0.065, 1.1, '0 0 1 0', 'POST', 'baseColor 0.98 0.76 0.0 metalness 0 roughness 0.35') >%
      %<= box(x, 0, 0.008, 0.22, 0.22, 0.016, 'FOOT', 'baseColor 0.1 0.1 0.1 metalness 0.3 roughness 0.6') >%
      %< } >%
      %< for (const z of [0.45, 1.0]) { >%
      %<= cyl(L / 2, 0, z, 0.045, L, '0 1 0 1.5708', 'RAIL', 'baseColor 0.1 0.1 0.1 metalness 0 roughness 0.4') >%
      %< } >%
    ]
  }
}
"""

PROTOS['Bollard'] = r"""# Steel bollard (concrete filled), painted yellow with black bands.
# template language: javascript

PROTO Bollard [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "bollard"
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= cyl(0, 0, 0.6, 0.085, 1.2, '0 0 1 0', 'BOL', 'baseColor 0.98 0.76 0.0 metalness 0.2 roughness 0.4') >%
      %< for (const z of [0.85, 1.05]) { >%
      %<= cyl(0, 0, z, 0.087, 0.08, '0 0 1 0', 'BAND', 'baseColor 0.05 0.05 0.05 metalness 0.2 roughness 0.5') >%
      %< } >%
      %<= cyl(0, 0, 1.205, 0.07, 0.01, '0 0 1 0', 'BAND', '') >%
    ]
  }
}
"""

PROTOS['RollerShutterDoor'] = r"""# Industrial roller shutter door in the hall wall: hazard-striped jambs,
# hood box, slatted curtain, bottom bar, push buttons and a warning light.
# Faces +x (inside of the hall). Origin at floor, wall face.
# template language: javascript

PROTO RollerShutterDoor [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "roller shutter door"
  field SFFloat    width       4.0
  field SFFloat    height      4.5
]
{
  %<""" + HELP + r"""
    const W = fields.width.value, H = fields.height.value;
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %< for (const s of [-1, 1]) { >%
      Pose { translation 0.1 %<= s * (W / 2 + 0.1) >% %<= H / 2 >% children [ Shape {
        appearance %<= defined['JAMB'] ? 'USE JAMB' : (defined['JAMB'] = true, 'DEF JAMB PBRAppearance { baseColorMap ImageTexture { url [ "textures/hazard_stripes.png" ] filtering 4 } metalness 0 roughness 0.5 textureTransform TextureTransform { scale 1 10 } }') >%
        geometry Box { size 0.2 0.2 %<= H >% } } ] }
      %< } >%
      %<= box(0.25, 0, H + 0.3, 0.5, W + 0.6, 0.6, 'HOOD', 'baseColor 0.55 0.57 0.6 metalness 0.6 roughness 0.45') >%
      Pose { translation 0.05 0 %<= H / 2 >% children [ Shape {
        appearance PBRAppearance { baseColorMap ImageTexture { url [ "textures/wall_cladding.png" ] filtering 4 } baseColor 0.85 0.88 0.92 metalness 0.5 roughness 0.45 textureTransform TextureTransform { rotation 1.5708 scale 1 %<= H / 0.25 >% } }
        geometry Box { size 0.05 %<= W >% %<= H >% } } ] }
      %<= box(0.09, 0, 0.05, 0.04, W, 0.1, 'BOTTOMBAR', 'baseColor 0.1 0.1 0.1 metalness 0.3 roughness 0.6') >%
      %<= box(0.22, W / 2 + 0.4, 1.4, 0.06, 0.16, 0.25, 'BUTTONS', 'baseColor 0.8 0.8 0.8 metalness 0.2 roughness 0.5') >%
      %<= cyl(0.255, W / 2 + 0.4, 1.45, 0.025, 0.02, '0 1 0 1.5708', 'BTN_G', 'baseColor 0 0.6 0.1 metalness 0 roughness 0.4') >%
      %<= cyl(0.255, W / 2 + 0.4, 1.35, 0.025, 0.02, '0 1 0 1.5708', 'BTN_R', 'baseColor 0.8 0.05 0.05 metalness 0 roughness 0.4') >%
      %<= cyl(0.25, W / 2 + 0.3, H + 0.15, 0.05, 0.08, '0 1 0 1.5708', 'LIGHT', 'baseColor 0.2 0.05 0.0 emissiveColor 0.9 0.3 0.0 metalness 0 roughness 0.3') >%
    ]
  }
}
"""

PROTOS['ExitDoor'] = r"""# Personnel fire-exit door in the hall wall (steel door leaf, push bar,
# frame) with the illuminated FIRE EXIT sign above. Faces +x.
# template language: javascript

PROTO ExitDoor [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "fire exit door"
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0.03, 0, 1.075, 0.06, 1.25, 2.25, 'FRAME', 'baseColor 0.25 0.26 0.28 metalness 0.5 roughness 0.45') >%
      %<= box(0.065, 0, 1.03, 0.02, 1.05, 2.06, 'LEAF', 'baseColor 0.1 0.45 0.25 metalness 0.3 roughness 0.45') >%
      %<= box(0.10, 0, 1.0, 0.04, 0.85, 0.05, 'BAR', 'baseColor 0.85 0.86 0.88 metalness 1 roughness 0.25') >%
      %<= box(0.04, 0, 2.55, 0.08, 0.72, 0.26, 'SIGNBOX', 'baseColor 0.9 0.9 0.9 metalness 0.2 roughness 0.4') >%
      %<= tex(0.081, 0, 2.55, FACE_PX, 0.66, 0.22, 'textures/sign_fire_exit.png', 1.2) >%
    ]
  }
}
"""

PROTOS['ForkliftCharger'] = r"""# Wall-mounted traction battery charger for electric forklifts with its
# charging cable and connector; status LEDs. Faces +x. Origin at the wall.
# template language: javascript

PROTO ForkliftCharger [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "forklift charger"
]
{
  %<""" + HELP + r"""
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0.12, 0, 1.3, 0.24, 0.5, 0.65, 'CASE', 'baseColor 0.82 0.83 0.85 metalness 0.3 roughness 0.45') >%
      %<= box(0.242, 0, 1.57, 0.004, 0.46, 0.05, 'STRIPE', 'baseColor 0.06 0.35 0.72 metalness 0.1 roughness 0.4') >%
      %<= box(0.241, -0.12, 1.42, 0.002, 0.14, 0.07, 'LCD', 'baseColor 0 0.1 0.05 emissiveColor 0.2 0.9 0.3 emissiveIntensity 1.5 metalness 0 roughness 0.2') >%
      %<= cyl(0.242, 0.05, 1.42, 0.012, 0.004, '0 1 0 1.5708', 'LED_G', 'baseColor 0.1 0.1 0.1 emissiveColor 0 1 0 emissiveIntensity 2 metalness 0 roughness 0.3') >%
      %<= cyl(0.242, 0.11, 1.42, 0.012, 0.004, '0 1 0 1.5708', 'LED_OFF', 'baseColor 0.15 0.15 0.15 metalness 0 roughness 0.3') >%
      %<= cyl(0.242, 0.17, 1.42, 0.012, 0.004, '0 1 0 1.5708', 'LED_OFF', '') >%
      # cable saddle bracket + draped orange HV charging cable reaching the forklift battery bay
      %<= box(0.08, 0, 0.82, 0.16, 0.20, 0.04, 'PLUG', 'baseColor 0.12 0.12 0.14 metalness 0.3 roughness 0.5') >%
      %<= cyl(0.15, 0, 0.62, 0.015, 0.75, '0 0 1 0', 'CABLE', 'baseColor 0.95 0.38 0.02 metalness 0 roughness 0.55') >%
      %<= cyl(0.15, 0.32, 0.26, 0.015, 0.66, '1 0 0 1.5708', 'CABLE', '') >%
      %<= cyl(0.75, 0.64, 0.26, 0.015, 1.22, '0 1 0 1.5708', 'CABLE', '') >%
      %<= cyl(1.36, 0.64, 0.50, 0.015, 0.50, '0 0 1 0', 'CABLE', '') >%
      %<= box(1.36, 0.64, 0.76, 0.09, 0.09, 0.07, 'PLUG', '') >%
    ]
  }
}
"""

PROTOS['WasteBinSet'] = r"""# Colour-coded waste station: general waste, metal scrap and a lidded red
# Li-ion battery waste bin on a drip tray. Labels face -y.
# template language: javascript

PROTO WasteBinSet [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "waste station"
]
{
  %<""" + HELP + r"""
    const bins = [[-0.75, 'BIN_GREY', '0.35 0.36 0.38', 'textures/bin_general.png'],
                  [0.0, 'BIN_BLUE', '0.05 0.3 0.65', 'textures/bin_metal.png'],
                  [0.75, 'BIN_RED', '0.75 0.06 0.06', 'textures/bin_liion.png']];
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(0, 0.05, 0.02, 2.3, 0.9, 0.04, 'TRAY', 'baseColor 0.2 0.2 0.2 metalness 0.5 roughness 0.5') >%
      %< bins.forEach(b => { >%
      %<= box(b[0], 0.05, 0.5, 0.62, 0.62, 0.92, b[1], 'baseColor ' + b[2] + ' metalness 0.2 roughness 0.5') >%
      %<= box(b[0], 0.05, 0.98, 0.66, 0.66, 0.04, 'LID', 'baseColor 0.1 0.1 0.1 metalness 0.2 roughness 0.6') >%
      %<= tex(b[0], -0.2605, 0.62, FACE_NY, 0.4, 0.2, b[3], 0) >%
      %< }); >%
    ]
  }
}
"""

PROTOS['CableDuct'] = r"""# Heavy-duty floor cable protector (rubber ramp, yellow lid) carrying the
# robot power and signal cables on the floor. Runs from x = 0 to x = length.
# template language: javascript

PROTO CableDuct [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "cable duct"
  field SFFloat    length      3.0
]
{
  %<""" + HELP + r"""
    const L = fields.length.value;
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      %<= box(L / 2, 0, 0.02, L, 0.30, 0.04, 'RAMP', 'baseColor 0.08 0.08 0.08 metalness 0 roughness 0.9') >%
      %<= box(L / 2, 0, 0.041, L, 0.10, 0.004, 'LID', 'baseColor 0.98 0.78 0.0 metalness 0 roughness 0.6') >%
      %< for (let x = 0.45; x < L; x += 0.9) { >%
      %<= box(x, 0, 0.0435, 0.01, 0.30, 0.002, 'JOINT', 'baseColor 0.2 0.2 0.2 metalness 0 roughness 0.8') >%
      %< } >%
    ]
  }
}
"""

PROTOS['EyewashStation'] = r"""# Free-standing emergency safety shower & eyewash station (ANSI Z358.1)
# for Li-ion battery electrolyte safety: green pipework, overhead drench
# shower with pull rod, stainless eyewash bowl, foot treadle and ISO sign.
# Front faces +x. Origin at floor centre.
# template language: javascript

PROTO EyewashStation [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "eyewash station"
]
{
  %<""" + HELP + r"""
    const GRN = 'baseColor 0.0 0.52 0.24 metalness 0.25 roughness 0.4';
    const YEL = 'baseColor 0.98 0.78 0.0 metalness 0.1 roughness 0.4';
    const SS  = 'baseColor 0.82 0.84 0.86 metalness 0.95 roughness 0.2';
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      # base flange & green vertical riser
      %<= cyl(0, 0, 0.015, 0.16, 0.03, '0 0 1 0', 'BASE', 'baseColor 0.2 0.22 0.24 metalness 0.6 roughness 0.45') >%
      %<= cyl(0, 0, 1.15, 0.024, 2.30, '0 0 1 0', 'PIPE', GRN) >%
      # overhead shower arm, drench head & pull rod
      %<= cyl(0.22, 0, 2.28, 0.020, 0.44, '0 1 0 1.5708', 'PIPE', '') >%
      %<= cyl(0.42, 0, 2.18, 0.11, 0.08, '0 0 1 0', 'SHOWER', YEL) >%
      %<= cyl(0.18, 0.12, 1.90, 0.006, 0.65, '0 0 1 0', 'SS', SS) >%
      %<= box(0.18, 0.12, 1.55, 0.012, 0.14, 0.016, 'SHOWER', '') >%
      # eyewash bowl, twin nozzles & hand paddle + foot treadle
      %<= cyl(0.12, 0, 1.00, 0.016, 0.24, '0 1 0 1.5708', 'PIPE', '') >%
      %<= cyl(0.26, 0, 1.04, 0.15, 0.08, '0 0 1 0', 'SS', '') >%
      %< for (const y of [-0.06, 0.06]) { >%
      %<= cyl(0.26, y, 1.09, 0.014, 0.04, '0 0 1 0', 'SHOWER', '') >%
      %< } >%
      %<= box(0.26, 0.16, 1.08, 0.014, 0.09, 0.09, 'SHOWER', '') >%
      %<= box(0.16, 0, 0.12, 0.18, 0.14, 0.02, 'SHOWER', '') >%
      # green backboard + ISO 7010 eyewash sign
      %<= box(-0.04, 0, 1.55, 0.015, 0.56, 0.72, 'PIPE', '') >%
      %<= tex(-0.031, 0, 1.55, FACE_PX, 0.50, 0.625, 'textures/sign_eyewash.png', 0) >%
    ]
  }
}
"""

PROTOS['UtilityDrop'] = r"""# Overhead utility drop column bringing power cable ladder and compressed-air
# drop line (with shutoff valve and FRL unit) from the roof truss down to a
# control cabinet. Origin at floor, faces +x.
# template language: javascript

PROTO UtilityDrop [
  field SFVec3f    translation 0 0 0
  field SFRotation rotation    0 0 1 0
  field SFString   name        "utility drop"
  field SFFloat    height      7.6
]
{
  %<""" + HELP + r"""
    const H = fields.height.value;
    const GALV = 'baseColor 0.68 0.70 0.73 metalness 0.8 roughness 0.35';
  >%
  Solid {
    translation IS translation
    rotation IS rotation
    name IS name
    children [
      # galvanized cable ladder rails & rungs
      %< for (const y of [-0.14, 0.14]) { >%
      %<= box(0, y, H / 2, 0.05, 0.025, H, 'TRAY', GALV) >%
      %< } for (let z = 0.4; z < H; z += 0.35) { >%
      %<= box(0, 0, z, 0.02, 0.28, 0.02, 'TRAY', '') >%
      %< } >%
      # heavy black power feeder cables inside ladder
      %< for (const y of [-0.07, 0.0, 0.07]) { >%
      %<= cyl(0.01, y, H / 2, 0.016, H, '0 0 1 0', 'CBL', 'baseColor 0.06 0.06 0.07 metalness 0.1 roughness 0.7') >%
      %< } >%
      # blue compressed air drop pipe + yellow shutoff valve + FRL unit
      %<= cyl(0, 0.28, H / 2 + 0.5, 0.024, H - 1.0, '0 0 1 0', 'AIR', 'baseColor 0.06 0.42 0.82 metalness 0.4 roughness 0.35') >%
      %<= box(0.04, 0.28, 1.55, 0.08, 0.025, 0.025, 'VALVE', 'baseColor 0.98 0.78 0.0 metalness 0.1 roughness 0.4') >%
      %<= box(0.03, 0.28, 1.25, 0.09, 0.14, 0.16, 'FRL', 'baseColor 0.22 0.24 0.26 metalness 0.5 roughness 0.4') >%
      %<= cyl(0.03, 0.25, 1.12, 0.026, 0.10, '0 0 1 0', 'BOWL', 'baseColor 0.7 0.78 0.85 transparency 0.45 metalness 0 roughness 0.15') >%
    ]
  }
}
"""


def main():
    for name, body in PROTOS.items():
        path = os.path.join(OUT, name + '.proto')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(HEADER + body)
        print('  wrote', os.path.normpath(path))


if __name__ == '__main__':
    main()
