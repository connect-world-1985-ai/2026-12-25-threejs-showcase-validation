#!/usr/bin/env python3
"""
Aurelia Prism — Blender Cycles OptiX (RTX 4080) 1280x720 Preview Renderer.
Matches the Three.js showcase scene geometry, materials, three-point lighting, and camera framing.

Usage:
  blender -b --factory-startup -P blender/render_preview.py -- --output preview-4080.png [--samples 96]
"""

import argparse
import json
import math
import os
import sys
import time

import bpy
from mathutils import Euler, Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Render Aurelia Prism preview with Blender Cycles OptiX")
    parser.add_argument("--output", required=True, help="Output PNG file path")
    parser.add_argument("--samples", type=int, default=96, help="Cycles render samples (default: 96)")
    parser.add_argument("--width", type=int, default=1280, help="Output width (default: 1280)")
    parser.add_argument("--height", type=int, default=720, help="Output height (default: 720)")
    return parser.parse_args(argv)


def t2b(x: float, y: float, z: float) -> Vector:
    """Convert Three.js Y-up (x, y, z) to Blender Z-up (x, -z, y)."""
    return Vector((x, -z, y))


def set_input(bsdf, names, value):
    """Set Principled BSDF input compatibly across Blender 3.x / 4.x / 5.x."""
    if isinstance(names, str):
        names = [names]
    for name in names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return True
    return False


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_principled_material(
    name: str,
    base_color,
    metallic: float = 0.0,
    roughness: float = 0.3,
    ior: float = 1.45,
    transmission: float = 0.0,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.15,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)

    set_input(bsdf, "Base Color", (*base_color, 1.0))
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "IOR", ior)
    set_input(bsdf, ["Transmission Weight", "Transmission"], transmission)
    set_input(bsdf, ["Coat Weight", "Clearcoat"], coat_weight)
    set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_roughness)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def hex_to_linear_rgb(hex_val: int):
    r = ((hex_val >> 16) & 0xFF) / 255.0
    g = ((hex_val >> 8) & 0xFF) / 255.0
    b = (hex_val & 0xFF) / 255.0

    def srgb_to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b))


