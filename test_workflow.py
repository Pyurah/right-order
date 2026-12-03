import unittest
from unittest.mock import patch
import server
class Tests(unittest.TestCase):
    def setUp(self):
        self.case={'case':'A school is considering using AI to write all student essays.','mode':'independent'}
        self.q=server.process('/api/questions',self.case)
        self.data={**self.case,'token':self.q['token'],'answers':['A complete answer discussing facts and reasons.']*5}
        self.f=server.process('/api/followup',self.data)
        self.complete={**self.data,'token':self.f['token'],'followup':'A serious objection could concern educational outcomes.','proposal':'Permit AI use with safeguards for learning.','why':'Education should develop independent reasoning.','confirmed':True}
        self.result={'status':'no disorder established','summary':'Conditional sample.','facts':[],'unknowns':[],'goods':[{'name':'Education','role':'End'},{'name':'Efficiency','role':'Means'}],'tenets':[{'tenet':'RG'+str(i),'analysis':'Test analysis.'} for i in range(1,5)],'principles':[{'id':'A47','application':'Test.'}],'user_order':[],'proposed_order':[{'lower':'Efficiency','higher':'Education','relation':'serves','explanation':'Test.'}],'diagnosis':'Test.','moral_limits':[],'alternatives':[],'objection':'Test.','circumstances':[{'change':'No AI is used','effect':'Reconsider.'}],'reflection':'Test.'}
    def test_questions(self): self.assertEqual(len(self.q['questions']),5)
    def test_early_assessment(self):
        with self.assertRaises(ValueError): server.process('/api/assessment',self.data)
    def test_unconfirmed(self):
        with self.assertRaises(ValueError): server.process('/api/assessment',{**self.complete,'confirmed':False})
    def test_missing_answer(self):
        with self.assertRaises(ValueError): server.process('/api/followup',{**self.data,'answers':['']*5})
    def test_changed_answer(self):
        with self.assertRaises(ValueError): server.process('/api/assessment',{**self.complete,'answers':['Different complete answer.']*5})
    def test_tampered_token(self):
        with self.assertRaises(ValueError): server.process('/api/assessment',{**self.complete,'token':self.f['token']+'x'})
    def test_mock_assessment(self):
        passages=[{'id':f'P{i}','source_id':f'S{i}','source':'Test source','url':'https://example.com','location':'Test','fetched':'2026-12-03','text':'Fixture only, not a primary text.'} for i in range(3)]
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'Fixture application','anchor':'Fixture only, not a primary text.'}]
        with patch.object(server.corpus,'retrieve',return_value=passages),patch.object(server,'ai',return_value=self.result) as ai:
            r=server.process('/api/assessment',self.complete); self.assertEqual(r['evidence'][0]['source'],'Test source');self.assertEqual(ai.call_count,2)
    def test_invented_passage(self):
        self.result['evidence']=[{'passage_id':'fake','principle_id':'A47','application':'Fixture'}]
        with self.assertRaises(ValueError):server.assess_validate(self.result,[{'id':'P0'}])
    def test_false_inversion(self):
        self.result['status']='disorder indicated'
        with self.assertRaises(ValueError):server.assess_validate(self.result)
    def test_no_corpus(self):
        with patch.object(server.corpus,'retrieve',side_effect=ValueError('No corpus')):
            with self.assertRaises(ValueError):server.process('/api/assessment',self.complete)
    def test_proposed_inversion(self):
        self.result['proposed_order'][0]['relation']='overrides'
        with self.assertRaises(ValueError):server.assess_validate(self.result)
    def test_bad_edge(self):
        self.result['proposed_order'][0]['higher']='Nonexistent'
        with self.assertRaises(ValueError): server.assess_validate(self.result)
    def test_bad_reference(self):
        self.result['principles'][0]['id']='invented'
        with self.assertRaises(ValueError): server.assess_validate(self.result)
    def test_uncertainty(self):
        self.result['status']='insufficient information'
        with self.assertRaises(ValueError): server.assess_validate(self.result)
if __name__=='__main__': unittest.main()
