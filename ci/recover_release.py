"""Manual, read-only by default. Recover only the original signed files for an existing tag."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_gate as gate
from verify_circle import REPO, signing_job


def gh(*args):
    return subprocess.check_output(['gh',*args])


def existing(tag):
    # Include authenticated drafts. Ambiguity and API failures must not look like absence.
    rows = json.loads(gh('api','--paginate','--slurp',f'repos/{REPO}/releases?per_page=100'))
    matches = [r for page in rows for r in page if r['tag_name']==tag]
    gate.require(len(matches)<=1, 'Ambiguous release records')
    return matches[0] if matches else None


def compare(record, files):
    if record is None:
        return set(files)
    gate.require(not record['prerelease'], 'Unexpected prerelease')
    missing = set(files)
    for asset in record['assets']:
        name = asset['name']
        gate.require(name in missing and asset['state']=='uploaded' and
                     asset['size']==len(files[name]), 'Unexpected, incomplete or duplicate asset')
        data = gh('api',f"repos/{REPO}/releases/assets/{int(asset['id'])}",
                  '-H','Accept: application/octet-stream')
        gate.require(data == files[name], 'Existing asset differs. Never overwrite it.')
        missing.remove(name)
    return missing


def recover(tag, head, digest, folder, apply=False):
    files = gate.verified_files(folder,tag,head,digest)

    def guard():
        gate.require(gate.tag_commit(tag)==head, 'Missing or changed tag. Stop recovery.')

    guard()
    record = existing(tag)
    missing = compare(record,files)
    print('Release state:', 'absent' if record is None else 'draft' if record['draft'] else 'public',
          'Missing:', sorted(missing))
    if record and not record['draft'] and not missing:
        return gate.confirm_public(tag,head,files)
    if not apply:
        print('Read-only inspection. Recovery still required.')
        return False
    if record is None:
        guard()
        gh('release','create',tag,'--repo',REPO,'--draft','--verify-tag','--target',head,
           '--title',tag,'--generate-notes')
        record = existing(tag)
        gate.require(record and record['draft'], 'Expected a draft for this tag')
        missing = compare(record, files)
    for name in sorted(missing):
        guard()
        # No --clobber. A race or interrupted upload must fail closed.
        gh('release','upload',tag,str(folder/name),'--repo',REPO)
    final = existing(tag)
    gate.require(final and final['id']==record['id'] and not compare(final,files),
                 'Release identity or assets changed')
    guard()
    if final['draft']:
        gh('api','--method','PATCH',f"repos/{REPO}/releases/{int(final['id'])}",'-F','draft=false')
    return gate.confirm_public(tag,head,files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag')
    parser.add_argument('head',help='Full SHA from the original verified build')
    parser.add_argument('digest',help='APK SHA-256 recorded during verification')
    parser.add_argument('--apply',action='store_true',help='Attach missing assets and publish the verified draft')
    args = parser.parse_args()
    gate.version_code(args.tag)
    gate.require(re.fullmatch('[a-f0-9]{40}',args.head) and re.fullmatch('[a-f0-9]{64}',args.digest),
                 'Invalid revision or checksum')
    gate.require(gate.tag_commit(args.tag)==args.head, 'Tag must already point at the verified revision')
    statuses = json.loads(gh('api',f'repos/{REPO}/commits/{args.head}/statuses?per_page=100'))
    job = signing_job(statuses)
    gate.require(job, 'Missing matching signing workflow')
    print('Using CircleCI sign job', job)
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        for name,limit in [('Drawer-Relay-'+args.tag[1:]+'.apk',32*1024*1024),('SHA256SUMS',512)]:
            data = gate.read_url(f'https://output.circle-artifacts.com/output/job/{job}/artifacts/0/dist/release/{name}',limit)
            gate.require(0<len(data)<=limit,'Empty or oversized asset')
            (folder/name).write_bytes(data)
        if recover(args.tag,args.head,args.digest,folder,args.apply) is False:
            raise SystemExit(2)


if __name__=='__main__':
    main()
