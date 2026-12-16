"""Compile and inspect a versioned APK without a production key."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from sign import stamp, validate


def prepare(plan, env, head):
    if any(env.get(key) for key in ('DR_P12_BASE64', 'DR_P12_PASSWORD', 'GH_TOKEN', 'DR_SIGN_DIR')):
        raise ValueError('Unexpected credential in the build job')
    validate(dict(env, DR_REPO='Dr-Crow/drawer-relay'), plan['head'])
    if plan['head'] != head:
        raise ValueError('Incorrect checkout')


def main():
    plan = json.loads(Path('dist/plan/version.json').read_text())
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    prepare(plan, os.environ, head)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        for item in ('AndroidManifest.xml', 'build.sh', 'ci', 'res', 'src', 'tests'):
            if Path(item).is_dir():
                shutil.copytree(item, work/item, ignore=shutil.ignore_patterns('__pycache__'))
            else:
                shutil.copyfile(item, work/item)
        stamp(work, plan)
        subprocess.run(['bash', 'build.sh'], cwd=work, check=True,
                       env=dict(os.environ, DR_BUILD_COMMIT=head))
        # The aligned APK precedes local test signing. Discard all test keys.
        apk, = (work/'build').glob('run-*/aligned.apk')
        out = Path('dist/candidate')
        out.mkdir()
        shutil.copyfile(apk, out/'aligned.apk')


if __name__ == '__main__':
    main()
