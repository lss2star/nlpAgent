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
import Proof_Root_8
open scoped Topology
theorem final_target : ∀ (V W U : Type) [AddCommGroup V] [Module ℝ V] [AddCommGroup W] [Module ℝ W] [AddCommGroup U] [Module ℝ U] (T : V →ₗ[ℝ] W) (S : W →ₗ[ℝ] U), (∀ v, T v = 0 → v = 0) → (∀ w, S w = 0 → w = 0) → Function.Injective (S.comp T) := Solved_Root
#print axioms final_target
