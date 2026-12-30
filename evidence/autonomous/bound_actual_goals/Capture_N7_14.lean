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
import Capture_N2_6
import Capture_N3_8
import Capture_N4_10
import Capture_N6_12
open scoped Topology
def ParentType_Capture_N7_14 : Prop := CaptureScaffoldCapture_N6_12.Goal.g0
theorem CaptureScaffoldCapture_N7_14 : CaptureScaffoldCapture_N6_12.Goal.g0 := by
  intro a b c hab hbc
  apply le_of_eq
  export_workflow_goals CaptureScaffoldCapture_N7_14.Goal against ParentType_Capture_N7_14
