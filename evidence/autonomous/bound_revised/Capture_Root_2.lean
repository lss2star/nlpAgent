import Mathlib.LinearAlgebra.LinearIndependent.Basic
import Mathlib.Topology.Instances.Real.Lemmas
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.SpecificLimits.Basic
import WorkflowSupport
import InputModule
open scoped Topology
def ParentType_Capture_Root_2 : Prop := InputTarget
theorem CaptureScaffoldCapture_Root_2 : InputTarget := by
  intro a b c hab hbc
  apply le_trans hab
  export_workflow_goals CaptureScaffoldCapture_Root_2.Goal against ParentType_Capture_Root_2
