"""
photo-to-blender/venice_blender_scene.py — Rainy Night Venetian Canal in Blender 5.3 Cycles Path Tracing

Turn 2+ Cinema-Grade Upgrade over WebGL2:
  - Clean stormy cobalt-indigo Venetian night sky for camera rays + vignaioli_night_2k.hdr IBL for wet reflections
  - High-contrast AgX filmic look: deep velvety twilight shadows vs. blazing molten 1950K Venetian amber lanterns
  - Ornate wrought-iron scrolled wall brackets + leaded hexagonal Venetian lantern cages (zero white box lamps!)
  - Real Poly Haven photogrammetry glTF props (wine_barrel_01, Lantern_01, outdoor_table_chair_set_01, potted_plant_01)
  - Physical Cycles canal water with anisotropic wind ripples + crisp concentric Voronoi raindrop splash rings
  - Mirror wet rainwater puddles on realistically scaled cobblestones & foreground Istrian canal landing steps
  - Sculpted arched Romanesque/Venetian palazzo windows with warm curtained interior rooms & damp mossy waterlines
  - Hero glossy-black Venetian Gondola positioned so its gleaming 6-prong steel Ferro da Prua, brass cavalli,
    tufted burgundy velvet seat & warm bow lantern command the left foreground, tied with an 18-point catenary hemp rope
  - Clean single-scatter Cycles volumetric night rain mist + subtle falling rain streaks + compositor Fog Glow
"""

import argparse
import math
import random
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

BASE_DIR = Path(__file__).resolve().parent
VENICE_ASSETS = BASE_DIR.parent / "scene-stress-test" / "assets"


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--device", choices=["GPU", "CPU"], default="GPU")
    parser.add_argument("--save-blend", default="")
    return parser.parse_args(argv)


# =============================================================================
# CYCLES ONEAPI & COMPOSITOR SETUP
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
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 0  # Clean, fast single-scatter volumetric halos!
    if hasattr(scene.cycles, "volume_step_rate"):
        scene.cycles.volume_step_rate = 3.5
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.sample_clamp_direct = 14.0
    scene.cycles.sample_clamp_indirect = 5.0

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = -0.38
    scene.view_settings.gamma = 1.0

    # Cinema-lens Fog Glow halation around warm Venetian amber lanterns
    try:
        scene.use_nodes = True
        cnt = scene.node_tree
        if cnt is not None:
            rl = cnt.nodes.get("Render Layers")
            comp = cnt.nodes.get("Composite")
            if rl and comp:
                glare = cnt.nodes.new("CompositorNodeGlare")
                glare.glare_type = "FOG_GLOW"
                glare.quality = "HIGH"
                if hasattr(glare, "threshold"):
                    glare.threshold = 1.15
                if hasattr(glare, "size"):
                    glare.size = 8
                if hasattr(glare, "mix"):
                    glare.mix = -0.62
                cnt.links.new(rl.outputs["Image"], glare.inputs["Image"])
                cnt.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass
    return scene


def setup_venice_night_world(scene):
    """Stormy deep cobalt Venetian twilight rain-cloud sky for camera + vignaioli_night_2k.hdr IBL for reflections."""
    world = bpy.data.worlds.new("VeniceNightWorld")
    scene.world = world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")

    # Separate Camera Sky vs. Reflection/Diffuse IBL via Light Path -> ZERO unwanted baked HDRI streetlamps!
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Dramatic stormy nocturnal Venetian cobalt-indigo sky with delicate moonlit raincloud variation!
    cloud_n = nt.nodes.new("ShaderNodeTexNoise")
    cloud_n.inputs["Scale"].default_value = 3.8
    cloud_n.inputs["Detail"].default_value = 6.0
    cloud_n.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Generated"], cloud_n.inputs["Vector"])

    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    sky_ramp.color_ramp.elements[0].position = 0.0
    sky_ramp.color_ramp.elements[0].color = (0.012, 0.026, 0.068, 1.0)
    el1 = sky_ramp.color_ramp.elements.new(0.18)
    el1.color = (0.028, 0.058, 0.145, 1.0)
    sky_ramp.color_ramp.elements[2].position = 0.52
    sky_ramp.color_ramp.elements[2].color = (0.008, 0.018, 0.052, 1.0)
    nt.links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])

    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.blend_type = "MULTIPLY"
    c_mix.inputs["Factor"].default_value = 0.36
    nt.links.new(sky_ramp.outputs["Color"], c_mix.inputs[6])
    nt.links.new(cloud_n.outputs["Fac"], c_mix.inputs[7])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.05
    nt.links.new(c_mix.outputs[2], bg_cam.inputs["Color"])

    # IBL shader for lighting & wet surface reflections (using real vignaioli_night_2k.hdr tinted deep nocturnal blue!)
    bg_ibl = nt.nodes.new("ShaderNodeBackground")
    hdr_path = VENICE_ASSETS / "hdri" / "vignaioli_night_2k.hdr"
    if hdr_path.exists():
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(245.0))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdr_path), check_existing=True)
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        tint_m = nt.nodes.new("ShaderNodeMix")
        tint_m.data_type = "RGBA"
        tint_m.blend_type = "MULTIPLY"
        tint_m.inputs["Factor"].default_value = 1.0
        tint_m.inputs[7].default_value = (0.28, 0.45, 0.85, 1.0)
        nt.links.new(env.outputs["Color"], tint_m.inputs[6])
        nt.links.new(tint_m.outputs[2], bg_ibl.inputs["Color"])
        bg_ibl.inputs["Strength"].default_value = 0.55
    else:
        nt.links.new(c_mix.outputs[2], bg_ibl.inputs["Color"])
        bg_ibl.inputs["Strength"].default_value = 0.55

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


# =============================================================================
# PHYSICAL WET-NIGHT VENICE SHADERS
# =============================================================================
def set_input(bsdf, names, val):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def make_mat(name, color=(0.5, 0.5, 0.5, 1.0), rough=0.45, metal=0.0, coat=0.0, coat_rough=0.08, spec=0.45, emit=0.0, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", rough)
    set_input(bsdf, "Metallic", metal)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)
    set_input(bsdf, ["Specular IOR Level", "Specular"], spec)
    if sheen > 0:
        set_input(bsdf, ["Sheen Weight", "Sheen"], sheen)
    if emit > 0:
        set_input(bsdf, ["Emission Color", "Emission"], color)
        set_input(bsdf, "Emission Strength", emit)
    return m