def create_torus_knot_mesh(name, radius=0.72, tube=0.115, p=2, q=3, tubular_segments=220, bevel_res=16, material=None):
    """Build exact Three.js TorusKnotGeometry(radius, tube, ..., p, q) centerline as a smooth beveled curve."""
    curve_data = bpy.data.curves.new(name=f"{name}_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = tube
    curve_data.bevel_resolution = bevel_res
    curve_data.resolution_u = 2

    spline = curve_data.splines.new("POLY")
    spline.points.add(tubular_segments - 1)
    spline.use_cyclic_u = True

    for i in range(tubular_segments):
        u = (i / tubular_segments) * p * math.tau
        cu = math.cos(u)
        su = math.sin(u)
        qu_over_p = (q / p) * u
        cs = math.cos(qu_over_p)
        tx = radius * (2.0 + cs) * 0.5 * cu
        ty = radius * (2.0 + cs) * 0.5 * su
        tz = radius * math.sin(qu_over_p) * 0.5
        bpt = t2b(tx, ty, tz)
        spline.points[i].co = (bpt.x, bpt.y, bpt.z, 1.0)

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def set_smooth(obj, smooth=True):
    if obj.type == "MESH" and obj.data and hasattr(obj.data, "polygons"):
        for poly in obj.data.polygons:
            poly.use_smooth = smooth


def create_torus_ring(name, major_radius, minor_radius, location, rotation_euler_three=(0.0, 0.0, 0.0), material=None):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=120,
        minor_segments=32,
        major_radius=major_radius,
        minor_radius=minor_radius,
        location=(0, 0, 0),
    )
    obj = bpy.context.active_object
    obj.name = name
    # Blender torus lies in XY plane (horizontal, matching Three.js rotated X=pi/2).
    # For Three.js default vertical XY torus, rotate +90 deg around X first, then apply Three.js rotation.
    obj.rotation_euler = Euler((math.pi / 2.0 + rotation_euler_three[0], -rotation_euler_three[2], rotation_euler_three[1]), "XYZ")
    obj.location = location
    set_smooth(obj, True)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def build_scene():
    clear_scene()
    scene = bpy.context.scene

    # Dark Studio World with subtle gradient reflection
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree
    wn.nodes.clear()
    w_out = wn.nodes.new("ShaderNodeOutputWorld")
    w_bg = wn.nodes.new("ShaderNodeBackground")
    w_bg.inputs["Color"].default_value = (*hex_to_linear_rgb(0x0A0D14), 1.0)
    w_bg.inputs["Strength"].default_value = 0.35
    wn.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # Materials
    floor_mat = make_principled_material("FloorSlate", hex_to_linear_rgb(0x0D1017), metallic=0.18, roughness=0.26)
    plinth_base_mat = make_principled_material("PlinthBase", hex_to_linear_rgb(0x171B24), metallic=0.42, roughness=0.34)
    plinth_top_mat = make_principled_material("PlinthTop", hex_to_linear_rgb(0x1C2230), metallic=0.55, roughness=0.24)
    gold_mat = make_principled_material(
        "BrushedGold", hex_to_linear_rgb(0xE8BE63), metallic=0.96, roughness=0.16, coat_weight=0.25, coat_roughness=0.14
    )
    copper_mat = make_principled_material(
        "RoseCopper", hex_to_linear_rgb(0xD48C70), metallic=0.92, roughness=0.20, coat_weight=0.20, coat_roughness=0.18
    )
    crystal_mat = make_principled_material(
        "OpticalCrystal", hex_to_linear_rgb(0xD8F3FF), metallic=0.0, roughness=0.03, ior=1.52, transmission=0.96
    )

    # 1. Studio Floor
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=24.0, fill_type="NGON", location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(floor_mat)

    # 2. Two-Tier Pedestal
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=1.72, radius2=1.65, depth=0.18, location=t2b(0, 0.09, 0))
    base_tier = bpy.context.active_object
    base_tier.name = "PedestalBase"
    set_smooth(base_tier, True)
    base_tier.data.materials.append(plinth_base_mat)

    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=1.32, radius2=1.25, depth=0.24, location=t2b(0, 0.30, 0))
    top_tier = bpy.context.active_object
    top_tier.name = "PedestalTop"
    set_smooth(top_tier, True)
    top_tier.data.materials.append(plinth_top_mat)

    # Horizontal gold accent ring on pedestal
    bpy.ops.mesh.primitive_torus_add(
        major_segments=120, minor_segments=28, major_radius=1.25, minor_radius=0.022, location=t2b(0, 0.425, 0)
    )
    accent_ring = bpy.context.active_object
    accent_ring.name = "PedestalAccentRing"
    set_smooth(accent_ring, True)
    accent_ring.data.materials.append(gold_mat)

    # 3. Hero Sculpture Center (Three.js y = 1.85 -> Blender z = 1.85)
    center = t2b(0.0, 1.85, 0.0)

    # 3a. Brushed Gold (2,3) Torus Knot
    knot = create_torus_knot_mesh("GoldTorusKnot", radius=0.72, tube=0.115, p=2, q=3, material=gold_mat)
    knot.location = center

    # 3b. Faceted Optical Crystal Icosahedron Core
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.54, location=center)
    core = bpy.context.active_object
    core.name = "CrystalIcosahedronCore"
    set_smooth(core, False)
    core.data.materials.append(crystal_mat)

    # 3c. Tilted Rose-Copper Halo Ring
    create_torus_ring(
        "CopperHaloRing",
        major_radius=1.48,
        minor_radius=0.032,
        location=center,
        rotation_euler_three=(math.radians(28.0), 0.0, math.radians(-22.0)),
        material=copper_mat,
    )

    # 3d. Three Floating Faceted Glass Octahedron Prisms
    prism_configs = [
        (0.0, -0.25),
        (2.0 * math.pi / 3.0, 0.24),
        (4.0 * math.pi / 3.0, -0.05),
    ]
    for idx, (angle, y_off) in enumerate(prism_configs):
        loc = t2b(math.cos(angle) * 1.72, 1.85 + y_off, math.sin(angle) * 1.72)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.19, location=loc)
        # Convert to crisp octahedron-like faceted gem via scaling/rotation
        prism = bpy.context.active_object
        prism.name = f"FloatingPrism_{idx}"
        prism.rotation_euler = Euler((0.4, angle, 0.3), "XYZ")
        set_smooth(prism, False)
        prism.data.materials.append(crystal_mat)

    # 4. Three-Point Studio Area Lights + Subtle Core Glow
    def add_area_light(name, loc_three, target_three, color_hex, energy, size):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.color = hex_to_linear_rgb(color_hex)
        ldata.energy = energy
        ldata.shape = "DISK"
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = t2b(*loc_three)
        direction = t2b(*target_three) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    add_area_light("KeyLight_Warm", (4.5, 5.2, 4.2), (0.0, 1.6, 0.0), 0xFFF1DC, energy=480.0, size=2.4)
    add_area_light("RimLight_Cool", (-4.8, 4.2, -3.5), (0.0, 1.6, 0.0), 0x66B8FF, energy=420.0, size=2.0)
    add_area_light("FillLight_Violet", (-4.2, 2.2, 3.6), (0.0, 1.6, 0.0), 0xC88CFF, energy=180.0, size=3.2)

    # Subtle cyan core accent light
    glow_data = bpy.data.lights.new(name="CoreGlow", type="POINT")
    glow_data.color = hex_to_linear_rgb(0x7CD4FF)
    glow_data.energy = 14.0
    glow_data.shadow_soft_size = 0.25
    glow_obj = bpy.data.objects.new("CoreGlow", glow_data)
    bpy.context.collection.objects.link(glow_obj)
    glow_obj.location = center

    # Overhead soft studio strip for crisp metallic reflections on gold knot
    add_area_light("OverheadStrip", (0.2, 6.2, 0.8), (0.0, 1.85, 0.0), 0xE6EEFF, energy=140.0, size=3.8)

    # 5. Camera (matches Three.js PerspectiveCamera(38, 16/9) at (0, 2.35, 5.6) -> (0, 1.55, 0))
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.lens_unit = "FOV"
    cam_data.angle = math.radians(38.0)
    cam_data.clip_start = 0.1
    cam_data.clip_end = 100.0
    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = t2b(0.0, 2.35, 5.6)
    cam_dir = t2b(0.0, 1.55, 0.0) - cam_obj.location
    cam_obj.rotation_euler = cam_dir.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    return scene


