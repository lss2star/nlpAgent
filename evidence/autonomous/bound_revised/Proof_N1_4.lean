import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
import Capture_Root_2
open scoped Topology
theorem Solved_N1 : CaptureScaffoldCapture_Root_2.Goal.g0 := by
  intro a b c hab hbc
  exact hbc
#print axioms Solved_N1
#print Solved_N1
