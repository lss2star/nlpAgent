import Capture_Root_2
#print axioms CaptureScaffoldCapture_Root_2.Goal.g0
example : True := by
  compare_workflow_props CaptureScaffoldCapture_Root_2.Goal.g0 against InputTarget
  trivial
