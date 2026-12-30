import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
open scoped Topology
theorem Solved_Root : InputTarget := by
  intro V W U _ _ _ _ _ _ T S hT hS x y hxy
  change S (T x) = S (T y) at hxy
  apply sub_eq_zero.mp
  apply hT
  apply hS
  simpa only [map_sub, sub_eq_zero] using hxy
#print axioms Solved_Root
#print Solved_Root
