"""Repo-relative paths. Use these instead of hard-coded absolute paths (repo is used on Windows and Linux)."""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

REFERENCE_HTML = REPO_ROOT / "reference" / "original-walkthrough" / "index.html"
BLEND_DIR = REPO_ROOT / "source" / "blender"
TEXTURES_SOURCE = REPO_ROOT / "assets" / "textures" / "source"
TEXTURES_BAKED = REPO_ROOT / "assets" / "textures" / "baked"
HDRI_DIR = REPO_ROOT / "assets" / "hdri"
WEB_DIR = REPO_ROOT / "web"

BUILD_DIR = REPO_ROOT / "build"
BUILD_EXTRACT = BUILD_DIR / "extract"
BUILD_EXPORT = BUILD_DIR / "export"
BUILD_WEB = BUILD_DIR / "web"
