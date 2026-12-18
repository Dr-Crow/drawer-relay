"""Use the restricted context only after a separate job built the candidate."""
import base64, hashlib, json, os, re, subprocess, tempfile, zipfile
from pathlib import Path

def require(ok):
    if not ok:
        raise SystemExit('Signing policy rejected the job or APK')

os.umask(0o077)
e = os.environ
blob = e.pop('DR_P12_BASE64', '')
password = e.pop('DR_P12_PASSWORD', '')
require(e['CIRCLE_BRANCH'] == 'main' and not e.get('CIRCLE_TAG') and not e.get('GH_TOKEN'))
require(e['CIRCLE_PROJECT_USERNAME'] + '/' + e['CIRCLE_PROJECT_REPONAME'] ==
        e['DR_REPO'] == 'Dr-Crow/drawer-relay')
require(e['DR_PUBLIC_CERT_SHA256'] == '344fcb5d20aa227157c561a6da4f6c96bbdfdf80eb8f441016e9bd37f1a4962c')
require(blob and password)
plan = json.loads(Path('dist/plan/version.json').read_text())
version, head = plan['version'], plan['head']
require(re.fullmatch(r'[0-9a-f]{40}', head) and e['CIRCLE_SHA1'] == head)
require(re.fullmatch(r'[0-9]{1,4}[.][0-9]{1,3}[.][0-9]{1,3}', version))
major, minor, patch = map(int, version.split('.'))
require(7000 < plan['code'] == major*1000000 + minor*1000 + patch <= 2100000000)
src = Path('dist/candidate/aligned.apk')
require(src.is_file() and not src.is_symlink())
with zipfile.ZipFile(src) as z:
    require(len(set(z.namelist())) == len(z.namelist()))
    require(z.read('assets/drawer-relay.commit') == head.encode())
bt = Path(e['ANDROID_HOME'])/'build-tools/36.0.0'
badging = subprocess.check_output([bt/'aapt2','dump','badging',src], text=True).splitlines()[0]
require(badging.startswith(f"package: name='local.drawerrelay' versionCode='{plan['code']}' versionName='{version}'"))
out = Path('dist/release')
out.mkdir()
apk = out/('Drawer-Relay-'+version+'.apk')
with tempfile.TemporaryDirectory() as temp:
    key = Path(temp)/'release.p12'
    key.write_bytes(base64.b64decode(blob, validate=True))
    subprocess.run([bt/'apksigner','sign','--ks',key,'--ks-pass','stdin',
                    '--v4-signing-enabled','false','--out',apk,src],
                   input=(password+'\n').encode(), check=True)
certs = subprocess.check_output([bt/'apksigner','verify','--print-certs',apk], text=True)
require(re.findall(r'^Signer #\d+ certificate SHA-256 digest: (\w+)$', certs, re.M) ==
        [e['DR_PUBLIC_CERT_SHA256']])
subprocess.run([bt/'zipalign','-c','4',apk], check=True)
(out/'SHA256SUMS').write_text(hashlib.sha256(apk.read_bytes()).hexdigest()+'  '+apk.name+'\n')
print('Verified production signature and checksum for', apk.name)
