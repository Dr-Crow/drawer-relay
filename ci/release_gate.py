"""Check the two public downloads against the verified build. This entry point is read-only."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_circle import REPO, verify

URL = 'https://github.com/' + REPO


def require(condition, message):
    if not condition:
        raise ValueError(message)


def version_code(tag):
    require(re.fullmatch(r'v(0|[1-9]\d{0,3})\.(0|[1-9]\d{0,2})\.(0|[1-9]\d{0,2})', tag),
            'Invalid release tag')
    major, minor, patch = map(int, tag[1:].split('.'))
    code = major*1000000 + minor*1000 + patch
    require(7000 < code <= 2100000000, 'Version code outside release range')
    return code


def read_url(url, size):
    with urlopen(url, timeout=45) as response:
        return response.read(size + 1)


def tag_commit(tag):
    ref = 'refs/tags/' + tag
    # Semantic-release creates lightweight tags. Refuse missing or unexpected refs.
    raw = subprocess.check_output(['git', 'ls-remote', '--refs', URL+'.git', ref], text=True)
    return raw.strip().split('\t')[0] if raw.endswith('\t'+ref+'\n') else None


def verified_files(folder, tag, head, digest):
    plan = dict(head=head, version=tag[1:], code=version_code(tag))
    require(re.fullmatch('[0-9a-f]{40}', head), 'Invalid revision')
    apk = folder / ('Drawer-Relay-'+plan['version']+'.apk')
    sums = folder / 'SHA256SUMS'
    require(not folder.is_symlink() and set(folder.iterdir()) == {apk, sums}
            and all(p.is_file() and not p.is_symlink() for p in (apk, sums)), 'Unexpected files')
    files = {p.name:p.read_bytes() for p in (apk, sums)}
    require(sha256(files[apk.name]).hexdigest() == digest and
            files[sums.name] == (digest+'  '+apk.name+'\n').encode(), 'Receipt or checksum mismatch')
    tools = Path(os.environ['ANDROID_HOME']) / 'build-tools/36.0.0'
    verify(apk, files[sums.name].decode(), plan, tools)
    subprocess.run([tools/'zipalign','-c','4',apk], check=True)
    return files


def confirm(tag, head, files):
    version_code(tag)
    require(set(files) == {'Drawer-Relay-'+tag[1:]+'.apk','SHA256SUMS'}, 'Missing assets')
    require(tag_commit(tag) == head, 'Missing or mismatched remote tag')
    for name, expected in files.items():
        actual = read_url(f'{URL}/releases/download/{tag}/{name}', len(expected))
        require(actual == expected, 'Public download differs: '+name)
    require(tag_commit(tag) == head, 'Tag changed while verifying')
    print('PASS public APK and SHA256SUMS match the verified files', tag, head,
          sha256(files['Drawer-Relay-'+tag[1:]+'.apk']).hexdigest())


def confirm_public(tag, head, files):
    # CDN propagation can lag publication. Never retry a mismatch or modify a release.
    for attempt in range(4):
        try:
            return confirm(tag, head, files)
        except (URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(5 * (attempt+1))


def main():
    plan = json.loads(Path('dist/plan/version.json').read_text())
    mode = Path('ci/publisher').read_text().strip()
    head = subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()
    tag = 'v'+plan['version']
    env = os.environ
    require(plan['head'] == head and plan['code'] == version_code(tag), 'Wrong plan')
    if mode == 'circleci':
        receipt = json.loads(Path('dist/verified.json').read_text())
        require(env['CIRCLE_JOB']=='confirm-release' and env['CIRCLE_BRANCH']=='main' and
                env['CIRCLE_SHA1']==head==receipt['head'] and receipt['tag']==tag and
                receipt['workflow']==env['CIRCLE_WORKFLOW_ID'], 'Wrong workflow or receipt')
        digest = receipt['digest']
    else:
        require(mode=='actions' and env['GITHUB_REPOSITORY']==REPO and env['GITHUB_SHA']==head
                and env['GITHUB_REF']=='refs/heads/main' and env['VERIFIED_TAG']==tag, 'Wrong Actions run')
        digest = env['VERIFIED_DIGEST']
    require(not any(env.get(k) for k in ('DR_RELEASE_TOKEN','DR_P12_BASE64','DR_P12_PASSWORD',
                                         'GITHUB_TOKEN','GH_TOKEN')), 'Unexpected credentials')
    confirm_public(tag, head, verified_files(Path('dist/release'),tag,head,digest))


if __name__ == '__main__':
    main()
