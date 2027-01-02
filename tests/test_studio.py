import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from studio import service, coach, retrieval


class Mentor:
    name = 'Fixture'
    usage = []

    @staticmethod
    def count(s):
        return len(s.split())

    def ask(self, prompt, payload, limit):
        if prompt == coach.DEMAND:
            return dict(explicit='Identify the pilot',concept='Bank linkage',implicit='context')
        if prompt == coach.CHECK:
            return dict(search='bank linkage')
        if prompt == coach.VERIFY:
            return dict(quote='RBI',correction='NABARD ran the pilot.',reference=1,skill='attribution')
        if prompt == coach.RETRY:
            return dict(resolved=True,change='Correct attribution.')
        return dict(**{k:'Review' for k in coach.FIELDS},strength='Good example.',skill='attribution',
                    feedback='NABARD ran it.',potential='Good',sufficient=True,references=[1])


class StudioTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        path=Path(self.tmp.name)/'db'
        service.init(path)
        self.db=service.connect(path)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.db.close)
        self.patch=patch('studio.retrieval.vectors',side_effect=lambda xs:[[] for _ in xs])
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def do(self,op,owner=1,blob=None,**kw):
        with self.db:
            return service.handle(self.db,Mentor(),op,dict(owner=owner,**kw),blob)

    def upload(self):
        with patch('studio.retrieval.pdf',return_value=['Joint liability and collective guarantee under bank linkage.','']):
            return self.do('upload',blob=b'%PDF-123',name='study.pdf')['id']

    def submit(self):
        return self.do('submit',question=dict(question='Explain bank linkage',marks=10,format='Brainstorm'),
                       answer=dict(Body='RBI'),elapsed=130)

    def test_profile_isolation(self):
        i=self.upload()
        other=self.do('create',name='Other')['id']
        self.assertFalse(self.do('search',owner=other,text='joint liability')['items'])
        self.assertTrue(self.do('search',text='collective guarantee')['items'])
        with self.assertRaises(ValueError):
            self.do('pdf',owner=other,id=i)
        self.do('confirm',id=i,page=2,text='Health care and empowerment')
        self.assertEqual(self.do('home')['docs'][0]['pending'],[])
        self.do('delete')
        self.assertFalse(self.db.execute('select * from passage').fetchall())

    def test_reveal_and_retry(self):
        i=self.upload()
        a=self.submit()
        self.assertTrue(a['critical'])
        self.assertNotIn('NABARD',json.dumps(a))
        b=self.do('retry',id=a['id'],answer=dict(Body='NABARD'))
        self.assertEqual(b['outcome'],'After hint')
        self.assertEqual(b['change'],'In Body, you replaced “RBI” with “NABARD”. This addresses the flagged attribution.')
        self.assertEqual(b['answer']['Body'],'RBI')
        self.assertEqual(b['retry']['Body'],'NABARD')
        self.assertIn('NABARD',b['correction'])
        self.assertTrue(b['evidence'][0]['used'])
        self.do('remove',id=i)
        self.assertEqual(self.do('review',id=a['id'])['evidence'][0]['name'],'Source removed')
        self.assertEqual(len(self.do('home')['history']),1)
        self.assertEqual(self.submit()['strategy'],'Saved cue')

    def test_reveal_no_retry_reset(self):
        self.upload()
        a=self.submit()
        b=self.do('reveal',id=a['id'])
        self.assertEqual(b['outcome'],'Revealed')
        self.assertIn('NABARD',b['feedback'])
        self.do('reset')
        self.assertEqual(len(self.do('home')['docs']),1)
        self.assertFalse(self.do('home')['history'])

    def test_no_spoiler(self):
        d=dict(sufficient=False,critical=True,answer='RBI',correction='NABARD',cue='Who ran it?',skill='attribution')
        self.assertEqual(coach.mentor(d,[dict(outcome='Independent')]*2)['strategy'],'Self-check')
        self.assertNotIn('NABARD',coach.mentor(d,[dict(outcome='Revealed',cue='Use NABARD')])['hint'])
        self.assertEqual(coach.mentor(dict(d,sufficient=True),[])['hint'],'No retry needed.')

    def test_avoid_unsolicited_extra_dimensions(self):
        tip='Keep your tailoring example. The answer should include challenges and limitations.'
        self.assertEqual(coach.concise({'question':'Elucidate the benefits.'},tip,''),'Keep your tailoring example.')
        self.assertEqual(coach.concise({'question':'Explain the benefits and limitations.'},tip,''),tip)

    def test_reject_invalid(self):
        for name in ('note.txt','bad.pdf'):
            with self.assertRaises(ValueError):
                self.do('upload',blob=b'not a pdf',name=name)
