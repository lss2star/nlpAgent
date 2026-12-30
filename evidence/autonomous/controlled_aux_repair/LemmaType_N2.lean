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
def AuxType_N2 : Prop := ∀ (V W : Type) [AddCommGroup V] [Module ℝ V] [AddCommGroup W] [Module ℝ W] (T : V →ₗ[ℝ] W), (∀ v, T v = 0 → v = 0) → Function.Injective T
#print axioms AuxType_N2
