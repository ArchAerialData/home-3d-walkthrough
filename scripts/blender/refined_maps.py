"""Registered albedo microdetail and an analytic daylight environment.

These are deterministic refinements of project-native procedural assets. No
external imagery, new seams, decorative motifs or baked object shadows are used.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import bpy
import numpy as np

from material_maps import noise


def pixels(image):
    values = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(values)
    return values.reshape(image.size[1], image.size[0], 4)


def bilinear(source, width, height):
    sh, sw = source.shape[:2]
    x = np.clip((np.arange(width, dtype=np.float32)+.5)*sw/width-.5, 0, sw-1)
    y = np.clip((np.arange(height, dtype=np.float32)+.5)*sh/height-.5, 0, sh-1)
    ix, iy = x.astype(int), y.astype(int)
    fx, fy = (x-ix)[None, :, None], (y-iy)[:, None, None]
    a = source[iy[:, None], ix[None, :]]*(1-fx) + source[iy[:, None], np.minimum(ix+1, sw-1)[None, :]]*fx
    b = source[np.minimum(iy+1, sh-1)[:, None], ix[None, :]]*(1-fx) + source[np.minimum(iy+1, sh-1)[:, None], np.minimum(ix+1, sw-1)[None, :]]*fx
    return a*(1-fy)+b*fy


def nearest(source, width, height):
    sh, sw = source.shape[:2]
    return source[np.minimum(np.arange(height)*sh//height, sh-1)[:, None],
                  np.minimum(np.arange(width)*sw//width, sw-1)[None, :]]


def edge_mask(rgb):
    padded = np.pad(rgb, ((1, 1), (1, 1), (0, 0)), mode="edge")
    gradient = np.zeros(rgb.shape[:2], dtype=np.float32)
    h, w = rgb.shape[:2]
    for dy, dx in ((0, 1), (2, 1), (1, 0), (1, 2)):
        gradient = np.maximum(gradient, np.max(np.abs(rgb-padded[dy:dy+h, dx:dx+w]), axis=2))
    edges = gradient > 16/255
    padded_edges = np.pad(edges, 1, mode="edge")
    return np.logical_or.reduce([padded_edges[y:y+h, x:x+w] for y in range(3) for x in range(3)])


def detail_field(record, size):
    rng = np.random.default_rng(record["seed"])
    u, v = np.arange(size, dtype=np.float32)[None, :]/size, np.arange(size, dtype=np.float32)[:, None]/size
    broad, fine = noise(size, 24, 24, rng), noise(size, 180, 180, rng)
    pattern = record["pattern"]
    if pattern.startswith("wood_grain"):
        cross, along = (v, u) if pattern.endswith("horizontal") else (u, v)
        bend = .22*np.sin(2*math.pi*along*3) + .11*broad
        return .65*np.sin(2*math.pi*(cross*110+bend)) + .35*(fine-.5)
    if pattern == "woven_fibers":
        return .45*np.sin(2*math.pi*u*90)*np.cos(2*math.pi*v*90) + .55*(fine-.5)
    if pattern == "boucle_loops":
        return .5*np.sin(2*math.pi*(u*75+.12*np.sin(v*2*math.pi*11)))*np.cos(v*2*math.pi*79) + .5*(fine-.5)
    return .7*(fine-.5)+.3*(noise(size, 70, 70, rng)-.5)


def refine_pixels(source, record):
    width, height = record["master_size"]
    if width != height:
        raise ValueError("Current approved technical recipes require square source images")
    output = bilinear(source, width, height)
    protected = nearest(edge_mask(source[:, :, :3]), width, height)
    eligible = ~protected & np.all((output[:, :, :3] >= 5/255) & (output[:, :, :3] <= 250/255), axis=2)
    delta = detail_field(record, width).astype(np.float32)
    by, bx = 8*height//source.shape[0], 8*width//source.shape[1]
    if height % by or width % bx:
        raise ValueError("Registered source blocks must exactly divide the master")
    # Project each registered block onto zero mean over eligible pixels only.
    for y in range(0, height, by):
        for x in range(0, width, bx):
            mask = eligible[y:y+by, x:x+bx]
            patch = delta[y:y+by, x:x+bx]
            patch[~mask] = 0
            if mask.any():
                patch[mask] -= patch[mask].mean(dtype=np.float64)
                patch *= (5/255) / max(float(np.max(np.abs(patch))), 1e-8)
    output[:, :, :3] += delta[:, :, None]
    output[:, :, 3] = nearest(source[:, :, 3], width, height)
    return output


def write_albedo(original, record, repo):
    original.use_fake_user = True
    rgba = refine_pixels(pixels(original), record)
    path = repo / "assets/textures/baked/refined_albedo" / (record["refined_from_image_id"]+".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    image = None
    # Reuse only after comparing every decoded channel with freshly computed
    # recipe pixels. File presence, timestamps or a stale manifest are not proof.
    if path.exists():
        cached = bpy.data.images.load(str(path), check_existing=False)
        cached.colorspace_settings.name = "sRGB"
        cached.alpha_mode = original.alpha_mode
        if tuple(cached.size) == (rgba.shape[1], rgba.shape[0]) and np.max(np.abs(pixels(cached)-rgba))*255 <= .501:
            image = cached
            image.name = record["refined_image_id"]
            print(f"Reused pixel-verified master: {path.name}", flush=True)
        else:
            bpy.data.images.remove(cached)
    if image is None:
        image = bpy.data.images.new(record["refined_image_id"], width=rgba.shape[1], height=rgba.shape[0], alpha=True)
        image.colorspace_settings.name = "sRGB"
        image.alpha_mode = original.alpha_mode
        image.pixels.foreach_set(rgba.astype(np.float32).ravel())
        image.file_format = "PNG"
        image.filepath_raw = str(path)
        image.save()
    image.pack()
    image.use_fake_user = True
    image["refinement_kind"] = "albedo"
    image["refinement_version"] = 1
    image["refined_from_image_id"] = record["refined_from_image_id"]
    return image, {"refined_image_id": record["refined_image_id"],
                   "refined_from_image_id": record["refined_from_image_id"],
                   "original_image_name": original.name, "image_name": image.name,
                   "path": path.relative_to(repo).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                   "width": image.size[0], "height": image.size[1]}


def sky_values(directions, config):
    sky = config["environment"]["analytic_sky"]
    y = directions[:, :, 1]
    horizon, zenith, ground = (np.asarray(sky[k], dtype=np.float32) for k in ("horizon_linear", "zenith_linear", "ground_linear"))
    rgb = horizon + (zenith-horizon)*np.maximum(y, 0)[:, :, None]**.55
    lower = np.clip(-y*5, 0, 1)[:, :, None]
    rgb = rgb*(1-lower)+ground*lower
    toward_sun = np.asarray([-48, 58, 48], dtype=np.float32)
    toward_sun /= np.linalg.norm(toward_sun)
    angle = np.arccos(np.clip(np.sum(directions*toward_sun, axis=2), -1, 1))
    lobe = np.exp(-.5*(angle/sky["soft_lobe_width_radians"])**2)
    return rgb + lobe[:, :, None]*np.asarray(sky["soft_lobe_linear"], dtype=np.float32)


def write_rgbe(path, rgb):
    """Radiance RGBE with standard per-channel scanline RLE literal packets."""
    peak = np.max(rgb, axis=2)
    mantissa, exponent = np.frexp(peak)
    scale = np.where(peak > 1e-32, mantissa*256/np.maximum(peak, 1e-32), 0)
    rgbe = np.empty((*rgb.shape[:2], 4), dtype=np.uint8)
    rgbe[:, :, :3] = np.clip(rgb*scale[:, :, None], 0, 255).astype(np.uint8)
    rgbe[:, :, 3] = np.where(peak > 1e-32, exponent+128, 0).astype(np.uint8)
    h, w = peak.shape
    with path.open("wb") as stream:
        stream.write(f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n".encode("ascii"))
        for row in rgbe:
            stream.write(bytes([2, 2, w >> 8, w & 255]))
            for channel in range(4):
                data = row[:, channel].tolist()
                x = 0
                while x < w:
                    run = 1
                    while x+run < w and run < 127 and data[x+run] == data[x]: run += 1
                    if run >= 4:
                        stream.write(bytes([128+run, data[x]])); x += run
                    else:
                        start = x; x += run
                        while x < w and x-start < 127:
                            upcoming = 1
                            while x+upcoming < w and upcoming < 4 and data[x+upcoming] == data[x]: upcoming += 1
                            if upcoming >= 4: break
                            x += min(upcoming, 127-(x-start))
                        stream.write(bytes([x-start])); stream.write(bytes(data[start:x]))


def generate_sky(config, repo):
    directory = repo / "assets/hdri/refined_sky"
    directory.mkdir(parents=True, exist_ok=True)
    # Web HDR uses top-first latitude rows, original HTML Y-up coordinates.
    w, h = 1024, 512
    u, v = (np.arange(w)+.5)[None, :]/w, (np.arange(h)+.5)[:, None]/h
    lon, lat = (u-.5)*2*math.pi, (.5-v)*math.pi
    directions = np.stack(np.broadcast_arrays(np.cos(lat)*np.cos(lon), np.sin(lat), np.cos(lat)*np.sin(lon)), axis=2)
    web_rgb = sky_values(directions, config)
    web_path = directory / "daylight-web.hdr"
    write_rgbe(web_path, web_rgb)
    # Cycles direction_to_equirectangular: u=.5-atan2(y,x)/(2pi),
    # v=.5+asin(z)/pi. Bpy buffers run bottom-first. See projection.h in Cycles.
    # Map Blender ENU direction to HTML NEU; do not reuse the web-axis image.
    w, h = 2048, 1024
    u, v = (np.arange(w)+.5)[None, :]/w, (np.arange(h)+.5)[:, None]/h
    lon, lat = (.5-u)*2*math.pi, (v-.5)*math.pi
    bx, by, bz = np.broadcast_arrays(np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat))
    html_directions = np.stack([by, bz, bx], axis=2)
    rgb = sky_values(html_directions, config)
    rgba = np.ones((h, w, 4), dtype=np.float32); rgba[:, :, :3] = rgb
    generated = bpy.data.images.new("refined.daylight.environment.generated", width=w, height=h, float_buffer=True)
    export_scene = bpy.data.scenes.new("refined.daylight.linear_export")
    blender_path = directory / "daylight-blender.exr"
    try:
        generated.colorspace_settings.name = "Linear Rec.709"
        generated.pixels.foreach_set(rgba.ravel())
        # Image.save() in Blender 5.3 converts generated float pixels to sRGB,
        # even for EXR. A temporary scene gives save_render an explicit linear
        # output contract without changing the authoring scene's color settings.
        settings = export_scene.render.image_settings
        settings.file_format = "OPEN_EXR"
        settings.color_mode = "RGBA"
        settings.color_depth = "32"
        settings.exr_codec = "ZIP"
        settings.color_management = "OVERRIDE"
        settings.linear_colorspace_settings.name = "Linear Rec.709"
        generated.save_render(str(blender_path), scene=export_scene)
    finally:
        bpy.data.scenes.remove(export_scene)
        bpy.data.images.remove(generated)
    image = bpy.data.images.load(str(blender_path), check_existing=False)
    image.name = "refined.daylight.environment"
    image.colorspace_settings.name = "Linear Rec.709"
    image.pack()
    image.use_fake_user = True
    if (image.colorspace_settings.name != "Linear Rec.709" or not image.is_float
            or bytes(image.packed_file.data)[:4] != b"\x76\x2f\x31\x01"):
        raise ValueError("Generated environment must remain packed linear floating-point EXR")
    decoded = np.empty(rgba.size, dtype=np.float32)
    image.pixels.foreach_get(decoded)
    if not np.isfinite(decoded).all() or np.max(np.abs(decoded - rgba.ravel())) > 1e-6:
        raise ValueError("Saved linear environment radiance differs from the analytic recipe")
    return image, {"web_path": web_path.relative_to(repo).as_posix(), "web_sha256": hashlib.sha256(web_path.read_bytes()).hexdigest(),
                   "blender_path": Path(image.filepath_raw).relative_to(repo).as_posix(),
                   "blender_sha256": hashlib.sha256(bytes(image.packed_file.data)).hexdigest(),
                   "image_name": image.name, "web_size": [1024, 512], "blender_size": [2048, 1024]}
