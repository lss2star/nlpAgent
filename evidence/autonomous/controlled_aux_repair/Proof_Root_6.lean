import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
import LemmaType_N1
import Proof_N1_3
import LemmaType_N2
import Proof_N2_5
open scoped Topology
theorem Solved_Root : InputTarget := by
  intro V W U _ _ _ _ _ _ T S hT hS
  intro x y hxy
  apply Solved_N2 V W T hT
  apply Solved_N2 W U S hS
  exact hxy
#print axioms Solved_Root
#print Solved_Root
