"""Stamp only an isolated source copy before the protected Android build."""
from pathlib import Path
import os, re, json, subprocess, tempfile, shutil

def stamp(project, proposed):
    v = proposed['version']
    if not re.fullmatch(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)', v):
        raise ValueError('Expected a stable version')
    major,minor,patch=map(int,v.split('.'))
    code=major*1000000+minor*1000+patch
    if major>2099 or minor>999 or patch>999 or code!=proposed['code']:
        raise ValueError("Invalid Android code")
    manifest=project/'AndroidManifest.xml'
    xml=manifest.read_text()
    old=int(re.search(r'android:versionCode="(\d+)"',xml)[1])
    current=re.search(r'android:versionName="([0-9.]+)"',xml)[1]
    if code<=old or tuple(map(int,v.split('.')))<=tuple(map(int,current.split('.'))):
        raise ValueError('Version must advance')
    manifest.write_text(xml.replace(f'versionCode="{old}"',f'versionCode="{code}"')
                         .replace(f'versionName="{current}"',f'versionName="{v}"'))
    strings=project/'res/values/strings.xml'
    text=strings.read_text()
    preview = 'Drawer Relay '+current+' · Test build'
    if text.count(preview)!=1:
        raise ValueError("Unexpected app footer")
    strings.write_text(text.replace(preview,'Drawer Relay '+v+' · Release'))

def validate(env, head):
    if (env.get('CIRCLE_BRANCH')!='main' or env.get('CIRCLE_TAG')
        or env.get('DR_REPO')!='Dr-Crow/drawer-relay'
        or env.get('CIRCLE_PROJECT_USERNAME')!='Dr-Crow'
        or env.get('CIRCLE_PROJECT_REPONAME')!='drawer-relay'
        or env.get('CIRCLE_SHA1')!=head or not re.fullmatch('[0-9a-f]{40}',head)):
        raise ValueError('Unexpected signing destination, branch or commit')

if __name__=='__main__':
    plan=json.loads(Path('dist/plan/version.json').read_text())
    validate(os.environ,plan['head'])
    if subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()!=plan['head']:
        raise ValueError('Wrong checkout')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name in ('AndroidManifest.xml','build.sh','ci','res','src','tests'):
            if Path(name).is_dir():
                shutil.copytree(name,p/name,ignore=shutil.ignore_patterns('__pycache__'))
            else:
                shutil.copyfile(name,p/name)
        stamp(p,plan)
        env=dict(os.environ, DR_PLANNED_VERSION=plan['version'])
        subprocess.run(['bash','ci/build.sh','release'],cwd=p,env=env,check=True)
        shutil.copytree(p/'dist/release','dist/release')
