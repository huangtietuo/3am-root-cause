# -*- coding: utf-8 -*-
"""
judge.py 的确定性测试。不联网、不依赖令牌。

运行：python tools/test_judge.py
全部通过时打印 ALL TESTS PASSED 并以退出码 0 结束。
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from judge import judge  # noqa: E402

data = json.load(open(os.path.join(ROOT, "data", "cases.json"), encoding="utf-8"))
CASES = {c["id"]: c for c in data["cases"]}

FAILURES = []


def check(name, cond, detail=""):
    status = "ok " if cond else "FAIL"
    print("  [%s] %s %s" % (status, name, detail))
    if not cond:
        FAILURES.append(name)


for case in CASES.values():
    print("== %s ==" % case["title"])

    # 1) 标准答案必须满分
    r = judge(case, {"root_cause": case["answer"]["root_cause"],
                     "evidence": case["answer"]["evidence"],
                     "action": case["answer"]["action"]})
    check("标准答案=100 分", r["scores"]["total"] == 100, str(r["scores"]))

    # 2) 全错：根因 0 分、证据 0 分、处置 0 分，且理由里给出正确答案与矛盾线索
    wrong_root = next(o["id"] for o in case["options"] if o["id"] != case["answer"]["root_cause"])
    wrong_action = next(a["id"] for a in case["actions"] if a["id"] != case["answer"]["action"])
    all_clue_ids = [c["id"] for c in case["clues"]]
    distractors = [c["id"] for c in case["clues"] if c["id"] not in case["answer"]["evidence"]]
    r2 = judge(case, {"root_cause": wrong_root, "evidence": distractors, "action": wrong_action})
    check("全错=0 分", r2["scores"]["total"] == 0, str(r2["scores"]))
    correct_opt = next(o for o in case["options"] if o["id"] == case["answer"]["root_cause"])
    check("错因解释提到正确答案",
          correct_opt["note"][:6] in "".join(r2["root_cause"]["lines"]) or
          any(case["answer"]["root_cause"] in ln for ln in r2["root_cause"]["lines"]))
    check("证据理由点名干扰项", len(r2["evidence"]["misses"]) == len(distractors))

    # 3) 只圈一半关键证据：分数>0 且 <40
    half = case["answer"]["evidence"][:max(1, len(case["answer"]["evidence"]) // 2)]
    r3 = judge(case, {"root_cause": case["answer"]["root_cause"], "evidence": half,
                      "action": case["answer"]["action"]})
    check("半对证据分>0 且 <40", 0 < r3["scores"]["evidence"] < 40, str(r3["scores"]["evidence"]))

    # 4) 答案字段绝不出现在脱敏数据里（server.sanitize_case）
    sys.path.insert(0, ROOT)
    import server
    s = json.dumps(server.sanitize_case(case), ensure_ascii=False)
    check("脱敏数据不含 answer", '"answer"' not in s)
    check("脱敏数据不含判分依据 note", '"note"' not in s and '"support"' not in s)

print()
if FAILURES:
    print("FAILED: %d 项 -> %s" % (len(FAILURES), FAILURES))
    sys.exit(1)
print("ALL TESTS PASSED")
