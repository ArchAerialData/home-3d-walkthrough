"""Production promotion must reject changes made during a material build."""
import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def material_build(monkeypatch):
    directory = Path(__file__).resolve().parents[1] / "scripts" / "build"
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location("material_build_cli", directory / "upgrade_materials.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_changed_during_build_is_preserved(material_build, tmp_path):
    source = tmp_path / "house.blend"
    source.write_bytes(b"initial saved scene")
    snapshot = material_build.source_digest(source)
    material_build.require_unchanged_source(source, snapshot)
    source.write_bytes(b"new user edits saved during export")
    with pytest.raises(RuntimeError, match="Production source changed"):
        material_build.require_unchanged_source(source, snapshot)
    assert source.read_bytes() == b"new user edits saved during export"


def test_source_created_during_build_is_preserved(material_build, tmp_path):
    source = tmp_path / "house.blend"
    snapshot = material_build.source_digest(source)
    assert snapshot is None
    material_build.require_unchanged_source(source, snapshot)
    source.write_bytes(b"newly created user scene")
    with pytest.raises(RuntimeError, match="Production source changed"):
        material_build.require_unchanged_source(source, snapshot)
    assert source.read_bytes() == b"newly created user scene"


def test_source_removed_during_build_blocks_promotion(material_build, tmp_path):
    source = tmp_path / "house.blend"
    source.write_bytes(b"initial saved scene")
    snapshot = material_build.source_digest(source)
    source.unlink()
    with pytest.raises(RuntimeError, match="Production source changed"):
        material_build.require_unchanged_source(source, snapshot)
    assert not source.exists()
