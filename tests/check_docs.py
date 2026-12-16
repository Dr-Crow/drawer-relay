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
assert 'put secure selected_search_engine ' + manifest.attrib['package'] in guide
assert 'delete secure selected_search_engine' in guide and 'ORIGINAL_PACKAGE' in guide
assert 'pm grant' not in guide and 'pm clear' not in guide
assert len(re.findall(r'<img [^>]*alt="[^"]+"',readme)) == 4
cfg = (root / '.circleci/config.yml').read_text()
assert 'pipeline.event.name == "push"' in cfg and 'pipeline.integration_source == "github_app"' in cfg
if 'publish' in cfg:
    assert cfg == (root / '.circleci/config.yml.example').read_text()
print(f'PASS {len(docs)} docs, {count} local links and images, version, rollback and push-only filter')
