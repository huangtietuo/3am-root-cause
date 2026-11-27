# -*- coding: utf-8 -*-
"""
演示版一致性测试：验证 docs/judge.js（前端判定）与 judge.py（服务端判定）
在相同案件、相同作答下输出完全一致（含理由文案与分数）。

前置：先运行 python tools/build_demo.py 生成 docs/data.js。

运行：python tools/test_demo_parity.py   （需要本机装有 node）
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from judge import judge as py_judge  # noqa: E402

data = json.load(open(os.path.join(ROOT, "data", "cases.json"), encoding="utf-8"))
CASES = {c["id"]: c for c in data["cases"]}
case_ids = list(CASES)

# 场景电池：满分 / 全错 / 半对 / 缺证据 / 无效作答
scenarios = []
for cid in case_ids:
    ans = CASES[cid]["answer"]
    distractors = [c["id"] for c in CASES[cid]["clues"] if c["id"] not in ans["evidence"]]
    scenarios.append({"case_id": cid, "answers": {
        "root_cause": ans["root_cause"], "evidence": ans["evidence"], "action": ans["action"]}})
    scenarios.append({"case_id": cid, "answers": {
        "root_cause": distractors[0], "evidence": distractors, "action": distractors[0]}})
    scenarios.append({"case_id": cid, "answers": {
        "root_cause": ans["root_cause"],
        "evidence": ans["evidence"][:1] + distractors[:1],
        "action": distractors[0]}})
    scenarios.append({"case_id": cid, "answers": {
        "root_cause": ans["root_cause"], "evidence": [], "action": ans["action"]}})
    scenarios.append({"case_id": cid, "answers": {
        "root_cause": None, "evidence": None, "action": None}})

# Python 侧判定
py_results = [py_judge(CASES[s["case_id"]], s["answers"] or {}) for s in scenarios]

# JS 侧判定
proc = subprocess.run(
    ["node", os.path.join(HERE, "run_judge_js.js")],
    input=json.dumps(scenarios).encode("utf-8"),
    capture_output=True, timeout=60,
)
if proc.returncode != 0:
    print("node 运行失败：", proc.stderr.decode("utf-8", "replace")[:500])
    sys.exit(1)
js_results = json.loads(proc.stdout.decode("utf-8"))

fails = 0
for i, (s, p, j) in enumerate(zip(scenarios, py_results, js_results)):
    if p == j:
        print("  [ok ] %-8s 场景%d  总分 py=%s js=%s" % (s["case_id"], i, p["scores"]["total"], j["scores"]["total"]))
    else:
        fails += 1
        print("  [FAIL] %s 场景%d" % (s["case_id"], i))
        print("    py:", json.dumps(p, ensure_ascii=False)[:300])
        print("    js:", json.dumps(j, ensure_ascii=False)[:300])

print()
if fails:
    print("FAILED: %d 个场景不一致" % fails)
    sys.exit(1)
print("PARITY OK：%d 个场景 py/js 输出完全一致" % len(scenarios))
