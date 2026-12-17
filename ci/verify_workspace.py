"""Verify the CircleCI workspace in a fresh job with no signing or publishing context."""
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import subprocess
import sys
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_circle import verify, REPO

def main():
    env = os.environ
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    workflow = str(UUID(env['CIRCLE_WORKFLOW_ID']))
    plan = json.loads(Path('dist/plan/version.json').read_text())
    if (env.get('CIRCLE_BRANCH') != 'main' or env.get('CIRCLE_TAG') or
        env['CIRCLE_PROJECT_USERNAME'] + '/' + env['CIRCLE_PROJECT_REPONAME'] != REPO or
        env['CIRCLE_SHA1'] != head or head != plan['head'] or
        any(env.get(k) for k in ('DR_P12_PASSWORD', 'DR_P12_BASE64', 'DR_RELEASE_TOKEN',
                                 'GH_TOKEN', 'GITHUB_TOKEN')) or
        not re.fullmatch(r'\d+\.\d+\.\d+', plan['version'])):
        raise ValueError('Invalid workflow or credential in verification job')
    folder = Path('dist/release')
    apk = folder / f"Drawer-Relay-{plan['version']}.apk"
    checksum = folder / 'SHA256SUMS'
    if (folder.is_symlink() or set(folder.iterdir()) != {apk, checksum} or
        any(p.is_symlink() or not p.is_file() for p in (apk, checksum))):
        raise ValueError('Invalid release contents')
    tools = Path(env['ANDROID_HOME']) / 'build-tools/36.0.0'
    verify(apk, checksum.read_text(), plan, tools)
    subprocess.run([tools/'zipalign', '-c', '4', apk], check=True)
    receipt = dict(workflow=workflow, head=head, tag='v'+plan['version'],
                   digest=sha256(apk.read_bytes()).hexdigest())
    with Path('dist/verified.json').open('x') as out:
        json.dump(receipt, out)
    print('Verified build', json.dumps(receipt, sort_keys=True))
    print('Verified signer, package, commit, version, alignment and checksum')

if __name__ == '__main__':
    main()
