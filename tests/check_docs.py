"""Validate local docs and release boundaries without a network connection."""
from pathlib import Path
from urllib.parse import urlsplit
import re
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
docs = sorted(root.glob("*.md")) + sorted((root / "docs").glob("*.md"))
count = 0
for path in docs:
    data = path.read_text()
    targets = re.findall(r'\]\(([^)]+)\)|<img [^>]*src="([^"]+)"', data)
    for link, img in targets:
        url = urlsplit(link or img)
        if url.scheme == "https":
            continue
        assert not url.scheme and not url.netloc, (path, url)
        target = (path.parent / url.path).resolve() if url.path else path
        assert root in target.parents and target.is_file(), (path, url)
        if url.fragment:
            headers = re.findall(r'^#+ (.+)$', target.read_text(), re.M)
            assert url.fragment in [x.lower().replace(' ', '-') for x in headers], (path, url)
        count += 1
    assert data.count('```') % 2 == 0, path

readme = (root / 'README.md').read_text()
manifest = ET.parse(root / 'AndroidManifest.xml').getroot()
version = manifest.attrib['{http://schemas.android.com/apk/res/android}versionName']
assert version + ' preview' in readme
guide = (root / 'Pixel-bottom-bar.md').read_text()
dock = ET.parse(root / 'res/values/dock.xml').getroot()
steps = {e.attrib['name']:e.text.replace(r'\n\n', '\n') for e in dock.findall('string') if e.attrib['name'].startswith('adb_')}
assert list(steps) == ['adb_checks','adb_enable','adb_restore','adb_unset','adb_google']
assert re.findall(r'```sh\n(.*?)\n```', readme, re.S) == list(steps.values())
pkg = manifest.attrib['package']
role = 'android.app.role.SEARCH_ENGINE'
get_role = f'adb shell cmd role get-role-holders --user 0 {role}'
add = f'adb shell cmd role add-role-holder --user 0 {role} '
base = 'adb shell settings --user 0 '
keys = ['user_setup_search_engine','selected_search_engine']
assert steps['adb_checks'].splitlines() == ['adb devices','adb shell am get-current-user',
    'adb shell pm path --user 0 '+pkg,base+'get secure search_engine_role_available',get_role,
    *[base+'get secure '+k for k in keys]]
assert steps['adb_enable'].splitlines() == [*[base+'put secure '+k+' '+pkg for k in keys],add+pkg,get_role]
assert steps['adb_restore'].splitlines() == [base+'put secure '+k+' ORIGINAL_'+v for k,v in zip(keys,['SETUP','SELECTED'])]
assert steps['adb_unset'].splitlines() == [base+'delete secure '+k for k in keys]
assert steps['adb_google'].splitlines() == [add+'com.google.android.googlequicksearchbox',get_role]
for forbidden in ['pm grant','pm clear','set-bypassing-role-qualification','put secure search_engine_role_available']:
    assert forbidden not in readme + guide
print('PASS matching wizard and README commands for owner, role, separate saved values and Google rollback')
assert len(re.findall(r'<img [^>]*alt="[^"]+"',readme)) == 4
cfg = (root / '.circleci/config.yml').read_text()
assert 'pipeline.event.name == "push"' in cfg and 'pipeline.integration_source == "github_app"' in cfg
if 'publish' in cfg:
    assert cfg == (root / '.circleci/config.yml.example').read_text()
print(f'PASS {len(docs)} docs, {count} local links and images, version, rollback and push-only filter')
