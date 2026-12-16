"""Run from the project root. Use a disposable test identity and no external services."""
import base64
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'ci'))
from version import version

v=version()
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td)
    project=tmp/'rehearsal'
    project.mkdir()
    for item in ('AndroidManifest.xml','build.sh','src','res','tests','ci'):
        p=Path(item)
        if p.is_dir():
            shutil.copytree(p,project/p,ignore=shutil.ignore_patterns('__pycache__'))
        else:
            shutil.copyfile(p,project/p)
    env={k:os.environ[k] for k in ('PATH','HOME','LANG','JAVA_HOME','ANDROID_HOME','ANDROID_SDK_ROOT','BT','PLATFORM') if k in os.environ}
    key=tmp/'disposable.p12'
    env['TEST_PASS']=secrets.token_hex(24)
    args=['-keystore',str(key),'-storetype','PKCS12','-alias','rehearsal','-storepass:env','TEST_PASS']
    def run(cmd,**kw):
        return subprocess.run(cmd,cwd=project,env=env,check=True,**kw)
    run(['keytool','-genkeypair',*args,'-keyalg','RSA','-keysize','2048','-validity','2',
         '-dname','CN=Disposable local rehearsal','-keypass:env','TEST_PASS'])
    cert=run(['keytool','-exportcert',*args],stdout=subprocess.PIPE).stdout
    expected=hashlib.sha256(cert).hexdigest()
    env.update(CIRCLE_PROJECT_USERNAME='example',CIRCLE_PROJECT_REPONAME='relay',
               DR_REPO='example/relay',CIRCLE_TAG='v'+v,DR_PUBLIC_CERT_SHA256=expected,
               DR_P12_BASE64=base64.b64encode(key.read_bytes()).decode(),
               DR_P12_PASSWORD=env.pop('TEST_PASS'))
    run(['bash','ci/build.sh','release'])
    del env['DR_P12_PASSWORD'],env['DR_P12_BASE64']
    staged=project/'dist'/'release'
    assert sorted(p.name for p in staged.iterdir())==['Drawer-Relay-'+v+'.apk','SHA256SUMS']
    run([sys.executable,'tests/publish.py',str(staged)])
    print('PASS isolated release signing and simulated GitHub upload using staged APK and checksum')
