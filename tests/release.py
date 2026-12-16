from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'ci'))
from guard import check, PRIVATE_TEST_CERTS
from version import version

v = version()
ok = dict(CIRCLE_PROJECT_USERNAME='example', CIRCLE_PROJECT_REPONAME='relay',
          DR_REPO='example/relay', CIRCLE_TAG='v'+v, DR_PUBLIC_CERT_SHA256='a'*64)
check(ok,v,'a'*64)
bad = [dict(CIRCLE_TAG='v0.0.0-invalid'), dict(CIRCLE_TAG=''), dict(CIRCLE_BRANCH='main'),
       dict(DR_REPO='another/relay'), dict(DR_PUBLIC_CERT_SHA256=''),
       *[dict(DR_PUBLIC_CERT_SHA256=d) for d in PRIVATE_TEST_CERTS]]
for override in bad:
    try: check({**ok,**override},v)
    except ValueError: continue
    raise AssertionError(override)
for digest in ('', 'b'*64):
    try: check(ok,v,digest)
    except ValueError: continue
    raise AssertionError('mismatched signer')
print('PASS release checks for project, tag, branch, missing, test and incorrect signers')
