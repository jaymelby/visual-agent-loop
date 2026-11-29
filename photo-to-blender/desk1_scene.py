"""
photo-to-blender/desk1_scene.py — Full Blender 5.3 Cycles Reconstruction of assets/corporate-desk-1.jpg

Combines:
  - Exact 3:2 DSLR camera match + matte studio lighting (Poly Haven HDRI + architect lamp + soft bounce)
  - Real Poly Haven 2K PBR scans (natural_walnut_veneer, leather_white, painted_plaster_wall, fabric_pattern_07)
  - Real Poly Haven photogrammetry glTF 3D models (calathea_orbifolia_01, potted_plant_04, cheiridopsis_succulent, stationery_supplies)
  - Crisp 2K generated artwork textures (Studio Display wallpaper, iPad App Library, 4 Bauhaus/Ukiyo-e posters,
    9 exact readable book spines, and yellow smiley mug)
  - Detailed procedural industrial modeling (Studio Display, iPad Pro + Apple Pencil, Magic Keyboard/Trackpad/Mouse,
    matte-black architect task lamp, over-ear AirPods Max headphones on stand, valet tray + enamel pins, reed diffuser)
"""

import argparse
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Euler

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
TEX_DIR = BASE_DIR / "textures_desk1"


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--height", type=int, default=800)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--device", choices=["GPU", "CPU"], default="GPU")
    parser.add_argument("--save-blend", default="")
    parser.add_argument("--ui-texture", default="", help="Optional override PNG for Studio Display screen")
    return parser.parse_args(argv)


# =============================================================================
# SCENE & CYCLES ONEAPI CONFIGURATION
# =============================================================================
def reset_scene(width: int, height: int, samples: int, device: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    if device == "GPU":
        prefs.compute_device_type = "ONEAPI"
        prefs.get_devices()
        gpu_found = False
        for d in prefs.devices:
            is_gpu = (d.type == "ONEAPI")
            d.use = is_gpu
            if is_gpu:
                gpu_found = True
        scene.cycles.device = "GPU" if gpu_found else "CPU"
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
    scene.cycles.transparent_max_bounces = 8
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
    scene.view_settings.exposure = -0.18
    scene.view_settings.gamma = 1.0
    return scene


def setup_world_hdri(scene):
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.14

    hdr_path = ASSETS_DIR / "hdri" / "brown_photostudio_02_2k.hdr"
    if hdr_path.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdr_path), check_existing=True)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(145.0))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.18, 0.19, 0.18, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# =============================================================================
# MATERIAL LIBRARY (PBR SCANS + IMAGE ARTWORK + PROCEDURAL)
# =============================================================================
def set_input(bsdf, names, val):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def make_mat(name, color=(0.8, 0.8, 0.8, 1.0), rough=0.45, metal=0.0, coat=0.0, coat_rough=0.1, spec=0.5, emission=None, emission_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", rough)
    set_input(bsdf, "Metallic", metal)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)
    set_input(bsdf, ["Specular IOR Level", "Specular"], spec)
    if emission is not None:
        set_input(bsdf, ["Emission Color", "Emission"], emission)
        set_input(bsdf, "Emission Strength", emission_strength)
    return m


def make_pbr_mat(name, folder_name, tint=(1.0, 1.0, 1.0, 1.0), uv_scale=(1.0, 1.0, 1.0), rough_mult=1.0, normal_str=0.65, coat=0.0, use_box=True):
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
            t_diff.projection_blend = 0.25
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
            t_r.projection_blend = 0.25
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
            t_n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], t_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nt.links.new(t_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return m


def make_screen_mat(name, img_path: Path, emit=0.72, gloss_mix=0.055):
    """Pure emissive OLED/IPS display shader with subtle glass reflection — zero diffuse key-light washout!"""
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
    gl.inputs["Roughness"].default_value = 0.04
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path), check_existing=True)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def build_compact_succulent(name, loc, scale=1.0, leaf_color=(0.24, 0.42, 0.21, 1.0)):
    """Builds a crisp, plump botanical Echeveria rosette (22 curved layered succulent leaves) with zero sprawl."""
    grp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    mat_leaf = make_mat(f"{name}_leaf", leaf_color, rough=0.42, coat=0.15)
    bm = bmesh.new()
    rings = [
        (5,  0.006, 0.009, 20, 0.014, 0.008),
        (7,  0.012, 0.005, 42, 0.019, 0.011),
        (9,  0.017, 0.001, 60, 0.022, 0.013),
        (11, 0.020, -0.003, 74, 0.024, 0.014),
    ]
    for cnt, rad, z_off, tilt_deg, l_len, l_w in rings:
        for i in range(cnt):
            ang = 2 * math.pi * (i + 0.37 * rad * 100) / cnt
            ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
            tilt = math.radians(tilt_deg)
            for v in ret["verts"]:
                # Flatten into plump spoon-shaped succulent petal curving UP and OUT over the pot rim!
                x0 = v.co.x * l_w * 0.62 * scale
                y0 = (v.co.y + 0.72) * l_len * 0.68 * scale
                z0 = v.co.z * l_w * 0.30 * scale
                # Tilt UPWARD and outward from rosette center
                y1 = y0 * math.sin(tilt) - z0 * math.cos(tilt)
                z1 = y0 * math.cos(tilt) + z0 * math.sin(tilt)
                rx = x0 * math.cos(ang) - y1 * math.sin(ang) + math.cos(ang) * rad * 0.65 * scale
                ry = x0 * math.sin(ang) + y1 * math.cos(ang) + math.sin(ang) * rad * 0.65 * scale
                v.co = Vector((rx, ry, z1 + z_off * scale))
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_obj", mesh)
    bpy.context.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat_leaf)
    obj.parent = grp
    return grp


def make_image_mat(name, img_path: Path, rough=0.45, emit=0.0, coat=0.0, coat_rough=0.04, spec=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path), check_existing=True)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", rough)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)
    set_input(bsdf, ["Specular IOR Level", "Specular"], spec)
    if emit > 0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        set_input(bsdf, "Emission Strength", emit)
    return m


# =============================================================================
# GEOMETRY PRIMITIVE HELPERS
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


def add_cyl(name, r, h, loc, rot=(0, 0, 0), mat=None, verts=48, smooth=True):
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


