import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
import Capture_Root_2
import Proof_N1_4
import Proof_Root_5
open scoped Topology
theorem final_target : ∀ (a b c : ℝ), |a| ≤ b → b ≤ c → |a| ≤ c := Solved_Root
#print axioms final_target
