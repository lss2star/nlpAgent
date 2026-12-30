import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
open scoped Topology
theorem current_goal : ∀ (V : Type) [AddCommGroup V] (x y : V), x-y=0 → x=y := by
  intro V _ x y h
  exact sub_eq_zero.mp h

#print axioms current_goal
