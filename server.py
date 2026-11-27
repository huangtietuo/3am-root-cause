# -*- coding: utf-8 -*-
"""
凌晨三点 —— 本地 AI 代理服务

职责（以及它们为什么这样分工）：
  1. 托管静态页面 index.html
  2. 提供案件数据接口——答案（answer）与判分依据（support/contradict/note）
     绝不发给前端，判定只能在服务端完成
  3. /api/judge：调用 judge.py 的确定性判定。对错与得分由代码说了算，
     模型无权参与——这是本作品"至少一段逻辑不是模型说了算"的落点
  4. /api/narrate：把判定理由讲成人话。这是全游戏唯一的模型调用，
     返回结果带 model 标注，前端必须显示"AI 生成"
  5. /api/save_run：把一次真实运行写入 runs/*.json，供溯源与复现

启动：  python server.py            （默认 http://127.0.0.1:8849）
依赖：  Python 标准库，无第三方包
令牌：  复制 config.example.json 为 config.json 并填入 api_key，
        或设置环境变量 MOARK_API_KEY。没有令牌也能玩（AI 复盘降级为离线说明）
"""

import datetime
import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
# 保证任何方式启动（python / python -I / 双击）都能导入同目录的 judge.py
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
CONFIG = os.path.join(ROOT, "config.json")
CASES_FILE = os.path.join(ROOT, "data", "cases.json")
PROMPTS_DIR = os.path.join(ROOT, "prompts")
RUNS_DIR = os.path.join(ROOT, "runs")

BASE = "https://api.moark.com/v1"
PORT = 8849


# ---------------------------------------------------------------- 配置
def load_config():
    key = os.environ.get("MOARK_API_KEY", "").strip()
    cfg = {}
    if os.path.exists(CONFIG):
        try:
            cfg = json.load(open(CONFIG, encoding="utf-8"))
            key = key or cfg.get("api_key", "").strip()
        except Exception as e:
            print("  [config] 读取失败:", e)
    return key, cfg


API_KEY, CFG = load_config()

# 模型分工：全游戏只有一个模型调用点（复盘解说），主力 + 兜底各一。
# 两个模型均来自课程第二课实测清单（docs/model-list.md）。
NARRATOR = CFG.get("narrator_model", "internlm3-8b-instruct")
NARRATOR_FALLBACK = CFG.get("narrator_fallback_model", "InternVL3-78B")
NARRATOR_MAX_TOKENS = int(CFG.get("narrator_max_tokens", 600))

os.makedirs(RUNS_DIR, exist_ok=True)


# ---------------------------------------------------------------- 数据
def load_cases():
    data = json.load(open(CASES_FILE, encoding="utf-8"))
    return {c["id"]: c for c in data["cases"]}, data.get("game", ""), data.get("version", "")


CASES, GAME_TITLE, DATA_VERSION = load_cases()


def sanitize_case(case):
    """去掉一切会泄题/泄判分依据的字段。前端永远拿不到 answer。"""
    return {
        "id": case["id"],
        "title": case["title"],
        "difficulty": case["difficulty"],
        "service": case["service"],
        "time_window": case["time_window"],
        "brief": case["brief"],
        "clues": [
            {
                "id": c["id"], "time": c["time"], "type": c["type"],
                "title": c["title"], "body": c["body"],
                "credibility": c["credibility"], "cred_note": c["cred_note"],
            }
            for c in case["clues"]
        ],
        "options": [{"id": o["id"], "label": o["label"], "desc": o["desc"]} for o in case["options"]],
        "actions": [{"id": a["id"], "label": a["label"]} for a in case["actions"]],
    }


def load_prompts():
    """读取 prompts/ 下的提示词档案。## 开头的行是注释，发送给模型前剔除。"""
    prompts = {}
    for name in ("narrator_system.txt", "narrator_user.txt"):
        path = os.path.join(PROMPTS_DIR, name)
        if os.path.exists(path):
            prompts[name] = open(path, encoding="utf-8").read()
    return prompts


PROMPTS = load_prompts()


def strip_comments(text):
    """课程约定：## 开头的行是给人看的注释，不发给模型，其余逐字发送。"""
    kept = []
    for line in text.splitlines():
        if line.lstrip().startswith("##"):
            continue
        kept.append(line)
    return "\n".join(kept).strip()


def build_narrator_messages(case, judge_result):
    summary = summarize_for_narration(case, judge_result)
    system_text = strip_comments(PROMPTS.get("narrator_system.txt", ""))
    user_tpl = strip_comments(PROMPTS.get("narrator_user.txt", ""))
    user_text = (user_tpl
                 .replace("{case_title}", case["title"])
                 .replace("{difficulty_stars}", "★" * case["difficulty"])
                 .replace("{judge_summary}", summary))
    return [
        {"role": "system", "content": system_text},
        {"role": "user", "content": user_text},
    ]


