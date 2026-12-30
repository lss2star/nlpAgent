import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
open scoped Topology
theorem L1 : ∀ (V W : Type) [AddCommGroup V] [Module ℝ V] [AddCommGroup W] [Module ℝ W] (T : V →ₗ[ℝ] W) (x y : V), T (x-y) = T x - T y := by
  intro V W _ _ _ _ T x y
  exact map_sub T x y

theorem L2 : ∀ (V : Type) [AddCommGroup V] (x y : V), x-y=0 → x=y := by
  intro V _ x y h
  exact sub_eq_zero.mp h

theorem L3 : ∀ (V W U : Type) [AddCommGroup V] [Module ℝ V] [AddCommGroup W] [Module ℝ W] [AddCommGroup U] [Module ℝ U] (T : V →ₗ[ℝ] W) (S : W →ₗ[ℝ] U), (∀ v, T v = 0 → v = 0) → (∀ w, S w = 0 → w = 0) → ∀ v, S (T v) = 0 → v = 0 := by
  intro V W U _ _ _ _ _ _ T S hT hS v h
  exact hT v (hS (T v) h)

theorem L4 : ∀ (V W U : Type) [AddCommGroup V] [Module ℝ V] [AddCommGroup W] [Module ℝ W] [AddCommGroup U] [Module ℝ U] (T : V →ₗ[ℝ] W) (S : W →ₗ[ℝ] U), (∀ v, T v = 0 → v = 0) → (∀ w, S w = 0 → w = 0) → Function.Injective (fun x => S (T x)) := by
  intro V W U _ _ _ _ _ _ T S hT hS x y h
  change S (T x) = S (T y) at h
  apply L2 V x y
  apply L3 V W U T S hT hS (x - y)
  rw [map_sub, map_sub, h, sub_self]

theorem current_goal : ∀ (V W U : Type) [AddCommGroup V] [Module ℝ V] [AddCommGroup W] [Module ℝ W] [AddCommGroup U] [Module ℝ U] (T : V →ₗ[ℝ] W) (S : W →ₗ[ℝ] U), (∀ v, T v = 0 → v = 0) → (∀ w, S w = 0 → w = 0) → Function.Injective (S.comp T) := by
  intro V W U _ _ _ _ _ _ T S hT hS
  exact L4 V W U T S hT hS

#print axioms current_goal
