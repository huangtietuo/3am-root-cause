# -*- coding: utf-8 -*-
"""
judge.py —— 确定性判定器（本游戏的"规则即代码"核心）

职责：
  输入：一个案件字典 + 玩家的作答
  输出：每道判断的对错、可核对的理由（引用线索编号）、分数

铁律：
  - 本文件内没有任何模型调用。对错与得分完全由规则表决定。
  - 模型（server.py 里）只负责把本文件输出的理由讲成人话，且必须标注"AI 生成"。

评分口径（每案 100 分）：
  - 根因指认   40 分：选对得满分，选错 0 分
  - 关键证据   40 分：required 集合中每圈对一条得 40/len(required)，
                       每多圈一条干扰项扣 15 分，最低 0 分
  - 处置动作   20 分：选对得满分，选错 0 分
"""

import json
import os

CRED_LABEL = {
    "high": "高可信",
    "mid": "中等可信",
    "low": "低可信",
}

TYPE_LABEL = {
    "alert": "告警",
    "log": "日志",
    "change": "变更",
    "chat": "群聊",
    "config": "配置",
    "metric": "监控",
    "notice": "公告",
}

# 每圈对一条证据的得分基数；每圈错一条（干扰项/无关项）的扣分
EVIDENCE_HIT_SCORE = 40.0   # 会被 len(required) 均分
EVIDENCE_MISS_PENALTY = 15

ROOT_CAUSE_FULL = 40
ACTION_FULL = 20


def load_clue(clues, clue_id):
    for c in clues:
        if c["id"] == clue_id:
            return c
    return None


def clue_tag(clue):
    """线索的统一标注：L3（日志 · 高可信）"""
    if clue is None:
        return "?"
    return "%s（%s · %s）" % (clue["id"], TYPE_LABEL.get(clue["type"], clue["type"]),
                              CRED_LABEL.get(clue["credibility"], clue["credibility"]))


def judge_root_cause(case, picked):
    """根因指认：规则表比对 + 生成可核对的理由"""
    options = {o["id"]: o for o in case["options"]}
    clues = case["clues"]
    correct_id = case["answer"]["root_cause"]
    picked_opt = options.get(picked)
    correct_opt = options[correct_id]

    result = {
        "picked": picked,
        "correct_id": correct_id,
        "ok": picked == correct_id,
        "refs": [],       # [{clue_id, relation}] 供前端渲染线索引用
        "lines": [],      # 给玩家看的判定理由（确定性文本）
    }

    if picked_opt is None:
        result["lines"].append("作答缺失或无效。")
        return result

    if result["ok"]:
        for cid in correct_opt["support"]:
            clue = load_clue(clues, cid)
            if clue:
                result["refs"].append({"clue_id": cid, "relation": "support"})
                result["lines"].append("%s %s —— 支持该结论。" % (clue_tag(clue), clue["title"]))
        result["lines"].append("以上证据连成完整因果链，指认成立。")
    else:
        # 先解释玩家为什么错
        result["lines"].append("你选择了「%s」：%s" % (picked_opt["label"], picked_opt["note"]))
        for cid in picked_opt["support"]:
            clue = load_clue(clues, cid)
            if clue:
                result["refs"].append({"clue_id": cid, "relation": "weak"})
        for cid in picked_opt["contradict"]:
            clue = load_clue(clues, cid)
            if clue:
                result["refs"].append({"clue_id": cid, "relation": "contradict"})
                result["lines"].append("%s %s —— 与你选择的结论矛盾。" % (clue_tag(clue), clue["title"]))
        # 再给出正确结论及其证据
        result["lines"].append("正确答案是「%s」：%s" % (correct_opt["label"], correct_opt["note"]))
        for cid in correct_opt["support"]:
            clue = load_clue(clues, cid)
            if clue:
                result["refs"].append({"clue_id": cid, "relation": "support_correct"})
                result["lines"].append("%s %s —— 支持正确结论。" % (clue_tag(clue), clue["title"]))
    return result