def make_wet_pbr_mat(name, folder, tint=(1.0, 1.0, 1.0, 1.0), uv_scale=(0.35, 0.35, 0.35),
                     rough_mult=0.52, normal_str=0.90, coat=0.62, coat_rough=0.08, puddles=False, mossy_waterline=False):
    """2K Poly Haven Venetian textures + rainwater puddles + optional green-algae canal waterline darkening!"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = uv_scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tdir = VENICE_ASSETS / "textures" / folder
    diff_f = tdir / "diff.jpg"
    nor_f = tdir / "nor_gl.jpg"
    rough_f = tdir / "rough.jpg"

    base_col_out = None
    if diff_f.exists():
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(str(diff_f), check_existing=True)
        td.projection = "BOX"
        td.projection_blend = 0.22
        nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MULTIPLY"
        mix_t.inputs["Factor"].default_value = 1.0
        mix_t.inputs[7].default_value = tint
        nt.links.new(td.outputs["Color"], mix_t.inputs[6])
        base_col_out = mix_t.outputs[2]
    else:
        set_input(bsdf, "Base Color", tint)

    if mossy_waterline and base_col_out:
        # World-Z damp dark-green algae stain from canal waterline Z=0.0 up to Z=0.85!
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Position"], sep_z.inputs["Vector"])
        m_ramp = nt.nodes.new("ShaderNodeValToRGB")
        m_ramp.color_ramp.elements[0].position = 0.05
        m_ramp.color_ramp.elements[0].color = (0.04, 0.10, 0.04, 1.0)
        m_ramp.color_ramp.elements[1].position = 0.88
        m_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(sep_z.outputs["Z"], m_ramp.inputs["Fac"])
        moss_mix = nt.nodes.new("ShaderNodeMix")
        moss_mix.data_type = "RGBA"
        moss_mix.blend_type = "MULTIPLY"
        moss_mix.inputs["Factor"].default_value = 0.82
        nt.links.new(base_col_out, moss_mix.inputs[6])
        nt.links.new(m_ramp.outputs["Color"], moss_mix.inputs[7])
        base_col_out = moss_mix.outputs[2]

    rough_out = None
    if rough_f.exists():
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(str(rough_f), check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        tr.projection = "BOX"
        tr.projection_blend = 0.22
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        mul_r = nt.nodes.new("ShaderNodeMath")
        mul_r.operation = "MULTIPLY"
        mul_r.use_clamp = True
        mul_r.inputs[1].default_value = rough_mult
        nt.links.new(tr.outputs["Color"], mul_r.inputs[0])
        rough_out = mul_r.outputs["Value"]

    norm_out = None
    nmap = None
    if nor_f.exists():
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(str(nor_f), check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        tn.projection = "BOX"
        tn.projection_blend = 0.22
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_str
        nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
        norm_out = nmap.outputs["Normal"]

    if puddles:
        # Dramatic wet Venetian rainwater puddles catching golden streetlamp streaks!
        p_noi = nt.nodes.new("ShaderNodeTexNoise")
        p_noi.inputs["Scale"].default_value = 0.72
        p_noi.inputs["Detail"].default_value = 5.0
        p_noi.inputs["Roughness"].default_value = 0.55
        nt.links.new(tc.outputs["Object"], p_noi.inputs["Vector"])

        p_ramp = nt.nodes.new("ShaderNodeValToRGB")
        p_ramp.color_ramp.elements[0].position = 0.41
        p_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        p_ramp.color_ramp.elements[1].position = 0.54
        p_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(p_noi.outputs["Fac"], p_ramp.inputs["Fac"])

        if base_col_out:
            dark_mix = nt.nodes.new("ShaderNodeMix")
            dark_mix.data_type = "RGBA"
            dark_mix.blend_type = "MULTIPLY"
            dark_mix.inputs[7].default_value = (0.36, 0.38, 0.42, 1.0)
            nt.links.new(p_ramp.outputs["Color"], dark_mix.inputs["Factor"])
            nt.links.new(base_col_out, dark_mix.inputs[6])
            nt.links.new(dark_mix.outputs[2], bsdf.inputs["Base Color"])

        if rough_out:
            r_mix = nt.nodes.new("ShaderNodeMix")
            r_mix.data_type = "FLOAT"
            r_mix.inputs[3].default_value = 0.012
            nt.links.new(p_ramp.outputs["Color"], r_mix.inputs["Factor"])
            nt.links.new(rough_out, r_mix.inputs[2])
            nt.links.new(r_mix.outputs[0], bsdf.inputs["Roughness"])
        else:
            set_input(bsdf, "Roughness", 0.12)

        if norm_out and nmap:
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            nt.links.new(p_ramp.outputs["Color"], inv.inputs[1])
            n_scale = nt.nodes.new("ShaderNodeMath")
            n_scale.operation = "MULTIPLY"
            n_scale.inputs[1].default_value = normal_str
            nt.links.new(inv.outputs["Value"], n_scale.inputs[0])
            nt.links.new(n_scale.outputs["Value"], nmap.inputs["Strength"])
            nt.links.new(norm_out, bsdf.inputs["Normal"])

        set_input(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
        set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.014)
        set_input(bsdf, ["Specular IOR Level", "Specular"], 0.68)
    else:
        if base_col_out:
            nt.links.new(base_col_out, bsdf.inputs["Base Color"])
        if rough_out:
            nt.links.new(rough_out, bsdf.inputs["Roughness"])
        else:
            set_input(bsdf, "Roughness", 0.45 * rough_mult)
        if norm_out:
            nt.links.new(norm_out, bsdf.inputs["Normal"])
        set_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
        set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_rough)

    return m


def make_canal_water_mat():
    """Physical Cycles Venetian canal water: deep dark mirror + anisotropic swell + crisp concentric raindrop splash rings!"""
    m = bpy.data.materials.new("VeniceCanalWater")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    set_input(bsdf, "Base Color", (0.002, 0.009, 0.011, 1.0))
    set_input(bsdf, "Roughness", 0.012)
    set_input(bsdf, "IOR", 1.333)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.78)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.006)

    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Layer 1: Anisotropic cross-canal ripples (stretches golden lantern reflections into shimmering liquid vertical ribbons!)
    mp_aniso = nt.nodes.new("ShaderNodeMapping")
    mp_aniso.inputs["Scale"].default_value = (1.15, 4.4, 1.0)
    nt.links.new(geom.outputs["Position"], mp_aniso.inputs["Vector"])

    swell = nt.nodes.new("ShaderNodeTexNoise")
    swell.inputs["Scale"].default_value = 0.62
    swell.inputs["Detail"].default_value = 5.0
    swell.inputs["Roughness"].default_value = 0.48
    nt.links.new(mp_aniso.outputs["Vector"], swell.inputs["Vector"])

    # Layer 2: Fine shimmering wind capillary waves
    cap = nt.nodes.new("ShaderNodeTexNoise")
    cap.inputs["Scale"].default_value = 3.8
    cap.inputs["Detail"].default_value = 6.0
    nt.links.new(mp_aniso.outputs["Vector"], cap.inputs["Vector"])

    # Layer 3: Crisp Multi-Scale Concentric Raindrop Splash Ripples (in true World Coordinates!)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 2.15
    vor.inputs["Randomness"].default_value = 0.94
    nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])

    m_freq = nt.nodes.new("ShaderNodeMath")
    m_freq.operation = "MULTIPLY"
    m_freq.inputs[1].default_value = 44.0
    nt.links.new(vor.outputs["Distance"], m_freq.inputs[0])

    m_sin = nt.nodes.new("ShaderNodeMath")
    m_sin.operation = "SINE"
    nt.links.new(m_freq.outputs["Value"], m_sin.inputs[0])

    env_ramp = nt.nodes.new("ShaderNodeValToRGB")
    env_ramp.color_ramp.elements[0].position = 0.0
    env_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    env_ramp.color_ramp.elements[1].position = 0.40
    env_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], env_ramp.inputs["Fac"])

    m_ring = nt.nodes.new("ShaderNodeMath")
    m_ring.operation = "MULTIPLY"
    nt.links.new(m_sin.outputs["Value"], m_ring.inputs[0])
    nt.links.new(env_ramp.outputs["Color"], m_ring.inputs[1])

    # Chained Bump nodes: painterly shimmering golden water ribbons + crisp raindrop splash rings!
    b1 = nt.nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value = 0.24
    b1.inputs["Distance"].default_value = 0.08
    nt.links.new(swell.outputs["Fac"], b1.inputs["Height"])

    b2 = nt.nodes.new("ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.21
    b2.inputs["Distance"].default_value = 0.030
    nt.links.new(cap.outputs["Fac"], b2.inputs["Height"])
    nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])

    b3 = nt.nodes.new("ShaderNodeBump")
    b3.inputs["Strength"].default_value = 0.54
    b3.inputs["Distance"].default_value = 0.036
    nt.links.new(m_ring.outputs["Value"], b3.inputs["Height"])
    nt.links.new(b2.outputs["Normal"], b3.inputs["Normal"])

    nt.links.new(b3.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_warm_window_mat():
    """Realistic candlelit Venetian room window with subtle draped curtain & cozy muted amber interior gradient."""
    m = bpy.data.materials.new("WarmVeniceWindow")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noi = nt.nodes.new("ShaderNodeTexNoise")
    noi.inputs["Scale"].default_value = 5.5
    noi.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noi.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.36, 0.08, 0.01, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (1.0, 0.26, 0.03, 1.0)
    nt.links.new(noi.outputs["Fac"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, "Emission Strength", 0.92)
    set_input(bsdf, "Roughness", 0.08)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    return m


def make_fiery_lantern_glass_mat():
    """AgX-safe Venetian amber lantern glass: blazing molten gold core fading to rich deep fiery orange edges!"""
    m = bpy.data.materials.new("WarmLanternAmber")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 3.1

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.0, 0.28, 0.015, 1.0)  # molten amber core
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (1.0, 0.08, 0.004, 1.0)  # deep fiery Venetian orange edge
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def make_louvered_shutter_mat():
    """Wet dark Venetian green-ebony wooden shutters with crisp procedural horizontal louver slats!"""
    m = bpy.data.materials.new("WetDarkShutter")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.wave_profile = "SAW"
    wave.inputs["Scale"].default_value = 18.0
    wave.inputs["Distortion"].default_value = 0.15
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.12
    ramp.color_ramp.elements[0].color = (0.012, 0.018, 0.012, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.042, 0.056, 0.038, 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.014
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    set_input(bsdf, "Roughness", 0.36)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.65)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.12)
    return m


def make_striped_palo_mat(name, col_a, col_b):
    """Weathered helical-striped Venetian mooring pole (palo da casada) with wet algae waterline."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 2.6
    wave.inputs["Distortion"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = col_a
    ramp.color_ramp.elements[1].position = 0.52
    ramp.color_ramp.elements[1].color = col_b
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

    noi = nt.nodes.new("ShaderNodeTexNoise")
    noi.inputs["Scale"].default_value = 18.0
    noi.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noi.inputs["Vector"])

    # Darken waterline algae near Z=0..0.55
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_z.inputs["Vector"])
    alg_r = nt.nodes.new("ShaderNodeValToRGB")
    alg_r.color_ramp.elements[0].position = 0.02
    alg_r.color_ramp.elements[0].color = (0.05, 0.12, 0.05, 1.0)
    alg_r.color_ramp.elements[1].position = 0.65
    alg_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep_z.outputs["Z"], alg_r.inputs["Fac"])

    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "RGBA"
    mix_w.blend_type = "MULTIPLY"
    mix_w.inputs["Factor"].default_value = 0.40
    nt.links.new(ramp.outputs["Color"], mix_w.inputs[6])
    nt.links.new(noi.outputs["Fac"], mix_w.inputs[7])

    mix_a = nt.nodes.new("ShaderNodeMix")
    mix_a.data_type = "RGBA"
    mix_a.blend_type = "MULTIPLY"
    mix_a.inputs["Factor"].default_value = 0.85
    nt.links.new(mix_w.outputs[2], mix_a.inputs[6])
    nt.links.new(alg_r.outputs["Color"], mix_a.inputs[7])
    nt.links.new(mix_a.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(noi.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    set_input(bsdf, "Roughness", 0.34)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.72)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.12)
    return m


