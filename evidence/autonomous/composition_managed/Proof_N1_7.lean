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
open scoped Topology
theorem Solved_N1 : CaptureScaffoldCapture_Root_2.Goal.g0 := by
  intro V W U _ _ _ _ _ _ T S hT hS x y hxy
  rw [map_sub, map_sub]
  apply sub_eq_zero.mpr
  use_workflow_proof Solved_N2
#print axioms Solved_N1
#print Solved_N1
