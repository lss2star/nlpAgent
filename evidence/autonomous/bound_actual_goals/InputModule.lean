import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
open scoped Topology
def InputTarget : Prop := ∀ (a b c : ℝ), |a| ≤ b → b ≤ c → |a| ≤ c
#print axioms InputTarget
