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
open scoped Topology
def ParentType_Capture_N2_6 : Prop := CaptureScaffoldCapture_N1_4.Goal.g0
theorem CaptureScaffoldCapture_N2_6 : CaptureScaffoldCapture_N1_4.Goal.g0 := by
  intro a b c hab hbc
  apply le_of_eq
  export_workflow_goals CaptureScaffoldCapture_N2_6.Goal against ParentType_Capture_N2_6