# =============================================================================
# GEOMETRY PRIMITIVES & GLTF LOADER
# =============================================================================
def add_box(name, size, loc, rot=(0, 0, 0), mat=None, bevel=0.0, segs=2):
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


def add_cyl(name, r, h, loc, rot=(0, 0, 0), mat=None, verts=32, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if smooth:
        bpy.ops.object.shade_smooth()
    if mat:
        obj.data.materials.append(mat)
    return obj


def sweep_tube(name, pts, radii, mat, ring_n=10):
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        side = t.cross(up).normalized()
        nrm = side.cross(t).normalized()
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ring = [bm.verts.new(p + side * (r * math.cos(2 * math.pi * j / ring_n)) + nrm * (r * math.sin(2 * math.pi * j / ring_n))) for j in range(ring_n)]
        rings.append(ring)
    for i in range(n - 1):
        for j in range(ring_n):
            jn = (j + 1) % ring_n
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    return obj


def import_gltf_model(name: str, gltf_path: Path, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=1.0, make_wet=True):
    if not gltf_path.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_path))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    roots = [o for o in imported if o.parent is None]
    for o in roots:
        o.parent = root
    if make_wet:
        for o in imported:
            if o.type == "MESH":
                for slot in o.material_slots:
                    if slot.material and slot.material.use_nodes:
                        bsdf = slot.material.node_tree.nodes.get("Principled BSDF")
                        if bsdf:
                            set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.72)
                            set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.10)
    root.location = loc
    root.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    root.scale = (scale, scale, scale)
    return root


def add_point_light(name, loc, energy, color=(1.0, 0.36, 0.05), radius=0.07, glossy_vis=True):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name + "_obj", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = loc
    if not glossy_vis:
        lo.visible_glossy = False
    return lo


# =============================================================================
# ORNATE WROUGHT-IRON VENETIAN WALL LANTERN (SCROLLED BRACKET + LEADED HEX CAGE!)
# =============================================================================
def build_venetian_wall_lantern(idx, side, ly, lz, mat_iron, mat_glow, energy):
    x_wall = side * 5.95
    lx = side * 5.18
    grp = bpy.data.objects.new(f"VenetianWallLantern_{idx}", None)
    bpy.context.collection.objects.link(grp)

    # Ornate wall backplate & double S-scrolled wrought-iron bracket!
    plate = add_box(f"LPlate_{idx}", (0.06, 0.16, 0.58), (x_wall - side * 0.03, ly, lz - 0.18), mat=mat_iron, bevel=0.01)
    arm_top = sweep_tube(f"LArmTop_{idx}", [
        Vector((x_wall, ly, lz + 0.06)),
        Vector((x_wall - side * 0.35, ly, lz + 0.16)),
        Vector((x_wall - side * 0.65, ly, lz + 0.28)),
        Vector((lx, ly, lz + 0.24)),
    ], [0.026, 0.022, 0.020, 0.018], mat_iron, ring_n=8)
    arm_scroll = sweep_tube(f"LArmScroll_{idx}", [
        Vector((x_wall, ly, lz - 0.42)),
        Vector((x_wall - side * 0.28, ly, lz - 0.22)),
        Vector((x_wall - side * 0.48, ly, lz + 0.05)),
        Vector((x_wall - side * 0.62, ly, lz + 0.22)),
    ], [0.022, 0.018, 0.016, 0.014], mat_iron, ring_n=8)
    for o in (plate, arm_top, arm_scroll):
        o.parent = grp

    # Tapered Hexagonal Venetian Lantern Cage (visible_shadow=False so inner 1950K light bursts 360 deg!)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.14, radius2=0.22, depth=0.38, location=(lx, ly, lz - 0.05))
    glass = bpy.context.active_object
    glass.name = f"LGlass_{idx}"
    glass.data.materials.append(mat_glow)
    glass.visible_shadow = False
    glass.parent = grp

    # Stepped ornate wrought-iron cupola hood + spire finial + base drop finial!
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.28, radius2=0.06, depth=0.18, location=(lx, ly, lz + 0.23))
    hood = bpy.context.active_object
    hood.name = f"LHood_{idx}"
    hood.data.materials.append(mat_iron)
    hood.parent = grp

    spire = add_cyl(f"LSpire_{idx}", 0.022, 0.14, (lx, ly, lz + 0.36), mat=mat_iron, verts=12)
    base_cap = add_cyl(f"LBase_{idx}", 0.14, 0.06, (lx, ly, lz - 0.26), mat=mat_iron, verts=6, smooth=False)
    drop = add_cyl(f"LDrop_{idx}", 0.024, 0.12, (lx, ly, lz - 0.34), mat=mat_iron, verts=12)
    for o in (spire, base_cap, drop):
        o.parent = grp

    # 6 dark wrought-iron vertical cage ribs framing the glowing amber glass!
    for k in range(6):
        ang = k * (math.pi / 3.0)
        p_bot = Vector((lx + 0.145 * math.cos(ang), ly + 0.145 * math.sin(ang), lz - 0.24))
        p_top = Vector((lx + 0.225 * math.cos(ang), ly + 0.225 * math.sin(ang), lz + 0.14))
        rib = sweep_tube(f"LRib_{idx}_{k}", [p_bot, p_top], 0.011, mat_iron, ring_n=6)
        rib.visible_shadow = False
        rib.parent = grp

    # Rich 1900K Venetian sodium-amber light casting molten golden reflections onto walls, puddles & canal!
    add_point_light(f"StreetLight_{idx}", (lx - side * 0.04, ly, lz - 0.06), energy=energy, color=(1.0, 0.30, 0.03), radius=0.09, glossy_vis=True)
    return grp


