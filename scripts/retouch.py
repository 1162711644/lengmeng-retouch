#!/usr/bin/env python3
"""冷檬修图：从本地图鉴索引中检索 Look、拼合最终出图提示词。

数据来自 assets/library.json（由 update_library.py 从线上图鉴提取）。

常用：
  python3 retouch.py categories
  python3 retouch.py search 阴天 平光 灰片 街拍 人像 --category 通透系 --person --limit 5
  python3 retouch.py prompt --id look_warm_001 --level refined --person female \
      --shoot travel --aux flat,gray --extra "保留手中咖啡杯上的文字不变"
  python3 retouch.py aux-list
  python3 retouch.py show look_warm_001
"""
import argparse
import json
import re
import sys
from pathlib import Path

LIB_PATH = Path(__file__).resolve().parent.parent / "assets" / "library.json"

# 检索字段权重：标签/分类/名称最能代表一条 Look 的适用场景
WEIGHTS = {
    "navTags": 5.0,
    "navCategory": 4.0,
    "name": 4.0,
    "fitScenes": 3.0,
    "visualDescription": 2.0,
    "aiPrompt": 1.0,
}


def load_lib():
    if not LIB_PATH.exists():
        sys.exit(f"❌ 找不到 {LIB_PATH}，先运行 update_library.py 生成索引。")
    return json.loads(LIB_PATH.read_text(encoding="utf-8"))


def cjk_bigrams(text: str):
    runs = re.findall(r"[一-鿿]+", text)
    grams = set()
    for run in runs:
        if len(run) == 1:
            grams.add(run)
        for i in range(len(run) - 1):
            grams.add(run[i:i + 2])
    return grams


def query_terms(query: str):
    terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    terms |= cjk_bigrams(query)
    # 完整中文词也保留（双字以上整串），用于标签精确包含
    for run in re.findall(r"[一-鿿]{2,}", query):
        terms.add(run)
    return {t for t in terms if t}


def field_text(item, key):
    v = item.get(key, "")
    if isinstance(v, list):
        return " ".join(str(x) for x in v)
    return str(v or "")


def score_item(item, terms, required_tags, category):
    if category and item.get("navCategory") != category:
        return None
    tags = [str(t) for t in item.get("navTags", [])]
    if required_tags:
        tag_blob = " ".join(tags)
        if not all(t in tag_blob for t in required_tags):
            return None

    score = 0.0
    matched = set()
    for field, weight in WEIGHTS.items():
        blob = field_text(item, field).lower()
        if not blob:
            continue
        for term in terms:
            if term in blob:
                # 短 gram 命中权重略降，避免单字泛匹配
                hit_w = weight * (0.6 if len(term) == 1 else 1.0)
                score += hit_w
                if field in ("navTags", "navCategory", "name", "fitScenes"):
                    matched.add(term)

    # 标签整词精确命中额外加权
    tag_set = {t.lower() for t in tags}
    for term in terms:
        if term in tag_set:
            score += 6.0
            matched.add(term)

    return score, sorted(matched)


def cmd_categories(lib, args):
    counts = {}
    for d in lib["looks"]:
        counts[d.get("navCategory", "未分类")] = counts.get(d.get("navCategory", "未分类"), 0) + 1
    if args.json:
        print(json.dumps(counts, ensure_ascii=False, indent=1))
    else:
        for k, v in sorted(counts.items(), key=lambda x: -x[1]):
            print(f"{k}\t{v}")


def cmd_search(lib, args):
    terms = query_terms(" ".join(args.query))
    required_tags = [t for t in (args.tag or [])]
    categories = set(args.category or [])
    results = []
    for item in lib["looks"]:
        if args.client_only and not item.get("clientSuitable"):
            continue
        if args.person and not item.get("clientSuitable"):
            # 有人像的客片修图默认只在客片适配池里选；非客片创意类仍可用 --all 放开
            if not args.include_all:
                continue
        if args.recommend and item.get("clientRecommend") != args.recommend:
            continue
        cats = categories or {None}
        for cat in cats:
            scored = score_item(item, terms, required_tags, cat)
            if scored and scored[0] > 0:
                s, matched = scored
                results.append((s, item, matched))
                break

    results.sort(key=lambda x: -x[0])
    results = results[: args.limit]
    if not results:
        print("没有匹配的 Look。减少关键词或去掉 --category/--tag/--person 限制后重试。", file=sys.stderr)
        sys.exit(1)

    payload = []
    for s, item, matched in results:
        payload.append({
            "score": round(s, 1),
            "id": item["id"],
            "name": item.get("name"),
            "category": item.get("navCategory"),
            "tags": item.get("navTags", [])[:14],
            "fitScenes": item.get("fitScenes", []),
            "avoidScenes": item.get("avoidScenes", []),
            "colorDNA": item.get("colorDNA", []),
            "clientSuitable": item.get("clientSuitable", False),
            "clientRecommend": item.get("clientRecommend"),
            "matched": matched,
            "visualDescription": item.get("visualDescription", ""),
        })

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return

    for i, r in enumerate(payload, 1):
        dna = " / ".join(f"{c.get('name')}{c.get('hex', '')}" for c in r["colorDNA"])
        print(f"{i}. [{r['score']}] {r['name']}  ({r['id']})")
        print(f"   {r['category']}｜客片:{'是·' + str(r['clientRecommend']) if r['clientSuitable'] else '否'}")
        print(f"   适配: {'、'.join(r['fitScenes'][:5])}")
        if r["avoidScenes"]:
            print(f"   避开: {'、'.join(r['avoidScenes'][:4])}")
        print(f"   色卡: {dna}")
        print(f"   {r['visualDescription']}")
        print()
    print("用 `retouch.py prompt --id <id>` 生成最终提示词。")


