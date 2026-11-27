// judge.js —— judge.py 的 JS 移植（静态演示版用）
// 规则、评分口径、理由文案与 judge.py 逐条一致；一致性由 tools/test_demo_parity.py 验证。
// 注意：这是"在线演示版"的判定层（在前端运行）。完整版（python server.py）判定在服务端完成。
"use strict";

var CRED_LABEL = { high: "高可信", mid: "中等可信", low: "低可信" };
var TYPE_LABEL = { alert: "告警", log: "日志", change: "变更", chat: "群聊", config: "配置", metric: "监控", notice: "公告" };

var EVIDENCE_HIT_SCORE = 40.0;
var EVIDENCE_MISS_PENALTY = 15;
var ROOT_CAUSE_FULL = 40;
var ACTION_FULL = 20;

// Python 3 的 round()：银行家舍入（.5 取偶）。JS Math.round 与之不同，必须单独实现。
function pyRound(x) {
  var f = Math.floor(x);
  var d = x - f;
  if (d > 0.5) return f + 1;
  if (d < 0.5) return f;
  return (f % 2 === 0) ? f : f + 1;
}

function loadClue(clues, clueId) {
  for (var i = 0; i < clues.length; i++) if (clues[i].id === clueId) return clues[i];
  return null;
}

function clueTag(clue) {
  if (!clue) return "?";
  return clue.id + "（" + (TYPE_LABEL[clue.type] || clue.type) + " · " + (CRED_LABEL[clue.credibility] || clue.credibility) + "）";
}

function judgeRootCause(caseObj, picked) {
  var options = {};
  caseObj.options.forEach(function (o) { options[o.id] = o; });
  var clues = caseObj.clues;
  var correctId = caseObj.answer.root_cause;
  var pickedOpt = options[picked];
  var correctOpt = options[correctId];

  var result = {
    picked: picked, correct_id: correctId, ok: picked === correctId,
    refs: [], lines: []
  };

  if (!pickedOpt) {
    result.lines.push("作答缺失或无效。");
    return result;
  }

  var i, clue, cid;
  if (result.ok) {
    for (i = 0; i < correctOpt.support.length; i++) {
      cid = correctOpt.support[i];
      clue = loadClue(clues, cid);
      if (clue) {
        result.refs.push({ clue_id: cid, relation: "support" });
        result.lines.push(clueTag(clue) + " " + clue.title + " —— 支持该结论。");
      }
    }
    result.lines.push("以上证据连成完整因果链，指认成立。");
  } else {
    result.lines.push("你选择了「" + pickedOpt.label + "」：" + pickedOpt.note);
    for (i = 0; i < pickedOpt.support.length; i++) result.refs.push({ clue_id: pickedOpt.support[i], relation: "weak" });
    for (i = 0; i < pickedOpt.contradict.length; i++) {
      cid = pickedOpt.contradict[i];
      clue = loadClue(clues, cid);
      if (clue) {
        result.refs.push({ clue_id: cid, relation: "contradict" });
        result.lines.push(clueTag(clue) + " " + clue.title + " —— 与你选择的结论矛盾。");
      }
    }
    result.lines.push("正确答案是「" + correctOpt.label + "」：" + correctOpt.note);
    for (i = 0; i < correctOpt.support.length; i++) {
      cid = correctOpt.support[i];
      clue = loadClue(clues, cid);
      if (clue) {
        result.refs.push({ clue_id: cid, relation: "support_correct" });
        result.lines.push(clueTag(clue) + " " + clue.title + " —— 支持正确结论。");
      }
    }
  }
  return result;
}

function judgeEvidence(caseObj, pickedIds) {
  var clueMap = {};
  caseObj.clues.forEach(function (c) { clueMap[c.id] = c; });
  var required = caseObj.answer.evidence.slice();
  var validPicked = (pickedIds || []).filter(function (p) { return clueMap[p] !== undefined; });

  var hits = validPicked.filter(function (c) { return required.indexOf(c) >= 0; });
  var misses = validPicked.filter(function (c) { return required.indexOf(c) < 0; });
  var missing = required.filter(function (c) { return validPicked.indexOf(c) < 0; });

  var perHit = EVIDENCE_HIT_SCORE / required.length;
  var score = pyRound(perHit * hits.length - EVIDENCE_MISS_PENALTY * misses.length);
  score = Math.max(0, Math.min(Math.round(EVIDENCE_HIT_SCORE), score));

  var result = {
    picked: validPicked, required: required, hits: hits, misses: misses, missing: missing,
    ok: (hits.length === required.length) && (misses.length === 0),
    score: score, refs: [], lines: []
  };

  var i, clue;
  if (result.ok) {
    for (i = 0; i < required.length; i++) {
      clue = clueMap[required[i]];
      result.refs.push({ clue_id: required[i], relation: "support" });
      result.lines.push(clueTag(clue) + " " + clue.title + " —— 关键证据，圈对了。");
    }
    result.lines.push("关键证据链完整，没有圈入干扰项。");
    return result;
  }
  for (i = 0; i < hits.length; i++) {
    clue = clueMap[hits[i]];
    result.refs.push({ clue_id: hits[i], relation: "support" });
    result.lines.push(clueTag(clue) + " " + clue.title + " —— 属于关键证据，圈对了。");
  }
  for (i = 0; i < missing.length; i++) {
    clue = clueMap[missing[i]];
    result.refs.push({ clue_id: missing[i], relation: "missing" });
    result.lines.push(clueTag(clue) + " " + clue.title + " —— 这是关键证据，但你没有圈中。");
  }
  for (i = 0; i < misses.length; i++) {
    clue = clueMap[misses[i]];
    result.refs.push({ clue_id: misses[i], relation: "distractor" });
    result.lines.push(clueTag(clue) + " " + clue.title + " —— 不在关键证据链上（" + (clue.cred_note || "与根因无直接因果") + "），圈它扣 " + EVIDENCE_MISS_PENALTY + " 分。");
  }
  return result;
}

function judgeAction(caseObj, picked) {
  var actions = {};
  caseObj.actions.forEach(function (a) { actions[a.id] = a; });
  var correctId = caseObj.answer.action;
  var pickedAct = actions[picked];
  var correctAct = actions[correctId];

  var result = { picked: picked, correct_id: correctId, ok: picked === correctId, refs: [], lines: [] };

  if (!pickedAct) {
    result.lines.push("作答缺失或无效。");
    return result;
  }
  if (result.ok) {
    result.lines.push("「" + pickedAct.label + "」是本案正确的处置：" + pickedAct.note);
  } else {
    result.lines.push("你选择了「" + pickedAct.label + "」：" + pickedAct.note);
    result.lines.push("正确处置是「" + correctAct.label + "」：" + correctAct.note);
  }
  return result;
}

function judge(caseObj, answers) {
  var root = judgeRootCause(caseObj, answers.root_cause);
  var evid = judgeEvidence(caseObj, answers.evidence);
  var act = judgeAction(caseObj, answers.action);

  var scores = {
    root_cause: root.ok ? ROOT_CAUSE_FULL : 0,
    evidence: evid.score,
    action: act.ok ? ACTION_FULL : 0
  };
  scores.total = scores.root_cause + scores.evidence + scores.action;

  return {
    case_id: caseObj.id,
    root_cause: root,
    evidence: evid,
    action: act,
    scores: scores,
    passed: scores.total >= 60
  };
}

// 浏览器与 Node 双端可用
if (typeof window !== "undefined") { window.judgeCase = judge; }
if (typeof module !== "undefined" && module.exports) { module.exports = { judge: judge, pyRound: pyRound }; }