# =============================================================================
# HERO COMPONENT 1: SCULPTED GLOSSY-BLACK VENETIAN GONDOLA + FERRO DA PRUA
# =============================================================================
def build_venetian_gondola(name, loc, rot_z_deg, mat_hull, mat_steel, mat_brass, mat_velvet, mat_wood, mat_glow):
    grp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc
    grp.rotation_euler = (0, 0, math.radians(rot_z_deg))

    # 1. Sleek sculpted banana-curve Venetian gondola hull (length ~7.5m, beam ~1.36m)
    bm = bmesh.new()
    n_len = 30
    n_prof = 14
    rings = []
    for i in range(n_len + 1):
        t = -1.0 + 2.0 * (i / n_len)  # -1 stern, +1 bow
        y = t * 3.75
        beam = 0.70 * max(0.025, (1.0 - t * t) ** 0.68)
        sheer_z = 0.04 + 0.62 * (abs(t) ** 2.60) + (0.16 * max(0.0, t) ** 3.0)
        keel_z = -0.14 + 0.44 * (abs(t) ** 2.85)
        depth = max(0.08, 0.44 * (1.0 - 0.62 * (t * t)))

        ring = []
        for j in range(n_prof):
            u = -1.0 + 2.0 * (j / (n_prof - 1))
            x = u * beam * (0.68 + 0.32 * abs(u))
            z = keel_z + depth * (abs(u) ** 1.55)
            if abs(u) > 0.85:
                z = sheer_z + 0.29 * (1.0 - 0.35 * (t * t))
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(n_len):
        for j in range(n_prof - 1):
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]))

    hull_mesh = bpy.data.meshes.new(f"{name}_HullMesh")
    bm.to_mesh(hull_mesh)
    bm.free()
    hull_obj = bpy.data.objects.new(f"{name}_Hull", hull_mesh)
    bpy.context.collection.objects.link(hull_obj)
    for p in hull_obj.data.polygons:
        p.use_smooth = True
    sol = hull_obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.045
    hull_obj.data.materials.append(mat_hull)
    hull_obj.parent = grp

    # Curved lacquered decks + varnished wood floorboard + wooden gunwale trim
    deck_f = add_box(f"{name}_DeckF", (0.76, 1.50, 0.035), (0, 2.20, 0.45), rot=(math.radians(9.0), 0, 0), mat=mat_hull, bevel=0.01)
    deck_b = add_box(f"{name}_DeckB", (0.72, 1.40, 0.035), (0, -2.15, 0.43), rot=(math.radians(-8.5), 0, 0), mat=mat_hull, bevel=0.01)
    floor_b = add_box(f"{name}_Floor", (0.94, 2.55, 0.03), (0, 0.0, 0.04), mat=mat_wood)
    for o in (deck_f, deck_b, floor_b):
        o.parent = grp

    # 2. Sculpted Plush Burgundy-Velvet Passenger Throne + Gold Trim + Brass Seahorse Cavalli!
    seat_frame = add_box(f"{name}_SeatFrame", (0.94, 0.68, 0.14), (0, -0.30, 0.12), mat=mat_hull, bevel=0.02, segs=3)
    seat_cush = add_box(f"{name}_SeatCush", (0.86, 0.58, 0.18), (0, -0.28, 0.24), mat=mat_velvet, bevel=0.06, segs=4)
    seat_back = add_box(f"{name}_SeatBack", (0.88, 0.16, 0.48), (0, -0.60, 0.48), rot=(math.radians(-12), 0, 0), mat=mat_velvet, bevel=0.05, segs=4)
    gold_trim = add_box(f"{name}_GoldTrim", (0.90, 0.06, 0.045), (0, -0.58, 0.72), mat=mat_brass, bevel=0.01)
    bolster_l = add_cyl(f"{name}_BolsterL", 0.075, 0.54, (-0.42, -0.30, 0.36), rot=(math.radians(90), 0, 0), mat=mat_velvet, verts=20)
    bolster_r = add_cyl(f"{name}_BolsterR", 0.075, 0.54, (0.42, -0.30, 0.36), rot=(math.radians(90), 0, 0), mat=mat_velvet, verts=20)
    for side in (-1, 1):
        c_pts = [
            Vector((side * 0.48, 0.04, 0.36)),
            Vector((side * 0.51, 0.16, 0.48)),
            Vector((side * 0.49, 0.08, 0.59)),
            Vector((side * 0.46, -0.04, 0.52)),
        ]
        cav = sweep_tube(f"{name}_Cavallo_{side}", c_pts, [0.022, 0.026, 0.022, 0.016], mat_brass, ring_n=10)
        cav.parent = grp
    for o in (seat_frame, seat_cush, seat_back, gold_trim, bolster_l, bolster_r):
        o.parent = grp

    # 3. Gleaming Hammered Steel 6-Prong Ferro da Prua (Iconic Venetian Bow Ornament!)
    ferro_spine = [
        Vector((0, 3.55, 0.68)),
        Vector((0, 3.82, 0.98)),
        Vector((0, 3.92, 1.36)),
        Vector((0, 3.78, 1.66)),
        Vector((0, 3.52, 1.78)),
    ]
    f_main = sweep_tube(f"{name}_FerroSpine", ferro_spine, [0.030, 0.028, 0.030, 0.034, 0.020], mat_steel, ring_n=10)
    f_main.parent = grp
    crest = add_box(f"{name}_FerroCrest", (0.018, 0.38, 0.28), (0, 3.64, 1.60), rot=(math.radians(18), 0, 0), mat=mat_steel, bevel=0.005)
    crest.parent = grp
    for p_idx in range(6):
        pz = 0.94 + p_idx * 0.088
        py = 3.86 + 0.04 * math.sin(p_idx * 0.55)
        prong = add_box(f"{name}_FerroProng_{p_idx}", (0.014, 0.22, 0.036), (0, py + 0.09, pz), rot=(math.radians(-6), 0, 0), mat=mat_steel, bevel=0.003)
        prong.parent = grp
    back_prong = add_box(f"{name}_FerroGiudecca", (0.014, 0.17, 0.042), (0, 3.72, 1.14), mat=mat_steel, bevel=0.003)
    back_prong.parent = grp

    # 4. Ornate Brass Gondola Bow Lantern casting warm golden firelight on the lacquered hull & water!
    l_post = add_cyl(f"{name}_LanternPost", 0.015, 0.40, (0.28, 2.70, 0.64), mat=mat_brass, verts=16)
    l_globe = add_cyl(f"{name}_LanternGlass", 0.062, 0.15, (0.28, 2.70, 0.89), mat=mat_glow, verts=6, smooth=False)
    l_globe.visible_shadow = False
    l_cap = add_cyl(f"{name}_LanternCap", 0.085, 0.045, (0.28, 2.70, 0.98), mat=mat_brass, verts=6, smooth=False)
    for o in (l_post, l_globe, l_cap):
        o.parent = grp

    ang_r = math.radians(rot_z_deg)
    lx = loc[0] + 0.28 * math.cos(ang_r) - 2.70 * math.sin(ang_r)
    ly = loc[1] + 0.28 * math.sin(ang_r) + 2.70 * math.cos(ang_r)
    add_point_light(f"{name}_BowLight", (lx, ly, loc[2] + 0.90), energy=195.0, color=(1.0, 0.36, 0.04), radius=0.06, glossy_vis=True)
    return grp


