"""Accept only CircleCI's four successful statuses on this commit and a pinned Android signer."""
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import subprocess
import time
import urllib.request
import zipfile

REPO = 'Dr-Crow/drawer-relay'
CERT = '344fcb5d20aa227157c561a6da4f6c96bbdfdf80eb8f441016e9bd37f1a4962c'
NAMES = ('check', 'version-check', 'candidate', 'sign')
LINK = re.compile(r'https://app\.circleci\.com/workflow/([0-9a-f-]{36})/job/([0-9a-f-]{36})')


def signing_job(statuses):
    latest = {}
    for row in statuses:  # GitHub returns newest first.
        if (row.get('creator') or {}).get('id') != 127350680:
            continue
        latest.setdefault(row['context'], row)
    workflow = None
    for name in NAMES:
        status = latest.get('ci/circleci: ' + name)
        if not status or status['state'] == 'pending':
            return None
        if status['state'] != 'success':
            raise ValueError('CircleCI failed')
        match = LINK.fullmatch(status.get('target_url') or '')
        if not match or workflow and match[1] != workflow:
            raise ValueError('Invalid or mixed workflow')
        workflow, job = match.groups()
    return job


def wait_for_sign(head):
    for _ in range(90):
        raw = subprocess.check_output(['gh', 'api', f'repos/{REPO}/commits/{head}/statuses?per_page=100'])
        job = signing_job(json.loads(raw))
        if job:
            return job
        time.sleep(15)
    raise TimeoutError('CircleCI signing timeout')


def verify(apk, checksum, plan, tools):
    if checksum != sha256(apk.read_bytes()).hexdigest()+'  '+apk.name+'\n':
        raise ValueError('Checksum mismatch')
    text = subprocess.check_output([tools/'apksigner', 'verify', '--print-certs', apk], text=True)
    if re.findall(r'^Signer #\d+ certificate SHA-256 digest: (\w+)$',text,re.M) != [CERT]:
        raise ValueError('Invalid Android signer')
    with zipfile.ZipFile(apk) as z:
        if len(set(z.namelist()))!=len(z.namelist()) or z.read('assets/drawer-relay.commit') != plan['head'].encode():
            raise ValueError('Wrong APK commit')
    badging = subprocess.check_output([tools/'aapt2','dump','badging',apk],text=True)
    if not badging.startswith(f"package: name='local.drawerrelay' versionCode='{plan['code']}' versionName='{plan['version']}'"):
        raise ValueError('Wrong package or version')


def main():
    e = os.environ
    head = e['GITHUB_SHA']
    if (e['GITHUB_REPOSITORY']!=REPO or e['GITHUB_EVENT_NAME']!='push' or
        e['GITHUB_REF']!='refs/heads/main' or not re.fullmatch('[0-9a-f]{40}',head)):
        raise ValueError('Unexpected workflow')
    plan = json.loads(Path('dist/plan/version.json').read_text())
    if plan['head']!=head or not re.fullmatch(r'\d+\.\d+\.\d+',plan['version']):
        raise ValueError('Plan mismatch')
    job = e.get('VERIFIED_JOB') or wait_for_sign(head)
    if not re.fullmatch('[a-f0-9-]{36}',job):
        raise ValueError('Unexpected job ID')
    out = Path('dist/release')
    out.mkdir()
    apk = out/f"Drawer-Relay-{plan['version']}.apk"
    checksum = out/'SHA256SUMS'
    for path,limit in ((apk,32*1024*1024),(checksum,512)):
        url = f'https://output.circle-artifacts.com/output/job/{job}/artifacts/0/dist/release/{path.name}'
        with urllib.request.urlopen(url,timeout=40) as response:
            data=response.read(limit+1)
        if not data or len(data)>limit:
            raise ValueError('Invalid artifact size')
        path.write_bytes(data)
    verify(apk, checksum.read_text(), plan, Path(e['ANDROID_HOME'])/'build-tools/36.0.0')
    digest=sha256(apk.read_bytes()).hexdigest()
    if e.get('VERIFIED_JOB'):
        if e['VERIFIED_DIGEST']!=digest or e['VERIFIED_TAG']!='v'+plan['version']:
            raise ValueError('Job, digest or tag changed between verification and publication')
    else:
        with open(e['GITHUB_OUTPUT'],'a') as f:
            print('job='+job,'digest='+digest,'tag=v'+plan['version'],sep='\n',file=f)
    print('Verified build', head, 'v'+plan['version'], digest)
    print('Verified CircleCI reports, signing certificate, version, commit and checksum')


if __name__=='__main__':
    main()
