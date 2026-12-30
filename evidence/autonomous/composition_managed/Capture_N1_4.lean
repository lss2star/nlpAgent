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
def ParentType_Capture_N1_4 : Prop := CaptureScaffoldCapture_Root_2.Goal.g0
theorem CaptureScaffoldCapture_N1_4 : CaptureScaffoldCapture_Root_2.Goal.g0 := by
  intro V W U _ _ _ _ _ _ T S hT hS x y hxy
  rw [map_sub, map_sub]
  apply sub_eq_zero.mpr
  export_workflow_goals CaptureScaffoldCapture_N1_4.Goal against ParentType_Capture_N1_4
