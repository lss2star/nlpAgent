import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
open scoped Topology
def AuxType_N1 : Prop := ∀ (T : ℝ →ₗ[ℝ] ℝ), T 0 = 0 → Function.Injective T
#print axioms AuxType_N1
