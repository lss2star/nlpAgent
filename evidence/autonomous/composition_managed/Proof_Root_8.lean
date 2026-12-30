import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
import Capture_Root_2
import Capture_N1_4
import Proof_N2_6
import Proof_N1_7
open scoped Topology
theorem Solved_Root : InputTarget := by
  intro V W U _ _ _ _ _ _ T S hT hS x y hxy
  apply sub_eq_zero.mp
  apply hT (x - y)
  apply hS (T (x - y))
  use_workflow_proof Solved_N1
#print axioms Solved_Root
#print Solved_Root
