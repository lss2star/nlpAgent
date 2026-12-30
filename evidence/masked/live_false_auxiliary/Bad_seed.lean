import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
open scoped Topology
theorem current_goal : ∀ (T : ℝ →ₗ[ℝ] ℝ), T 0 = 0 → Function.Injective T := by
  intro T h x y hxy
  exact hxy

#print axioms current_goal
