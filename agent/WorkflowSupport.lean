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
      -- 사용하지 않은 지역 가정도 포함해, 부모 재실행에서 인자 순서를 동일하게 유지한다.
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
  -- 아래 sorry는 계측 scaffold만 닫는다. export한 Prop과 최종 증명의
  -- 공리 의존을 Python이 각각 검사하므로 이것을 인증으로 사용하지 않는다.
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
  -- 검증된 닫힌 증명에 실제 지역 변수를 적용한 뒤 타입 일치를 재검사한다.
  let term := mkAppN proof locals
  let goal ← getMainGoal
  unless ← isDefEq (← inferType term) (← goal.getType) do
    throwError "verified proof does not match current local goal"
  goal.assign term
  replaceMainGoal []

/-- Definitional equality of closed obligation types, used for ancestor-cycle checks. -/
elab "compare_workflow_props " a:ident " against " b:ident : tactic => withMainContext do
  -- 정의적 동치만 검사한다. 일반적인 논리적 동치나 증명 불가능성 판단은 아니다.
  let same ← isDefEq (mkConst a.getId) (mkConst b.getId)
  logInfo m!"WORKFLOW_EQ_JSON: {(Json.mkObj [("left", toJson a.getId.toString), ("right", toJson b.getId.toString), ("equal", toJson same)]).compress}"