# =============================================================================
# HERO COMPONENT 2: ARCHED ISTRIAN-STONE VENETIAN FOOTBRIDGE (PONTE)
# =============================================================================
def build_venice_bridge(y_center, mat_stone, mat_trim, mat_iron, mat_glow):
    grp = bpy.data.objects.new("VeniceBridge", None)
    bpy.context.collection.objects.link(grp)
    grp.location = (0.0, y_center, 0.0)

    half_span = 4.65
    bridge_d = 3.50
    n_seg = 30

    bm = bmesh.new()
    for i in range(n_seg):
        t0 = -1.0 + 2.0 * (i / n_seg)
        t1 = -1.0 + 2.0 * ((i + 1) / n_seg)
        x0, x1 = t0 * half_span, t1 * half_span
        z_arch0 = 0.25 + 3.05 * math.sqrt(max(0.0, 1.0 - (t0 * 0.96) ** 2))
        z_arch1 = 0.25 + 3.05 * math.sqrt(max(0.0, 1.0 - (t1 * 0.96) ** 2))
        z_top0 = 1.65 + 2.25 * math.cos(t0 * math.pi * 0.48)
        z_top1 = 1.65 + 2.25 * math.cos(t1 * math.pi * 0.48)

        y0, y1 = -bridge_d * 0.5, bridge_d * 0.5
        v0 = bm.verts.new((x0, y0, z_arch0))
        v1 = bm.verts.new((x1, y0, z_arch1))
        v2 = bm.verts.new((x1, y0, z_top1))
        v3 = bm.verts.new((x0, y0, z_top0))
        v4 = bm.verts.new((x0, y1, z_arch0))
        v5 = bm.verts.new((x1, y1, z_arch1))
        v6 = bm.verts.new((x1, y1, z_top1))
        v7 = bm.verts.new((x0, y1, z_top0))
        bm.faces.new((v0, v1, v2, v3))
        bm.faces.new((v5, v4, v7, v6))
        bm.faces.new((v3, v2, v6, v7))
        bm.faces.new((v4, v5, v1, v0))

    bmesh_data = bpy.data.meshes.new("BridgeArchMesh")
    bm.to_mesh(bmesh_data)
    bm.free()
    arch_obj = bpy.data.objects.new("BridgeArch", bmesh_data)
    bpy.context.collection.objects.link(arch_obj)
    arch_obj.data.materials.append(mat_stone)
    arch_obj.parent = grp

    for i in range(n_seg):
        tm = -1.0 + 2.0 * ((i + 0.5) / n_seg)
        xm = tm * half_span
        zm_arch = 0.25 + 3.05 * math.sqrt(max(0.0, 1.0 - (tm * 0.96) ** 2))
        zm_top = 1.65 + 2.25 * math.cos(tm * math.pi * 0.48)
        slope = -2.25 * (math.pi * 0.48 / half_span) * math.sin(tm * math.pi * 0.48)
        rot_y = -math.atan(slope)
        for ys in (-bridge_d * 0.5 + 0.14, bridge_d * 0.5 - 0.14):
            p_seg = add_box(f"BridgeParapet_{i}_{ys:.1f}", (0.35, 0.26, 0.74), (xm, ys, zm_top + 0.35), rot=(0, rot_y, 0), mat=mat_stone, bevel=0.015)
            p_cap = add_box(f"BridgeCap_{i}_{ys:.1f}", (0.37, 0.34, 0.11), (xm, ys, zm_top + 0.74), rot=(0, rot_y, 0), mat=mat_trim, bevel=0.015)
            p_seg.parent = grp
            p_cap.parent = grp
        v_rot = math.atan2(-3.05 * tm * 0.96 / max(0.18, math.sqrt(max(0.01, 1.0 - (tm * 0.96) ** 2))), half_span)
        vous = add_box(f"BridgeVoussoir_{i}", (0.34, 0.14, 0.25), (xm, -bridge_d * 0.5 - 0.02, zm_arch + 0.08), rot=(0, -v_rot, 0), mat=mat_trim, bevel=0.012)
        vous.parent = grp

    # Ornate Iron Lamp Post crowning the bridge apex with glowing warm hexagonal Venetian lantern!
    post_z = 3.90 + 0.78
    b_post = add_cyl("BridgeLampPost", 0.044, 1.55, (0.0, -bridge_d * 0.5 + 0.14, post_z + 0.77), mat=mat_iron, verts=16)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.13, radius2=0.20, depth=0.34, location=(0.0, -bridge_d * 0.5 + 0.14, post_z + 1.70))
    b_globe = bpy.context.active_object
    b_globe.name = "BridgeLampGlobe"
    b_globe.data.materials.append(mat_glow)
    b_globe.visible_shadow = False
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.25, radius2=0.05, depth=0.16, location=(0.0, -bridge_d * 0.5 + 0.14, post_z + 1.94))
    b_cap = bpy.context.active_object
    b_cap.name = "BridgeLampCap"
    b_cap.data.materials.append(mat_iron)
    for o in (b_post, b_globe, b_cap):
        o.parent = grp

    add_point_light("BridgeCrownLight", (0.0, y_center - bridge_d * 0.5 + 0.14, post_z + 1.72), energy=640.0, color=(1.0, 0.36, 0.04), radius=0.09, glossy_vis=True)
    # Subtle warm bounce under bridge arch illuminating stone vault soffit!
    add_point_light("BridgeArchUnderLight", (0.0, y_center, 2.35), energy=145.0, color=(1.0, 0.42, 0.08), radius=0.35, glossy_vis=False)
    return grp


