"""Require a complete set of matching CircleCI success reports on the exact revision."""
from pathlib import Path
import sys
import unittest
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ci'))
from verify_circle import signing_job


class CircleReports(unittest.TestCase):
    def setUp(self):
        self.jobs = [str(uuid4()) for _ in range(4)]
        workflow = uuid4()
        self.rows = [
            dict(context='ci/circleci: '+name, creator={'id':127350680}, state='success',
                 target_url=f'https://app.circleci.com/workflow/{workflow}/job/{job}')
            for name, job in zip(('check','version-check','candidate','sign'), self.jobs)
        ]

    def test_all_passed(self):
        self.assertEqual(signing_job(self.rows[::-1]),self.jobs[-1])

    def test_missing_or_pending(self):
        for idx, row in enumerate(self.rows):
            self.assertIsNone(signing_job(self.rows[:idx]+self.rows[idx+1:]))
            self.assertIsNone(signing_job([dict(row,state='pending')]+self.rows))

    def test_untrusted_origin(self):
        for creator in (None, {'id':1}):
            self.assertIsNone(signing_job([dict(self.rows[0],creator=creator)]+self.rows[1:]))

    def test_mixed_or_failed(self):
        for change in (dict(state='failure'),dict(target_url='https://example.invalid'),
                       dict(target_url=f'https://app.circleci.com/workflow/{uuid4()}/job/{uuid4()}')):
            with self.assertRaises(ValueError):
                signing_job([dict(self.rows[-1],**change)]+self.rows)


if __name__=='__main__':
    unittest.main()
