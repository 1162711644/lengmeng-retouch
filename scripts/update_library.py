#!/usr/bin/env python3
"""从「冷檬修片提示词库」HTML 中提取 Look 数据与辅助提示词，生成 assets/library.json。

用法：
  python3 update_library.py --html /path/to/提示词库.html
  python3 update_library.py --url https://<发布地址>/app/app_xxx

仅依赖标准库。线上页面是纯静态单文件，所有数据内嵌在 DEFAULT_SEED 等 JS 常量中。
"""
import argparse
import datetime as _dt
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

DEFAULT_URL = "https://ncn6nldsoooq.doubao.link/app/app_17m0f0mdz69"
OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "library.json"


def js_unescape(text: str) -> str:
    out = []
    i = 0
    escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\", "/": "/", "b": "\b", "f": "\f"}
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt == "u" and i + 5 < len(text):
                try:
                    out.append(chr(int(text[i + 2:i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            out.append(escapes.get(nxt, nxt))
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _match_balanced(s: str, open_idx: int, open_ch: str, close_ch: str) -> int:
    """从 open_idx 处的括号开始做字符串感知的配对，返回闭合括号下标。"""
    depth = 0
    quote = None
    i = open_idx
    while i < len(s):
        c = s[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
        else:
            if c in ("'", '"', "`"):
                quote = c
            elif c == open_ch:
                depth += 1
            elif c == close_ch:
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise ValueError(f"未找到匹配的 {close_ch}")


def extract_seed_array(html: str):
    m = re.search(r"const\s+DEFAULT_SEED\s*=\s*\[", html)
    if not m:
        raise ValueError("未找到 DEFAULT_SEED 数组，确认 HTML 是否为提示词库原文件")
    start = html.index("[", m.start())
    end = _match_balanced(html, start, "[", "]")
    return json.loads(html[start:end + 1])


def extract_flat_object(html: str, name: str):
    m = re.search(rf"const\s+{re.escape(name)}\s*=\s*\{{", html)
    if not m:
        return {}
    start = html.index("{", m.start())
    end = _match_balanced(html, start, "{", "}")
    body = html[start + 1:end]
    result = {}
    for km in re.finditer(r"([A-Za-z0-9_]+)\s*:\s*'((?:\\.|[^'\\])*)'", body, re.S):
        result[km.group(1)] = js_unescape(km.group(2))
    return result


def extract_string_const(html: str, name: str) -> str:
    m = re.search(rf"const\s+{re.escape(name)}\s*=\s*'((?:\\.|[^'\\])*)'", html, re.S)
    return js_unescape(m.group(1)) if m else ""


def extract_title(html: str) -> str:
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    return m.group(1).strip() if m else ""


def fetch_url(url: str) -> str:
    last_err = None
    for attempt in range(1, 5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (lengmeng-retouch skill)"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read()
            text = raw.decode("utf-8", errors="ignore")
            if "DEFAULT_SEED" in text:
                return text
            last_err = ValueError("返回页面不含 DEFAULT_SEED（可能是外壳页）")
        except Exception as e:
            last_err = e
        print(f"⚠️ 第 {attempt} 次拉取未成功：{last_err}，准备重试...", file=sys.stderr)
        time.sleep(3 * attempt)
    raise RuntimeError(f"多次拉取失败: {last_err}")


def build_library(html: str, source: str) -> dict:
    looks = extract_seed_array(html)
    client = {
        "level": extract_flat_object(html, "CLIENT_LEVEL_PROMPTS"),
        "person": extract_flat_object(html, "CLIENT_PERSON_PROMPTS"),
        "shoot": extract_flat_object(html, "CLIENT_SHOOT_PROMPTS"),
        "common_guard": extract_string_const(html, "CLIENT_COMMON_GUARD"),
    }
    aux = extract_flat_object(html, "AUX_PROMPTS")
    missing = [k for k, v in [("level", client["level"]), ("person", client["person"]),
                              ("shoot", client["shoot"]), ("aux", aux)] if not v]
    if missing:
        print(f"⚠️ 以下辅助词模块未提取到: {', '.join(missing)}", file=sys.stderr)
    return {
        "source_url": DEFAULT_URL,
        "source": source,
        "html_title": extract_title(html),
        "extracted_at": _dt.datetime.now().isoformat(timespec="seconds"),
        "count": len(looks),
        "looks": looks,
        "client": client,
        "aux": aux,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", help="本地提示词库 HTML 路径")
    ap.add_argument("--url", nargs="?", const=DEFAULT_URL, help=f"线上地址（默认 {DEFAULT_URL}）")
    ap.add_argument("--output", default=str(OUTPUT))
    args = ap.parse_args()

    if args.html:
        html = Path(args.html).read_text(encoding="utf-8", errors="ignore")
        source = str(Path(args.html).resolve())
    else:
        url = args.url or DEFAULT_URL
        print(f"下载 {url} ...", file=sys.stderr)
        html = fetch_url(url)
        source = url

    if "DEFAULT_SEED" not in html:
        print("❌ 页面中没有 DEFAULT_SEED 数据（线上可能是外壳页）。"
              "请改用 --html 指定从应用导出的原始 HTML 文件。", file=sys.stderr)
        sys.exit(2)

    lib = build_library(html, source)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(lib, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ {lib['count']} 条 Look｜精修档位 {len(lib['client']['level'])}｜"
          f"人像维度 {len(lib['client']['person'])}｜拍摄类型 {len(lib['client']['shoot'])}｜"
          f"修复词 {len(lib['aux'])}")
    print(f"写入 {out}")


if __name__ == "__main__":
    main()
