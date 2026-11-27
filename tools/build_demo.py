# -*- coding: utf-8 -*-
"""
build_demo.py —— 生成 GitHub Pages 静态演示版所需的 docs/ 资源

做什么：
  1. 把 data/cases.json 内嵌为 docs/data.js（window.CASES_DATA，演示版判定在前端）
  2. 把 prompts/*.txt 与 runs/*.json 复制到 docs/ 下（访客可直接查看溯源材料）

不碰的东西：根目录的 index.html / server.py / judge.py 保持原样。
运行：python tools/build_demo.py
"""

import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")

os.makedirs(DOCS, exist_ok=True)

# 1) data.js（浏览器 / Node 双端可用）
data = json.load(open(os.path.join(ROOT, "data", "cases.json"), encoding="utf-8"))
with open(os.path.join(DOCS, "data.js"), "w", encoding="utf-8") as f:
    f.write("// 由 tools/build_demo.py 自动生成，勿手改\n")
    f.write("var CASES_DATA = ")
    json.dump(data, f, ensure_ascii=False, indent=2)
    f.write(";\n")
    f.write("if (typeof window !== 'undefined') { window.CASES_DATA = CASES_DATA; }\n")
    f.write("if (typeof module !== 'undefined' && module.exports) { module.exports = CASES_DATA; }\n")
print("生成 docs/data.js（%d 个案件）" % len(data["cases"]))

# 2) prompts / runs 副本（溯源材料，静态可访问）
for name in ("prompts", "runs"):
    src = os.path.join(ROOT, name)
    dst = os.path.join(DOCS, name)
    if os.path.exists(src):
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        print("复制 %s/ -> docs/%s/（%d 个文件）" % (name, name, len(os.listdir(dst))))
