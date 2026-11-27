"""Deterministic, tileable technical PBR maps for the source surface families.

These are procedural surface-data recipes, not replacement artwork or albedo.
They contain no baked illumination, geometry displacement, added wear or decals.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import bpy
import numpy as np

RECIPE_VERSION = 1


def noise(size, rows, columns, rng):
    """Periodic smooth value noise; grid count defines repeatable physical detail."""
    grid = rng.random((rows, columns), dtype=np.float32)
    y = np.arange(size, dtype=np.float32) * rows / size
    x = np.arange(size, dtype=np.float32) * columns / size
    yi, xi = y.astype(int), x.astype(int)
    yf, xf = y - yi, x - xi
    yf, xf = yf*yf*(3-2*yf), xf*xf*(3-2*xf)
    top = grid[yi[:, None], xi[None, :]] * (1-xf)[None, :] + grid[yi[:, None], (xi+1)[None, :] % columns] * xf[None, :]
    bottom = grid[(yi+1)[:, None] % rows, xi[None, :]] * (1-xf)[None, :] + grid[(yi+1)[:, None] % rows, (xi+1)[None, :] % columns] * xf[None, :]
    return top*(1-yf)[:, None] + bottom*yf[:, None]


def surface_fields(pattern, size, seed=None):
    if pattern == "wood_grain_horizontal":
        height, variation = surface_fields("wood_grain", size, seed)
        # Rotate height/roughness before deriving normal vectors. Rotating an
        # RGB normal image alone would leave its tangent components incorrect.
        return np.rot90(height), np.rot90(variation)
    seed = seed if seed is not None else int.from_bytes(hashlib.sha256(pattern.encode()).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    u = np.arange(size, dtype=np.float32)[None, :] / size
    v = np.arange(size, dtype=np.float32)[:, None] / size
    tau = np.float32(2 * math.pi)
    fine = noise(size, 256, 256, rng)
    medium = noise(size, 64, 64, rng)
    broad = noise(size, 13, 13, rng)
    if pattern == "wood_grain":
        bend = .9*np.sin(tau*v*2) + .25*np.sin(tau*v*7) + .35*broad
        rings = np.sin(tau*(u*120 + bend))
        pores = noise(size, 26, 480, rng)
        height = .40*rings + .42*pores + .06*fine
        variation = .65*pores + .35*medium
    elif pattern == "woven_fibers":
        warp = np.cos(tau*u*64)
        weft = np.cos(tau*v*64)
        over = np.sin(tau*u*32)*np.sin(tau*v*32)
        height = .30*(warp + weft) + .18*over + .12*fine
        variation = .5 + .2*over + .3*(fine-.5)
    elif pattern == "boucle_loops":
        loops = np.sin(tau*(u*47 + .24*np.sin(tau*v*9))) * np.cos(tau*(v*43 + .17*np.sin(tau*u*11)))
        height = .5*loops + .22*medium + .08*fine
        variation = .4 + .25*loops + .3*fine
    elif pattern == "plaster":
        height = .15*broad + .45*medium + .4*fine
        variation = .7*medium + .3*fine
    elif pattern == "mineral":
        pits = np.maximum(0, .32-medium)
        height = .18*broad + .45*medium + .22*fine - 1.2*pits
        variation = .5*medium + .5*fine
    elif pattern == "ceramic":
        height = .75*broad + .12*medium + .015*fine
        variation = .75*broad + .25*medium
    elif pattern == "polished_stone":
        height = .10*medium + .035*fine + .05*broad
        variation = .55*broad + .45*medium
    elif pattern == "brushed_metal":
        lines = noise(size, 11, 640, rng)
        height = .7*lines + .02*fine
        variation = .8*lines + .2*medium
    else:
        raise ValueError(f"Unrecognized surface recipe {pattern}")
    return height.astype(np.float32), np.clip(variation, 0, 1).astype(np.float32)


def map_pixels(profile, size):
    height, variation = surface_fields(profile["normal_pattern"], size, profile.get("seed"))
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * size * .5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * size * .5
    # Normalize average slope across profile types; per-material normal strength
    # is explicit in the upgrade plan. Only shading changes, never silhouette.
    slope = np.sqrt(np.mean(dx*dx + dy*dy))
    scale = .45 / max(float(slope), 1e-8)
    dx, dy = -dx*scale, -dy*scale
    inv = 1 / np.sqrt(dx*dx + dy*dy + 1)
    normal = np.ones((size, size, 4), dtype=np.float32)
    normal[:, :, 0] = dx*inv*.5 + .5
    normal[:, :, 1] = dy*inv*.5 + .5
    normal[:, :, 2] = inv*.5 + .5
    lo, hi = profile.get("roughness_multiplier_range", [.82, 1])
    orm = np.ones_like(normal)
    orm[:, :, 1] = lo + variation*(hi-lo)
    return {"normal": normal, "orm": orm}


def generate_master_maps(profiles, repo):
    files = []
    for profile in profiles:
        size = profile.get("master_size", 2048)
        print(f"Baking technical maps: {profile['id']} ({size}px)", flush=True)
        for channel, pixels in map_pixels(profile, size).items():
            relative = Path("assets/textures/baked/pbr") / profile["id"] / f"{channel}.png"
            path = repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            image = bpy.data.images.new(f"pbr.{profile['id']}.{channel}.master", width=size, height=size, alpha=False)
            image.colorspace_settings.name = "Non-Color"
            image.pixels.foreach_set(pixels.ravel())
            image.file_format = "PNG"
            image.filepath_raw = str(path)
            image.save()
            image.pack()
            image["pbr_profile"] = profile["id"]
            image["pbr_channel"] = channel
            image["pbr_tier"] = "master"
            image["pbr_recipe_version"] = RECIPE_VERSION
            image.use_fake_user = True
            files.append({"profile_id": profile["id"], "channel": channel, "tier": "master",
                          "width": size, "height": size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                          "path": relative.as_posix(), "colorspace": "Non-Color", "image_name": image.name})
    return files