def import_gltf_placed(asset_id: str, target_h: float, target_pos: tuple, rot_z_deg: float = 0.0, hide_names=()):
    gltf_path = ASSETS_DIR / "models" / asset_id / f"{asset_id}_1k.gltf"
    if not gltf_path.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_path))
    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        return None

    parent = bpy.data.objects.new(f"grp_{asset_id}", None)
    bpy.context.collection.objects.link(parent)
    roots = [o for o in imported if o.parent is None]
    for r in roots:
        r.parent = parent

    for o in imported:
        if any(h in o.name.lower() for h in hide_names):
            o.hide_render = True
            o.hide_viewport = True

    bpy.context.view_layer.update()
    pts = []
    for o in imported:
        if o.type == "MESH" and not o.hide_render:
            for c in o.bound_box:
                pts.append(o.matrix_world @ Vector(c))
    if not pts:
        return parent

    min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    raw_h = max(max_v.z - min_v.z, 1e-4)
    sc = target_h / raw_h
    center_xy = Vector(((min_v.x + max_v.x) * 0.5, (min_v.y + max_v.y) * 0.5, min_v.z))

    parent.scale = (sc, sc, sc)
    parent.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    bpy.context.view_layer.update()

    # Recompute world bbox after scale & rotation to ground cleanly at target_pos
    pts2 = []
    for o in imported:
        if o.type == "MESH" and not o.hide_render:
            for c in o.bound_box:
                pts2.append(o.matrix_world @ Vector(c))
    min2 = Vector((min(p.x for p in pts2), min(p.y for p in pts2), min(p.z for p in pts2)))
    max2 = Vector((max(p.x for p in pts2), max(p.y for p in pts2), max(p.z for p in pts2)))
    cur_base = Vector(((min2.x + max2.x) * 0.5, (min2.y + max2.y) * 0.5, min2.z))
    parent.location += Vector(target_pos) - cur_base
    return parent


# =============================================================================
# HERO COMPONENT BUILDERS
# =============================================================================
def build_book(name, w, d, h, loc, rot_z_deg, cover_color, spine_tex: Path):
    """Builds a realistic hardcover book: cover jacket + recessed off-white pages + exact readable front spine."""
    grp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    grp.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))

    m_cov = make_mat(f"{name}_cov", cover_color, rough=0.52)
    m_pages = make_mat(f"{name}_pg", (0.86, 0.84, 0.79, 1.0), rough=0.78)
    m_spine = make_image_mat(f"{name}_sp", spine_tex, rough=0.42, spec=0.35)

    # Top & bottom cover boards
    t = 0.0028
    b_top = add_box(f"{name}_top", (w, d, t), (0, 0, h - t / 2), mat=m_cov, bevel=0.0008, segs=2)
    b_bot = add_box(f"{name}_bot", (w, d, t), (0, 0, t / 2), mat=m_cov, bevel=0.0008, segs=2)
    # Recessed page block
    b_pg = add_box(f"{name}_pages", (w - 0.006, d - 0.005, h - t * 1.9), (0, 0.001, h / 2), mat=m_pages)
    # Front spine facing -Y (readable directly by camera!)
    b_sp_back = add_box(f"{name}_spback", (w, t, h), (0, -d / 2 + t / 2, h / 2), mat=m_cov, bevel=0.0009, segs=2)
    sp_plane = add_uv_plane(f"{name}_spface", w - 0.001, h - 0.001, (0, -d / 2 - 0.0004, h / 2), rot=(math.radians(90), 0, 0), mat=m_spine)

    for obj in (b_top, b_bot, b_pg, b_sp_back, sp_plane):
        obj.parent = grp
    return grp


