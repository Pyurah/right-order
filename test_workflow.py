import unittest
import copy
import types
from unittest.mock import patch
import server, evaluate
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
    def _assessment_passages(self):
        passages=[{'id':f'P{i}','source_id':f'S{i}','source':'Test source','url':'https://example.com','location':'Test','fetched':'2026-12-03','text':'Fixture only, not a primary text.'} for i in range(3)]
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'Fixture application','anchor':'Fixture only, not a primary text.'}]
        return passages
    def test_review_uses_reviewer_when_configured(self):
        passages=self._assessment_passages();rev=types.SimpleNamespace(model='rev-model',kind='openai')
        seen=[]
        def fake_ai(schema,name,instruction,data,provider=None):seen.append((name,provider));return self.result
        with patch.object(server,'REVIEWER',rev),patch.object(server.corpus,'retrieve',return_value=passages),patch.object(server,'ai',side_effect=fake_ai):
            server.process('/api/assessment',self.complete)
        self.assertEqual([p for n,p in seen if n=='assessment'],[None])   # draft on primary
        self.assertEqual([p for n,p in seen if n=='review'],[rev])        # review on reviewer
    def test_review_falls_back_to_primary_when_no_reviewer(self):
        passages=self._assessment_passages();seen=[]
        def fake_ai(schema,name,instruction,data,provider=None):seen.append((name,provider));return self.result
        with patch.object(server,'REVIEWER',None),patch.object(server.corpus,'retrieve',return_value=passages),patch.object(server,'ai',side_effect=fake_ai):
            server.process('/api/assessment',self.complete)
        self.assertEqual([p for n,p in seen if n=='review'],[None])        # review on primary model
    def test_review_degrades_to_primary_on_reviewer_failure(self):
        passages=self._assessment_passages();rev=types.SimpleNamespace(model='rev-model',kind='openai');seen=[]
        def fake_ai(schema,name,instruction,data,provider=None):
            seen.append((name,provider))
            if name=='review' and provider is rev:raise ValueError('reviewer down')
            return self.result
        with patch.object(server,'REVIEWER',rev),patch.object(server.corpus,'retrieve',return_value=passages),patch.object(server,'ai',side_effect=fake_ai):
            r=server.process('/api/assessment',self.complete)
        self.assertEqual(r['status'],self.result['status'])               # assessment still returned
        self.assertEqual([p for n,p in seen if n=='review'],[rev,None])   # tried reviewer, degraded to primary
    def test_ai_text_truncates_not_rejects(self):
        # too short -> reject (a real generation failure)
        with self.assertRaises(ValueError): server.ai_text('hi','Follow-up')
        with self.assertRaises(ValueError): server.ai_text('','Question')
        # normal length -> passed through unchanged
        q='Is the chosen means actually just, given what is owed to the people affected?'
        self.assertEqual(server.ai_text(q,'Question'),q)
        # over the cap -> truncated with an ellipsis, cut at a word boundary, never raises
        long=('word '*400).strip()
        out=server.ai_text(long,'Follow-up',maxlen=800)
        self.assertLessEqual(len(out),801);self.assertTrue(out.endswith('…'));self.assertNotIn('  ',out)
        # a single giant token still truncates rather than raising
        self.assertTrue(server.ai_text('x'*2000,'Question',maxlen=800).endswith('…'))
    def test_eval_scoring(self):
        good={'status':'disorder indicated','user_order':[{'relation':'overrides','lower':'a','higher':'b'}]}
        self.assertTrue(all(evaluate.score(good,{'status_in':['disorder indicated'],'inversion':True}).values()))
        bad={'status':'no disorder established','user_order':[]}
        s=evaluate.score(bad,{'status_in':['disorder indicated'],'inversion':True})
        self.assertFalse(s['status']);self.assertFalse(s['inversion'])
    def _cite_passages(self, text):
        return [{'id':'P0','source_id':'S0','source':'s','url':'https://u','location':'l','fetched':'2026-12-03','text':text}]
    def test_citation_tolerates_case_and_corpus_artifacts(self):
        # anchor differs only by sentence-initial case; corpus text carries a stray replacement char
        passages=self._cite_passages('The just, then, is the lawful and the fair�, and the unjust is the unlawful.')
        self.result['principles']=[{'id':'A47','application':'x'}]
        self.result['evidence']=[
            {'passage_id':'P0','principle_id':'A47','application':'Applies prudence.','anchor':'the just, then, is the lawful'},
            {'passage_id':'P0','principle_id':'RG4','application':'Extra grounding.','anchor':'the unjust is the unlawful'},  # principle not in the listed set is allowed
        ]
        self.assertEqual(server.assess_validate(self.result,passages)['status'],self.result['status'])
    def test_citation_tolerates_internal_punctuation(self):
        # Model drops/alters punctuation inside an otherwise verbatim phrase: still a valid locator.
        passages=self._cite_passages('Justice, then — the lawful and fair (as Aristotle holds): is a mean.')
        self.result['principles']=[{'id':'A47','application':'x'}]
        self.result['evidence']=[
            {'passage_id':'P0','principle_id':'A47','application':'Order to the just.','anchor':'then the lawful and fair'},
            {'passage_id':'P0','principle_id':'RG4','application':'Mean.','anchor':'as Aristotle holds is a mean'},
        ]
        self.assertEqual(server.assess_validate(self.result,passages)['status'],self.result['status'])
    def test_reordered_quote_still_rejected(self):
        # Same words, WRONG order, must still fail — punctuation-insensitivity does not forgive this.
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A47','application':'x'}]
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'x','anchor':'the fair the lawful just'}]
        with self.assertRaises(ValueError): server.assess_validate(self.result,passages)
    def test_unknown_principle_id_is_dropped_not_fatal(self):
        # Model invents/varies a principle id among several: drop it, keep the valid grounded one.
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A47','application':'x'},{'id':'INVENTED99','application':'y'}]
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'x','anchor':'the just is the lawful'}]
        out=server.assess_validate(self.result,passages)
        ids=[p['id'] for p in out['principles']]
        self.assertIn('A47',ids); self.assertNotIn('INVENTED99',ids)  # unknown id dropped, assessment survives
    def test_all_principle_ids_invalid_rejected(self):
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'INVENTED99','application':'y'}]
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'x','anchor':'the just is the lawful'}]
        with self.assertRaises(ValueError): server.assess_validate(self.result,passages)  # nothing valid left
    def test_fabricated_quote_still_rejected(self):
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A47','application':'x'}]
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'x','anchor':'liberty is the highest good'}]
        with self.assertRaises(ValueError): server.assess_validate(self.result,passages)
    def test_fabricated_passage_still_rejected(self):
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A47','application':'x'}]
        self.result['evidence']=[{'passage_id':'NOPE','principle_id':'A47','application':'x','anchor':'the just is the lawful'}]
        with self.assertRaises(ValueError): server.assess_validate(self.result,passages)
    def test_applied_principle_without_evidence_is_pruned(self):
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A47','application':'x'},{'id':'A18','application':'y'}]
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'x','anchor':'the just is the lawful'}]  # A18 ungrounded
        out=server.assess_validate(self.result,passages)
        ids=[p['id'] for p in out['principles']]
        self.assertIn('A47',ids); self.assertNotIn('A18',ids)  # ungrounded principle dropped, not fatal
    def test_no_grounded_principle_rejected(self):
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A18','application':'y'}]  # only A18 listed, but evidence grounds A47
        self.result['evidence']=[{'passage_id':'P0','principle_id':'A47','application':'x','anchor':'the just is the lawful'}]
        with self.assertRaises(ValueError): server.assess_validate(self.result,passages)
    def test_eval_cases_wellformed(self):
        valid=set(server.RESULT_SCHEMA['properties']['status']['enum']);ids=[c['id'] for c in evaluate.CASES]
        self.assertEqual(len(ids),len(set(ids)))
        for c in evaluate.CASES:
            for k in ('id','case','answers','proposal','why','followup','expect'):self.assertIn(k,c)
            self.assertEqual(len(c['answers']),5);self.assertTrue(set(c['expect']['status_in'])<=valid)
    def test_invented_passage(self):
        self.result['evidence']=[{'passage_id':'fake','principle_id':'A47','application':'Fixture'}]
        with self.assertRaises(ValueError):server.assess_validate(self.result,[{'id':'P0'}])
    def test_false_inversion(self):
        # "disorder indicated" without a shown override is now SOFT: returns with a consistency note.
        self.result['status']='disorder indicated'
        out=server.assess_validate(self.result)
        self.assertEqual(out['status'],'disorder indicated')
        self.assertTrue(any('overriding' in n for n in out['completeness']['notes']))
    def test_no_corpus(self):
        with patch.object(server.corpus,'retrieve',side_effect=ValueError('No corpus')):
            with self.assertRaises(ValueError):server.process('/api/assessment',self.complete)
    def test_proposed_inversion_edge_dropped(self):
        # A suggested order can never endorse an override: the offending edge is dropped, not fatal.
        self.result['proposed_order'][0]['relation']='overrides'
        out=server.assess_validate(self.result)
        self.assertEqual(out['proposed_order'],[])
        self.assertFalse(any(e['relation']=='overrides' for e in out['proposed_order']))
    def test_edge_endpoint_need_not_be_a_declared_good(self):
        # Models phrase a good more granularly in an edge than in the goods list; that is allowed.
        self.result['proposed_order'][0]['higher']='A more granular phrasing of Education'
        self.assertEqual(server.assess_validate(self.result)['status'],self.result['status'])
    def test_bad_edge_dropped_not_fatal(self):
        r1=copy.deepcopy(self.result);r1['proposed_order'][0]['higher']='   '
        self.assertEqual(server.assess_validate(r1)['proposed_order'],[])  # empty endpoint -> dropped
        r2=copy.deepcopy(self.result);e=r2['proposed_order'][0];e['higher']=e['lower']
        self.assertEqual(server.assess_validate(r2)['proposed_order'],[])  # self-loop -> dropped
    def test_bad_reference(self):
        self.result['principles'][0]['id']='invented'
        with self.assertRaises(ValueError): server.assess_validate(self.result)  # no valid principle left -> floor
    def test_uncertainty_is_soft(self):
        # insufficient-information without listed unknowns is SOFT: returns with a note, not fatal.
        self.result['status']='insufficient information'
        out=server.assess_validate(self.result)
        self.assertEqual(out['status'],'insufficient information')
        self.assertTrue(out['completeness']['notes'])
    def test_tenets_need_not_be_exactly_four(self):
        self.result['tenets']=[{'tenet':'RG1','analysis':'x'},{'tenet':'RG2','analysis':'y'}]  # only two
        self.assertEqual([t['tenet'] for t in server.assess_validate(self.result)['tenets']],['RG1','RG2'])
    def test_goods_deduped_and_emptied(self):
        self.result['goods']=[{'name':'Education','role':'a'},{'name':'education','role':'dup'},{'name':'  ','role':'empty'}]
        self.assertEqual([g['name'] for g in server.assess_validate(self.result)['goods']],['Education'])
    def test_bad_evidence_item_dropped_partial_assessment(self):
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A47','application':'x'}]
        self.result['evidence']=[
            {'passage_id':'P0','principle_id':'A47','application':'ok','anchor':'the just is the lawful'},   # valid
            {'passage_id':'NOPE','principle_id':'A47','application':'bad','anchor':'the just is the lawful'},# invented source
        ]
        out=server.assess_validate(self.result,passages)
        self.assertEqual(len(out['evidence']),1)                       # bad item dropped, valid kept
        self.assertEqual(out['completeness']['evidence_dropped'],1)
        self.assertIn('A47',[p['id'] for p in out['principles']])      # grounding survives
    def test_completeness_flags_thin_sections(self):
        self.result['alternatives']=[];self.result['moral_limits']=[];self.result['circumstances']=[]
        thin=server.assess_validate(self.result)['completeness']['thin_sections']
        for s in ('alternatives','moral_limits','circumstances'):self.assertIn(s,thin)
    def test_internal_ids_stripped_from_prose(self):
        # The model sometimes bleeds passage ids into display text; they must not reach the reader.
        self.result['diagnosis']='The risks are grounded in the classical account (RE3-64bab7ff36a59e, RE3-426fa7a54bd966).'
        self.result['proposed_order'][0]['explanation']='Instrumental good. Supported by AU1-d2272149f66d74 (Augustine) and AR1-8afc9e62c5f9dd (soul).'
        out=server.assess_validate(self.result)
        self.assertNotRegex(out['diagnosis'],r'[A-Za-z]{1,4}\d{0,3}-[0-9a-f]{10,}')
        self.assertNotIn('()',out['diagnosis'])                       # empty parenthetical cleaned
        self.assertNotRegex(out['proposed_order'][0]['explanation'],r'[A-Za-z]{1,4}\d{0,3}-[0-9a-f]{10,}')
        self.assertIn('Augustine',out['proposed_order'][0]['explanation'])  # real prose preserved
    def test_ungrounded_floor_logs_drop_reasons(self):
        # When nothing grounds, the floor rejects AND logs structural drop reasons for diagnosis.
        passages=self._cite_passages('The just is the lawful and the fair.')
        self.result['principles']=[{'id':'A47','application':'x'}]
        self.result['evidence']=[
            {'passage_id':'NOPE','principle_id':'A47','application':'x','anchor':'the just is the lawful'},   # unreal source
            {'passage_id':'P0','principle_id':'A47','application':'x','anchor':'liberty is the highest good'},# paraphrased/non-verbatim
        ]
        with self.assertLogs(server.LOG,level='ERROR') as cm:
            with self.assertRaises(ValueError): server.assess_validate(self.result,passages)
        rec=next(r for r in cm.records if r.msg=='assessment.ungrounded')
        self.assertEqual(rec.evidence_total,2);self.assertEqual(rec.evidence_kept,0)
        self.assertEqual(rec.drop_reasons.get('unknown_passage'),1)
        self.assertEqual(rec.drop_reasons.get('anchor_not_verbatim'),1)
if __name__=='__main__': unittest.main()
