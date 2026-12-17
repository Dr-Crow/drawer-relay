"""Offline workflow matrix for both CircleCI files. Requires PyYAML."""
from pathlib import Path
import re
import hashlib
import yaml

base = {
    "integration_source": "github_app",
    "event.name": "push",
    "event.github.repository.owner.login": "Dr-Crow",
    "event.github.repository.name": "drawer-relay",
    "git.repo_id": "1499768142",
    "event.github.ref": "refs/heads/main",
}
matrix = [
    ({}, True),
    ({"event.github.ref": "refs/heads/feature/test"}, True),
    ({"event.github.ref": "refs/heads/v0.8.0"}, True),
    ({"event.github.ref": "refs/tags/v0.8.0"}, False),
    ({"event.github.ref": "refs/pull/2/head"}, False),
    ({"event.github.ref": ""}, False),
    ({"event.github.ref": None}, False),
    ({"event.github.repository.owner.login": "fork"}, False),
    ({"event.github.repository.name": "other"}, False),
    ({"git.repo_id": "1234"}, False),
    ({"integration_source": "github"}, False),
    ({"event.name": "pull_request"}, False),
    ({"event.name": "pull_request", "event.github.repository.owner.login": "fork"}, False),
    ({"event.name": "api"}, False),
    ({"event.name": "schedule"}, False),
]

def allows(expression, event):
    conditions = expression.split(" and ")
    assert len(conditions) == len(base)
    for clause in conditions:
        m = re.fullmatch(r'pipeline\.([a-z._]+) (==|starts-with) "([^"]*)"', clause)
        assert m, clause
        key, op, value = m.groups()
        actual = event[key]
        if not isinstance(actual, str):
            return False
        if not (actual == value if op == "==" else actual.startswith(value)):
            return False
    return True

for example in (False,True):
    p=Path('.circleci/config.yml'+('.example' if example else ''))
    cfg=yaml.safe_load(p.read_text())
    assert list(cfg['workflows'])==['push']
    workflow=cfg['workflows']['push']
    for changes,result in matrix:
        assert allows(workflow['when'],dict(base,**changes))==result,changes
    jobs=workflow['jobs']
    assert jobs[:2]==['check','version-check']
    assert p.read_text()==Path('.circleci/config.yml').read_text()
    assert len(jobs)==7 and set(cfg['jobs'])=={'check','version-check','sign','candidate','verify-release','publish','confirm-release'}
    for job,previous in zip(jobs[2:], [jobs[:2], ['candidate'], ['sign'], ['verify-release'], ['publish']]):
        name,=job
        assert job[name]['requires']==previous
        assert job[name]['filters']=={'branches':{'only':'main'}}
        assert job[name].get('context')==('drawer-relay-'+name if name in ('sign','publish') else None)
    assert 'serial-group' in jobs[5]['publish']
    assert p.read_text().count('context:')==2
    signer=str(cfg['jobs']['sign'])
    assert all('checkout' not in s for s in cfg['jobs']['sign']['steps'])
    assert 'sha256sum -c -' in signer and 'python3 -I ci/sign_candidate.py' in signer
    assert hashlib.sha256(Path('ci/sign_candidate.py').read_bytes()).hexdigest() in signer
    assert 'DR_P12' not in p.read_text()
    assert 'verify_workspace.py' in str(cfg['jobs']['verify-release'])
    assert 'env -u DR_RELEASE_TOKEN npm ci --ignore-scripts' in str(cfg['jobs']['publish'])
    assert 'node ci/publish.mjs' in str(cfg['jobs']['publish'])
    assert 'cat ci/publisher' in str(cfg['jobs']['publish'])
    assert 'python3 -I ci/release_gate.py' in str(cfg['jobs']['confirm-release'])
    assert 'context' not in jobs[-1]['confirm-release']
assert Path('ci/publisher').read_text() in ('circleci\n','actions\n')
actions=yaml.safe_load(Path('.github/workflows/release.yml').read_text())['jobs']
assert "needs.verify.outputs.publisher == 'actions'" in actions['publish']['if']
assert 'cat ci/publisher' in str(actions['verify']['steps'])
assert 'GITHUB_TOKEN' in actions['publish']['steps'][-2]['env']
assert actions['publish']['steps'][-2]['run']=='node ci/publish-actions.mjs'
assert actions['publish']['steps'][-1]['run']=='python3 -I ci/release_gate.py'
assert 'DR_RELEASE_TOKEN' not in str(actions)
print(f'PASS {2*len(matrix)} workflow cases, context separation and main-only release dependency chain')