def judge_evidence(case, picked_ids):
    """关键证据：required 集合比对，圈错扣分"""
    clues = case["clues"]
    clue_map = {c["id"]: c for c in clues}
    required = list(case["answer"]["evidence"])
    picked = [p for p in (picked_ids or []) if p in clue_map]

    hits = [c for c in picked if c in required]
    misses = [c for c in picked if c not in required]
    missing = [c for c in required if c not in picked]

    per_hit = EVIDENCE_HIT_SCORE / len(required)
    score = int(round(per_hit * len(hits) - EVIDENCE_MISS_PENALTY * len(misses)))
    score = max(0, min(int(EVIDENCE_HIT_SCORE), score))

    result = {
        "picked": picked,
        "required": required,
        "hits": hits,
        "misses": misses,
        "missing": missing,
        "ok": len(hits) == len(required) and len(misses) == 0,
        "score": score,
        "refs": [],
        "lines": [],
    }

    if result["ok"]:
        for cid in required:
            clue = clue_map[cid]
            result["refs"].append({"clue_id": cid, "relation": "support"})
            result["lines"].append("%s %s —— 关键证据，圈对了。" % (clue_tag(clue), clue["title"]))
        result["lines"].append("关键证据链完整，没有圈入干扰项。")
        return result

    for cid in hits:
        clue = clue_map[cid]
        result["refs"].append({"clue_id": cid, "relation": "support"})
        result["lines"].append("%s %s —— 属于关键证据，圈对了。" % (clue_tag(clue), clue["title"]))
    for cid in missing:
        clue = clue_map[cid]
        result["refs"].append({"clue_id": cid, "relation": "missing"})
        result["lines"].append("%s %s —— 这是关键证据，但你没有圈中。" % (clue_tag(clue), clue["title"]))
    for cid in misses:
        clue = clue_map[cid]
        result["refs"].append({"clue_id": cid, "relation": "distractor"})
        result["lines"].append("%s %s —— 不在关键证据链上（%s），圈它扣 %d 分。"
                               % (clue_tag(clue), clue["title"],
                                  clue.get("cred_note", "与根因无直接因果"), EVIDENCE_MISS_PENALTY))
    return result


def judge_action(case, picked):
    """处置动作：映射表比对"""
    actions = {a["id"]: a for a in case["actions"]}
    correct_id = case["answer"]["action"]
    picked_act = actions.get(picked)
    correct_act = actions[correct_id]

    result = {
        "picked": picked,
        "correct_id": correct_id,
        "ok": picked == correct_id,
        "refs": [],
        "lines": [],
    }

    if picked_act is None:
        result["lines"].append("作答缺失或无效。")
        return result

    if result["ok"]:
        result["lines"].append("「%s」是本案正确的处置：%s" % (picked_act["label"], picked_act["note"]))
    else:
        result["lines"].append("你选择了「%s」：%s" % (picked_act["label"], picked_act["note"]))
        result["lines"].append("正确处置是「%s」：%s" % (correct_act["label"], correct_act["note"]))
    return result


def judge(case, answers):
    """总判定入口。answers 形如 {"root_cause": "B", "evidence": ["L3","L5"], "action": "B"}"""
    root = judge_root_cause(case, answers.get("root_cause"))
    evid = judge_evidence(case, answers.get("evidence"))
    act = judge_action(case, answers.get("action"))

    scores = {
        "root_cause": ROOT_CAUSE_FULL if root["ok"] else 0,
        "evidence": evid["score"],
        "action": ACTION_FULL if act["ok"] else 0,
    }
    scores["total"] = scores["root_cause"] + scores["evidence"] + scores["action"]

    return {
        "case_id": case["id"],
        "root_cause": root,
        "evidence": evid,
        "action": act,
        "scores": scores,
        "passed": scores["total"] >= 60,
    }


def summarize_for_narration(case, judge_result):
    """把判定结果压成给模型看的纯文本（模型只能转述，不能改判）"""
    s = judge_result["scores"]
    lines = [
        "代码判定得分：%d/100（根因 %d/40，证据 %d/40，处置 %d/20）" % (
            s["total"], s["root_cause"], s["evidence"], s["action"]),
    ]
    for part, label in (("root_cause", "根因指认"), ("evidence", "关键证据"), ("action", "处置动作")):
        block = judge_result[part]
        lines.append("[%s] %s" % (label, "判断正确" if block["ok"] else "判断错误"))
        for ln in block["lines"]:
            lines.append("  - " + ln)
    return "\n".join(lines)


if __name__ == "__main__":
    # 自检：python judge.py 会对三个案件跑一遍"标准答案"，必须全部满分
    here = os.path.dirname(os.path.abspath(__file__))
    data = json.load(open(os.path.join(here, "data", "cases.json"), encoding="utf-8"))
    for case in data["cases"]:
        r = judge(case, {
            "root_cause": case["answer"]["root_cause"],
            "evidence": case["answer"]["evidence"],
            "action": case["answer"]["action"],
        })
        status = "OK" if r["scores"]["total"] == 100 else "FAIL"
        print("[%s] %s -> %d 分" % (status, case["title"], r["scores"]["total"]))
