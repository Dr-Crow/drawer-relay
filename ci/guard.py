"""Validate the protected destination and signer before staging a public APK."""
import os
import re
import sys
from version import version

PRIVATE_TEST_CERTS = {
    'c71b42c7c80458cf4bcaa879b83e3f6787a7455386a88af3fbf01288b1a9fdc7',
    '963d70a178502c1f6b3c8d91ae93159de4fa0a3283f4d612aac1e359aed3ab1e',
}

def check(env, ver, actual=None):
    dest = env.get('DR_REPO', '')
    if not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9._-]+', dest):
        raise ValueError('Missing or invalid destination')
    if dest != env.get('CIRCLE_PROJECT_USERNAME','') + '/' + env.get('CIRCLE_PROJECT_REPONAME',''):
        raise ValueError('Wrong project')
    if env.get('DR_PLANNED_VERSION'):
        from sign import validate
        validate(env,env.get('CIRCLE_SHA1',''))
        if env['DR_PLANNED_VERSION']!=ver or env.get('GH_TOKEN'):
            raise ValueError('Unexpected plan or publishing credential in signing')
    elif env.get('CIRCLE_TAG') != 'v' + ver or env.get('CIRCLE_BRANCH'):
        raise ValueError('Require a matching release tag')
    expected = env.get('DR_PUBLIC_CERT_SHA256','')
    if not re.fullmatch('[0-9a-f]{64}', expected) or expected in PRIVATE_TEST_CERTS:
        raise ValueError('Require a dedicated public signing identity')
    if actual is not None and actual != expected:
        raise ValueError('Unexpected signing certificate')

if __name__ == '__main__':
    check(os.environ, version(), *sys.argv[1:])