# =============================================================================
# HERO COMPONENT 3: VENETIAN PALAZZO FACADES (ARCHED WINDOWS + BALCONIES!)
# =============================================================================
def build_palazzo_row(side, mat_plasters, mat_stone, mat_shutter, mat_glass_dark, mat_glass_warm, mat_iron, rng):
    x_face = side * 5.95
    y_cursor = -12.0
    widths = [7.4, 8.2, 7.8, 8.6, 8.4, 9.2]
    heights = [13.4, 12.0, 14.0, 12.6, 14.2, 12.8]

    for b_idx, (bw, bh) in enumerate(zip(widths, heights)):
        yc = y_cursor + bw * 0.5
        mat_wall = mat_plasters[(b_idx + (0 if side < 0 else 2)) % len(mat_plasters)]

        add_box(f"Palazzo_{side}_{b_idx}", (4.2, bw - 0.08, bh), (x_face + side * 2.1, yc, bh * 0.5), mat=mat_wall, bevel=0.02)
        # Clean continuous Istrian stone base plinth + crisp horizontal water-table ledge (zero patchwork!)
        add_box(f"PalPlinth_{side}_{b_idx}", (0.18, bw - 0.04, 1.05), (x_face - side * 0.06, yc, 1.54), mat=mat_stone, bevel=0.015)
        add_box(f"PalWaterTable_{side}_{b_idx}", (0.28, bw, 0.14), (x_face - side * 0.11, yc, 2.08), mat=mat_stone, bevel=0.012)

        for fz in (4.55, 8.05, bh - 0.25):
            add_box(f"PalCornice_{side}_{b_idx}_{fz:.1f}", (0.34, bw + 0.04, 0.22), (x_face - side * 0.12, yc, fz), mat=mat_stone, bevel=0.015)
        add_box(f"PalRoof_{side}_{b_idx}", (4.6, bw + 0.16, 0.45), (x_face + side * 2.0, yc, bh + 0.18), rot=(0, math.radians(-side * 12), 0), mat=mat_shutter)

        n_bays = 3 if bw < 8.4 else 4
        bay_step = (bw - 1.2) / n_bays
        y_start = yc - (n_bays - 1) * bay_step * 0.5

        for bay in range(n_bays):
            by = y_start + bay * bay_step
            if bay == n_bays // 2:
                # Arched Venetian Portal Doorway: wooden panel & carved lintel cleanly mask bottom half of circular fanlight!
                add_box(f"DoorFrame_{side}_{b_idx}_{bay}", (0.14, 1.48, 2.45), (x_face - side * 0.04, by, 2.24), mat=mat_stone, bevel=0.02)
                add_cyl(f"DoorArch_{side}_{b_idx}_{bay}", 0.74, 0.14, (x_face - side * 0.04, by, 3.42), rot=(0, math.radians(90), 0), mat=mat_stone, verts=20)
                d_lit = rng.random() < 0.45
                add_cyl(f"DoorFanlight_{side}_{b_idx}_{bay}", 0.54, 0.04, (x_face - side * 0.102, by, 3.42), rot=(0, math.radians(90), 0), mat=mat_glass_warm if d_lit else mat_glass_dark, verts=18)
                # Carved wooden double door sitting cleanly IN FRONT of lower fanlight half (Z = 1.02 .. 3.42)!
                add_box(f"DoorWood_{side}_{b_idx}_{bay}", (0.07, 1.18, 2.42), (x_face - side * 0.125, by, 2.22), mat=mat_shutter, bevel=0.012)
                add_box(f"DoorTransomBar_{side}_{b_idx}_{bay}", (0.09, 1.24, 0.10), (x_face - side * 0.13, by, 3.42), mat=mat_stone, bevel=0.01)
                # Radial iron fanlight spokes!
                for spk in (-35, 0, 35):
                    add_box(f"DoorSpoke_{side}_{b_idx}_{bay}_{spk}", (0.03, 0.035, 0.54), (x_face - side * 0.128, by, 3.68), rot=(math.radians(spk), 0, 0), mat=mat_iron)
            else:
                add_box(f"GWinFrame_{side}_{b_idx}_{bay}", (0.14, 1.20, 1.65), (x_face - side * 0.04, by, 2.75), mat=mat_stone, bevel=0.015)
                add_cyl(f"GWinArch_{side}_{b_idx}_{bay}", 0.60, 0.14, (x_face - side * 0.04, by, 3.55), rot=(0, math.radians(90), 0), mat=mat_stone, verts=18)
                g_warm = rng.random() < 0.28
                add_box(f"GWinGlass_{side}_{b_idx}_{bay}", (0.05, 0.92, 1.48), (x_face - side * 0.108, by, 2.75), mat=mat_glass_warm if g_warm else mat_glass_dark)
                add_cyl(f"GWinTopGlass_{side}_{b_idx}_{bay}", 0.46, 0.05, (x_face - side * 0.108, by, 3.50), rot=(0, math.radians(90), 0), mat=mat_glass_warm if g_warm else mat_glass_dark, verts=16)
                # Crisp ground-floor window muntins + stone sill + louvered wooden shutters!
                add_box(f"GWinSill_{side}_{b_idx}_{bay}", (0.30, 1.30, 0.13), (x_face - side * 0.13, by, 1.98), mat=mat_stone, bevel=0.012)
                add_box(f"GWinBarV_{side}_{b_idx}_{bay}", (0.035, 0.042, 1.92), (x_face - side * 0.135, by, 2.98), mat=mat_shutter)
                add_box(f"GWinBarH1_{side}_{b_idx}_{bay}", (0.035, 0.92, 0.042), (x_face - side * 0.135, by, 2.80), mat=mat_shutter)
                add_box(f"GWinBarH2_{side}_{b_idx}_{bay}", (0.035, 0.92, 0.042), (x_face - side * 0.135, by, 3.48), mat=mat_shutter)
                for sh_s in (-1, 1):
                    ang_sh = math.radians(side * sh_s * (15 + rng.uniform(-5, 10)))
                    add_box(f"GShutter_{side}_{b_idx}_{bay}_{sh_s}", (0.06, 0.42, 1.54),
                            (x_face - side * 0.17, by + sh_s * 0.68, 2.76), rot=(0, 0, ang_sh), mat=mat_shutter, bevel=0.006)

            # Upper stories: Sculpted Arched Venetian Windows — selectively candlelit (~26%) so golden street lanterns shine!
            for f_idx, wz in enumerate((6.15, 9.55)):
                if wz + 1.45 > bh:
                    continue
                is_lit = rng.random() < (0.30 if f_idx == 0 else 0.22)
                add_box(f"WinFrame_{side}_{b_idx}_{bay}_{f_idx}", (0.14, 1.18, 1.55), (x_face - side * 0.04, by, wz - 0.12), mat=mat_stone, bevel=0.015)
                add_cyl(f"WinArchStone_{side}_{b_idx}_{bay}_{f_idx}", 0.59, 0.14, (x_face - side * 0.04, by, wz + 0.62), rot=(0, math.radians(90), 0), mat=mat_stone, verts=18)
                add_box(f"WinSill_{side}_{b_idx}_{bay}_{f_idx}", (0.34, 1.34, 0.14), (x_face - side * 0.14, by, wz - 0.94), mat=mat_stone, bevel=0.012)
                w_gmat = mat_glass_warm if is_lit else mat_glass_dark
                add_box(f"WinGlass_{side}_{b_idx}_{bay}_{f_idx}", (0.05, 0.90, 1.40), (x_face - side * 0.11, by, wz - 0.10), mat=w_gmat)
                add_cyl(f"WinGlassArch_{side}_{b_idx}_{bay}_{f_idx}", 0.45, 0.05, (x_face - side * 0.11, by, wz + 0.60), rot=(0, math.radians(90), 0), mat=w_gmat, verts=16)
                add_box(f"WinBarV_{side}_{b_idx}_{bay}_{f_idx}", (0.035, 0.042, 1.85), (x_face - side * 0.135, by, wz + 0.08), mat=mat_shutter)
                add_box(f"WinBarH_{side}_{b_idx}_{bay}_{f_idx}", (0.035, 0.90, 0.042), (x_face - side * 0.135, by, wz + 0.14), mat=mat_shutter)
                add_box(f"WinBarH2_{side}_{b_idx}_{bay}_{f_idx}", (0.035, 0.90, 0.042), (x_face - side * 0.135, by, wz + 0.58), mat=mat_shutter)
                for sh_s in (-1, 1):
                    ang_sh = math.radians(side * sh_s * (16 + rng.uniform(-6, 12)))
                    add_box(f"Shutter_{side}_{b_idx}_{bay}_{f_idx}_{sh_s}", (0.06, 0.44, 1.56),
                            (x_face - side * 0.18, by + sh_s * 0.68, wz - 0.08), rot=(0, 0, ang_sh), mat=mat_shutter, bevel=0.006)
                if f_idx == 0 and (bay == n_bays // 2 or rng.random() < 0.35):
                    add_box(f"BalcFloor_{side}_{b_idx}_{bay}", (0.68, 1.56, 0.14), (x_face - side * 0.34, by, wz - 0.96), mat=mat_stone, bevel=0.015)
                    add_box(f"BalcRailTop_{side}_{b_idx}_{bay}", (0.06, 1.54, 0.05), (x_face - side * 0.64, by, wz - 0.16), mat=mat_iron)
                    for r_i in range(7):
                        ry = by - 0.68 + r_i * (1.36 / 6.0)
                        add_cyl(f"BalcBar_{side}_{b_idx}_{bay}_{r_i}", 0.014, 0.78, (x_face - side * 0.64, ry, wz - 0.54), mat=mat_iron, verts=8)

        y_cursor += bw


# =============================================================================
# HERO COMPONENT 4: BACKGROUND VENETIAN CAMPANILE BELL TOWER
# =============================================================================
def build_campanile(loc, mat_brick, mat_stone, mat_spire, mat_brass, mat_glow):
    grp = bpy.data.objects.new("VeniceCampanile", None)
    bpy.context.collection.objects.link(grp)
    grp.location = loc

    shaft = add_box("CampShaft", (4.4, 4.4, 17.5), (0, 0, 8.75), mat=mat_brick, bevel=0.04)
    shaft.parent = grp
    for px in (-1.6, -0.55, 0.55, 1.6):
        pil = add_box(f"CampPil_{px:.1f}", (0.34, 0.24, 16.5), (px, -2.22, 8.5), mat=mat_brick)
        pil.parent = grp

    b_ledge = add_box("CampBelfryLedge", (5.0, 5.0, 0.55), (0, 0, 17.6), mat=mat_stone, bevel=0.04)
    b_core = add_box("CampBelfryGlow", (3.2, 3.2, 3.2), (0, 0, 19.4), mat=mat_glow)
    b_top = add_box("CampBelfryCap", (5.2, 5.2, 0.75), (0, 0, 21.35), mat=mat_stone, bevel=0.04)
    b_attic = add_box("CampAttic", (4.5, 4.5, 1.55), (0, 0, 22.45), mat=mat_stone, bevel=0.04)
    for o in (b_ledge, b_core, b_top, b_attic):
        o.parent = grp
    for cx in (-2.0, -0.7, 0.7, 2.0):
        for cy in (-2.0, 2.0):
            col = add_box(f"CampCol_{cx:.1f}_{cy:.1f}", (0.45, 0.45, 3.4), (cx, cy, 19.45), mat=mat_stone, bevel=0.02)
            col.parent = grp

    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=3.15, radius2=0.08, depth=7.2, location=(0, 0, 26.8), rotation=(0, 0, math.radians(45)))
    spire = bpy.context.active_object
    spire.name = "CampSpire"
    spire.data.materials.append(mat_spire)
    spire.parent = grp

    fin_v = add_cyl("CampFinialV", 0.06, 1.25, (0, 0, 30.8), mat=mat_brass, verts=12)
    fin_h = add_cyl("CampFinialH", 0.045, 0.65, (0, 0, 31.05), rot=(0, math.radians(90), 0), mat=mat_brass, verts=12)
    fin_v.parent = grp
    fin_h.parent = grp
    return grp


