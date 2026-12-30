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
open scoped Topology
def ParentType_Capture_N3_8 : Prop := CaptureScaffoldCapture_N2_6.Goal.g0
theorem CaptureScaffoldCapture_N3_8 : CaptureScaffoldCapture_N2_6.Goal.g0 := by
  intro a b c hab hbc
  apply le_antisymm
  export_workflow_goals CaptureScaffoldCapture_N3_8.Goal against ParentType_Capture_N3_8
