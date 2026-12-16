"""Offline exercise of publication checks using fake git and gh, never a network command."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
from version import version

v=version()
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    for name in ('ci/guard.py','ci/version.py','ci/publish.sh','AndroidManifest.xml'):
        (root/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(name,root/name)
    for binary,code in {
        'git':'if [ "$2" = HEAD ]; then echo same; else echo "$TEST_TAG_COMMIT"; fi',
        'gh':'printf "%s\\n" "$@" > "$TEST_LOG"',
    }.items():
        script=root/binary
        script.write_text('#!/bin/sh\n'+code+'\n')
        script.chmod(0o700)
    release=root/'dist'/'release'
    release.mkdir(parents=True)
    apk=release/('Drawer-Relay-'+v+'.apk')
    if len(sys.argv)==2:
        src=Path(sys.argv[1])
        shutil.copyfile(src/apk.name,apk)
        shutil.copyfile(src/'SHA256SUMS',release/'SHA256SUMS')
    else:
        apk.write_bytes(b'fixture')
        (release/'SHA256SUMS').write_text(hashlib.sha256(b'fixture').hexdigest()+'  '+apk.name+'\n')
    log=root/'observed'
    env=dict(PATH=td+':'+os.environ['PATH'],TEST_LOG=str(log),TEST_TAG_COMMIT='same',
             CIRCLE_PROJECT_USERNAME='example',CIRCLE_PROJECT_REPONAME='relay',
             DR_REPO='example/relay', CIRCLE_TAG='v'+v, DR_PUBLIC_CERT_SHA256='a'*64,
             GH_TOKEN='fake-only')
    assert shutil.which('gh',path=env['PATH'])==str(root/'gh')
    def replay(success,**extra):
        if log.exists(): log.unlink()
        result=subprocess.run(['bash','ci/publish.sh'],cwd=root,env={**env,**extra},capture_output=True)
        assert (result.returncode==0)==success and log.exists()==success, result.stderr
    replay(True)
    assert log.read_text().splitlines()==['release','create','v'+v,apk.name,'SHA256SUMS',
           '--repo','example/relay','--verify-tag','--title','Drawer Relay '+v,'--generate-notes']
    replay(False,TEST_TAG_COMMIT='changed')
    replay(False,GH_TOKEN='')
    replay(False,DR_REPO='wrong/repo')
    apk.write_bytes(b'changed')
    replay(False)
    print('PASS offline release rehearsal and four negative cases')
