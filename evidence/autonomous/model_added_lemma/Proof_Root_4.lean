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
open scoped Topology
theorem Solved_Root : InputTarget := by
  intro V W U _ _ _ _ _ _ T S hT hS
  have hTi : Function.Injective T := Solved_N1 V W T hT
  have hSi : Function.Injective S := Solved_N1 W U S hS
  intro x y hxy
  apply hTi
  apply hSi
  exact hxy
#print axioms Solved_Root
#print Solved_Root
