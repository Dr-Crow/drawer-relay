"""No credentials or network. Use a fake Releases API, plus an optional real signed fixture."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'ci'))
import release_gate as gate
import recover_release as recovery


class Releases:
    def __init__(self):
        self.record = None
        self.assets = {}
        self.writes = []

    def gh(self, *args):
        if args[:3] == ('api','--paginate','--slurp'):
            return json.dumps([[self.record]] if self.record else [[]])
        if args[:2] == ('release','create'):
            assert '--draft' in args and '--verify-tag' in args and self.record is None
            self.record = dict(tag_name=args[2],id=71,draft=True,prerelease=False,assets=[])
            self.writes.append('draft')
        elif args[:2] == ('release','upload'):
            path = Path(args[3])
            assert args[2]==self.record['tag_name'] and '--clobber' not in args
            assert path.name not in self.assets
            self.assets[path.name]=path.read_bytes()
            self.record['assets'].append(dict(id=len(self.assets),name=path.name,
                                              state='uploaded',size=path.stat().st_size))
            self.writes.append(path.name)
        elif args[:3] == ('api','--method','PATCH'):
            assert args[3:] == ('repos/'+gate.REPO+'/releases/71','-F','draft=false')
            assert len(self.assets)==2
            self.record['draft']=False
            self.writes.append('publish')
        elif args[0]=='api' and '/releases/assets/' in args[1]:
            asset=self.record['assets'][int(args[1].split('/')[-1])-1]
            return self.assets[asset['name']]
        else:
            raise AssertionError('Unexpected API operation')

    def download(self,url,limit):
        assert self.record and not self.record['draft']
        name=url.split('/')[-1]
        assert url==gate.URL+'/releases/download/'+self.record['tag_name']+'/'+name
        return self.assets[name][:limit+1]


class GateTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack()
        self.addCleanup(self.stack.close)
        self.api=Releases()
        self.folder=Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.head='a'*40
        self.tag='v0.7.2'
        self.name='Drawer-Relay-0.7.2.apk'
        self.digest=sha256(b'fixture').hexdigest()
        self.files={self.name:b'fixture','SHA256SUMS':(self.digest+'  '+self.name+'\n').encode()}
        for name,data in self.files.items():
            (self.folder/name).write_bytes(data)
        self.stack.enter_context(patch.object(recovery,'gh',self.api.gh))
        self.stack.enter_context(patch.object(gate,'read_url',self.api.download))
        self.tag_lookup=self.stack.enter_context(patch.object(gate,'tag_commit',return_value=self.head))
        self.stack.enter_context(patch.object(gate,'verified_files',return_value=self.files))

    def run_recovery(self, apply=True):
        return recovery.recover(self.tag,self.head,self.digest,self.folder,apply)

    def test_inspection_is_read_only(self):
        self.assertFalse(self.run_recovery(False))
        self.assertEqual(self.api.writes,[])

    def test_tag_only_then_idempotent(self):
        self.run_recovery()
        self.run_recovery()
        self.assertEqual(self.api.writes,['draft',self.name,'SHA256SUMS','publish'])
        self.assertEqual(self.api.assets,self.files)

    def test_partial_draft_or_public(self):
        for draft in (True,False):
            self.api.__init__()
            self.api.gh('release','create',self.tag,'--draft','--verify-tag')
            self.api.gh('release','upload',self.tag,str(self.folder/self.name))
            self.api.record['draft']=draft
            self.api.writes.clear()
            self.run_recovery()
            self.assertEqual(self.api.writes,['SHA256SUMS']+(['publish'] if draft else []))

    def test_unexpected_asset(self):
        self.run_recovery()
        self.api.writes.clear()
        self.api.assets[self.name]=b'changed'
        with self.assertRaisesRegex(ValueError,'never overwrite|Never overwrite'):
            self.run_recovery()
        self.assertFalse(self.api.writes)

    def test_no_or_wrong_tag(self):
        for wrong in [None,'b'*40]:
            self.tag_lookup.return_value=wrong
            with self.assertRaises(ValueError):
                self.run_recovery()
        self.assertFalse(self.api.writes)

    def test_tag_changed_mid_repair(self):
        self.tag_lookup.side_effect=[self.head,self.head,'b'*40]
        with self.assertRaises(ValueError):
            self.run_recovery()
        self.assertEqual(self.api.writes,['draft'])

    def test_bad_downloads(self):
        self.run_recovery()
        for name,original in self.files.items():
            for bad in (b'',original+b'!',b'x'+original[1:]):
                self.api.assets[name]=bad
                with self.assertRaisesRegex(ValueError,'Public download differs'):
                    gate.confirm(self.tag,self.head,self.files)
                self.api.assets[name]=original

    def test_tag_changed_during_download(self):
        self.run_recovery()
        self.tag_lookup.side_effect=[self.head,'b'*40]
        with self.assertRaisesRegex(ValueError,'Tag changed'):
            gate.confirm(self.tag,self.head,self.files)


def signed_fixture():
    # Invoked only inside the disposable project from rehearse_semantic.py.
    folder=Path('dist/release')
    receipt=json.loads(Path('dist/verified.json').read_text())
    tag,head,digest=(receipt[k] for k in ('tag','head','digest'))
    def git(*args):
        return subprocess.check_output(['git',*args],text=True).strip()
    assert git('rev-parse','HEAD')==head
    git('tag',tag,head)
    remote=Path.cwd().parent/'fixture'
    git('clone','-q','--bare','.',str(remote)+'.git')
    api=Releases()
    with patch.object(gate,'URL',remote.as_uri()), patch.object(gate,'read_url',api.download), \
         patch.object(recovery,'gh',api.gh):
        before=gate.tag_commit(tag)
        assert before==head
        recovery.recover(tag,head,digest,folder,True)
        assert api.assets=={p.name:p.read_bytes() for p in folder.iterdir()}
        for mode in ('actions','circleci'):
            Path('ci/publisher').write_text(mode+'\n')
            env = dict(ANDROID_HOME=os.environ['ANDROID_HOME'], PATH=os.environ['PATH'],
                       JAVA_HOME=os.environ['JAVA_HOME'], GIT_ALLOW_PROTOCOL='file')
            if mode=='actions':
                env.update(GITHUB_REPOSITORY=gate.REPO,GITHUB_SHA=head,GITHUB_REF='refs/heads/main',
                           VERIFIED_TAG=tag,VERIFIED_DIGEST=digest)
            else:
                env.update(CIRCLE_JOB='confirm-release',CIRCLE_BRANCH='main',CIRCLE_SHA1=head,
                           CIRCLE_WORKFLOW_ID=receipt['workflow'])
            with patch.dict(os.environ, env, clear=True):
                gate.main()
                os.environ['DR_RELEASE_TOKEN']='unexpected'
                try:
                    gate.main()
                except ValueError as exc:
                    assert str(exc)=='Unexpected credentials'
                else:
                    raise AssertionError('Gate accepted a publishing credential')
        assert gate.tag_commit(tag)==before
        print('PASS recovered the exact signed APK and checksum with unchanged Git tag')


if __name__=='__main__':
    if sys.argv[1:]==['--signed-fixture']:
        signed_fixture()
    else:
        unittest.main()
