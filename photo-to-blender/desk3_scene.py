"""
photo-to-blender/desk3_scene.py — Full Blender 5.3 Cycles Reconstruction of assets/corporate-desk-3.png

Sunlit Scandinavian Apartment Dual-Monitor Standing Desk:
  - Floor-to-ceiling bright apartment window + sheer pleated linen curtain + soft city street exterior
  - Poly Haven 2K PBR scans (oak_veneer_01 desk/shelves, laminate_floor_02 oak planks, wool_boucle woven rug,
    rough_linen sheer curtain & charcoal wool desk mat, brushed_concrete snake-plant planter)
  - Dual 27" monitors on sculpted black articulated V-arm clamp with vibrant macOS wave wallpapers
  - Keychron-style 75% mechanical keyboard (with orange Esc key!), ergonomic MX Master mouse, Mac Studio + SSD,
    black hardcover notebook, cylindrical desk lamp, tall white-frame oak shelving unit with framed abstract art
  - Detailed parametric Herman Miller Aeron ergonomic chair with translucent woven Pellicle Cycles mesh!
"""

import argparse
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
TEX_DIR = BASE_DIR / "textures_desk3"


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=1024)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--device", choices=["GPU", "CPU"], default="GPU")
    parser.add_argument("--save-blend", default="")
    parser.add_argument("--left-ui", default="", help="Optional custom UI PNG for Left 27in monitor")
    parser.add_argument("--right-ui", default="", help="Optional custom UI PNG for Right 27in monitor")
    return parser.parse_args(argv)


