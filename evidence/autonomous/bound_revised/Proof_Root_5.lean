import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
import Capture_Root_2
import Proof_N1_4
open scoped Topology
theorem Solved_Root : InputTarget := by
  intro a b c hab hbc
  apply le_trans hab
  use_workflow_proof Solved_N1
#print axioms Solved_Root
#print Solved_Root
