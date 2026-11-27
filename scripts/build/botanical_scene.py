"""Build, verify, optimize and explicitly promote the botanical geometry stage."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import shutil
import subprocess
import sys
from detail_scene import (artifact,read_json,write_json,require_artifact,require_digest,validate_saved_report,
    validate_browser_report,validate_geometry_report,optimize_delivery)
from rebuild_baseline import find_blender
from upgrade_materials import source_digest,require_unchanged_source
from refine_scene import promote_candidate

REPO=Path(__file__).resolve().parents[2]
OUT=REPO/'build/botanical'


def promote(browser_path):
    receipt_path=OUT/'build-report.json';receipt_artifact=artifact(receipt_path);receipt=read_json(receipt_path)
    if not receipt.get('local_checks_passed'):raise RuntimeError('Passing local botanical checks required')
    candidate=require_artifact(receipt['candidate']);digest=receipt['candidate']['sha256']
    if not candidate.is_relative_to(REPO/'build'):raise RuntimeError('Promote only a generated candidate')
    for record in receipt['evidence']:require_artifact(record)
    saved=read_json(require_artifact(receipt['saved_report']));validate_saved_report(saved,digest)
    delivery=read_json(require_artifact(receipt['delivery_report']))
    for tier in delivery['exports']:
        for value in (tier,tier['unoptimized'],tier['optimization_report']):require_artifact(value)
    browser_artifact=artifact(browser_path);browser=read_json(browser_path)
    validate_browser_report(browser,digest,delivery)
    validate_geometry_report(REPO/'build/verify/botanical-geometry-report.json',digest,delivery)
    target=REPO/'source/blender/house.blend';old=receipt['predecessor_blend_sha256']
    require_unchanged_source(target,old)
    backup=OUT/f'previous-house.{old}.blend'
    require_artifact(receipt_artifact);require_artifact(browser_artifact)
    for record in receipt['evidence']:require_artifact(record)
    promote_candidate(candidate,target,backup,digest,old)
    result={'passed':True,'promoted_at':datetime.now(timezone.utc).isoformat(),'production':artifact(target),
        'candidate':receipt['candidate'],'backup':artifact(backup),'browser_report':browser_artifact,'build_receipt':receipt_artifact}
    write_json(OUT/'promotion-receipt.json',result);print(__import__('json').dumps(result,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender');parser.add_argument('--input',default='source/blender/house.blend')
    parser.add_argument('--export-only',action='store_true');parser.add_argument('--verify-existing',action='store_true')
    parser.add_argument('--reuse-saved-proof',action='store_true',help='With --verify-existing, reuse a passing saved check for the identical candidate SHA')
    parser.add_argument('--promote-verified',action='store_true')
    parser.add_argument('--browser-report',default='build/verify/botanical-browser-report.json')
    args=parser.parse_args();OUT.mkdir(parents=True,exist_ok=True)
    if args.reuse_saved_proof and not args.verify_existing:parser.error('--reuse-saved-proof requires --verify-existing')
    if args.promote_verified:return promote((REPO/args.browser_report).resolve())
    blender=find_blender(args.blender);node=shutil.which('node')
    if not node:raise RuntimeError('Node required')
    input_path=(REPO/args.input).resolve();input_record=artifact(input_path)
    target=REPO/'source/blender/house.blend';production_before=source_digest(target)
    def run(command):subprocess.run([str(c) for c in command],cwd=REPO,check=True)
    if not args.verify_existing:
        run([blender,'--background',input_path,'--python-exit-code','1','--python','scripts/blender/botanical_scene.py','--',*(['--export-only'] if args.export_only else [])])
    require_artifact(input_record)
    candidate=input_path if args.export_only or args.verify_existing else OUT/'house-botanical.blend'
    digest=source_digest(candidate)
    saved_path=REPO/'build/verify/botanical-saved-report.json'
    if not args.reuse_saved_proof:
        run([blender,'--background',candidate,'--python-exit-code','1','--python','scripts/blender/check_botanical_scene.py','--',
            '--botanical-report','build/botanical/botanical-report.json','--report','build/verify/botanical-saved-report.json'])
    saved=read_json(saved_path);validate_saved_report(saved,digest)
    delivery_path=OUT/'delivery-report.json';delivery=read_json(delivery_path)
    # A verified prior optimization is reusable only when all its bytes still match.
    if delivery.get('delivery_optimization')=='exact_bin_payload_deduplication':
        if delivery['blend_sha256']!=digest:raise RuntimeError('Stale optimized delivery')
        for entry in delivery['exports']:
            for value in (entry,entry['unoptimized'],entry['optimization_report']):require_artifact(value)
    else:
        write_json(OUT/'unoptimized-delivery-report.json',delivery)
        delivery,_=optimize_delivery(delivery,digest,run,node,prefix='botanical')
        write_json(delivery_path,delivery)
    run([node,'scripts/build/check_botanical_geometry.mjs'])
    geometry_path=REPO/'build/verify/botanical-geometry-report.json'
    validate_geometry_report(geometry_path,digest,delivery)
    require_unchanged_source(target,production_before);require_artifact(input_record)
    require_digest(candidate,digest,'Botanical candidate')
    stage=read_json(OUT/'botanical-report.json')
    if not args.export_only and not args.verify_existing and stage['predecessor_blend_sha256']!=input_record['sha256']:
        raise RuntimeError('Generated candidate does not derive from the selected input')
    evidence=[artifact(p) for p in (saved_path,delivery_path,geometry_path,OUT/'botanical-report.json')]
    for entry in delivery['exports']:
        evidence.extend(artifact(REPO/value['path']) for value in (entry,entry['unoptimized'],entry['optimization_report']))
    evidence.extend(artifact(REPO/item['path']) for item in stage['files'])
    result={'schema_version':1,'local_checks_passed':True,'status':'awaiting_browser_verification',
        'reused_identical_saved_proof':args.reuse_saved_proof,
        'candidate':artifact(candidate),'predecessor_blend_sha256':stage['predecessor_blend_sha256'],
        'production_before_sha256':production_before,'saved_report':artifact(saved_path),
        'delivery_report':artifact(delivery_path),'geometry_report':artifact(geometry_path),'evidence':evidence}
    write_json(OUT/'build-report.json',result)
    print(__import__('json').dumps(result,indent=2))


if __name__=='__main__':main()
