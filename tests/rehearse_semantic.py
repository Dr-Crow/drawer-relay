"""Disposable, entirely local rehearsal from a Conventional Commit to a verified Android APK."""
from pathlib import Path
import os, shutil, tempfile, subprocess, base64, hashlib, json, secrets

root=Path.cwd()
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'project'
    p.mkdir()
    for item in ('AndroidManifest.xml','src','res','tests','ci','build.sh'):
        if Path(item).is_dir():
            shutil.copytree(item,p/item,ignore=shutil.ignore_patterns('__pycache__'))
        else:
            shutil.copyfile(item,p/item)
    env={k:os.environ[k] for k in ('PATH','LANG','JAVA_HOME','ANDROID_HOME','ANDROID_SDK_ROOT','BT','PLATFORM') if k in os.environ}
    env.update(HOME=td, GIT_CONFIG_NOSYSTEM='1', GIT_ALLOW_PROTOCOL='file',
               GIT_AUTHOR_NAME='Test', GIT_COMMITTER_NAME='Test',
               GIT_AUTHOR_EMAIL='test@example.invalid',GIT_COMMITTER_EMAIL='test@example.invalid')
    def run(*args, capture=False):
        return subprocess.run(args,cwd=p,env=env,check=True,stdout=subprocess.PIPE if capture else None).stdout
    run('git','init','-q','-b','main')
    run('git','add','.')
    run('git','commit','-qm','chore: baseline')
    run('git','tag','v0.7.0')
    run('git','commit','-q','--allow-empty','-m','feat: add shortcut')
    head=run('git','rev-parse','HEAD',capture=True).decode().strip()
    run('node',str(root/'ci/plan.mjs'))
    plan=json.loads((p/'dist/plan/version.json').read_text())
    assert plan==dict(head=head,previous='0.7.0',version='0.8.0',code=8000,type='minor')
    assert 'add shortcut' in (p/'dist/plan/notes.md').read_text()
    key=Path(td)/'temporary.p12'
    env['TEST_PASS']=secrets.token_hex(24)
    opts=['-keystore',str(key),'-storetype','PKCS12','-alias','demo','-storepass:env','TEST_PASS']
    run('keytool','-genkeypair',*opts,'-keyalg','RSA','-keysize','2048','-validity','1','-dname','CN=Disposable rehearsal','-keypass:env','TEST_PASS')
    fingerprint=hashlib.sha256(run('keytool','-exportcert',*opts,capture=True)).hexdigest()
    env.update(CIRCLE_BRANCH='main',CIRCLE_SHA1=head,CIRCLE_PROJECT_USERNAME='Dr-Crow',
               CIRCLE_PROJECT_REPONAME='drawer-relay',DR_REPO='Dr-Crow/drawer-relay',
               DR_P12_PASSWORD=env.pop('TEST_PASS'),DR_P12_BASE64=base64.b64encode(key.read_bytes()).decode(),
               DR_PUBLIC_CERT_SHA256=fingerprint)
    run('python3','ci/sign.py')
    del env['DR_P12_BASE64'],env['DR_P12_PASSWORD']
    assert (p/'AndroidManifest.xml').read_bytes()==(root/'AndroidManifest.xml').read_bytes()
    apk=p/'dist/release/Drawer-Relay-0.8.0.apk'
    bt=Path(env['BT']) if 'BT' in env else Path(env.get('ANDROID_HOME') or env['ANDROID_SDK_ROOT'])/'build-tools/36.0.0'
    badging=run(bt/'aapt2','dump','badging',apk,capture=True).decode().splitlines()[0]
    assert "versionCode='8000'" in badging and "versionName='0.8.0'" in badging
    assert 'Drawer Relay 0.8.0' in run(bt/'aapt2','dump','resources',apk,capture=True).decode()
    assert fingerprint in run(bt/'apksigner','verify','--print-certs',apk,capture=True).decode()
    assert (p/'dist/release/SHA256SUMS').read_text()==hashlib.sha256(apk.read_bytes()).hexdigest()+'  '+apk.name+'\n'
    print('PASS synthetic feat commit, notes, signed Android 0.8.0 (8000), footer, checksum and unchanged checkout')
