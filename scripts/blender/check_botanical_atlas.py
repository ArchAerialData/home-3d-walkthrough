"""Cheap, read-only atlas/evidence binding; never reruns geometry captures."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

REPO = Path(__file__).resolve().parents[2]


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def validate_binding(stage, saved, candidate_sha256, repo=REPO):
    errors, rows = [], []
    if saved.get('passed') is not True or saved.get('errors') != [] or saved.get('blend_sha256') != candidate_sha256:
        errors.append('Passing native report does not bind these exact candidate bytes')
    if saved.get('source_sha256') != stage.get('source_sha256') or saved.get('predecessor_blend_sha256') != stage.get('predecessor_blend_sha256'):
        errors.append('Native/stage source or predecessor identity differs')
    files = stage['files']; expected = stage['expected']['detail_state']['images']
    if len(files) != 3 or {r['channel'] for r in files} != {'color', 'normal', 'orm'} or {r['image_name'] for r in files} != set(stage['added_image_names']):
        errors.append('Atlas must contain exactly the three declared color/normal/ORM masters')
    for record in files:
        path = (repo / record['path']).resolve()
        row = {'image_name': record['image_name'], 'channel': record['channel'], 'path': record['path'], 'passed': False}
        try:
            if not path.is_relative_to((repo / 'assets/textures/baked/botanical').resolve()):
                raise ValueError('Atlas path leaves its allowed asset folder')
            image = expected[record['image_name']]
            digest = file_hash(path)
            with path.open('rb') as stream:
                header = stream.read(24)
            if header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR':
                raise ValueError('Atlas master is not a PNG with an IHDR header')
            size = list(struct.unpack('>II', header[16:24]))
            if digest != record['sha256'] or digest != image['packed_sha256']:
                raise ValueError('Disk/declaration/verified packed-image bytes differ')
            if size != record['size'] or size != image['size']:
                raise ValueError('Disk/declaration/verified image dimensions differ')
            if image['colorspace'] != ('sRGB' if record['channel'] == 'color' else 'Non-Color'):
                raise ValueError('Verified map color-space differs from its channel')
            row.update(passed=True, sha256=digest, verified_packed_sha256=image['packed_sha256'], size=size, colorspace=image['colorspace'])
        except Exception as error:
            row['error'] = str(error); errors.append(f'{record["image_name"]}: {error}')
        rows.append(row)
    return {'passed': not errors, 'errors': errors, 'maps': rows}


def main():
    import bpy
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-report', default='build/botanical/botanical-report.json')
    parser.add_argument('--native-report', default='build/verify/botanical-saved-report.json')
    parser.add_argument('--report', default='build/verify/botanical-atlas-binding.json')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    candidate = Path(bpy.data.filepath); candidate_sha = file_hash(candidate)
    stage_path, native_path = (REPO / args.stage_report).resolve(), (REPO / args.native_report).resolve()
    stage_bytes, native_bytes = stage_path.read_bytes(), native_path.read_bytes()
    stage, saved = json.loads(stage_bytes), json.loads(native_bytes)
    embedded_text = bpy.data.texts['scene.botanical.json'].as_string()
    embedded = json.loads(embedded_text)
    result = validate_binding(stage, saved, candidate_sha)
    embedded_equal = embedded == stage and canonical_hash(embedded) == canonical_hash(stage)
    if not embedded_equal:
        result['passed'] = False; result['errors'].append('External stage JSON differs from the candidate embedded botanical contract')
    result.update(schema_version=1, blend_sha256=candidate_sha,
        native_report_path=args.native_report, native_report_sha256=hashlib.sha256(native_bytes).hexdigest(),
        stage_json_path=args.stage_report, stage_json_sha256=hashlib.sha256(stage_bytes).hexdigest(),
        embedded_stage_sha256=hashlib.sha256(embedded_text.encode()).hexdigest(),
        canonical_stage_sha256=canonical_hash(embedded), external_equals_embedded=embedded_equal,
        scope='Same-candidate passing native capture proves packed images; this focused check binds all three declared masters to exact disk bytes and proves external/embedded stage identity. No geometry check or Blender save is performed.')
    if file_hash(candidate) != candidate_sha or native_path.read_bytes() != native_bytes or stage_path.read_bytes() != stage_bytes:
        result['passed'] = False; result['errors'].append('Candidate or evidence changed during read-only verification')
    output = (REPO / args.report).resolve()
    if not output.is_relative_to((REPO / 'build').resolve()):
        raise ValueError('Atlas proof must remain under build/')
    output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'passed': result['passed'], 'errors': result['errors'], 'maps': len(result['maps']), 'report': str(output)}), flush=True)
    if not result['passed']:
        raise RuntimeError('Botanical atlas binding failed')


if __name__ == '__main__':
    main()
