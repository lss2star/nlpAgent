import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
open scoped Topology
theorem current_goal : ¬ (∀ (T : ℝ →ₗ[ℝ] ℝ), T 0 = 0 → Function.Injective T) := by
  intro h
  have hinj : Function.Injective (0 : ℝ →ₗ[ℝ] ℝ) := h 0 rfl
  have heq : (0 : ℝ) = 1 := hinj (by simp)
  exact zero_ne_one heq

#print axioms current_goal
