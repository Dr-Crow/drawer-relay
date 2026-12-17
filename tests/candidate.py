from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import shutil
sys.path.insert(0, 'ci')
from candidate import prepare, stamp

head = 'a' * 40
plan = dict(head=head, version='0.7.1', code=7001)
env = dict(CIRCLE_BRANCH='main', CIRCLE_PROJECT_USERNAME='Dr-Crow',
           CIRCLE_PROJECT_REPONAME='drawer-relay', CIRCLE_SHA1=head)
prepare(plan, env, head)
for override in [dict(CIRCLE_TAG='main'), dict(CIRCLE_BRANCH='pr'),
                 dict(CIRCLE_SHA1='b'*40), dict(CIRCLE_PROJECT_USERNAME='fork'),
                 *[{k:'unexpected'} for k in ('GH_TOKEN','DR_P12_BASE64','DR_P12_PASSWORD','DR_SIGN_DIR')]]:
    try:
        prepare(plan, dict(env, **override), head)
    except ValueError:
        continue
    raise AssertionError('Expected rejection')
with TemporaryDirectory() as temp:
    p = Path(temp)
    (p/'res/values').mkdir(parents=True)
    for item in ('AndroidManifest.xml','res/values/strings.xml'):
        shutil.copyfile(item, p/item)
    stamp(p, plan)
    assert 'versionCode="7001"' in (p/'AndroidManifest.xml').read_text()
    assert 'Drawer Relay 0.7.1 · Release' in (p/'res/values/strings.xml').read_text()
    assert '· Test build' in Path('res/values/strings.xml').read_text()
print('PASS credential-free candidate, stamp and rejection cases')
