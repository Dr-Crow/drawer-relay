"""Offline workflow matrix for both CircleCI files. Requires PyYAML."""
from pathlib import Path
import re
import yaml

base = dict(integration_source="github_app",event_name="push",git_repo_owner="Dr-Crow",
            git_repo_name="drawer-relay",git_branch="main",git_tag="")
matrix = [({},True), (dict(git_branch="feature/test"),True),
          (dict(event_name="pull_request"),False),
          (dict(event_name="pull_request",git_repo_owner="fork"),False),
          (dict(git_repo_owner="fork"),False),(dict(git_repo_name="elsewhere"),False),
          (dict(git_branch="",git_tag="v0.8.0"),False),(dict(git_branch=""),False),
          (dict(event_name="api"),False),(dict(event_name="schedule"),False),
          (dict(integration_source="github"),False)]
def allows(expression,event):
    conditions=expression.split(' and ')
    assert len(conditions)==6
    for clause in conditions:
        m=re.fullmatch(r'pipeline\.([a-z._]+) (==|!=) "([^"]*)"',clause)
        assert m,clause
        key,op,value=m.groups()
        if (event[key.replace('.','_')]==value)!=(op=='=='):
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
        assert len(jobs)==2 and set(cfg['jobs'])==set(jobs)
        assert 'context:' not in p.read_text() and 'GH_TOKEN' not in p.read_text()
    else:
        assert len(jobs)==4
        for n,label in enumerate(['sign','publish'],2):
            job=jobs[n][label]
            assert job['filters']=={'branches':{'only':'main'}}
            assert job['context']=='drawer-relay-'+label
        assert jobs[2]['sign']['requires']==jobs[:2]
        assert jobs[3]['publish']['requires']==['sign']
        assert 'serial-group' in jobs[3]['publish']
print('PASS 22 workflow cases, context separation and main-only release dependency chain')