# =============================================================================
# MAIN SCENE ASSEMBLY
# =============================================================================
def build_scene(args):
    scene = reset_scene(args.width, args.height, args.samples, args.device)
    setup_venice_night_world(scene)
    rng = random.Random(2028)

    # 1. Wet Venetian Night PBR & Physical Materials
    m_water = make_canal_water_mat()
    m_cobbles = make_wet_pbr_mat("WetVeniceCobbles", "cobblestone_01", tint=(0.64, 0.62, 0.60, 1.0), uv_scale=(0.74, 0.74, 0.74), rough_mult=0.48, normal_str=0.95, puddles=True)
    m_stone = make_wet_pbr_mat("WetIstrianStone", "stone_wall_04", tint=(0.66, 0.64, 0.60, 1.0), uv_scale=(0.36, 0.36, 0.36), rough_mult=0.52, normal_str=0.85, coat=0.70, coat_rough=0.10, mossy_waterline=True)
    m_stone_light = make_wet_pbr_mat("WetIstrianTrim", "stone_wall_04", tint=(0.82, 0.79, 0.72, 1.0), uv_scale=(0.44, 0.44, 0.44), rough_mult=0.52, normal_str=0.58, coat=0.65, coat_rough=0.12)

    m_plasters = [
        make_wet_pbr_mat("PalazzoTerracotta", "rough_plaster_brick", tint=(0.72, 0.34, 0.20, 1.0), uv_scale=(0.24, 0.24, 0.24), rough_mult=0.56, normal_str=0.90, coat=0.52),
        make_wet_pbr_mat("PalazzoOchreMoss", "worn_mossy_plasterwall", tint=(0.72, 0.48, 0.24, 1.0), uv_scale=(0.24, 0.24, 0.24), rough_mult=0.58, normal_str=0.90, coat=0.52),
        make_wet_pbr_mat("PalazzoVenetianRose", "rough_plaster_brick", tint=(0.64, 0.28, 0.22, 1.0), uv_scale=(0.22, 0.22, 0.22), rough_mult=0.60, normal_str=0.88, coat=0.48),
        make_wet_pbr_mat("PalazzoSienna", "worn_mossy_plasterwall", tint=(0.58, 0.38, 0.24, 1.0), uv_scale=(0.26, 0.26, 0.26), rough_mult=0.60, normal_str=0.88, coat=0.48),
    ]
    m_camp_brick = make_wet_pbr_mat("CampanileBrick", "rough_plaster_brick", tint=(0.38, 0.16, 0.11, 1.0), uv_scale=(0.20, 0.20, 0.20), rough_mult=0.72, normal_str=0.70, coat=0.25)

    m_shutter = make_louvered_shutter_mat()
    m_iron = make_mat("WetWroughtIron", (0.018, 0.020, 0.024, 1.0), rough=0.28, metal=0.88, coat=0.65, coat_rough=0.08)
    m_hull = make_mat("GondolaBlackLacquer", (0.006, 0.007, 0.009, 1.0), rough=0.08, coat=1.0, coat_rough=0.018, spec=0.68)
    m_steel = make_mat("FerroPolishedSteel", (0.86, 0.88, 0.90, 1.0), rough=0.12, metal=0.98)
    m_brass = make_mat("PolishedVeniceBrass", (0.88, 0.62, 0.18, 1.0), rough=0.14, metal=0.96)
    m_velvet = make_mat("GondolaBurgundyVelvet", (0.11, 0.007, 0.012, 1.0), rough=0.86, spec=0.16, sheen=0.75)
    m_wood = make_mat("WetMahogany", (0.12, 0.05, 0.024, 1.0), rough=0.24, coat=0.75, coat_rough=0.08)
    m_rope = make_mat("WetHempRope", (0.24, 0.18, 0.11, 1.0), rough=0.84)
    m_glass_dark = make_mat("NightWindowGlass", (0.012, 0.025, 0.045, 1.0), rough=0.04, coat=1.0, coat_rough=0.015, spec=0.85)
    m_glass_warm = make_warm_window_mat()
    # Blazing fiery Venetian amber-orange Fresnel core-to-edge shader (stays molten golden-orange under AgX!)
    m_lantern_glow = make_fiery_lantern_glass_mat()
    m_camp_glow = make_mat("CampBelfryWarm", (1.0, 0.24, 0.03, 1.0), rough=0.5, emit=0.52)
    m_spire = make_mat("CampanileSlateSpire", (0.032, 0.044, 0.062, 1.0), rough=0.40, metal=0.25, coat=0.35)

    m_palo_red = make_striped_palo_mat("PaloRedStripe", (0.50, 0.04, 0.04, 1.0), (0.76, 0.72, 0.64, 1.0))
    m_palo_blue = make_striped_palo_mat("PaloBlueStripe", (0.04, 0.11, 0.32, 1.0), (0.76, 0.72, 0.64, 1.0))

    # 2. Canal Water Surface & Dark Canal Bed
    add_box("VeniceWaterSurface", (14.0, 95.0, 0.04), (0.0, 26.0, -0.02), mat=m_water)
    add_box("CanalDarkBed", (14.0, 95.0, 0.20), (0.0, 26.0, -1.20), mat=make_mat("CanalBed", (0.003, 0.006, 0.008, 1.0), rough=0.95))

    # 3. Left & Right Wet Cobblestone Quays, Istrian Coping & Foreground Canal Steps!
    for side in (-1, 1):
        add_box(f"QuayCobble_{side}", (2.40, 72.0, 0.14), (side * 5.05, 22.0, 0.95), mat=m_cobbles, bevel=0.015)
        add_box(f"QuayWall_{side}", (0.42, 72.0, 1.95), (side * 3.92, 22.0, 0.02), mat=m_stone, bevel=0.015)
        add_box(f"QuayCoping_{side}", (0.36, 72.0, 0.12), (side * 3.94, 22.0, 1.02), mat=m_stone_light, bevel=0.015)

        step_y = -7.6 if side < 0 else -7.4
        for st in range(5):
            sz = 0.84 - st * 0.19
            sx = side * (3.70 - st * 0.20)
            add_box(f"CanalStep_{side}_{st}", (0.28, 2.35, 0.18), (sx, step_y, sz), mat=m_stone_light, bevel=0.012)
        for st in range(4):
            sz = 0.84 - st * 0.21
            sx = side * (3.70 - st * 0.18)
            add_box(f"MidStep_{side}_{st}", (0.26, 1.55, 0.18), (sx, 11.8, sz), mat=m_stone_light, bevel=0.010)

    # 4. Venetian Palazzos Along Both Banks + Staggered Misty Canal-Bend Silhouette + Bridge + Campanile!
    build_palazzo_row(-1, m_plasters, m_stone, m_shutter, m_glass_dark, m_glass_warm, m_iron, rng)
    build_palazzo_row(1, m_plasters, m_stone, m_shutter, m_glass_dark, m_glass_warm, m_iron, rng)
    # Organic staggered low Venetian canal-bend rooftops flanking left & right behind the bridge (no flat prison wall!)
    add_box("DistBendL", (6.5, 4.5, 6.2), (-4.2, 54.5, 3.1), mat=m_plasters[2])
    add_box("DistBendR", (6.5, 4.5, 5.4), (4.4, 55.5, 2.7), mat=m_plasters[0])
    add_box("DistBendLow", (6.2, 3.5, 2.4), (0.0, 56.0, 1.2), mat=m_stone)
    add_point_light("DistantCanalGlow", (0.0, 42.0, 3.0), energy=190.0, color=(1.0, 0.34, 0.05), radius=0.45, glossy_vis=False)

    build_venice_bridge(19.5, m_stone, m_stone_light, m_iron, m_lantern_glow)
    build_campanile((0.45, 46.5, 0.0), m_camp_brick, m_stone_light, m_spire, m_brass, m_camp_glow)

    # 5. Hero Venetian Gondolas:
    # Positioned cleanly right of red mooring palo so ALL 6 steel Ferro da Prua prongs silhouette cleanly!
    build_venetian_gondola("HeroGondolaFG", (-0.76, -3.15, 0.02), rot_z_deg=144.0,
                           mat_hull=m_hull, mat_steel=m_steel, mat_brass=m_brass, mat_velvet=m_velvet, mat_wood=m_wood, mat_glow=m_lantern_glow)
    build_venetian_gondola("MidGondolaBG", (1.45, 9.6, 0.02), rot_z_deg=12.0,
                           mat_hull=m_hull, mat_steel=m_steel, mat_brass=m_brass, mat_velvet=m_velvet, mat_wood=m_wood, mat_glow=m_lantern_glow)

    # 6. Spiral-Striped Mooring Pali da Casada + Brass Finials + Smooth 18-Point Catenary Mooring Rope!
    pali_specs = [
        (-3.36, -6.4, 2.38, m_palo_red),
        (-2.85, 2.8, 2.22, m_palo_red),
        (-3.10, 12.2, 2.15, m_palo_red),
        (2.85, -5.2, 2.32, m_palo_blue),
        (3.10, 5.4, 2.20, m_palo_blue),
        (3.05, 13.8, 2.15, m_palo_blue),
    ]
    for idx, (px, py, ph, pmat) in enumerate(pali_specs):
        add_cyl(f"Palo_{idx}", 0.115, ph + 0.6, (px, py, ph * 0.5 - 0.3), mat=pmat, verts=28)
        add_cyl(f"PaloCollar_{idx}", 0.128, 0.06, (px, py, ph - 0.02), mat=m_brass, verts=24)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=0.115, location=(px, py, ph + 0.09))
        ball = bpy.context.active_object
        ball.name = f"PaloFinial_{idx}"
        bpy.ops.object.shade_smooth()
        ball.data.materials.append(m_brass)

    p_start = Vector((-3.36, -6.40, 1.38))
    p_end = Vector((-2.62, -6.12, 0.84))
    rope_pts = []
    for k in range(18):
        t = k / 17.0
        p = p_start.lerp(p_end, t)
        p.z -= 0.25 * math.sin(t * math.pi)
        p.y += 0.15 * math.sin(t * math.pi)
        rope_pts.append(p)
    sweep_tube("GondolaMooringRope", rope_pts, 0.022, m_rope, ring_n=8)

    # 7. ORNATE VENETIAN WROUGHT-IRON WALL LANTERNS (BLAZING 1900K MOLTEN AMBER RADIANCE!) & GLTF PROPS!
    lantern_spots = [
        (-1, -8.5, 3.85, 840.0),
        (-1, -1.8, 3.68, 620.0),
        (-1, 8.2, 3.55, 500.0),
        (1, -5.8, 3.72, 840.0),
        (1, 3.6, 3.60, 580.0),
        (1, 12.2, 3.50, 480.0),
    ]
    for idx, (side, ly, lz, en) in enumerate(lantern_spots):
        build_venetian_wall_lantern(idx, side, ly, lz, m_iron, m_lantern_glow, en)

    mdl = VENICE_ASSETS / "models"
    oil_lantern = mdl / "Lantern_01" / "Lantern_01_1k.gltf"
    barrel = mdl / "wine_barrel_01" / "wine_barrel_01_1k.gltf"
    bistro = mdl / "outdoor_table_chair_set_01" / "outdoor_table_chair_set_01_1k.gltf"
    plant = mdl / "potted_plant_01" / "potted_plant_01_1k.gltf"

    # Foreground Right Quay: Oak Wine Barrel + Warm Glowing Brass Oil Lantern (un-blocked shadow!)
    import_gltf_model("FG_WineBarrel", barrel, loc=(4.72, -5.35, 1.02), rot_deg=(0, 0, 18), scale=1.12)
    b_lant = import_gltf_model("FG_BarrelLantern", oil_lantern, loc=(4.72, -5.35, 1.98), rot_deg=(0, 0, -25), scale=1.18)
    if b_lant:
        for ch in b_lant.children_recursive:
            if ch.type == "MESH":
                ch.visible_shadow = False
    b_flame = add_cyl("BarrelLanternFlame", 0.044, 0.095, (4.72, -5.35, 2.13), mat=m_lantern_glow, verts=16)
    b_flame.visible_shadow = False
    add_point_light("BarrelLanternLight", (4.72, -5.35, 2.15), energy=240.0, color=(1.0, 0.36, 0.04), radius=0.06, glossy_vis=True)

    # Wet Bistro Tables & Chairs + Terracotta Potted Mediterranean Plants along both banks!
    import_gltf_model("BistroSet_R1", bistro, loc=(4.95, 4.8, 1.02), rot_deg=(0, 0, -22), scale=1.0)
    import_gltf_model("BistroSet_L1", bistro, loc=(-4.95, 6.0, 1.02), rot_deg=(0, 0, 28), scale=1.0)
    import_gltf_model("Plant_L1", plant, loc=(-5.22, -6.5, 1.02), rot_deg=(0, 0, 15), scale=1.15)
    import_gltf_model("Plant_L2", plant, loc=(-5.20, 2.0, 1.02), rot_deg=(0, 0, -40), scale=1.08)
    import_gltf_model("Plant_R1", plant, loc=(5.20, -2.0, 1.02), rot_deg=(0, 0, 62), scale=1.12)
    import_gltf_model("Plant_R2", plant, loc=(5.18, 9.2, 1.02), rot_deg=(0, 0, -18), scale=1.05)

    # 8. COOL MIDNIGHT MOONLIT RIM LIGHT (Sculpts Wet Cobbles, Bridge Voussoirs & Campanile Spire!)
    moon_l = bpy.data.lights.new("VeniceMoonlight", type="SUN")
    moon_l.energy = 0.28
    moon_l.color = (0.28, 0.52, 1.0)
    moon_l.angle = math.radians(5.0)
    moon_o = bpy.data.objects.new("VeniceMoonlightObj", moon_l)
    bpy.context.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(52), math.radians(-18), math.radians(24))

    # 9. CRISP SINGLE-SCATTER VOLUMETRIC NIGHT RAIN-MIST BOX (True 3D Volumetric Golden Lantern Halos!)
    m_vol = bpy.data.materials.new("VeniceRainMistVolume")
    m_vol.use_nodes = True
    vnt = m_vol.node_tree
    vnt.nodes.clear()
    v_out = vnt.nodes.new("ShaderNodeOutputMaterial")
    v_scat = vnt.nodes.new("ShaderNodeVolumeScatter")
    v_scat.inputs["Color"].default_value = (0.34, 0.50, 0.78, 1.0)
    v_scat.inputs["Density"].default_value = 0.0046
    v_scat.inputs["Anisotropy"].default_value = 0.76
    vnt.links.new(v_scat.outputs["Volume"], v_out.inputs["Volume"])
    add_box("CanalMistVolume", (22.0, 76.0, 34.0), (0.0, 26.0, 16.5), mat=m_vol)

    # 10. DELICATE FALLING RAIN STREAKS CATCHING AMBER LANTERN & BLUE SKY BACKLIGHT!
    m_rain = bpy.data.materials.new("RainStreakMat")
    m_rain.use_nodes = True
    rnt = m_rain.node_tree
    rnt.nodes.clear()
    r_out = rnt.nodes.new("ShaderNodeOutputMaterial")
    r_mix = rnt.nodes.new("ShaderNodeMixShader")
    r_mix.inputs["Fac"].default_value = 0.22
    r_tr = rnt.nodes.new("ShaderNodeBsdfTransparent")
    r_em = rnt.nodes.new("ShaderNodeEmission")
    r_em.inputs["Color"].default_value = (0.52, 0.66, 0.90, 1.0)
    r_em.inputs["Strength"].default_value = 0.55
    rnt.links.new(r_tr.outputs["BSDF"], r_mix.inputs[1])
    rnt.links.new(r_em.outputs["Emission"], r_mix.inputs[2])
    rnt.links.new(r_mix.outputs["Shader"], r_out.inputs["Surface"])

    bm_r = bmesh.new()
    for _ in range(460):
        rx = rng.uniform(-5.4, 5.4)
        ry = rng.uniform(-9.2, 18.0)
        rz = rng.uniform(0.3, 10.5)
        rlen = rng.uniform(0.28, 0.56)
        rw = 0.0028
        tilt = 0.032
        v0 = bm_r.verts.new((rx - rw, ry, rz))
        v1 = bm_r.verts.new((rx + rw, ry, rz))
        v2 = bm_r.verts.new((rx + rw + tilt, ry, rz + rlen))
        v3 = bm_r.verts.new((rx - rw + tilt, ry, rz + rlen))
        bm_r.faces.new((v0, v1, v2, v3))
    r_mesh = bpy.data.meshes.new("RainStreaksMesh")
    bm_r.to_mesh(r_mesh)
    bm_r.free()
    r_obj = bpy.data.objects.new("RainStreaks", r_mesh)
    bpy.context.collection.objects.link(r_obj)
    r_obj.data.materials.append(m_rain)
    r_obj.visible_shadow = False

    # 11. CINEMATIC 16:9 VENICE CANAL CAMERA MATCHING WEBGL2 STRESS TEST!
    cam_data = bpy.data.cameras.new("VeniceCamera")
    cam_data.lens = 23.0
    cam_data.sensor_width = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 9.5
    cam_data.dof.aperture_fstop = 4.5

    cam_obj = bpy.data.objects.new("VeniceCameraObj", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = (0.0, -12.4, 2.32)
    target = Vector((0.0, 18.0, 3.55))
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
