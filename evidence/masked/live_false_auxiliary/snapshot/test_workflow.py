import unittest
from workflow import Graph,verdict
class WorkflowTests(unittest.TestCase):
 def setUp(self):self.g=Graph([{'id':'A','deps':[],'statement':'True'},{'id':'B','deps':['A'],'statement':'True ∧ True'}])
 def test_ready_requires_verified_predecessor(self):
  self.assertEqual([n['id'] for n in self.g.ready()],['A']);self.g.nodes['A']['status']='verified';self.assertEqual([n['id'] for n in self.g.ready()],['B'])
 def test_refuted_not_usable(self):self.g.nodes['A']['status']='refuted';self.assertFalse(self.g.ready())
 def test_cycle_addition_rolled_back(self):
  with self.assertRaisesRegex(ValueError,'circular'):self.g.add('A',{'id':'C','deps':['B'],'statement':'False'})
  self.assertNotIn('C',self.g.nodes);self.assertEqual(self.g.nodes['A']['deps'],[])
 def test_same_goal_not_sublemma(self):
  with self.assertRaisesRegex(ValueError,'same obligation'):self.g.add('A',{'id':'C','deps':[],'statement':'True'})
 def test_new_child_is_scheduled_before_parent(self):
  self.g.add('A',{'id':'C','deps':[],'statement':'1=1'});self.assertEqual([n['id'] for n in self.g.ready()],['C'])
 def test_transitive_dependency_order(self):self.g.add('B',{'id':'C','deps':['A'],'statement':'1=1'});self.assertEqual(self.g.dependencies('B'),['A','C'])
 def test_no_sorry_certificate(self):self.assertEqual(verdict({'exit_code':0,'text':"'current_goal' depends on axioms: [sorryAx]"}),'incomplete')
 def test_failure_is_not_false(self):self.assertEqual(verdict({'exit_code':1,'text':'unsolved goals'}),'candidate_failed')
if __name__=='__main__':unittest.main()
