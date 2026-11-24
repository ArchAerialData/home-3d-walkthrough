"""Units and coordinate-frame conversions. See docs/conventions.md and docs/decisions/0002.

Frames:
    html    original three.js page: feet, x = north, y = up, z = east
    blender project standard (ENU): meters, X = east, Y = north, Z = up
    gltf    Blender glTF export with +Y up: meters, x = east, y = up, z = south
"""
from __future__ import annotations

from typing import Tuple

Vec3 = Tuple[float, float, float]

FT_TO_M = 0.3048  # international foot, exact by definition
M_TO_FT = 1.0 / FT_TO_M


def ft_to_m(v: float) -> float:
    return v * FT_TO_M


def m_to_ft(v: float) -> float:
    return v / FT_TO_M


def html_to_blender(p: Vec3) -> Vec3:
    """Original HTML point (feet, x=N, y=up, z=E) -> Blender ENU meters."""
    x, y, z = p
    return (z * FT_TO_M, x * FT_TO_M, y * FT_TO_M)


def blender_to_html(p: Vec3) -> Vec3:
    X, Y, Z = p
    return (Y / FT_TO_M, Z / FT_TO_M, X / FT_TO_M)


def blender_to_gltf(p: Vec3) -> Vec3:
    """Blender (Z-up) -> glTF (Y-up), as done by Blender's glTF exporter with +Y up."""
    X, Y, Z = p
    return (X, Z, -Y)


def gltf_to_blender(p: Vec3) -> Vec3:
    x, y, z = p
    return (x, -z, y)


# Rotation matrices (row-major, act on column vectors), excluding unit scale.
HTML_TO_BLENDER_ROT = ((0, 0, 1), (1, 0, 0), (0, 1, 0))
BLENDER_TO_GLTF_ROT = ((1, 0, 0), (0, 0, 1), (0, -1, 0))