def configure_optix_render(scene, output_path: str, width: int, height: int, samples: int):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8

    # Enable OptiX GPU devices ONLY (disable CPU to prove pure RTX 4080 OptiX)
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()

    enabled_devices = []
    for dev in prefs.devices:
        if dev.type == "OPTIX":
            dev.use = True
            enabled_devices.append(dev.name)
        else:
            dev.use = False

    if not enabled_devices:
        raise RuntimeError("No OPTIX GPU devices found in Blender Cycles preferences!")

    # Denoising (prefer OPTIX, fallback to OPENIMAGEDENOISE if unavailable)
    scene.cycles.use_denoising = True
    denoiser_used = "OPENIMAGEDENOISE"
    try:
        scene.cycles.denoiser = "OPTIX"
        denoiser_used = "OPTIX"
    except Exception:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        denoiser_used = "OPENIMAGEDENOISE"

    # Color management (AgX if available in Blender 4+, else Filmic)
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = 0.15

    # Output format
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = os.path.abspath(output_path)

    return enabled_devices, denoiser_used


def main():
    args = parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    scene = build_scene()
    enabled_devices, denoiser_used = configure_optix_render(
        scene, args.output, args.width, args.height, args.samples
    )

    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    render_sec = round(time.perf_counter() - t0, 3)

    summary = {
        "blender_version": bpy.app.version_string,
        "render_engine": scene.render.engine,
        "compute_device_type": "OPTIX",
        "optix_devices": enabled_devices,
        "denoiser": denoiser_used,
        "resolution": f"{args.width}x{args.height}",
        "samples": args.samples,
        "render_seconds": render_sec,
        "output_path": os.path.abspath(args.output),
    }
    print("@@BLENDER_SUMMARY@@" + json.dumps(summary))


if __name__ == "__main__":
    main()
