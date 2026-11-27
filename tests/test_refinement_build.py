"""Promotion must use the exact candidate bytes that passed validation."""
import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def refinement_build(monkeypatch):
    directory = Path(__file__).resolve().parents[1] / "scripts" / "build"
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location("refinement_build_cli", directory / "refine_scene.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def files(tmp_path):
    candidate, target, backup = (tmp_path / name for name in ("candidate.blend", "house.blend", "backup.blend"))
    candidate.write_bytes(b"verified candidate")
    target.write_bytes(b"previous authoring source")
    return candidate, target, backup


def test_promotion_keeps_backup_and_uses_verified_bytes(refinement_build, tmp_path):
    candidate, target, backup = files(tmp_path)
    refinement_build.promote_candidate(candidate, target, backup,
        refinement_build.source_digest(candidate), refinement_build.source_digest(target))
    assert target.read_bytes() == b"verified candidate"
    assert backup.read_bytes() == b"previous authoring source"
    assert not list(tmp_path.glob("*.pending"))


def test_changed_candidate_cannot_replace_production(refinement_build, tmp_path):
    candidate, target, backup = files(tmp_path)
    expected = refinement_build.source_digest(candidate)
    candidate.write_bytes(b"different candidate after QA")
    with pytest.raises(RuntimeError, match="Candidate file changed"):
        refinement_build.promote_candidate(candidate, target, backup, expected, refinement_build.source_digest(target))
    assert target.read_bytes() == b"previous authoring source"
    assert not backup.exists()
    assert not list(tmp_path.glob("*.pending"))


def test_corrupt_staging_copy_cannot_replace_production(refinement_build, tmp_path, monkeypatch):
    candidate, target, backup = files(tmp_path)
    real_copy = refinement_build.shutil.copy2

    def corrupt_staging(source, destination, *args, **kwargs):
        result = real_copy(source, destination, *args, **kwargs)
        if str(destination).endswith(".pending"):
            Path(destination).write_bytes(b"bad staging copy")
        return result

    monkeypatch.setattr(refinement_build.shutil, "copy2", corrupt_staging)
    with pytest.raises(RuntimeError, match="Staged candidate file changed"):
        refinement_build.promote_candidate(candidate, target, backup,
            refinement_build.source_digest(candidate), refinement_build.source_digest(target))
    assert target.read_bytes() == b"previous authoring source"
    assert not backup.exists()
    assert not list(tmp_path.glob("*.pending"))