def _get_item(lib, look_id):
    for item in lib["looks"]:
        if item.get("id") == look_id:
            return item
    sys.exit(f"❌ 找不到 id={look_id}，用 search 先检索。")


def cmd_prompt(lib, args):
    item = _get_item(lib, args.id)
    parts = [str(item.get("aiPrompt", "")).strip()]

    aux_keys = [k.strip() for k in (args.aux or "").split(",") if k.strip()]
    for k in aux_keys:
        text = lib.get("aux", {}).get(k)
        if not text:
            valid = ", ".join(lib.get("aux", {}).keys())
            sys.exit(f"❌ 未知修复词 {k}，可选：{valid}")
        parts.append(text)

    use_client = item.get("clientSuitable") and not args.no_client
    if args.person == "none":
        use_client = False

    if use_client:
        client = lib["client"]
        level = args.level or item.get("clientRecommend") or "natural"
        level_text = client["level"].get(level)
        if level_text:
            parts.append(level_text)
        person_text = client["person"].get(args.person or "general", "")
        if person_text:
            parts.append(person_text)
        shoot_text = client["shoot"].get(args.shoot or "general", "")
        if shoot_text:
            parts.append(shoot_text)
        guard = client.get("common_guard", "")
        if guard:
            parts.append(guard)
    elif args.level or args.person not in (None, "general", "none") or args.shoot not in (None, "general"):
        print("⚠️ 该 Look 未标记客片适配，已按图鉴规则跳过客片增强模块；"
              "如确需叠加可加 --no-client 关闭本提示后自行组合。", file=sys.stderr)

    if args.extra:
        parts.append(args.extra.strip())

    prompt = "\n\n".join(p for p in parts if p)
    if args.json:
        print(json.dumps({"id": item["id"], "name": item.get("name"), "prompt": prompt},
                         ensure_ascii=False, indent=1))
    else:
        print(prompt)


def cmd_show(lib, args):
    print(json.dumps(_get_item(lib, args.id), ensure_ascii=False, indent=1))


def cmd_aux_list(lib, _args):
    for k, v in lib.get("aux", {}).items():
        print(f"{k}\t{v[:60]}...")


def main():
    parser = argparse.ArgumentParser(description="冷檬修图图鉴检索与拼词")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("categories")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_categories)

    s = sub.add_parser("search")
    s.add_argument("query", nargs="*", help="分析得到的关键词：光线/天气/场景/色调等")
    s.add_argument("--category", action="append", help="限定大类，可多次传")
    s.add_argument("--tag", action="append", help="要求命中的 navTag，可多次传")
    s.add_argument("--client-only", action="store_true", help="只看客片适配 Look")
    s.add_argument("--person", action="store_true", help="人像客片模式（默认优先客片池）")
    s.add_argument("--include-all", action="store_true", help="人像模式下也允许非客片/创意类")
    s.add_argument("--recommend", choices=["natural", "refined"])
    s.add_argument("--limit", type=int, default=5)
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_search)

    pr = sub.add_parser("prompt")
    pr.add_argument("--id", required=True)
    pr.add_argument("--level", choices=["natural", "refined"])
    pr.add_argument("--person", choices=["general", "female", "male", "child", "senior", "group", "none"])
    pr.add_argument("--shoot", choices=["general", "portrait", "wedding", "travel", "family",
                                        "professional", "night"])
    pr.add_argument("--aux", help="逗号分隔的修复词：flat,gray,underexposed,... 用 aux-list 查看")
    pr.add_argument("--extra", help="用户追加的硬性要求，原样拼在最后")
    pr.add_argument("--no-client", action="store_true", help="不拼客片增强模块")
    pr.add_argument("--json", action="store_true")
    pr.set_defaults(func=cmd_prompt)

    sh = sub.add_parser("show")
    sh.add_argument("id")
    sh.set_defaults(func=cmd_show)

    al = sub.add_parser("aux-list")
    al.set_defaults(func=cmd_aux_list)

    args = parser.parse_args()
    args.func(load_lib(), args)


if __name__ == "__main__":
    main()
