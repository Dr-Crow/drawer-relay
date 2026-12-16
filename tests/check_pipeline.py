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
    if not example:
        assert len(jobs)==4 and set(cfg['jobs'])=={'check','version-check','sign','candidate'}
        assert jobs[2]['candidate']=={'requires':jobs[:2],'filters':{'branches':{'only':'main'}}}
        assert jobs[3]['sign']=={'context':'drawer-relay-sign','requires':['candidate'],'filters':{'branches':{'only':'main'}}}
        assert p.read_text().count('context:')==1 and 'drawer-relay-publish' not in p.read_text()
        signer=str(cfg['jobs']['sign'])
        assert all('checkout' not in s for s in cfg['jobs']['sign']['steps'])
        assert 'sha256sum -c -' in signer and 'python3 -I ci/sign_candidate.py' in signer
        assert hashlib.sha256(Path('ci/sign_candidate.py').read_bytes()).hexdigest() in signer
        assert 'DR_P12' not in p.read_text()
    else:
        assert len(jobs)==4
        for n,label in enumerate(['sign','publish'],2):
            job=jobs[n][label]
            assert job['filters']=={'branches':{'only':'main'}}
            assert job['context']=='drawer-relay-'+label
        assert jobs[2]['sign']['requires']==jobs[:2]
        assert jobs[3]['publish']['requires']==['sign']
        assert 'serial-group' in jobs[3]['publish']
print(f'PASS {2*len(matrix)} workflow cases, context separation and main-only release dependency chain')
