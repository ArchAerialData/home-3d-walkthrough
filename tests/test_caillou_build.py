"""TV wrapper failures must not turn stale reports into successful acceptance."""
import importlib.util
import json
from pathlib import Path
import subprocess

import pytest


@pytest.fixture
def wrapper(monkeypatch):
    directory = Path(__file__).resolve().parents[1] / 'scripts/build'
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location('caillou_build_cli', directory / 'caillou_variant.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    monkeypatch.setattr(module.subprocess, 'check_output', lambda *a, **kw: 'Blender 5.3.0\n')
    return module


def inputs(module, repo):
    house = repo / 'source/blender/house.blend'; house.parent.mkdir(parents=True)
    house.write_bytes(b'protected-house')
    blend = house.with_name('caillou-tv.blend'); blend.write_bytes(b'supplement')
    asset = repo / 'build/caillou/caillou-tv.glb'; asset.parent.mkdir(parents=True)
    asset.write_bytes(b'overlay')
    record = {'path':asset.relative_to(repo).as_posix(),'sha256':module.digest(asset),'bytes':asset.stat().st_size}
    receipt = {'passed':True,'errors':[],'house_sha256':module.digest(house),
               'blend':{'sha256':module.digest(blend)},'asset':record}
    saved = {'passed':True,'errors':[],'house_sha256':module.digest(house),
             'blend_sha256':module.digest(blend),'asset':record}
    (asset.parent / 'overlay.json').write_text(json.dumps(receipt))
    (asset.parent / 'saved-report.json').write_text(json.dumps(saved))
    return house,blend,asset


@pytest.mark.parametrize('export_only',[False,True])
def test_isolated_commands_and_bound_success(wrapper,tmp_path,monkeypatch,export_only):
    inputs(wrapper,tmp_path); calls=[]
    monkeypatch.setattr(wrapper.subprocess,'run',lambda command,**kw:calls.append((command,kw)))
    assert wrapper.build_and_verify('blender',repo=tmp_path,export_only=export_only)['passed']
    assert len(calls)==2
    for command,kwargs in calls:
        assert command[command.index('--python-exit-code')+1]=='1'
        assert command[command.index('--python')+1]==str(tmp_path/'scripts/blender/caillou_variant.py')
        assert kwargs=={'cwd':tmp_path,'check':True}
    assert ('--export-only' in calls[0][0]) is export_only
    assert calls[1][0][-1]=='--verify'


def test_build_failure_stops_before_reopen(wrapper,tmp_path,monkeypatch):
    inputs(wrapper,tmp_path); calls=[]
    def fail(command,**kwargs):
        calls.append(command); raise subprocess.CalledProcessError(1,command)
    monkeypatch.setattr(wrapper.subprocess,'run',fail)
    with pytest.raises(subprocess.CalledProcessError): wrapper.build_and_verify('blender',repo=tmp_path)
    assert len(calls)==1


@pytest.mark.parametrize('changed,export_only,error',[('house',False,'house.blend changed'),('blend',True,'authoring .blend changed'),('asset',False,'exported GLB')])
def test_changed_evidence_is_rejected(wrapper,tmp_path,monkeypatch,changed,export_only,error):
    house,blend,asset=inputs(wrapper,tmp_path)
    def run(*args,**kwargs):
        {'house':house,'blend':blend,'asset':asset}[changed].write_bytes(b'changed')
    monkeypatch.setattr(wrapper.subprocess,'run',run)
    with pytest.raises(RuntimeError,match=error): wrapper.build_and_verify('blender',repo=tmp_path,export_only=export_only)


def test_wrong_blender_version_runs_no_build(wrapper,tmp_path,monkeypatch):
    monkeypatch.setattr(wrapper.subprocess,'check_output',lambda *a,**kw:'Blender 6.0.0\n')
    monkeypatch.setattr(wrapper.subprocess,'run',lambda *a,**kw:pytest.fail('wrong version started build'))
    with pytest.raises(RuntimeError,match='5.3'): wrapper.build_and_verify('blender',repo=tmp_path)
