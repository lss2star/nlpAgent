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
open scoped Topology
theorem Solved_N2 : AuxType_N2 := by
  intro V W _ _ _ _ T hT
  intro x y hxy
  apply sub_eq_zero.mp
  apply hT (x - y)
  rw [map_sub, hxy, sub_self]
#print axioms Solved_N2
#print Solved_N2
