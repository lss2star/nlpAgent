import Lean
open Lean Meta Elab Tactic

/-- Host instrumentation only: export actual open goals as closed propositions. -/
elab "export_workflow_goals " base:ident " against " parent:ident : tactic => do
  let gs ← getGoals
  if gs.isEmpty then throwError "no open goals; submit a full proof instead"
  if gs.length > 6 then throwError "too many goals for this development scope"
  let records ← gs.toArray.mapIdxM fun idx g =>
    g.withContext do
      let target ← instantiateMVars (← g.getType)
      unless ← isProp target do throwError "non-proposition goals currently unsupported"
      let mut locals : Array Expr := #[]
      for decl in (← getLCtx) do
        if !decl.isImplementationDetail then
          if decl.isLet then throwError "local let declarations currently unsupported"
          locals := locals.push (mkFVar decl.fvarId)
      let closed ← mkForallFVars locals target (usedOnly := false)
      let closed ← instantiateMVars closed
      if closed.hasMVar || closed.hasFVar then throwError "unresolved variables in exported goal"
      let name := Name.str base.getId ("g" ++ toString idx)
      addAndCompile <| .defnDecl {
        name := name, levelParams := [], type := mkSort .zero,
        value := closed, hints := .abbrev, safety := .safe }
      let same ← isDefEq closed (mkConst parent.getId)
      let contextText ← ppGoal g
      return Json.mkObj [
        ("name", toJson name.toString),
        ("closed_type", toJson (toString (← ppExpr closed))),
        ("actual_state", toJson (toString contextText)),
        ("same_as_parent", toJson same)]
  logInfo m!"WORKFLOW_GOALS_JSON: {(Json.arr records).compress}"
  for g in gs do
    g.withContext do
      g.assign (← mkSorry (← g.getType) true)
  setGoals []

/-- Replay a closed, separately verified proof on the matching original local context. -/
elab "use_workflow_proof " proofName:ident : tactic => withMainContext do
  let mut locals : Array Expr := #[]
  for decl in (← getLCtx) do
    if !decl.isImplementationDetail then
      if decl.isLet then throwError "local let declarations currently unsupported"
      locals := locals.push (mkFVar decl.fvarId)
  let proof ← mkConstWithFreshMVarLevels proofName.getId
  let term := mkAppN proof locals
  let goal ← getMainGoal
  unless ← isDefEq (← inferType term) (← goal.getType) do
    throwError "verified proof does not match current local goal"
  goal.assign term
  replaceMainGoal []

/-- Definitional equality of closed obligation types, used for ancestor-cycle checks. -/
elab "compare_workflow_props " a:ident " against " b:ident : tactic => withMainContext do
  let same ← isDefEq (mkConst a.getId) (mkConst b.getId)
  logInfo m!"WORKFLOW_EQ_JSON: {(Json.mkObj [("left", toJson a.getId.toString), ("right", toJson b.getId.toString), ("equal", toJson same)]).compress}"
