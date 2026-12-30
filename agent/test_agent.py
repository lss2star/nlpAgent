import unittest
from agent import Agent,certified,validate
class AgentTests(unittest.TestCase):
 def test_allow_standard_axioms(self):self.assertTrue(certified("'x' depends on axioms: [propext, Classical.choice, Quot.sound]",'x'))
 def test_reject_sorry(self):self.assertFalse(certified("'x' depends on axioms: [propext, sorryAx]",'x'))
 def test_unrelated_certificate_not_accepted(self):self.assertFalse(certified("'other' does not depend on any axioms",'target'))
 def test_proof_cannot_call_host_export(self):
  with self.assertRaises(ValueError):validate('export_workflow_goals SomeGoal against Other')
 def test_proof_cannot_call_host_closer(self):
  with self.assertRaises(ValueError):validate('use_workflow_proof Solved_N1')
 def test_no_sorry_in_model_proof(self):
  with self.assertRaises(ValueError):validate('exact sorry')
 def test_ordinary_lemma_call_allowed(self):self.assertEqual(validate('exact Solved_N1'),'exact Solved_N1')
 def test_host_citation(self):
  a=Agent.__new__(Agent);a.nodes={};a.check_citation({'evidence_source':'host','evidence_quote':'형식'},{'history':[{'source':'host','text':'형식 오류'}]})
 def test_citation_source_mismatch(self):
  a=Agent.__new__(Agent)
  with self.assertRaises(ValueError):a.check_citation({'evidence_source':'lean','evidence_quote':'형식'},{'history':[{'source':'host','text':'형식 오류'}]})
 def test_initial_empty_citation(self):Agent.__new__(Agent).check_citation({'evidence_source':'none','evidence_quote':''},{'history':[]})
 def test_false_auxiliary_returns_to_parent(self):
  a=Agent.__new__(Agent);a.event=lambda *args:None;a.feedback=lambda *args:None
  parent={'id':'Root','status':'pending','children':['N1'],'plan':{'kind':'lemma','children':['N1']}}
  bad={'id':'N1','status':'refuted','closed_type':'False'};a.nodes={'Root':parent,'N1':bad}
  self.assertIs(a.pick(),parent);self.assertIsNone(parent['plan']);self.assertEqual(parent['status'],'pending');self.assertEqual(bad['status'],'refuted')
 def test_pending_child_precedes_parent(self):
  a=Agent.__new__(Agent);parent={'id':'Root','status':'pending','children':['N1'],'plan':{'kind':'lemma','children':['N1']}};child={'id':'N1','status':'pending','children':[],'plan':None};a.nodes={'Root':parent,'N1':child};self.assertIs(a.pick(),child)
if __name__=='__main__':unittest.main()

class CapturedCitationTests(unittest.TestCase):
 def test_actual_captured_state_is_lean_evidence(self):
  Agent.__new__(Agent).check_citation({'evidence_source':'lean','evidence_quote':'h : P'},{'history':[],'actual_state':'h : P\n⊢ Q'})
 def test_proposed_statement_not_tool_evidence(self):
  with self.assertRaises(ValueError):Agent.__new__(Agent).check_citation({'evidence_source':'tool','evidence_quote':'P'},{'history':[],'actual_state':'P'})

class AvailableLemmaCitationTests(unittest.TestCase):
 def test_verified_declaration_metadata_is_host_evidence(self):
  a=Agent.__new__(Agent);a.nodes={'N1':{'status':'verified','statement':'Aux1','closed_type':'True'}}
  a.check_citation({'evidence_source':'host','evidence_quote':'"name": "Solved_N1"'},{'history':[]})