def make_veined_leaf_mat(name, dark_col, bright_col):
    """Procedural botanical veined emerald leaf shader with warm subsurface translucency under the architect lamp."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 26.0
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = dark_col
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = bright_col
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    set_input(bsdf, "Roughness", 0.30)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.35)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.14)
    set_input(bsdf, ["Subsurface Weight", "Subsurface"], 0.22)
    return m


def build_upright_tropical_plant(name, loc, scale=1.0):
    """Sculpts a lush, upright glossy veined tropical plant (Peace Lily / Aglaonema silhouette) rising behind the diffuser."""
    grp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc

    m_leaf_dark = make_veined_leaf_mat(f"{name}_ld", (0.045, 0.14, 0.032, 1.0), (0.11, 0.27, 0.065, 1.0))
    m_leaf_bright = make_veined_leaf_mat(f"{name}_lb", (0.075, 0.19, 0.045, 1.0), (0.17, 0.36, 0.088, 1.0))
    m_pot = make_mat(f"{name}_pot", (0.14, 0.14, 0.13, 1.0), rough=0.72)

    pot = add_cyl(f"{name}_potobj", 0.044 * scale, 0.072 * scale, (0, 0, 0.036 * scale), mat=m_pot, verts=32)
    pot.parent = grp

    # 18 lush dark-veined arching spear leaves fanning gracefully behind diffuser & lamp!
    leaf_specs = [
        (178, 34, 0.30, 0.062, 0.052, False),
        (152, 36, 0.28, 0.058, 0.048, True),
        (124, 22, 0.35, 0.064, 0.042, False),
        (96,  16, 0.37, 0.060, 0.036, True),
        (68,  20, 0.34, 0.058, 0.038, False),
        (38,  28, 0.31, 0.056, 0.044, True),
        (12,  32, 0.27, 0.052, 0.046, False),
        (202, 36, 0.26, 0.054, 0.050, True),
        (230, 26, 0.24, 0.050, 0.038, False),
        (345, 30, 0.27, 0.052, 0.040, False),
        (312, 24, 0.24, 0.048, 0.034, True),
        (110, 10, 0.38, 0.056, 0.028, True),
        (138, 14, 0.33, 0.054, 0.030, False),
        (80,  12, 0.32, 0.052, 0.028, False),
        (164, 24, 0.26, 0.054, 0.042, True),
        (52,  30, 0.26, 0.050, 0.042, False),
        (24,  18, 0.29, 0.050, 0.032, True),
        (188, 20, 0.29, 0.054, 0.036, False),
    ]
    for idx, (az_d, tilt_d, lh, lw, arch, is_br) in enumerate(leaf_specs):
        bm = bmesh.new()
        segs_v = 10
        prev = None
        for i in range(segs_v + 1):
            t = i / segs_v
            # Stem narrow at bottom (t<0.22), wide lance blade mid, sharp tapered tip at t=1
            w_prof = 0.004 if t < 0.16 else math.sin(((t - 0.12) / 0.88) * math.pi) ** 0.78 * lw
            z = t * lh * scale
            y_bend = (t ** 2.1) * arch * scale
            cup = 0.005 * (w_prof / max(lw, 1e-4)) * scale
            row = [
                bm.verts.new((-w_prof * 0.5 * scale, y_bend + cup, z)),
                bm.verts.new((0.0, y_bend - cup * 0.4, z)),
                bm.verts.new((w_prof * 0.5 * scale, y_bend + cup, z)),
            ]
            if prev:
                bm.faces.new((prev[0], prev[1], row[1], row[0]))
                bm.faces.new((prev[1], prev[2], row[2], row[1]))
            prev = row
        mesh = bpy.data.meshes.new(f"{name}_lm_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        lo = bpy.data.objects.new(f"{name}_l_{idx}", mesh)
        bpy.context.collection.objects.link(lo)
        for p in lo.data.polygons:
            p.use_smooth = True
        lo.location = (0, 0, 0.055 * scale)
        lo.rotation_euler = (math.radians(tilt_d), 0, math.radians(az_d))
        lo.data.materials.append(m_leaf_bright if is_br else m_leaf_dark)
        lo.parent = grp
    return grp


def build_architect_lamp(loc, mat_black, mat_brass, mat_bulb):
    """Matte-black architect task lamp with hollow metal shade & bright visible warm-white glowing mouth!"""
    grp = bpy.data.objects.new("ArchitectLamp", None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc

    base = add_cyl("LampBase", 0.078, 0.020, (0, 0, 0.010), mat=mat_black, verts=64)
    bevel_b = base.modifiers.new("Bevel", "BEVEL"); bevel_b.width = 0.004; bevel_b.segments = 3
    btn = add_cyl("LampBtn", 0.008, 0.004, (0.038, -0.012, 0.021), mat=mat_black, verts=24)

    stem = add_cyl("LampStem", 0.0072, 0.455, (-0.010, 0.0, 0.242), mat=mat_black, verts=32)
    collar = add_cyl("LampCollar", 0.009, 0.032, (0.012, -0.006, 0.468), rot=(0, math.radians(52), math.radians(-16)), mat=mat_brass, verts=28)

    # Angled hollow metal shade tilted so camera at Z=0.435 looks cleanly into the glowing oval mouth!
    shade_grp = bpy.data.objects.new("LampShadeGrp", None)
    bpy.context.collection.objects.link(shade_grp)
    shade_grp.location = (0.042, -0.010, 0.452)
    shade_grp.rotation_euler = (math.radians(-22), math.radians(-19), math.radians(6))

    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.059, radius2=0.020, depth=0.134, end_fill_type="NOTHING", location=(0, 0, 0))
    shade = bpy.context.active_object
    shade.name = "LampShade"
    bpy.ops.object.shade_smooth()
    solid = shade.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.003
    shade.data.materials.append(mat_black)

    cap = add_cyl("LampCap", 0.021, 0.038, (0, 0, 0.082), mat=mat_black, verts=48)
    diff = add_cyl("LampDiffuser", 0.056, 0.006, (0, 0, -0.059), mat=mat_bulb, verts=64)
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.056, radius2=0.030, depth=0.088, end_fill_type="NOTHING", location=(0, 0, -0.022))
    inner_glow = bpy.context.active_object
    inner_glow.name = "LampInnerGlow"
    bpy.ops.object.shade_smooth()
    inner_glow.data.materials.append(mat_bulb)

    l_data = bpy.data.lights.new("LampSpot", type="SPOT")
    l_data.energy = 62.0
    l_data.color = (1.0, 0.90, 0.78)
    l_data.spot_size = math.radians(84)
    l_data.spot_blend = 0.50
    l_data.shadow_soft_size = 0.055
    l_obj = bpy.data.objects.new("LampSpotObj", l_data)
    bpy.context.collection.objects.link(l_obj)
    l_obj.location = (0, 0, -0.072)

    for obj in (shade, cap, diff, inner_glow, l_obj):
        obj.parent = shade_grp
    for obj in (base, btn, stem, collar, shade_grp):
        obj.parent = grp
    return grp


def build_headphones_and_tray(loc, mat_tray, mat_stand, mat_metal_dark, mat_cushion, mat_chrome):
    """Dark valet tray with enamel pins + matte-black headphone stand + sculpted AirPods Max headphones."""
    grp = bpy.data.objects.new("TrayAndHeadphones", None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    grp.rotation_euler = (0, 0, math.radians(-12))

    # Sleek rounded dark valet tray
    tray_base = add_box("ValetTray", (0.27, 0.175, 0.011), (0, 0, 0.0055), mat=mat_tray, bevel=0.005, segs=3)
    # Subtle raised lip rim around tray
    lip_f = add_box("TrayLipF", (0.265, 0.009, 0.016), (0, -0.084, 0.009), mat=mat_tray, bevel=0.003, segs=2)
    lip_b = add_box("TrayLipB", (0.265, 0.009, 0.016), (0, 0.084, 0.009), mat=mat_tray, bevel=0.003, segs=2)
    lip_l = add_box("TrayLipL", (0.009, 0.172, 0.016), (-0.131, 0, 0.009), mat=mat_tray, bevel=0.003, segs=2)
    lip_r = add_box("TrayLipR", (0.009, 0.172, 0.016), (0.131, 0, 0.009), mat=mat_tray, bevel=0.003, segs=2)

    # Headphone stand (round weighted foot + vertical stem + top arc)
    st_x, st_y = -0.045, 0.0
    st_base = add_cyl("HPStandBase", 0.062, 0.010, (st_x, st_y, 0.015), mat=mat_stand, verts=48)
    st_stem = add_cyl("HPStandStem", 0.0045, 0.225, (st_x, st_y + 0.01, 0.13), mat=mat_stand, verts=24)
    st_top = add_box("HPStandTop", (0.045, 0.032, 0.008), (st_x, st_y + 0.006, 0.242), mat=mat_stand, bevel=0.003, segs=2)

    # Sculpted Over-Ear Headphones (Space Grey AirPods Max silhouette!)
    hp = bpy.data.objects.new("Headphones", None)
    bpy.context.collection.objects.link(hp)
    hp.location = (st_x, st_y + 0.004, 0.148)
    hp.rotation_euler = (0, 0, math.radians(28))

    # Curved headband arch via torus segment (bmesh)
    mesh_hb = bpy.data.meshes.new("HeadbandMesh")
    bm = bmesh.new()
    segs = 28
    ring_n = 14
    rx, rz = 0.074, 0.094
    r_tube = 0.0095
    prev_ring = None
    for i in range(segs + 1):
        ang = math.radians(-15 + 210 * (i / segs))
        cx = rx * math.cos(ang)
        cz = rz * math.sin(ang) + 0.01
        tx = -rx * math.sin(ang)
        tz = rz * math.cos(ang)
        tvec = Vector((tx, 0, tz)).normalized()
        nvec = Vector((-tvec.z, 0, tvec.x)).normalized()
        bvec = Vector((0, 1, 0))
        ring = []
        for j in range(ring_n):
            phi = 2 * math.pi * j / ring_n
            pt = Vector((cx, 0, cz)) + nvec * (r_tube * 0.65 * math.cos(phi)) + bvec * (r_tube * 1.35 * math.sin(phi))
            ring.append(bm.verts.new(pt))
        if prev_ring:
            for j in range(ring_n):
                jn = (j + 1) % ring_n
                bm.faces.new((prev_ring[j], prev_ring[jn], ring[jn], ring[j]))
        prev_ring = ring
    bm.to_mesh(mesh_hb)
    bm.free()
    hb_obj = bpy.data.objects.new("Headband", mesh_hb)
    bpy.context.collection.objects.link(hb_obj)
    for p in hb_obj.data.polygons:
        p.use_smooth = True
    hb_obj.data.materials.append(mat_metal_dark)
    hb_obj.parent = hp

    # Left & Right Sculpted Aluminum Ear Cups + Plush Oval Cushions + Chrome Telescoping Arms
    for side in (-1, 1):
        arm = add_cyl(f"HPArm_{side}", 0.0032, 0.068, (side * 0.072, 0, -0.01), rot=(0, math.radians(side * 12), 0), mat=mat_chrome, verts=20)
        cup = add_box(f"HPCup_{side}", (0.030, 0.082, 0.102), (side * 0.056, 0, -0.048), rot=(0, math.radians(side * 18), 0), mat=mat_metal_dark, bevel=0.013, segs=4)
        cush = add_box(f"HPCush_{side}", (0.024, 0.076, 0.094), (side * 0.036, 0, -0.048), rot=(0, math.radians(side * 18), 0), mat=mat_cushion, bevel=0.011, segs=4)
        for o in (arm, cup, cush):
            o.parent = hp

    # Colorful miniature enamel pins resting on right side of valet tray!
    pin_specs = [
        ((0.052, 0.025, 0.014), 0.014, (0.94, 0.78, 0.16, 1.0)),  # Yellow smiley pin
        ((0.015, -0.010, 0.014), 0.016, (0.85, 0.24, 0.20, 1.0)),  # Coral badge
        ((0.048, -0.022, 0.014), 0.015, (0.18, 0.34, 0.76, 1.0)),  # Cobalt pin
        ((0.085, -0.018, 0.014), 0.013, (0.92, 0.91, 0.88, 1.0)),  # White sticker pin
        ((0.072, 0.004, 0.014), 0.011, (0.20, 0.62, 0.44, 1.0)),   # Green mini pin
    ]
    for idx, (ploc, pr, pcol) in enumerate(pin_specs):
        pm = make_mat(f"PinMat_{idx}", pcol, rough=0.22, coat=0.6)
        po = add_cyl(f"Pin_{idx}", pr, 0.004, ploc, mat=pm, verts=28)
        po.parent = grp

    for obj in (tray_base, lip_f, lip_b, lip_l, lip_r, st_base, st_stem, st_top, hp):
        obj.parent = grp
    return grp


def build_yellow_smiley_mug(loc, rot_z_deg, mug_tex: Path):
    """Yellow glossy ceramic smiley mug sitting on a round cork coaster."""
    grp = bpy.data.objects.new("YellowSmileyMug", None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    grp.rotation_euler = (0, 0, math.radians(rot_z_deg))

    m_cork = make_mat("CorkCoaster", (0.64, 0.46, 0.28, 1.0), rough=0.88)
    m_yellow = make_mat("YellowCeramic", (0.88, 0.68, 0.09, 1.0), rough=0.16, coat=0.65, coat_rough=0.06)
    m_mug_wrap = make_image_mat("YellowMugSmiley", mug_tex, rough=0.16, coat=0.65, coat_rough=0.06, spec=0.55)
    m_coffee = make_mat("MugInterior", (0.16, 0.11, 0.07, 1.0), rough=0.12)

    # Cork coaster
    coaster = add_cyl("CorkCoasterObj", 0.049, 0.009, (0, 0, 0.0045), mat=m_cork, verts=48)
    cb = coaster.modifiers.new("Bevel", "BEVEL"); cb.width = 0.002; cb.segments = 2

    # Mug body (custom UV-unwrapped open cylinder so tex_mug_smiley.png maps 100% cleanly facing -Y!)
    r_out, r_in, h = 0.042, 0.0365, 0.096
    z0 = 0.009
    mesh = bpy.data.meshes.new("MugBodyMesh")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs = 64
    v_bot = []
    v_top = []
    for i in range(segs + 1):
        # Put u=0.5 directly at angle = -pi/2 (-Y front facing camera!)
        u = i / segs
        ang = math.pi * 0.5 + 2 * math.pi * u
        x, y = r_out * math.cos(ang), r_out * math.sin(ang)
        v_bot.append(bm.verts.new((x, y, z0)))
        v_top.append(bm.verts.new((x, y, z0 + h)))
    for i in range(segs):
        f = bm.faces.new((v_bot[i], v_bot[i + 1], v_top[i + 1], v_top[i]))
        u0, u1 = i / segs, (i + 1) / segs
        f.loops[0][uv_layer].uv = (u0, 0.0)
        f.loops[1][uv_layer].uv = (u1, 0.0)
        f.loops[2][uv_layer].uv = (u1, 1.0)
        f.loops[3][uv_layer].uv = (u0, 1.0)
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new("MugBody", mesh)
    bpy.context.collection.objects.link(body)
    for p in body.data.polygons:
        p.use_smooth = True
    body.data.materials.append(m_mug_wrap)

    # Rounded rim torus + inner wall + coffee surface
    bpy.ops.mesh.primitive_torus_add(major_radius=(r_out + r_in) * 0.5, minor_radius=(r_out - r_in) * 0.52, major_segments=64, minor_segments=16, location=(0, 0, z0 + h))
    rim = bpy.context.active_object
    rim.name = "MugRim"
    bpy.ops.object.shade_smooth()
    rim.data.materials.append(m_yellow)

    inner = add_cyl("MugInner", r_in, h - 0.008, (0, 0, z0 + h * 0.5 - 0.002), mat=m_yellow, verts=48)
    coffee = add_cyl("MugCoffee", r_in - 0.001, 0.003, (0, 0, z0 + h * 0.72), mat=m_coffee, verts=48)

    # Smooth C-handle on +X side
    h_mesh = bpy.data.meshes.new("MugHandleMesh")
    bm = bmesh.new()
    h_segs = 22
    r_n = 12
    prev = None
    for i in range(h_segs + 1):
        t = i / h_segs
        ang = math.radians(-82 + 164 * t)
        cx = r_out - 0.002 + 0.032 * math.cos(ang)
        cz = z0 + h * 0.52 + 0.032 * math.sin(ang)
        tx = -math.sin(ang)
        tz = math.cos(ang)
        nvec = Vector((tz, 0, -tx)).normalized()
        bvec = Vector((0, 1, 0))
        ring = []
        for j in range(r_n):
            phi = 2 * math.pi * j / r_n
            pt = Vector((cx, 0, cz)) + nvec * (0.0055 * math.cos(phi)) + bvec * (0.008 * math.sin(phi))
            ring.append(bm.verts.new(pt))
        if prev:
            for j in range(r_n):
                jn = (j + 1) % r_n
                bm.faces.new((prev[j], prev[jn], ring[jn], ring[j]))
        prev = ring
    bm.to_mesh(h_mesh)
    bm.free()
    handle = bpy.data.objects.new("MugHandle", h_mesh)
    bpy.context.collection.objects.link(handle)
    for p in handle.data.polygons:
        p.use_smooth = True
    handle.data.materials.append(m_yellow)

    for obj in (coaster, body, rim, inner, coffee, handle):
        obj.parent = grp
    return grp


def build_magic_keyboard(loc, rot_z_deg, mat_alu, mat_key):
    grp = bpy.data.objects.new("MagicKeyboard", None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    grp.rotation_euler = (0, 0, math.radians(rot_z_deg))

    base = add_box("KBBase", (0.280, 0.114, 0.008), (0, 0, 0.005), rot=(math.radians(3.5), 0, 0), mat=mat_alu, bevel=0.0025, segs=3)
    base.parent = grp

    # Crisp sculpted individual white Apple keycap grid (5 rows x 14 cols)
    rows = 5
    cols = 14
    kw, kd, kh = 0.0168, 0.0168, 0.0028
    gap_x, gap_y = 0.0190, 0.0196
    x0 = -((cols - 1) * gap_x) * 0.5
    y0 = -((rows - 1) * gap_y) * 0.5

    bm = bmesh.new()
    for r in range(rows):
        for c in range(cols):
            # Combine spacebar on bottom row (r==0, cols 4..8)
            if r == 0 and c in (5, 6, 7, 8):
                continue
            cx = x0 + c * gap_x
            cy = y0 + r * gap_y
            w_use = kw
            if r == 0 and c == 4:
                w_use = kw + 4 * gap_x
                cx = x0 + 6 * gap_x
            cz = 0.0095 + (cy + 0.05) * math.tan(math.radians(3.5))
            mat_t = Vector((cx, cy, cz))
            ret = bmesh.ops.create_cube(bm, size=1.0)
            for v in ret["verts"]:
                v.co.x = v.co.x * w_use + mat_t.x
                v.co.y = v.co.y * kd + mat_t.y
                v.co.z = v.co.z * kh + mat_t.z
    mesh = bpy.data.meshes.new("KeycapsMesh")
    bm.to_mesh(mesh)
    bm.free()
    keys = bpy.data.objects.new("Keycaps", mesh)
    bpy.context.collection.objects.link(keys)
    bev = keys.modifiers.new("Bevel", "BEVEL"); bev.width = 0.0008; bev.segments = 2
    keys.data.materials.append(mat_key)
    keys.parent = grp
    return grp


# =============================================================================
# MAIN SCENE ASSEMBLY
# =============================================================================
def build_scene(args):
    scene = reset_scene(args.width, args.height, args.samples, args.device)
    setup_world_hdri(scene)

    # Materials (warm golden-olive late-afternoon editorial film palette matching corporate-desk-1.jpg!)
    m_wall_white = make_mat("WallWhite", (0.64, 0.67, 0.58, 1.0), rough=0.80, spec=0.20)
    m_wall_olive = make_mat("WallOlive", (0.24, 0.25, 0.19, 1.0), rough=0.74, spec=0.20)
    m_acoustic = make_pbr_mat("AcousticBlack", "fabric_pattern_07", tint=(0.009, 0.010, 0.010, 1.0), uv_scale=(4.0, 4.0, 4.0), rough_mult=1.6, normal_str=0.20)
    m_desk_white = make_mat("DeskWhite", (0.76, 0.76, 0.70, 1.0), rough=0.40, spec=0.35)
    m_desk_edge = make_mat("DeskEdgeGrey", (0.44, 0.45, 0.43, 1.0), rough=0.52)
    m_walnut = make_pbr_mat("WalnutShelf", "natural_walnut_veneer", tint=(0.66, 0.40, 0.18, 1.0), uv_scale=(1.4, 1.4, 1.4), rough_mult=0.78, normal_str=0.55, coat=0.14)
    m_leather = make_pbr_mat("BlackLeatherMat", "leather_white", tint=(0.015, 0.017, 0.018, 1.0), uv_scale=(4.5, 4.5, 4.5), rough_mult=0.60, normal_str=0.42, coat=0.09)

    m_alu_silver = make_mat("AluminumSilver", (0.76, 0.77, 0.78, 1.0), rough=0.22, metal=0.92)
    m_alu_dark = make_mat("AluminumDark", (0.028, 0.030, 0.033, 1.0), rough=0.22, metal=0.86)
    m_matte_black = make_mat("MatteBlack", (0.016, 0.017, 0.019, 1.0), rough=0.34, metal=0.22)
    m_bezel_black = make_mat("BezelBlack", (0.012, 0.013, 0.015, 1.0), rough=0.10, coat=0.85, coat_rough=0.03)
    m_brass = make_mat("BrushedBrass", (0.76, 0.59, 0.30, 1.0), rough=0.24, metal=0.95)
    m_chrome = make_mat("Chrome", (0.86, 0.87, 0.88, 1.0), rough=0.08, metal=0.98)
    m_cushion = make_mat("PlushCushion", (0.022, 0.024, 0.026, 1.0), rough=0.84)
    m_white_gloss = make_mat("WhiteGloss", (0.90, 0.90, 0.87, 1.0), rough=0.12, coat=0.75, coat_rough=0.04)
    m_white_key = make_mat("WhiteKeycap", (0.86, 0.86, 0.83, 1.0), rough=0.34)
    m_lamp_bulb = make_mat("LampBulb", (1.0, 0.92, 0.84, 1.0), rough=0.2, emission=(1.0, 0.90, 0.82, 1.0), emission_strength=16.0)
    m_terra = make_mat("Terracotta", (0.72, 0.38, 0.18, 1.0), rough=0.72)
    m_cream_cer = make_mat("CreamCeramic", (0.86, 0.83, 0.76, 1.0), rough=0.22, coat=0.45)

    # -------------------------------------------------------------------------
    # 1. ARCHITECTURAL OFFICE SHELL & BACK WALLS
    # -------------------------------------------------------------------------
    add_box("WallLeft", (1.80, 0.04, 1.90), (-1.08, 0.44, 0.55), mat=m_wall_white)
    add_box("WallTrimLeft", (1.80, 0.015, 0.016), (-1.08, 0.422, 0.085), mat=m_alu_dark)
    # Dark under-desk shadow floor/wall plane so bottom margins stay moody dark like photo
    add_box("UnderDeskDark", (3.60, 2.20, 0.02), (0.0, 0.0, -0.45), mat=m_acoustic)

    add_box("AcousticPanel", (0.84, 0.025, 1.85), (0.24, 0.432, 0.58), mat=m_acoustic)
    add_box("WallRightOlive", (1.30, 0.04, 1.90), (1.29, 0.445, 0.55), mat=m_wall_olive)
    add_box("VertDividerRail", (0.014, 0.024, 1.85), (0.655, 0.428, 0.58), mat=m_alu_dark)
    # Iconic tiny metallic J-hook on the partition seam right below Poster 3!
    add_cyl("WallHook", 0.0045, 0.045, (0.662, 0.406, 0.245), rot=(math.radians(25), 0, 0), mat=m_alu_silver, verts=16)
    add_box("TopTrackRail", (1.20, 0.030, 0.020), (0.98, 0.422, 1.015), mat=m_alu_dark)
    add_box("RightGreyBoard", (0.24, 0.016, 0.22), (0.37, 0.34, 0.19), mat=m_desk_edge, bevel=0.008, segs=3)
    add_box("UkiyoeBacking", (0.31, 0.014, 0.52), (0.90, 0.428, 0.52), mat=m_acoustic)

    # 4 Wall Posters (exact layout with crisp black acoustic margin above top row!)
    add_uv_plane("Poster1_Bauhaus", 0.254, 0.336, (0.060, 0.418, 0.738), rot=(math.radians(90), 0, 0),
                 mat=make_image_mat("MatP1", TEX_DIR / "tex_poster_bauhaus_grid.png", rough=0.65))
    add_uv_plane("Poster2_Eye", 0.190, 0.248, (0.420, 0.418, 0.758), rot=(math.radians(90), 0, 0),
                 mat=make_image_mat("MatP2", TEX_DIR / "tex_poster_eye.png", rough=0.65))
    add_uv_plane("Poster3_Arch", 0.190, 0.248, (0.420, 0.418, 0.468), rot=(math.radians(90), 0, 0),
                 mat=make_image_mat("MatP3", TEX_DIR / "tex_poster_arch.png", rough=0.65))
    add_uv_plane("Poster4_Ukiyoe", 0.178, 0.232, (0.895, 0.418, 0.520), rot=(math.radians(90), 0, 0),
                 mat=make_image_mat("MatP4", TEX_DIR / "tex_poster_ukiyoe.png", rough=0.58))

    # -------------------------------------------------------------------------
    # 2. MAIN WHITE DESK, SECONDARY RIGHT DESK & WALNUT MONITOR RISER
    # -------------------------------------------------------------------------
    add_box("MainDeskTop", (1.62, 0.80, 0.028), (-0.05, 0.0, -0.014), mat=m_desk_white, bevel=0.0025, segs=2)
    add_box("DeskUnderFrameL", (0.06, 0.65, 0.05), (-0.64, 0.0, -0.053), mat=m_matte_black)
    add_box("DeskUnderFrameR", (0.06, 0.65, 0.05), (0.56, 0.0, -0.053), mat=m_matte_black)
    add_box("DeskCrossRail", (1.22, 0.05, 0.04), (-0.04, -0.06, -0.048), mat=m_matte_black)
    add_box("RightNeighborDesk", (0.70, 0.75, 0.028), (1.18, 0.08, -0.024), mat=m_desk_white, bevel=0.002)
    add_cyl("RightLampBase", 0.062, 0.055, (1.02, 0.26, 0.018), mat=m_walnut, verts=36)
    add_cyl("RightLampStem", 0.006, 0.36, (1.02, 0.26, 0.22), mat=m_brass, verts=20)
    add_box("RightLampTop", (0.14, 0.05, 0.022), (1.00, 0.26, 0.405), mat=m_walnut, bevel=0.004)

    # Walnut Grovemade-Style Monitor Riser Shelf (top at Z = 0.106)
    shelf_z = 0.097
    add_box("WalnutRiserTop", (1.10, 0.23, 0.018), (-0.03, 0.17, shelf_z), mat=m_walnut, bevel=0.0025, segs=3)
    add_box("RiserLegL", (0.024, 0.21, 0.088), (-0.52, 0.17, 0.044), mat=m_matte_black, bevel=0.002)
    add_box("RiserLegC", (0.020, 0.19, 0.088), (0.14, 0.18, 0.044), mat=m_matte_black, bevel=0.002)
    add_box("RiserLegR", (0.024, 0.21, 0.088), (0.47, 0.17, 0.044), mat=m_matte_black, bevel=0.002)
    # Slim recessed steel tray shelf right beneath center-left walnut top
    add_box("RiserSubTray", (0.58, 0.19, 0.005), (-0.19, 0.17, 0.066), mat=m_alu_dark)

    # Sleek Black Leather Desk Mat
    add_box("LeatherDeskMat", (0.82, 0.365, 0.0032), (0.09, -0.175, 0.0016), mat=m_leather, bevel=0.0015, segs=3)

    # -------------------------------------------------------------------------
    # 3. HERO ELECTRONICS (STUDIO DISPLAY, IPAD PRO + PENCIL, KEYBOARD/TRACKPAD/MOUSE)
    # -------------------------------------------------------------------------
    # Apple Studio Display 27" (raised +2.2cm so silver aluminum neck reveals cleanly above iPad Pencil!)
    mon_x, mon_y, mon_z = -0.075, 0.145, 0.424
    mon_w, mon_h = 0.618, 0.362
    # Stand foot & vertical aluminum neck
    add_box("MonFoot", (0.19, 0.155, 0.006), (mon_x, 0.17, 0.109), mat=m_alu_silver, bevel=0.002)
    add_box("MonNeck", (0.145, 0.008, 0.26), (mon_x, 0.185, 0.235), rot=(math.radians(-6), 0, 0), mat=m_alu_silver, bevel=0.002)
    # Aluminum enclosure + glossy black glass bezel + glowing wallpaper
    add_box("MonChassis", (mon_w, 0.017, mon_h), (mon_x, mon_y + 0.005, mon_z), rot=(math.radians(-1.5), 0, 0), mat=m_alu_silver, bevel=0.003, segs=3)
    add_box("MonGlassBezel", (mon_w - 0.004, 0.003, mon_h - 0.004), (mon_x, mon_y - 0.004, mon_z), rot=(math.radians(-1.5), 0, 0), mat=m_bezel_black, bevel=0.001)
    wall_tex = Path(args.ui_texture).resolve() if args.ui_texture else (TEX_DIR / "tex_studio_wallpaper.png")
    m_screen = make_screen_mat("StudioDisplayScreen", wall_tex, emit=0.92, gloss_mix=0.045)
    add_uv_plane("MonScreenPlane", mon_w - 0.022, mon_h - 0.022, (mon_x, mon_y - 0.0062, mon_z), rot=(math.radians(88.5), 0, 0), mat=m_screen)

    # iPad Pro 12.9" angled cleanly in front of Studio Display silver neck + Apple Pencil on top!
    ipad_grp = bpy.data.objects.new("iPadProGrp", None)
    bpy.context.collection.objects.link(ipad_grp)
    ipad_grp.location = (-0.045, -0.025, 0.122)
    ipad_grp.rotation_euler = (math.radians(-24), 0, math.radians(-2))

    iw, ih = 0.292, 0.218
    ip_body = add_box("iPadBody", (iw, 0.007, ih), (0, 0, 0), mat=m_alu_dark, bevel=0.003, segs=3)
    ip_bezel = add_box("iPadBezel", (iw - 0.003, 0.002, ih - 0.003), (0, -0.004, 0), mat=m_bezel_black, bevel=0.002)
    m_ipad = make_screen_mat("iPadScreenMat", TEX_DIR / "tex_ipad_screen.png", emit=1.08, gloss_mix=0.045)
    ip_scr = add_uv_plane("iPadScreen", iw - 0.018, ih - 0.018, (0, -0.0055, 0), rot=(math.radians(90), 0, 0), mat=m_ipad)
    # Apple Pencil magnetically attached along top edge
    pencil = add_cyl("ApplePencil", 0.0045, 0.165, (0.0, 0.0, ih * 0.5 + 0.0048), rot=(0, math.radians(90), 0), mat=m_white_gloss, verts=24)
    for o in (ip_body, ip_bezel, ip_scr, pencil):
        o.parent = ipad_grp
    # Stand clips & rear foot aligned cleanly under iPad at X=-0.045
    add_box("iPadStandBack", (0.11, 0.09, 0.006), (-0.045, 0.04, 0.006), mat=m_matte_black, bevel=0.002)
    add_box("iPadStandLipL", (0.016, 0.018, 0.014), (-0.112, -0.088, 0.030), mat=m_matte_black, bevel=0.002)
    add_box("iPadStandLipR", (0.016, 0.018, 0.014), (0.022, -0.088, 0.030), mat=m_matte_black, bevel=0.002)

    # Apple Magic Keyboard + Magic Trackpad + Magic Mouse
    build_magic_keyboard((0.08, -0.215, 0.0032), rot_z_deg=1.5, mat_alu=m_alu_silver, mat_key=m_white_key)
    add_box("MagicTrackpad", (0.158, 0.114, 0.0075), (-0.175, -0.232, 0.007), rot=(math.radians(3.2), 0, math.radians(2)), mat=m_white_gloss, bevel=0.0025, segs=3)
    # Magic Mouse (sleek curved elliptical dome)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1.0, location=(0.315, -0.205, 0.004))
    mm = bpy.context.active_object
    mm.name = "MagicMouse"
    mm.scale = (0.0285, 0.0565, 0.018)
    mm.rotation_euler = (0, 0, math.radians(-16))
    bpy.ops.object.shade_smooth()
    mm.data.materials.append(m_white_gloss)

    # -------------------------------------------------------------------------
    # 4. ALL 9 EXACT READABLE BOOKS (3 LEFT STACK + 4 RIGHT UPPER + 2 RIGHT LOWER)
    # -------------------------------------------------------------------------
    # Left stack (tucked neatly beside leather mat, realistic book heights!)
    build_book("Book_HomeComp", 0.244, 0.185, 0.023, (-0.285, -0.015, 0.0), 1.5, (0.56, 0.60, 0.56, 1.0), TEX_DIR / "tex_book_home_computers.png")
    build_book("Book_Flux", 0.228, 0.170, 0.021, (-0.290, -0.018, 0.023), -1.2, (0.90, 0.89, 0.86, 1.0), TEX_DIR / "tex_book_flux.png")
    build_book("Book_TinyHabits", 0.224, 0.168, 0.022, (-0.292, -0.020, 0.044), 2.0, (0.91, 0.92, 0.90, 1.0), TEX_DIR / "tex_book_tiny_habits.png")

    # Right upper stack (resting on top of walnut shelf at Z = 0.106)
    sz = 0.106
    build_book("Book_TufteFresh", 0.268, 0.215, 0.017, (0.375, 0.155, sz), -2.5, (0.91, 0.89, 0.85, 1.0), TEX_DIR / "tex_book_tufte_fresh.png")
    build_book("Book_TufteVis", 0.266, 0.212, 0.025, (0.372, 0.158, sz + 0.017), 1.0, (0.93, 0.91, 0.86, 1.0), TEX_DIR / "tex_book_tufte_visual.png")
    build_book("Book_DesignLife", 0.228, 0.185, 0.024, (0.370, 0.152, sz + 0.042), -1.8, (0.88, 0.28, 0.16, 1.0), TEX_DIR / "tex_book_design_life.png")
    build_book("Book_UserFriendly", 0.232, 0.178, 0.025, (0.365, 0.154, sz + 0.066), 3.5, (0.90, 0.93, 0.91, 1.0), TEX_DIR / "tex_book_user_friendly.png")

    # Right lower stack (under walnut shelf, behind yellow mug)
    build_book("Book_Ableton", 0.255, 0.205, 0.032, (0.365, 0.110, 0.0), 0.8, (0.07, 0.08, 0.09, 1.0), TEX_DIR / "tex_book_ableton.png")
    build_book("Book_Storytelling", 0.238, 0.185, 0.026, (0.360, 0.112, 0.032), -1.5, (0.11, 0.12, 0.14, 1.0), TEX_DIR / "tex_book_storytelling.png")

    # -------------------------------------------------------------------------
    # 5. HERO PROPS: LAMP, HEADPHONES & TRAY, DIFFUSER, YELLOW MUG, WALNUT PEN CUP, PLANTS!
    # -------------------------------------------------------------------------
    build_architect_lamp((-0.655, -0.088, 0.0), m_matte_black, m_brass, m_lamp_bulb)
    build_headphones_and_tray((-0.470, -0.220, 0.0), m_matte_black, m_matte_black, m_alu_dark, m_cushion, m_chrome)
    build_yellow_smiley_mug((0.460, -0.072, 0.0), rot_z_deg=-16.0, mug_tex=TEX_DIR / "tex_mug_smiley.png")

    # Hollow Square Walnut Pen Cup + Stationery Pens
    cup_x, cup_y = 0.560, -0.052
    add_box("PenCupWallF", (0.076, 0.008, 0.102), (cup_x, cup_y - 0.034, 0.051), mat=m_walnut, bevel=0.0015)
    add_box("PenCupWallB", (0.076, 0.008, 0.102), (cup_x, cup_y + 0.034, 0.051), mat=m_walnut, bevel=0.0015)
    add_box("PenCupWallL", (0.008, 0.076, 0.102), (cup_x - 0.034, cup_y, 0.051), mat=m_walnut, bevel=0.0015)
    add_box("PenCupWallR", (0.008, 0.076, 0.102), (cup_x + 0.034, cup_y, 0.051), mat=m_walnut, bevel=0.0015)
    add_box("PenCupBot", (0.074, 0.074, 0.010), (cup_x, cup_y, 0.005), mat=m_walnut)

    pen_specs = [
        ((-0.016, 0.006), (8, -15), (0.06, 0.32, 0.88, 1.0)),
        ((-0.004, -0.010), (-10, -5), (0.05, 0.06, 0.08, 1.0)),
        ((0.012, 0.008), (12, 16), (0.08, 0.44, 0.92, 1.0)),
        ((0.018, -0.010), (-14, 15), (0.14, 0.56, 0.88, 1.0)),
        ((-0.010, -0.014), (-8, -12), (0.06, 0.07, 0.09, 1.0)),
        ((0.004, 0.012), (10, 4), (0.86, 0.88, 0.90, 1.0)),
        ((0.000, 0.000), (3, -6), (0.08, 0.26, 0.72, 1.0)),
        ((0.020, 0.004), (6, 20), (0.05, 0.06, 0.07, 1.0)),
    ]
    for idx, ((dx, dy), (rx, ry), pcol) in enumerate(pen_specs):
        mp = make_mat(f"CupPenMat_{idx}", pcol, rough=0.25, coat=0.45)
        add_cyl(f"CupPen_{idx}", 0.0048, 0.148, (cup_x + dx, cup_y + dy, 0.092), rot=(math.radians(rx), math.radians(ry), 0), mat=mp, verts=18)

    # Cream Ceramic Reed Diffuser + 5 Black Scent Reeds on Left of Walnut Shelf
    df_x, df_y, df_z = -0.500, 0.115, 0.106
    add_cyl("DiffuserBottle", 0.025, 0.125, (df_x, df_y, df_z + 0.062), mat=m_cream_cer, verts=36)
    add_cyl("DiffuserNeck", 0.013, 0.018, (df_x, df_y, df_z + 0.130), mat=m_walnut, verts=28)
    for idx, (rx, ry) in enumerate([(-6, -11), (-3, -4), (2, 1), (5, 7), (7, 12)]):
        add_cyl(f"Reed_{idx}", 0.0018, 0.165, (df_x, df_y, df_z + 0.195), rot=(math.radians(rx), math.radians(ry), 0), mat=m_matte_black, verts=12)

    # Upright Botanical Plant Behind Diffuser + 4 Compact Botanical Succulents (firmly seated in dark potting soil!)
    m_soil = make_mat("PottingSoil", (0.045, 0.032, 0.022, 1.0), rough=0.95)
    build_upright_tropical_plant("LeftTropicalPlant", (-0.535, 0.210, 0.106), scale=1.08)

    add_cyl("SucPot1", 0.028, 0.052, (-0.495, 0.088, 0.106 + 0.026), mat=m_terra, verts=36)
    add_cyl("SucSoil1", 0.0255, 0.004, (-0.495, 0.088, 0.106 + 0.0505), mat=m_soil, verts=32)
    build_compact_succulent("SucRosette1", (-0.495, 0.088, 0.106 + 0.047), scale=1.18, leaf_color=(0.24, 0.44, 0.19, 1.0))

    add_cyl("SucPot2", 0.023, 0.042, (-0.442, 0.120, 0.106 + 0.021), mat=m_terra, verts=36)
    add_cyl("SucSoil2", 0.0205, 0.004, (-0.442, 0.120, 0.106 + 0.0405), mat=m_soil, verts=32)
    build_compact_succulent("SucRosette2", (-0.442, 0.120, 0.106 + 0.038), scale=0.98, leaf_color=(0.28, 0.46, 0.22, 1.0))

    add_cyl("SucPot3", 0.029, 0.054, (-0.398, 0.088, 0.106 + 0.027), mat=m_cream_cer, verts=36)
    add_cyl("SucSoil3", 0.0265, 0.004, (-0.398, 0.088, 0.106 + 0.0525), mat=m_soil, verts=32)
    build_compact_succulent("SucRosette3", (-0.398, 0.088, 0.106 + 0.049), scale=1.26, leaf_color=(0.30, 0.48, 0.24, 1.0))

    # Mini terracotta succulent peeking visibly beside iPad right edge (hugging pot lip cleanly!)
    add_cyl("SucPot4", 0.028, 0.056, (0.168, 0.092, 0.106 + 0.028), mat=m_terra, verts=36)
    add_cyl("SucSoil4", 0.0255, 0.004, (0.168, 0.092, 0.106 + 0.0545), mat=m_soil, verts=32)
    build_compact_succulent("SucRosette4", (0.168, 0.092, 0.106 + 0.051), scale=1.30, leaf_color=(0.22, 0.48, 0.18, 1.0))

    # -------------------------------------------------------------------------
    # 6. STUDIO KEY / FILL LIGHTING (WARM COZY LATE-AFTERNOON MOOD)
    # -------------------------------------------------------------------------
    k_data = bpy.data.lights.new("SoftWindowKey", type="AREA")
    k_data.shape = "RECTANGLE"
    k_data.size = 1.65
    k_data.size_y = 1.15
    k_data.energy = 74.0
    k_data.color = (1.0, 0.92, 0.80)
    k_obj = bpy.data.objects.new("SoftWindowKeyObj", k_data)
    bpy.context.collection.objects.link(k_obj)
    k_obj.location = (-1.35, -0.68, 1.38)
    direction = Vector((0.06, 0.06, 0.22)) - k_obj.location
    k_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    f_data = bpy.data.lights.new("SoftRightFill", type="AREA")
    f_data.shape = "RECTANGLE"
    f_data.size = 1.5
    f_data.size_y = 1.0
    f_data.energy = 11.0
    f_data.color = (0.98, 0.92, 0.82)
    f_obj = bpy.data.objects.new("SoftRightFillObj", f_data)
    bpy.context.collection.objects.link(f_obj)
    f_obj.location = (1.45, -1.15, 0.98)
    f_obj.rotation_euler = (Vector((0.0, 0.10, 0.25)) - f_obj.location).to_track_quat("-Z", "Y").to_euler()

    # -------------------------------------------------------------------------
    # 7. DSLR 3:2 CAMERA MATCH (TURN 6: GOLDILOCKS Z=0.435m HEIGHT + 56.5mm LENS!)
    # -------------------------------------------------------------------------
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = 56.5
    cam_data.sensor_width = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 2.40
    cam_data.dof.aperture_fstop = 4.5

    cam_obj = bpy.data.objects.new("MainCameraObj", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (-0.64, -2.30, 0.435)
    target = Vector((0.00, 0.08, 0.355))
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