# ---------------------------------------------------------------- 模型调用
def clean_md(text):
    """极轻的展示清洗：去掉模型偶尔带的 markdown 标记，不改任何文字内容。"""
    for a, b in (("### ", ""), ("## ", ""), ("**", ""), ("- ", "· ")):
        text = text.replace(a, b)
    return text.strip()


def chat(model, messages, max_tokens):
    req = urllib.request.Request(
        BASE + "/chat/completions",
        data=json.dumps({
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.6,
        }).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + API_KEY,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["choices"][0]["message"]["content"].strip()


def narrate(case, judge_result):
    """唯一的模型调用点。失败时返回 ok=false，前端降级为离线文案。"""
    if not API_KEY:
        return {"ok": False, "reason": "no_key",
                "message": "未配置令牌（config.json 或环境变量 MOARK_API_KEY）。判定理由不受影响。"}
    messages = build_narrator_messages(case, judge_result)
    tried = []
    for model in (NARRATOR, NARRATOR_FALLBACK):
        try:
            text = chat(model, messages, NARRATOR_MAX_TOKENS)
            return {"ok": True, "text": clean_md(text), "model": model}
        except Exception as e:
            tried.append("%s: %s" % (model, e))
    return {"ok": False, "reason": "api_error", "message": "；".join(tried)}


# ---------------------------------------------------------------- 存档
def save_run(payload):
    """一次完整运行 = 玩家作答 + 代码判定 + 模型解说 + 提示词快照。"""
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    case_id = payload.get("case_id", "unknown")
    record = {
        "saved_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "game": GAME_TITLE,
        "data_version": DATA_VERSION,
        "case_id": case_id,
        "answers": payload.get("answers"),
        "judge_result": payload.get("judge_result"),
        "narration": payload.get("narration"),
        "narrator_model": NARRATOR,
        "narrator_fallback_model": NARRATOR_FALLBACK,
        "prompt_snapshot": {
            "narrator_system.txt": PROMPTS.get("narrator_system.txt", ""),
            "narrator_user.txt": PROMPTS.get("narrator_user.txt", ""),
        },
    }
    path = os.path.join(RUNS_DIR, "%s-%s.json" % (ts, case_id))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    return {"ok": True, "file": os.path.relpath(path, ROOT)}


# ---------------------------------------------------------------- HTTP
# judge 是本作品"规则即代码"的核心，从 judge.py 显式导入以示分界
from judge import judge, summarize_for_narration  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("  [http]", self.address_string(), fmt % args)

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json_body(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            page = os.path.join(ROOT, "index.html")
            if os.path.exists(page):
                self._send(200, open(page, "rb").read(), "text/html; charset=utf-8")
            else:
                self._send(404, {"error": "index.html not found"})
        elif path == "/api/health":
            self._send(200, {
                "ok": True,
                "game": GAME_TITLE,
                "has_key": bool(API_KEY),
                "narrator_model": NARRATOR,
            })
        elif path == "/api/cases":
            # 只发脱敏数据：answer / support / contradict / note 全部不出服务端
            self._send(200, {
                "game": GAME_TITLE,
                "version": DATA_VERSION,
                "cases": [sanitize_case(c) for c in CASES.values()],
            })
        elif path == "/api/prompts":
            self._send(200, {"ok": True, "prompts": PROMPTS})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        body = self._json_body()
        if path == "/api/judge":
            case = CASES.get(body.get("case_id"))
            if case is None:
                self._send(400, {"error": "unknown case_id"})
                return
            result = judge(case, body.get("answers") or {})
            self._send(200, {"ok": True, "judge_result": result})
        elif path == "/api/narrate":
            case = CASES.get(body.get("case_id"))
            if case is None:
                self._send(400, {"error": "unknown case_id"})
                return
            self._send(200, narrate(case, body.get("judge_result") or {}))
        elif path == "/api/save_run":
            self._send(200, save_run(body))
        else:
            self._send(404, {"error": "not found"})


def main():
    print("=" * 56)
    print("  %s" % GAME_TITLE)
    print("  http://127.0.0.1:%d" % PORT)
    print("  令牌：%s" % ("已配置，AI 复盘可用" if API_KEY else "未配置，AI 复盘将降级为离线说明"))
    print("  判定：judge.py（确定性代码）| 模型仅负责复盘解说")
    print("=" * 56)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
