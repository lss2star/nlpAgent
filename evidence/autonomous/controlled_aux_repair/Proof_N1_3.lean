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
theorem Refuted_N1 : ¬ (AuxType_N1) := by
  intro h
  have hi : Function.Injective (0 : ℝ →ₗ[ℝ] ℝ) := h 0 (by simp)
  have he : (0 : ℝ) = 1 := hi (by simp)
  norm_num at he
#print axioms Refuted_N1
#print Refuted_N1