# =============================================================================
# SCENE & CYCLES ONEAPI SETUP
# =============================================================================
def reset_scene(width: int, height: int, samples: int, device: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    if device == "GPU":
        prefs.compute_device_type = "ONEAPI"
        prefs.get_devices()
        gpu_ok = False
        for d in prefs.devices:
            is_gpu = (d.type == "ONEAPI")
            d.use = is_gpu
            if is_gpu:
                gpu_ok = True
        scene.cycles.device = "GPU" if gpu_ok else "CPU"
    else:
        scene.cycles.device = "CPU"

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.32
    scene.view_settings.gamma = 1.0
    return scene


def setup_daylight_world(scene):
    world = bpy.data.worlds.new("ApartmentDaylight")
    scene.world = world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.88, 0.91, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.28
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# =============================================================================
# MATERIAL HELPERS
# =============================================================================
def set_input(bsdf, names, val):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def make_mat(name, color=(0.8, 0.8, 0.8, 1.0), rough=0.45, metal=0.0, coat=0.0, coat_rough=0.1, spec=0.45, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", rough)
    set_input(bsdf, "Metallic", metal)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)
    set_input(bsdf, ["Specular IOR Level", "Specular"], spec)
    if emit > 0:
        set_input(bsdf, ["Emission Color", "Emission"], color)
        set_input(bsdf, "Emission Strength", emit)
    return m


def make_pbr_mat(name, folder_name, tint=(1.0, 1.0, 1.0, 1.0), uv_scale=(1.0, 1.0, 1.0), rough_mult=1.0, normal_str=0.55, coat=0.0, use_box=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = uv_scale
    nt.links.new(tc.outputs["Object" if use_box else "UV"], mp.inputs["Vector"])

    pbr_dir = ASSETS_DIR / "textures" / folder_name
    diff_file = pbr_dir / "diffuse.jpg"
    nor_file = pbr_dir / "nor_gl.jpg"
    rough_file = pbr_dir / "rough.jpg"

    if diff_file.exists():
        t_diff = nt.nodes.new("ShaderNodeTexImage")
        t_diff.image = bpy.data.images.load(str(diff_file), check_existing=True)
        if use_box:
            t_diff.projection = "BOX"
            t_diff.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], t_diff.inputs["Vector"])
        if tint != (1.0, 1.0, 1.0, 1.0):
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = tint
            nt.links.new(t_diff.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(t_diff.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        set_input(bsdf, "Base Color", tint)

    if rough_file.exists():
        t_r = nt.nodes.new("ShaderNodeTexImage")
        t_r.image = bpy.data.images.load(str(rough_file), check_existing=True)
        t_r.image.colorspace_settings.name = "Non-Color"
        if use_box:
            t_r.projection = "BOX"
            t_r.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], t_r.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.use_clamp = True
        mul.inputs[1].default_value = rough_mult
        nt.links.new(t_r.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        set_input(bsdf, "Roughness", min(1.0, 0.5 * rough_mult))

    if nor_file.exists():
        t_n = nt.nodes.new("ShaderNodeTexImage")
        t_n.image = bpy.data.images.load(str(nor_file), check_existing=True)
        t_n.image.colorspace_settings.name = "Non-Color"
        if use_box:
            t_n.projection = "BOX"
            t_n.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], t_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return m


def make_screen_mat(name, img_path: Path, emit=0.92, gloss_mix=0.014, gamma_val=1.38, sat_val=1.24):
    """Vivid P3/IPS emissive monitor shader tuned to stay rich & saturated under AgX tone mapping."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = gloss_mix
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = emit
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.08
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path), check_existing=True)
    tex.extension = "EXTEND"
    gam = nt.nodes.new("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = gamma_val
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat_val
    nt.links.new(tex.outputs["Color"], gam.inputs["Color"])
    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def make_image_mat(name, img_path: Path, rough=0.55, emit=0.0, gamma_val=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path), check_existing=True)
    tex.extension = "EXTEND"
    src_out = tex.outputs["Color"]
    if abs(gamma_val - 1.0) > 0.01:
        gam = nt.nodes.new("ShaderNodeGamma")
        gam.inputs["Gamma"].default_value = gamma_val
        nt.links.new(src_out, gam.inputs["Color"])
        src_out = gam.outputs["Color"]
    nt.links.new(src_out, bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", rough)
    if emit > 0:
        nt.links.new(src_out, bsdf.inputs["Emission Color"])
        set_input(bsdf, "Emission Strength", emit)
    return m


def make_aeron_pellicle_mesh_mat():
    """Realistic dark-graphite translucent woven Herman Miller Aeron Pellicle mesh."""
    m = bpy.data.materials.new("AeronPellicleMesh")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (0.011, 0.012, 0.014, 1.0))
    set_input(bsdf, "Roughness", 0.54)
    set_input(bsdf, "Metallic", 0.04)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.20)

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.50, 0.52, 0.54, 1.0)

    # Fine ribbed horizontal/vertical Pellicle weave pattern
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w_h = nt.nodes.new("ShaderNodeTexWave")
    w_h.bands_direction = "Z"
    w_h.inputs["Scale"].default_value = 110.0
    w_v = nt.nodes.new("ShaderNodeTexWave")
    w_v.bands_direction = "X"
    w_v.inputs["Scale"].default_value = 65.0
    nt.links.new(tc.outputs["Object"], w_h.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], w_v.inputs["Vector"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(w_h.outputs["Fac"], mul.inputs[0])
    nt.links.new(w_v.outputs["Fac"], mul.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1.0)  # dense dark graphite strand
    ramp.color_ramp.elements[1].position = 0.74
    ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)  # subtle translucent pore
    nt.links.new(mul.outputs["Value"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def make_woven_oatmeal_rug_mat():
    """Textured flat-weave heathered oatmeal/taupe Scandinavian bouclé rug (no plaid!)."""
    m = bpy.data.materials.new("WovenOatmealRug")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Macro-visible woven sisal/bouclé ribs + warm mottled oatmeal yarn
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.bands_direction = "X"
    w1.inputs["Scale"].default_value = 34.0
    w1.inputs["Distortion"].default_value = 0.9
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.bands_direction = "Y"
    w2.inputs["Scale"].default_value = 24.0
    w2.inputs["Distortion"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], w2.inputs["Vector"])

    noi = nt.nodes.new("ShaderNodeTexNoise")
    noi.inputs["Scale"].default_value = 52.0
    noi.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], noi.inputs["Vector"])

    mix_w = nt.nodes.new("ShaderNodeMath")
    mix_w.operation = "MULTIPLY"
    nt.links.new(w1.outputs["Fac"], mix_w.inputs[0])
    nt.links.new(w2.outputs["Fac"], mix_w.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = (0.30, 0.28, 0.24, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.72, 0.68, 0.61, 1.0)
    nt.links.new(noi.outputs["Fac"], ramp.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 0.48
    nt.links.new(ramp.outputs["Color"], mix_col.inputs[6])
    nt.links.new(mix_w.outputs["Value"], mix_col.inputs[7])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.92
    bump.inputs["Distance"].default_value = 0.010
    nt.links.new(mix_w.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    set_input(bsdf, "Roughness", 0.94)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.12)
    return m


def make_sheer_curtain_mat():
    """Soft luminous translucent woven white sheer linen curtain."""
    m = bpy.data.materials.new("SheerLinenCurtain")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.44
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (0.94, 0.94, 0.92, 1.0))
    set_input(bsdf, "Roughness", 0.85)
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (0.95, 0.96, 0.94, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


# =============================================================================
# GEOMETRY PRIMITIVES
# =============================================================================
def add_box(name, size, loc, rot=(0, 0, 0), mat=None, bevel=0.0, segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segs
        mod.limit_method = "ANGLE"
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_cyl(name, r, h, loc, rot=(0, 0, 0), mat=None, verts=40, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if smooth:
        bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_uv_plane(name, w, h, loc, rot=(0, 0, 0), mat=None):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (w, h, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    return obj


def sweep_tube(name, pts, radii, mat, ring_n=14, closed=False):
    """Sweeps a smooth rounded tube along a 3D polyline with variable radius."""
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        if closed:
            p_prev = pts[(i - 1) % n]
            p_next = pts[(i + 1) % n]
            tangent = (p_next - p_prev).normalized()
        else:
            if i == 0:
                tangent = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                tangent = (pts[-1] - pts[-2]).normalized()
            else:
                tangent = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(tangent.z) < 0.92 else Vector((1, 0, 0))
        side = tangent.cross(up).normalized()
        nrm = side.cross(tangent).normalized()
        r_a, r_b = radii[i] if isinstance(radii[i], tuple) else (radii[i], radii[i])
        ring = []
        for j in range(ring_n):
            phi = 2 * math.pi * j / ring_n
            v = p + side * (r_a * math.cos(phi)) + nrm * (r_b * math.sin(phi))
            ring.append(bm.verts.new(v))
        rings.append(ring)

    seg_cnt = n if closed else n - 1
    for i in range(seg_cnt):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for j in range(ring_n):
            jn = (j + 1) % ring_n
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    mesh = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(mat)
    return obj


# =============================================================================
# HERO COMPONENT 1: HERMAN MILLER AERON ERGONOMIC MESH CHAIR
# =============================================================================
def build_aeron_chair(loc, rot_z_deg, mat_frame, mat_metal, mat_pad, mat_mesh):
    grp = bpy.data.objects.new("AeronChair", None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    grp.rotation_euler = (0, 0, math.radians(rot_z_deg))

    # 1. 5-Star Graphite Caster Base + Dual-Wheel Hooded Casters (grounded at Z=0!)
    hub_z = 0.105
    hub = add_cyl("AeronHub", 0.042, 0.080, (0, 0, hub_z), mat=mat_frame, verts=32)
    hub.parent = grp
    piston = add_cyl("AeronPiston", 0.026, 0.260, (0, 0, 0.240), mat=mat_frame, verts=32)
    piston_inner = add_cyl("AeronPistonInner", 0.016, 0.14, (0, 0, 0.34), mat=mat_metal, verts=28)
    piston.parent = grp
    piston_inner.parent = grp

    for i in range(5):
        ang = math.radians(18 + i * 72)
        dx, dy = math.cos(ang), math.sin(ang)
        leg_pts = [
            Vector((dx * 0.025, dy * 0.025, hub_z + 0.014)),
            Vector((dx * 0.150, dy * 0.150, hub_z - 0.012)),
            Vector((dx * 0.305, dy * 0.305, 0.066)),
            Vector((dx * 0.330, dy * 0.330, 0.060)),
        ]
        leg = sweep_tube(f"AeronLeg_{i}", leg_pts, [(0.024, 0.026), (0.020, 0.022), (0.016, 0.017), (0.014, 0.015)], mat_frame, ring_n=12)
        leg.parent = grp
        # Dual-wheel caster assembly touching Z=0.004 (top of rug!)
        cx, cy = dx * 0.326, dy * 0.326
        stem = add_cyl(f"CasterStem_{i}", 0.008, 0.032, (cx, cy, 0.048), mat=mat_frame, verts=16)
        w1 = add_cyl(f"CasterW1_{i}", 0.030, 0.015, (cx - dy * 0.015, cy + dx * 0.015, 0.032), rot=(math.radians(90), 0, ang), mat=mat_pad, verts=24)
        w2 = add_cyl(f"CasterW2_{i}", 0.030, 0.015, (cx + dy * 0.015, cy - dx * 0.015, 0.032), rot=(math.radians(90), 0, ang), mat=mat_pad, verts=24)
        hood = add_cyl(f"CasterHood_{i}", 0.031, 0.042, (cx, cy, 0.046), rot=(math.radians(90), 0, ang), mat=mat_frame, verts=20)
        for o in (stem, w1, w2, hood):
            o.parent = grp

    # 2. Sculpted Under-Seat Tilt Mechanism Box + Side Hip Pivots + Curved Chassis + Knobs
    mech = add_box("AeronTiltBox", (0.21, 0.28, 0.115), (0, -0.02, 0.388), mat=mat_frame, bevel=0.022, segs=3)
    mech_sub = add_box("AeronTiltSub", (0.28, 0.20, 0.055), (0, -0.01, 0.422), mat=mat_frame, bevel=0.014, segs=3)
    mech_cyl = add_cyl("AeronTensionCyl", 0.038, 0.18, (0, 0.04, 0.382), rot=(math.radians(90), 0, 0), mat=mat_frame, verts=24)
    hip_l = add_cyl("AeronHipL", 0.028, 0.045, (-0.23, -0.05, 0.435), rot=(0, math.radians(90), 0), mat=mat_frame, verts=20)
    hip_r = add_cyl("AeronHipR", 0.028, 0.045, (0.23, -0.05, 0.435), rot=(0, math.radians(90), 0), mat=mat_frame, verts=20)
    lever_r = add_cyl("AeronLeverR", 0.005, 0.14, (0.14, -0.02, 0.385), rot=(0, math.radians(90), 0), mat=mat_metal, verts=14)
    knob_r = add_cyl("AeronKnobR", 0.018, 0.038, (0.21, -0.02, 0.385), rot=(0, math.radians(90), 0), mat=mat_pad, verts=20)
    for o in (mech, mech_sub, mech_cyl, hip_l, hip_r, lever_r, knob_r):
        o.parent = grp

    # 3. Sculpted Waterfall Seat Pan Frame + Translucent Pellicle Seat Mesh!
    seat_z = 0.465
    n_seat = 36
    seat_pts = []
    for i in range(n_seat):
        t = 2 * math.pi * i / n_seat
        # Rounded squircle wider near front knees, slight ergonomic front waterfall drop
        sx = 0.258 * math.copysign(abs(math.cos(t)) ** 0.72, math.cos(t))
        sy = 0.235 * math.copysign(abs(math.sin(t)) ** 0.74, math.sin(t))
        # Subtle dish down in middle, waterfall curve down at front (+Y is forward toward desk!)
        dz = -0.024 * max(0.0, sy / 0.235) ** 2.2 + 0.014 * (sx / 0.258) ** 2
        seat_pts.append(Vector((sx, sy + 0.02, seat_z + dz)))
    seat_rim = sweep_tube("AeronSeatRim", seat_pts, [(0.018, 0.015)] * n_seat, mat_frame, ring_n=12, closed=True)
    seat_rim.parent = grp

    # Pellicle seat mesh spanning smoothly inside seat rim
    bm = bmesh.new()
    nu, nv = 18, 18
    grid = []
    for iu in range(nu + 1):
        u = -1.0 + 2.0 * iu / nu
        row = []
        for iv in range(nv + 1):
            v = -1.0 + 2.0 * iv / nv
            # Map square [-1,1]^2 smoothly onto squircle interior
            r_sq = math.sqrt(max(1e-6, u * u + v * v))
            scale_d = max(abs(u), abs(v)) / r_sq if r_sq > 0 else 0
            x = u * scale_d * 0.258
            y = v * scale_d * 0.236
            z = seat_z - 0.015 * (1 - u * u) - 0.022 * max(0.0, v) ** 2.1
            row.append(bm.verts.new((x, y + 0.02, z)))
        grid.append(row)
    for iu in range(nu):
        for iv in range(nv):
            bm.faces.new((grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]))
    s_mesh = bpy.data.meshes.new("AeronSeatMesh")
    bm.to_mesh(s_mesh)
    bm.free()
    seat_surf = bpy.data.objects.new("AeronSeatSurf", s_mesh)
    bpy.context.collection.objects.link(seat_surf)
    for p in seat_surf.data.polygons:
        p.use_smooth = True
    seat_surf.data.materials.append(mat_mesh)
    seat_surf.parent = grp

    # 4. Iconic Herman Miller Aeron Contoured Backrest Frame + Translucent Pellicle Back Mesh + Y-Spine!
    # Backrest sits along -Y (behind seat) curving ergonomically upward from Z=0.51 to Z=1.07!
    n_back = 44
    back_pts = []
    for i in range(n_back):
        t = 2 * math.pi * i / n_back
        vn = math.sin(t)
        un = math.cos(t)
        half_w = 0.205 + 0.044 * ((vn + 1.0) * 0.5) ** 0.85 - 0.022 * math.exp(-((vn + 0.35) / 0.35) ** 2)
        bx = half_w * math.copysign(abs(un) ** 0.78, un)
        bz = 0.805 + 0.270 * math.copysign(abs(vn) ** 0.82, vn)
        by = -0.215 - 0.075 * ((vn + 1.0) * 0.5) + 0.028 * math.exp(-((vn + 0.35) / 0.40) ** 2) + 0.044 * (un * un)
        back_pts.append(Vector((bx, by, bz)))
    back_rim = sweep_tube("AeronBackRim", back_pts, [(0.020, 0.016)] * n_back, mat_frame, ring_n=12, closed=True)
    back_rim.parent = grp

    # Translucent Pellicle backrest mesh spanning inside backrest frame!
    bm = bmesh.new()
    nu, nv = 20, 22
    bgrid = []
    for iu in range(nu + 1):
        u = -1.0 + 2.0 * iu / nu
        row = []
        for iv in range(nv + 1):
            v = -1.0 + 2.0 * iv / nv
            r_sq = math.sqrt(max(1e-6, u * u + v * v))
            sd = max(abs(u), abs(v)) / r_sq if r_sq > 0 else 0
            un = u * sd
            vn = v * sd
            half_w = 0.206 + 0.044 * ((vn + 1.0) * 0.5) ** 0.85 - 0.022 * math.exp(-((vn + 0.35) / 0.35) ** 2)
            bx = half_w * un
            bz = 0.805 + 0.270 * vn
            by = -0.215 - 0.075 * ((vn + 1.0) * 0.5) + 0.028 * math.exp(-((vn + 0.35) / 0.40) ** 2) + 0.043 * (un * un)
            row.append(bm.verts.new((bx, by, bz)))
        bgrid.append(row)
    for iu in range(nu):
        for iv in range(nv):
            bm.faces.new((bgrid[iu][iv], bgrid[iu + 1][iv], bgrid[iu + 1][iv + 1], bgrid[iu][iv + 1]))
    b_mesh = bpy.data.meshes.new("AeronBackMesh")
    bm.to_mesh(b_mesh)
    bm.free()
    back_surf = bpy.data.objects.new("AeronBackSurf", b_mesh)
    bpy.context.collection.objects.link(back_surf)
    for p in back_surf.data.polygons:
        p.use_smooth = True
    back_surf.data.materials.append(mat_mesh)
    back_surf.parent = grp

    # Iconic Rear Curved Aluminum Y-Spine + Slim Matte-Black PostureFit Butterfly Pads!
    spine_pts = [
        Vector((0, -0.05, 0.39)),
        Vector((0, -0.23, 0.42)),
        Vector((0, -0.295, 0.54)),
        Vector((0, -0.305, 0.72)),
    ]
    spine = sweep_tube("AeronSpine", spine_pts, [(0.024, 0.018), (0.022, 0.016), (0.019, 0.014), (0.016, 0.012)], mat_frame, ring_n=12)
    spine.parent = grp
    for side in (-1, 1):
        y_pts = [
            Vector((0, -0.300, 0.69)),
            Vector((side * 0.105, -0.278, 0.73)),
            Vector((side * 0.205, -0.240, 0.75)),
        ]
        y_arm = sweep_tube(f"AeronYArm_{side}", y_pts, [(0.015, 0.011), (0.013, 0.010), (0.011, 0.009)], mat_frame, ring_n=10)
        y_arm.parent = grp
        pf_pad = add_box(f"AeronPostureFit_{side}", (0.082, 0.014, 0.052), (side * 0.068, -0.268, 0.69), rot=(0, 0, math.radians(-side * 12)), mat=mat_frame, bevel=0.006, segs=2)
        pf_pad.parent = grp

    # 5. Swept Sculpted Armrest Yokes + Chunky Contoured Charcoal Padded Armrests!
    for side in (-1, 1):
        a_pts = [
            Vector((side * 0.18, -0.23, 0.55)),
            Vector((side * 0.275, -0.18, 0.55)),
            Vector((side * 0.295, -0.08, 0.605)),
            Vector((side * 0.295, 0.02, 0.635)),
        ]
        arm_post = sweep_tube(f"AeronArmPost_{side}", a_pts, [(0.016, 0.018), (0.015, 0.016), (0.014, 0.015), (0.014, 0.014)], mat_frame, ring_n=10)
        arm_pad = add_box(f"AeronArmPad_{side}", (0.105, 0.268, 0.040), (side * 0.298, 0.045, 0.654), rot=(math.radians(2.0), 0, math.radians(-side * 5)), mat=mat_pad, bevel=0.018, segs=4)
        arm_post.parent = grp
        arm_pad.parent = grp

    return grp


# =============================================================================
# HERO COMPONENT 2: SNAKE PLANT (SANSEVIERIA) IN CONCRETE POT
# =============================================================================
def build_snake_plant(name, loc, mat_pot, mat_soil):
    grp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc

    pot = add_cyl(f"{name}_pot", 0.070, 0.122, (0, 0, 0.068), mat=mat_pot, verts=48)
    bev = pot.modifiers.new("Bevel", "BEVEL"); bev.width = 0.004; bev.segments = 2
    saucer = add_cyl(f"{name}_saucer", 0.076, 0.014, (0, 0, 0.007), mat=mat_pot, verts=48)
    saucer_bev = saucer.modifiers.new("Bevel", "BEVEL"); saucer_bev.width = 0.003; saucer_bev.segments = 2
    soil = add_cyl(f"{name}_soil", 0.063, 0.008, (0, 0, 0.125), mat=mat_soil, verts=36)
    pot.parent = grp
    saucer.parent = grp
    soil.parent = grp

    # Variegated Sansevieria blade shader (horizontal dark/light green tiger bands + golden-lime hue!)
    m_blade = bpy.data.materials.new(f"{name}_blade_mat")
    m_blade.use_nodes = True
    nt = m_blade.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 16.0
    wave.inputs["Distortion"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.03, 0.09, 0.02, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.18, 0.30, 0.05, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.34)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.25)

    blade_specs = [
        ((0.0, 0.0), 0.255, 0.054, 4, 8, 15),
        ((-0.024, 0.012), 0.235, 0.050, 14, -18, 48),
        ((0.024, 0.010), 0.228, 0.048, -12, 20, -32),
        ((-0.016, -0.022), 0.205, 0.046, 20, -12, 115),
        ((0.020, -0.018), 0.195, 0.044, -16, 16, -78),
        ((-0.032, -0.005), 0.178, 0.042, 18, -26, 160),
        ((0.032, 0.004), 0.185, 0.042, -14, 24, -140),
        ((0.004, 0.026), 0.218, 0.046, -15, -6, 85),
        ((-0.008, -0.004), 0.242, 0.048, 8, 12, -108),
    ]
    for idx, ((ox, oy), bh, bw, rx, ry, rz) in enumerate(blade_specs):
        bm = bmesh.new()
        segs = 10
        prev = None
        for i in range(segs + 1):
            t = i / segs
            w = bw * (0.48 + 0.52 * math.sin(min(1.0, t * 1.15) * math.pi)) * (1.0 - 0.92 * (t ** 3.2))
            z = t * bh
            twist = t * 0.28
            c, s = math.cos(twist), math.sin(twist)
            row = [
                bm.verts.new((-w * 0.5 * c, -w * 0.5 * s + 0.004 * (1 - t), z)),
                bm.verts.new((0.0, -0.003 * (1 - t), z)),
                bm.verts.new((w * 0.5 * c, w * 0.5 * s + 0.004 * (1 - t), z)),
            ]
            if prev:
                bm.faces.new((prev[0], prev[1], row[1], row[0]))
                bm.faces.new((prev[1], prev[2], row[2], row[1]))
            prev = row
        mesh = bpy.data.meshes.new(f"{name}_bm_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        bo = bpy.data.objects.new(f"{name}_b_{idx}", mesh)
        bpy.context.collection.objects.link(bo)
        for p in bo.data.polygons:
            p.use_smooth = True
        bo.location = (ox, oy, 0.115)
        bo.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        bo.data.materials.append(m_blade)
        bo.parent = grp
    return grp


# =============================================================================
# HERO COMPONENT 3: 75% DARK MECHANICAL KEYBOARD (WITH ORANGE ESC KEY!)
# =============================================================================
def build_mech_keyboard(loc, rot_z_deg, mat_case, mat_key_dark, mat_key_mid, mat_esc_orange):
    grp = bpy.data.objects.new("MechKeyboard", None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    grp.rotation_euler = (0, 0, math.radians(rot_z_deg))

    case = add_box("MKB_Case", (0.318, 0.128, 0.018), (0, 0, 0.011), rot=(math.radians(5.5), 0, 0), mat=mat_case, bevel=0.0035, segs=3)
    case.parent = grp

    rows, cols = 6, 15
    kw, kd, kh = 0.016, 0.016, 0.009
    gx, gy = 0.0192, 0.0192
    x0 = -((cols - 1) * gx) * 0.5
    y0 = -((rows - 1) * gy) * 0.5

    bm_dark = bmesh.new()
    bm_mid = bmesh.new()
    for r in range(rows):
        for c in range(cols):
            if r == 0 and c in (4, 5, 6, 7, 8):
                continue
            if r == rows - 1 and c == 0:
                # Iconic bright orange Esc keycap!
                cx = x0 + c * gx
                cy = y0 + r * gy
                cz = 0.022 + (cy + 0.055) * math.tan(math.radians(5.5))
                esc_k = add_box("MKB_EscKey", (kw, kd, kh), (cx, cy, cz), rot=(math.radians(5.5), 0, 0), mat=mat_esc_orange, bevel=0.0018, segs=2)
                esc_k.parent = grp
                continue
            cx = x0 + c * gx
            cy = y0 + r * gy
            wu = kw
            if r == 0 and c == 3:
                wu = kw + 5 * gx
                cx = x0 + 5.5 * gx
            cz = 0.022 + (cy + 0.055) * math.tan(math.radians(5.5))
            bm_t = bm_dark if (c in (0, cols - 1) or r == 0 or r == rows - 1) else bm_mid
            ret = bmesh.ops.create_cube(bm_t, size=1.0)
            for v in ret["verts"]:
                taper = 0.84 if v.co.z > 0 else 1.0
                v.co = Vector((v.co.x * wu * taper + cx, v.co.y * kd * taper + cy, v.co.z * kh + cz))

    for tag, bm_cur, mat_cur in (("Dark", bm_dark, mat_key_dark), ("Mid", bm_mid, mat_key_mid)):
        mesh = bpy.data.meshes.new(f"MKB_Keys_{tag}")
        bm_cur.to_mesh(mesh)
        bm_cur.free()
        ko = bpy.data.objects.new(f"MKB_KeysObj_{tag}", mesh)
        bpy.context.collection.objects.link(ko)
        bev = ko.modifiers.new("Bevel", "BEVEL"); bev.width = 0.001; bev.segments = 2
        ko.data.materials.append(mat_cur)
        ko.parent = grp
    return grp


# =============================================================================
# MAIN SCENE ASSEMBLY
# =============================================================================
def build_scene(args):
    scene = reset_scene(args.width, args.height, args.samples, args.device)
    setup_daylight_world(scene)

    # PBR & Core Materials
    m_wall = make_mat("AptWallGreyWhite", (0.42, 0.43, 0.42, 1.0), rough=0.88, spec=0.14)
    m_ceiling = make_mat("AptCeiling", (0.56, 0.57, 0.56, 1.0), rough=0.88, spec=0.12)
    m_trim_white = make_mat("WhiteTrim", (0.86, 0.86, 0.85, 1.0), rough=0.35, spec=0.38)
    m_floor = make_pbr_mat("OakFloor", "laminate_floor_02", tint=(0.82, 0.69, 0.53, 1.0), uv_scale=(0.68, 0.68, 0.68), rough_mult=0.70, normal_str=0.38, coat=0.08)
    m_rug = make_woven_oatmeal_rug_mat()
    m_rug_trim = make_mat("RugBorder", (0.46, 0.44, 0.39, 1.0), rough=0.92)
    m_oak = make_pbr_mat("NordicOakDesk", "oak_veneer_01", tint=(0.79, 0.66, 0.50, 1.0), uv_scale=(1.15, 1.15, 1.15), rough_mult=0.76, normal_str=0.45, coat=0.06)
    m_felt = make_pbr_mat("CharcoalFeltMat", "rough_linen", tint=(0.015, 0.016, 0.018, 1.0), uv_scale=(11.0, 11.0, 11.0), rough_mult=1.80, normal_str=0.90)
    set_input(m_felt.node_tree.nodes.get("Principled BSDF"), ["Specular IOR Level", "Specular"], 0.08)
    m_concrete = make_pbr_mat("ConcretePot", "brushed_concrete", tint=(0.64, 0.65, 0.64, 1.0), uv_scale=(3.2, 3.2, 3.2), rough_mult=1.08, normal_str=0.50)

    m_matte_black = make_mat("MatteBlack", (0.013, 0.014, 0.016, 1.0), rough=0.34, metal=0.14, spec=0.38)
    m_graphite = make_mat("AeronGraphite", (0.014, 0.015, 0.017, 1.0), rough=0.35, metal=0.08, spec=0.36)
    m_arm_pad = make_mat("AeronArmPad", (0.016, 0.017, 0.019, 1.0), rough=0.38, coat=0.16, spec=0.40)
    m_pellicle = make_aeron_pellicle_mesh_mat()
    m_alu_silver = make_mat("MacStudioAlu", (0.72, 0.74, 0.76, 1.0), rough=0.28, metal=0.88)
    m_space_grey = make_mat("SpaceGreySSD", (0.14, 0.15, 0.17, 1.0), rough=0.28, metal=0.80)
    m_bezel = make_mat("MonitorBezel", (0.008, 0.009, 0.010, 1.0), rough=0.26, coat=0.0, spec=0.14)
    m_key_dark = make_mat("KeyDark", (0.012, 0.013, 0.016, 1.0), rough=0.48, spec=0.22)
    m_key_mid = make_mat("KeyMid", (0.022, 0.024, 0.028, 1.0), rough=0.48, spec=0.22)
    m_leather_black = make_mat("MoleskineLeather", (0.011, 0.012, 0.014, 1.0), rough=0.44, spec=0.20)
    m_esc_orange = make_mat("EscOrange", (0.86, 0.24, 0.06, 1.0), rough=0.34)
    m_soil = make_mat("DarkSoil", (0.04, 0.028, 0.020, 1.0), rough=0.95)
    m_curtain = make_sheer_curtain_mat()
    m_lamp_shade = make_mat("DeskLampCream", (0.96, 0.91, 0.80, 1.0), rough=0.52, emit=1.05)

    # -------------------------------------------------------------------------
    # 1. SUNLIT SCANDINAVIAN APARTMENT ARCHITECTURE (ZERO COPLANAR Z-FIGHTING!)
    # -------------------------------------------------------------------------
    add_box("OakFloorPlane", (6.5, 6.5, 0.04), (0.2, -0.6, -0.02), mat=m_floor)
    add_box("CeilingPlane", (6.5, 6.5, 0.04), (0.2, -0.6, 2.48), mat=m_ceiling)
    add_box("BackWall", (5.5, 0.06, 2.60), (1.0, 0.45, 1.28), mat=m_wall)
    add_box("BaseboardBack", (5.5, 0.02, 0.115), (1.0, 0.412, 0.0575), mat=m_trim_white, bevel=0.002)

    # Left Window Wall at X=-1.52 (interior face X=-1.43) — strictly NON-OVERLAPPING wall segments!
    # Corner pillar: Y = -0.36 .. +0.48 (length 0.84, center +0.06)
    add_box("WinWallCorner", (0.18, 0.84, 2.52), (-1.52, 0.06, 1.26), mat=m_wall)
    # Left front wall jamb: Y = -2.68 .. -1.48 (length 1.20, center -2.08) — brings left white window frame into view!
    add_box("WinWallFrontJamb", (0.18, 1.20, 2.52), (-1.52, -2.08, 1.26), mat=m_wall)
    # Window spandrel below & header above strictly spanning Y = -1.48 .. -0.36 (length 1.12, center -0.92)
    add_box("WinWallBelow", (0.18, 1.12, 0.46), (-1.52, -0.92, 0.23), mat=m_wall)
    add_box("WinWallAbove", (0.18, 1.12, 0.34), (-1.52, -0.92, 2.35), mat=m_wall)
    add_box("BaseboardLeft", (0.02, 3.20, 0.115), (-1.425, -1.15, 0.0575), mat=m_trim_white)

    # Crisp White Recessed Window Frame, Deep Sill & Horizontal Transom Mullions (Y = -1.48 .. -0.36, Z = 0.46 .. 2.18)
    add_box("WinSill", (0.24, 1.18, 0.036), (-1.48, -0.92, 0.46), mat=m_trim_white, bevel=0.003)
    add_box("WinMullionR", (0.07, 0.055, 1.76), (-1.50, -0.39, 1.32), mat=m_trim_white)
    add_box("WinMullionL", (0.07, 0.055, 1.76), (-1.50, -1.45, 1.32), mat=m_trim_white)
    add_box("WinMullionTop", (0.07, 1.12, 0.055), (-1.50, -0.92, 2.16), mat=m_trim_white)
    add_box("WinMullionLow", (0.06, 1.12, 0.042), (-1.50, -0.92, 0.88), mat=m_trim_white)
    add_box("WinMullionBot", (0.06, 1.12, 0.036), (-1.50, -0.92, 0.48), mat=m_trim_white)
    add_box("CurtainTrack", (0.020, 0.42, 0.016), (-1.37, -0.23, 2.455), mat=m_trim_white)

    # Subtle architectural clear window glass pane (96% transparent + 4% crisp glossy indoor reflection!)
    m_glass = bpy.data.materials.new("WindowGlassPane")
    m_glass.use_nodes = True
    gnt = m_glass.node_tree
    gnt.nodes.clear()
    g_out = gnt.nodes.new("ShaderNodeOutputMaterial")
    g_mix = gnt.nodes.new("ShaderNodeMixShader")
    g_mix.inputs["Fac"].default_value = 0.04
    g_tr = gnt.nodes.new("ShaderNodeBsdfTransparent")
    g_tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    g_gl = gnt.nodes.new("ShaderNodeBsdfGlossy")
    g_gl.inputs["Roughness"].default_value = 0.02
    gnt.links.new(g_tr.outputs["BSDF"], g_mix.inputs[1])
    gnt.links.new(g_gl.outputs["BSDF"], g_mix.inputs[2])
    gnt.links.new(g_mix.outputs["Shader"], g_out.inputs["Surface"])
    add_uv_plane("WinGlassObj", 1.28, 1.72, (-1.51, -1.01, 1.32), rot=(math.radians(90), 0, math.radians(90)), mat=m_glass)

    # Crisp Overcast Urban Brownstone Street Backdrop positioned right at eye-level outside window!
    m_city = make_image_mat("CityBackdrop", TEX_DIR / "tex_desk3_cityview.png", rough=0.9, emit=1.18, gamma_val=1.18)
    add_uv_plane("CityBackdropPlane", 2.15, 2.15, (-2.18, -1.12, 1.62), rot=(math.radians(90), 0, math.radians(90)), mat=m_city)

    # Pleated Sheer White Linen Curtain neatly gathered along window right edge (Y = -0.44 .. -0.02)
    bm = bmesh.new()
    nc, nz = 42, 16
    cgrid = []
    for iz in range(nz + 1):
        zf = 0.006 + 2.44 * (iz / nz)
        row = []
        for ic in range(nc + 1):
            t = ic / nc
            yc = -0.44 + t * 0.42
            xc = -1.37 + 0.024 * math.sin(t * math.pi * 13.0)
            row.append(bm.verts.new((xc, yc, zf)))
        cgrid.append(row)
    for iz in range(nz):
        for ic in range(nc):
            bm.faces.new((cgrid[iz][ic], cgrid[iz][ic + 1], cgrid[iz + 1][ic + 1], cgrid[iz + 1][ic]))
    cmesh = bpy.data.meshes.new("SheerCurtainMesh")
    bm.to_mesh(cmesh)
    bm.free()
    curt_obj = bpy.data.objects.new("SheerCurtain", cmesh)
    bpy.context.collection.objects.link(curt_obj)
    for p in curt_obj.data.polygons:
        p.use_smooth = True
    curt_obj.data.materials.append(m_curtain)

    # Woven Oatmeal Rug on lower-left floor under Aeron chair with stitched trim edge
    add_box("WovenRugObj", (1.44, 1.72, 0.008), (-0.82, -1.12, 0.004), mat=m_rug, bevel=0.002)
    add_box("WovenRugTrim", (1.46, 1.74, 0.006), (-0.82, -1.12, 0.003), mat=m_rug_trim, bevel=0.0015)

    # -------------------------------------------------------------------------
    # 2. TALL NORDIC WHITE-FRAME OAK BOOKSHELF IN CORNER (TUCKED BACK AT Y = +0.29!)
    # -------------------------------------------------------------------------
    sh_x, sh_y = -1.10, 0.29
    sh_w, sh_d = 0.56, 0.25
    # 4 slim white steel vertical uprights (height 1.66m so left monitor cleanly overlaps!)
    for sx in (-sh_w * 0.5, sh_w * 0.5):
        for sy in (-sh_d * 0.5, sh_d * 0.5):
            add_box(f"ShelfPost_{sx:.2f}_{sy:.2f}", (0.017, 0.017, 1.66), (sh_x + sx, sh_y + sy, 0.83), mat=m_trim_white)
    add_box("ShelfTopBarF", (sh_w, 0.015, 0.015), (sh_x, sh_y - sh_d * 0.5, 1.65), mat=m_trim_white)
    add_box("ShelfTopBarB", (sh_w, 0.015, 0.015), (sh_x, sh_y + sh_d * 0.5, 1.65), mat=m_trim_white)
    # 5 light oak shelf boards
    for idx, sz in enumerate([0.24, 0.56, 0.90, 1.24, 1.54]):
        add_box(f"ShelfBoard_{idx}", (sh_w - 0.01, sh_d - 0.01, 0.020), (sh_x, sh_y, sz), mat=m_oak, bevel=0.002)
    # Framed minimalist abstract art leaning on top oak shelf!
    art_grp = bpy.data.objects.new("FramedArt", None)
    bpy.context.collection.objects.link(art_grp)
    art_grp.location = (sh_x + 0.14, sh_y + 0.05, 1.80)
    art_grp.rotation_euler = (math.radians(-8), 0, math.radians(-8))
    af = add_box("ArtFrame", (0.38, 0.022, 0.50), (0, 0, 0), mat=m_matte_black, bevel=0.002)
    ap = add_uv_plane("ArtPrint", 0.355, 0.475, (0, -0.012, 0), rot=(math.radians(90), 0, 0),
                      mat=make_image_mat("ArtMat", TEX_DIR / "tex_desk3_abstract_art.png", rough=0.52))
    af.parent = art_grp
    ap.parent = art_grp

    # Books, potted plants & decor across shelves 2, 3, 4 & top shelf
    m_grn = make_mat("ShelfGreen", (0.10, 0.26, 0.07, 1.0), rough=0.40)
    m_grn_hi = make_mat("ShelfGreenHi", (0.16, 0.34, 0.10, 1.0), rough=0.38)
    # Top shelf bushy potted plant on left (lush organic multi-tier foliage!)
    add_cyl("TopShelfPot", 0.056, 0.092, (sh_x - 0.15, sh_y - 0.01, 1.596), mat=m_concrete, verts=32)
    add_cyl("TopShelfSoil", 0.052, 0.005, (sh_x - 0.15, sh_y - 0.01, 1.640), mat=m_soil, verts=28)
    for k in range(28):
        ang = k * (2 * math.pi / 28) + (k % 5) * 0.42
        rad = 0.018 + (k % 4) * 0.026
        lh = 1.662 + (k % 5) * 0.022
        add_box(f"TopLeaf_{k}", (0.032, 0.076, 0.005),
                (sh_x - 0.15 + rad * math.cos(ang), sh_y - 0.01 + rad * math.sin(ang), lh),
                rot=(math.radians(42 - (k % 4) * 14), math.radians(-18), ang), mat=m_grn if k % 2 == 0 else m_grn_hi, bevel=0.002)

    # Shelf 4 (Z=1.24): Vertical books on left + small white potted plant!
    s4_cols = [(0.12, 0.14, 0.17, 1.0), (0.82, 0.80, 0.75, 1.0), (0.34, 0.38, 0.32, 1.0), (0.64, 0.58, 0.50, 1.0), (0.18, 0.22, 0.26, 1.0)]
    for i, col in enumerate(s4_cols):
        add_box(f"S4Book_{i}", (0.024, 0.17, 0.20 + (i % 3) * 0.022), (sh_x - 0.20 + i * 0.027, sh_y + 0.01, 1.25 + 0.105), mat=make_mat(f"S4B_{i}", col, rough=0.62), bevel=0.002)
    add_cyl("S4Pot", 0.036, 0.060, (sh_x + 0.04, sh_y - 0.01, 1.280), mat=m_trim_white, verts=28)
    for k in range(8):
        ang = k * (2 * math.pi / 8)
        add_box(f"S4Leaf_{k}", (0.018, 0.050, 0.004), (sh_x + 0.04 + 0.018 * math.cos(ang), sh_y - 0.01 + 0.018 * math.sin(ang), 1.330),
                rot=(math.radians(26), 0, ang), mat=m_grn, bevel=0.001)

    # Shelf 3 (Z=0.90): Vertical books + dark speaker/camera + horizontal book stack
    for i, col in enumerate([(0.20, 0.22, 0.24, 1.0), (0.76, 0.73, 0.68, 1.0), (0.42, 0.38, 0.34, 1.0)]):
        add_box(f"S3Book_{i}", (0.025, 0.17, 0.19 + (i % 2) * 0.025), (sh_x - 0.20 + i * 0.028, sh_y + 0.01, 0.91 + 0.10), mat=make_mat(f"S3B_{i}", col, rough=0.62), bevel=0.002)
    add_box("S3CamBody", (0.075, 0.055, 0.068), (sh_x - 0.04, sh_y - 0.02, 0.945), mat=m_matte_black, bevel=0.005)
    add_box("S3Stack1", (0.18, 0.20, 0.028), (sh_x + 0.10, sh_y - 0.01, 0.924), mat=make_mat("S3S1", (0.84, 0.83, 0.79, 1.0), rough=0.6))
    add_box("S3Stack2", (0.16, 0.18, 0.024), (sh_x + 0.10, sh_y - 0.01, 0.950), mat=make_mat("S3S2", (0.16, 0.18, 0.20, 1.0), rough=0.6))

    # Shelf 2 (Z=0.56): Small green fern peeking under desk
    add_cyl("S2Pot", 0.044, 0.070, (sh_x - 0.12, sh_y - 0.02, 0.605), mat=m_trim_white, verts=28)
    for k in range(10):
        ang = k * (2 * math.pi / 10)
        add_box(f"S2Leaf_{k}", (0.022, 0.060, 0.004), (sh_x - 0.12 + 0.026 * math.cos(ang), sh_y - 0.02 + 0.026 * math.sin(ang), 0.655 + (k % 2) * 0.015),
                rot=(math.radians(35), 0, ang), mat=m_grn_hi, bevel=0.001)

    # -------------------------------------------------------------------------
    # 3. LIGHT-OAK STANDING DESK (TOP AT Z = 0.75m, TUCKED SNUG BY BOOKSHELF!)
    # -------------------------------------------------------------------------
    dz = 0.75
    desk_cx = -0.14
    add_box("OakDeskTop", (1.60, 0.78, 0.032), (desk_cx, -0.01, dz - 0.016), mat=m_oak, bevel=0.003, segs=3)
    # Chunky 2-stage telescoping matte-black standing legs + diagonal steel gusset + T-feet!
    for tag, lx in (("L", -0.76), ("R", 0.48)):
        add_box(f"DeskLegLow_{tag}", (0.084, 0.090, 0.42), (lx, 0.02, 0.23), mat=m_matte_black, bevel=0.004)
        add_box(f"DeskLegHigh_{tag}", (0.070, 0.076, 0.34), (lx, 0.02, 0.56), mat=m_matte_black, bevel=0.003)
        add_box(f"DeskFoot_{tag}", (0.080, 0.66, 0.026), (lx, 0.02, 0.013), mat=m_matte_black, bevel=0.004)
        add_box(f"DeskGusset_{tag}", (0.058, 0.60, 0.048), (lx, 0.02, dz - 0.054), mat=m_matte_black, bevel=0.003)
    add_box("DeskCrossbar", (1.24, 0.055, 0.048), (desk_cx, 0.04, dz - 0.054), mat=m_matte_black)
    # Tiny crisp white standing-desk height keypad tucked on front-left edge!
    add_box("HeightKeypad", (0.088, 0.032, 0.026), (-0.88, -0.395, dz - 0.022), mat=m_trim_white, bevel=0.003)

    # -------------------------------------------------------------------------
    # 4. DUAL 27" MONITORS ON SCULPTED PNEUMATIC BLACK V-ARM CLAMP (CLEAR OF BOOKSHELF!)
    # -------------------------------------------------------------------------
    arm_x, arm_y = -0.20, 0.29
    add_box("ArmClampBase", (0.122, 0.100, 0.056), (arm_x, arm_y, dz + 0.028), mat=m_matte_black, bevel=0.008, segs=3)
    # Taller, prouder sculpted 2-segment gas-spring V-arms with visible elbow knuckles!
    for side in (-1, 1):
        p0 = Vector((arm_x + side * 0.030, arm_y, dz + 0.048))
        p1 = Vector((arm_x + side * 0.165, arm_y - 0.06, dz + 0.210))
        p2 = Vector((arm_x + side * 0.285, arm_y - 0.16, dz + 0.365))
        sweep_tube(f"MonitorArmLow_{side}", [p0, p1], [(0.030, 0.022), (0.028, 0.021)], m_matte_black, ring_n=12)
        sweep_tube(f"MonitorArmHi_{side}", [p1, p2], [(0.026, 0.020), (0.022, 0.018)], m_matte_black, ring_n=12)
        add_cyl(f"MonitorElbow_{side}", 0.026, 0.050, p1, mat=m_graphite, verts=20)

    mw, mh = 0.655, 0.375
    mon_z = dz + 0.402
    l_tex = Path(args.left_ui).resolve() if args.left_ui else (TEX_DIR / "tex_desk3_wallpaper.png")
    r_tex = Path(args.right_ui).resolve() if args.right_ui else (TEX_DIR / "tex_desk3_wallpaper.png")
    m_scr_l = make_screen_mat("DualMonScrL", l_tex, emit=0.94, gloss_mix=0.003, gamma_val=1.48, sat_val=1.38)
    m_scr_r = make_screen_mat("DualMonScrR", r_tex, emit=0.94, gloss_mix=0.003, gamma_val=1.48, sat_val=1.38)

    for tag, mx, rot_z, smat in (("L", arm_x - 0.332, 3.5, m_scr_l), ("R", arm_x + 0.332, -3.5, m_scr_r)):
        mg = bpy.data.objects.new(f"Monitor_{tag}", None)
        bpy.context.collection.objects.link(mg)
        mg.location = (mx, 0.115, mon_z)
        mg.rotation_euler = (0, 0, math.radians(rot_z))
        body = add_box(f"MonBody_{tag}", (mw, 0.020, mh), (0, 0.010, 0), mat=m_bezel, bevel=0.0025, segs=2)
        bezel = add_box(f"MonBez_{tag}", (mw - 0.002, 0.003, mh - 0.002), (0, -0.001, 0), mat=m_bezel, bevel=0.001)
        scr = add_uv_plane(f"MonScr_{tag}", mw - 0.014, mh - 0.020, (0, -0.0035, 0.003), rot=(math.radians(90), 0, 0), mat=smat)
        for o in (body, bezel, scr):
            o.parent = mg

    # -------------------------------------------------------------------------
    # 5. DESK ACCESSORIES (CHARCOAL FELT MAT, KEYBOARD, MOUSE, MAC STUDIO, NOTEBOOK, SNAKE PLANT)
    # -------------------------------------------------------------------------
    # Dark Charcoal Wool-Felt Desk Mat (cleanly separated from front-right oak notebook!)
    add_box("FeltDeskMat", (0.86, 0.40, 0.005), (-0.36, -0.10, dz + 0.0025), mat=m_felt, bevel=0.002)

    # 75% Mechanical Keyboard (with orange Escape key!) + MX Master Mouse
    kb_grp = build_mech_keyboard((-0.44, -0.07, dz + 0.005), rot_z_deg=2.0, mat_case=m_matte_black, mat_key_dark=m_key_dark, mat_key_mid=m_key_mid, mat_esc_orange=m_esc_orange)
    kb_grp.scale = (1.06, 1.06, 1.12)
    for idx, cx0 in enumerate((-0.34, -0.29, -0.25)):
        c_pts = [Vector((cx0, 0.05, dz + 0.007)), Vector((cx0 + 0.05, 0.18, dz + 0.007)), Vector((arm_x - 0.03 + idx * 0.02, arm_y - 0.03, dz + 0.007))]
        sweep_tube(f"DeskCable_{idx}", c_pts, [0.0038, 0.0038, 0.0038], m_matte_black, ring_n=8)

    # Ergonomic sculpted MX Master 3 Mouse + silver thumb wheel accent
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=(-0.15, -0.12, dz + 0.020))
    mx = bpy.context.active_object
    mx.name = "MXMasterMouse"
    mx.scale = (0.045, 0.068, 0.028)
    mx.rotation_euler = (0, 0, math.radians(-16))
    bpy.ops.object.shade_smooth()
    mx.data.materials.append(m_graphite)
    add_cyl("MXScrollWheel", 0.007, 0.010, (-0.155, -0.095, dz + 0.044), rot=(0, math.radians(90), math.radians(-16)), mat=m_alu_silver, verts=18)

    # Apple Mac Studio (Bead-Blasted Silver Aluminum Cube with crisp dark top emblem + front ports)
    ms_x, ms_y = 0.25, 0.05
    add_box("MacStudioBody", (0.197, 0.197, 0.094), (ms_x, ms_y, dz + 0.049), mat=m_alu_silver, bevel=0.022, segs=5)
    add_box("MacStudioFoot", (0.175, 0.175, 0.005), (ms_x, ms_y, dz + 0.0025), mat=m_matte_black, bevel=0.002)
    add_cyl("MacStudioLogo", 0.025, 0.001, (ms_x, ms_y, dz + 0.0965), mat=m_bezel, verts=28)
    add_box("MS_Port1", (0.010, 0.004, 0.004), (ms_x - 0.032, ms_y - 0.098, dz + 0.026), mat=m_matte_black)
    add_box("MS_Port2", (0.010, 0.004, 0.004), (ms_x - 0.016, ms_y - 0.098, dz + 0.026), mat=m_matte_black)
    add_box("MS_SD", (0.024, 0.004, 0.003), (ms_x + 0.008, ms_y - 0.098, dz + 0.026), mat=m_matte_black)
    # Slim Space-Grey External SSD / Dock beside Mac Studio
    add_box("ExternalSSD", (0.105, 0.072, 0.018), (0.42, -0.02, dz + 0.009), rot=(0, 0, math.radians(-4)), mat=m_space_grey, bevel=0.003)

    # Black Hardcover Moleskine Notebook sitting cleanly on BARE front-right oak corner!
    nb_x, nb_y = 0.26, -0.24
    nb_rot = (0, 0, math.radians(-32))
    nb_grp = bpy.data.objects.new("MoleskineNotebook", None)
    bpy.context.collection.objects.link(nb_grp)
    nb_grp.location = (nb_x, nb_y, dz + 0.010)
    nb_grp.rotation_euler = nb_rot
    nb_cov = add_box("BlackNotebook", (0.148, 0.212, 0.020), (0, 0, 0), mat=m_leather_black, bevel=0.003)
    nb_pg = add_box("NotebookPages", (0.143, 0.204, 0.015), (0.003, 0, 0), mat=make_mat("NBPages", (0.86, 0.84, 0.78, 1.0), rough=0.8))
    nb_band = add_box("NotebookBand", (0.010, 0.216, 0.022), (0.056, 0, 0), mat=m_bezel, bevel=0.001)
    for o in (nb_cov, nb_pg, nb_band):
        o.parent = nb_grp

    # Small Cylindrical Frosted Cream Table Lamp & Matte Black Mini-Hub under Left Monitor
    add_cyl("SmallLampBase", 0.040, 0.010, (-0.64, 0.19, dz + 0.005), mat=m_oak, verts=32)
    add_cyl("SmallLampShade", 0.036, 0.140, (-0.64, 0.19, dz + 0.080), mat=m_lamp_shade, verts=36)
    add_box("ChargerPuck", (0.068, 0.068, 0.024), (-0.52, 0.17, dz + 0.012), mat=m_matte_black, bevel=0.008)

    # Concrete Planter + Saucer + Variegated Sansevieria Snake Plant on Far-Right Corner of Desk!
    build_snake_plant("DeskSnakePlant", (0.52, 0.13, dz), m_concrete, m_soil)

    # -------------------------------------------------------------------------
    # 6. FOREGROUND HERO: HERMAN MILLER AERON ERGONOMIC MESH CHAIR (INSIDE LEFT FRAME!)
    # -------------------------------------------------------------------------
    build_aeron_chair((-0.38, -0.68, 0.0), rot_z_deg=-44.0, mat_frame=m_graphite, mat_metal=m_alu_silver, mat_pad=m_arm_pad, mat_mesh=m_pellicle)

    # -------------------------------------------------------------------------
    # 7. BRIGHT NATURAL APARTMENT WINDOW DAYLIGHT (DIRECTIONAL GRADIENT + BOUNCE!)
    # -------------------------------------------------------------------------
    win_l = bpy.data.lights.new("WindowDaylight", type="AREA")
    win_l.shape = "RECTANGLE"
    win_l.size = 1.65
    win_l.size_y = 1.75
    win_l.energy = 215.0
    win_l.color = (0.98, 0.99, 1.0)
    if hasattr(win_l, "spread"):
        win_l.spread = math.radians(108)
    win_obj = bpy.data.objects.new("WindowDaylightObj", win_l)
    bpy.context.collection.objects.link(win_obj)
    win_obj.location = (-1.34, -1.05, 1.38)
    win_obj.rotation_euler = (Vector((0.20, 0.05, 0.78)) - win_obj.location).to_track_quat("-Z", "Y").to_euler()
    win_obj.visible_camera = False

    # Soft interior ceiling bounce fill so shadows remain crisp yet airy Scandinavian
    fill_l = bpy.data.lights.new("CeilingBounce", type="AREA")
    fill_l.shape = "RECTANGLE"
    fill_l.size = 2.4
    fill_l.size_y = 2.2
    fill_l.energy = 18.0
    fill_l.color = (1.0, 0.98, 0.95)
    fill_obj = bpy.data.objects.new("CeilingBounceObj", fill_l)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (0.20, -0.85, 2.38)
    fill_obj.rotation_euler = (0.0, 0.0, 0.0)
    fill_obj.visible_camera = False

    # -------------------------------------------------------------------------
    # 8. SQUARE 1:1 APARTMENT ARCHITECTURAL CAMERA MATCH (EXACT PHOTO CROP!)
    # -------------------------------------------------------------------------
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = 28.8
    cam_data.sensor_width = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 1.80
    cam_data.dof.aperture_fstop = 9.0

    cam_obj = bpy.data.objects.new("MainCameraObj", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.98, -1.46, 1.14)
    target = Vector((-0.40, -0.04, 0.85))
    cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=args.save_blend)
        print(f"SAVED_BLEND: {args.save_blend}")

    scene.render.filepath = args.out
    print(f"SCENE_INFO: objects={len(bpy.data.objects)} device={scene.cycles.device} samples={scene.cycles.samples}")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    build_scene(parse_args())
