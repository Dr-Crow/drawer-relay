"""Accept only CircleCI's four successful statuses on this commit and a pinned Android signer."""
from hashlib import sha256
import re
import subprocess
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
