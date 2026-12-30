import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
import LemmaType_N1
open scoped Topology
theorem Solved_N1 : AuxType_N1 := by
  intro V W _ _ _ _ T hT
  intro x y hxy
  have hzero : T (x - y) = 0 := by
    rw [map_sub, hxy, sub_self]
  have hsub : x - y = 0 := hT (x - y) hzero
  exact sub_eq_zero.mp hsub
#print axioms Solved_N1
#print Solved_N1
