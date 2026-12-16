#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""oss-hunter 采集脚本：GitHub 公开仓库元数据 + README 架构借鉴 -> Markdown 报告。

用法示例：
  python gh_harvest.py --query "agent memory" --min-stars 500 --limit 20 --out <PROJECTS>/_IntelHarvest/agent-memory
  python gh_harvest.py --org TencentCloud --org TencentARC --limit 30 --out <PROJECTS>/_IntelHarvest/tencent-oss

设计要点：
- 只用标准库（urllib），不依赖 requests，避免本机 pip 镜像坑。
- 未认证配额：core 60/h、search 10/min。search 调用间隔默认 7s，core 调用按需。
- license 为 NOASSERTION 时（腾讯系常见自有前置声明）不误判，--license-check 才逐字解析。
- 每条数据带 url / fetched_at / license，落盘 raw + reports + MANIFEST。
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

API = "https://api.github.com"
UA = "oss-hunter/1.0 (legal public-intel harvesting)"
SEARCH_INTERVAL = 7.0  # 秒，未认证 search 10 次/分钟


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_get(path, token=None, raw=False, accept=None, timeout=30):
    url = path if path.startswith("http") else API + path
    headers = {"User-Agent": UA, "Accept": accept or "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            return data.decode("utf-8", "replace") if raw else json.loads(data.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        if e.code == 403 and "rate limit" in body.lower():
            raise RuntimeError("RATE_LIMIT: " + body)
        raise RuntimeError("HTTP %s %s: %s" % (e.code, url, body))


def rate_limit(token):
    try:
        d = http_get("/rate_limit", token)
        c = d["resources"]["core"]
        s = d["resources"]["search"]
        return c["remaining"], s["remaining"]
    except Exception:
        return None, None


def build_query(queries, orgs, lang, min_stars, max_age_days):
    parts = []
    for q in queries:
        parts.append(q.strip())
    for o in orgs:
        parts.append("org:" + o.strip())
    if lang:
        parts.append("language:" + lang.strip())
    if min_stars:
        parts.append("stars:>=%d" % min_stars)
    if max_age_days:
        since = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).strftime("%Y-%m-%d")
        parts.append("pushed:>=" + since)
    return " ".join(parts)


def search_repos(q, limit, token):
    out, page = [], 1
    while len(out) < limit:
        params = urllib.parse.urlencode(
            {"q": q, "sort": "stars", "order": "desc", "per_page": min(100, limit - len(out)), "page": page}
        )
        for attempt in range(3):
            try:
                d = http_get("/search/repositories?" + params, token)
                break
            except RuntimeError as e:
                if "RATE_LIMIT" in str(e) and attempt < 2:
                    print("  [限流] 退避 30s 重试", file=sys.stderr)
                    time.sleep(30)
                else:
                    raise
        items = d.get("items", [])
        out.extend(items)
        print("  search page %d -> %d 条（累计 %d / %d）" % (page, len(items), len(out), limit), file=sys.stderr)
        if len(items) < 100 or len(out) >= limit:
            break
        page += 1
        time.sleep(SEARCH_INTERVAL)
    return out[:limit]


def pick(d, *names):
    for n in names:
        v = d.get(n)
        if v not in (None, ""):
            return v
    return None


def extract_arch(md):
    """从 README 抽取架构/设计段落要点。"""
    if not md:
        return []
    lines = md.splitlines()
    keys = ("架构", "architecture", "设计", "design", "核心概念", "concepts", "pipeline", "workflow", "技术栈", "tech stack")
    hits = []
    for i, ln in enumerate(lines):
        low = ln.lower()
        if ln.lstrip().startswith("#") and any(k in low for k in keys):
            buf, depth = [], 0
            for j in range(i + 1, min(i + 60, len(lines))):
                nxt = lines[j]
                if nxt.lstrip().startswith("#") and depth > 0:
                    break
                depth += 1
                if nxt.strip() and not nxt.strip().startswith("<!--"):
                    buf.append(nxt.strip())
                if len(buf) >= 12:
                    break
            if buf:
                hits.append("\n".join(buf))
            if len(hits) >= 2:
                break
    return hits


def md_escape(s):
    return (s or "").replace("\n", " ").replace("|", "\\|").strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", action="append", default=[], help="关键词，可重复")
    ap.add_argument("--org", action="append", default=[], help="组织名，可重复")
    ap.add_argument("--lang")
    ap.add_argument("--min-stars", type=int, default=0)
    ap.add_argument("--max-age-days", type=int, default=0, help="只取 N 天内有推送的仓库")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--out", required=True)
    ap.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"))
    ap.add_argument("--no-readme", action="store_true")
    ap.add_argument("--license-check", action="store_true", help="对 NOASSERTION 逐字解析 license（耗 core 配额）")
    args = ap.parse_args()

    if not args.query and not args.org:
        ap.error("至少给 --query 或 --org")

    os.makedirs(os.path.join(args.out, "raw", "readmes"), exist_ok=True)
    os.makedirs(os.path.join(args.out, "reports"), exist_ok=True)

    c_rem, s_rem = rate_limit(args.token)
    print("[配额] core=%s search=%s" % (c_rem, s_rem), file=sys.stderr)

    q = build_query(args.query, args.org, args.lang, args.min_stars, args.max_age_days)
    print("[查询] %s" % q, file=sys.stderr)
    repos = search_repos(q, args.limit, args.token)
    if not repos:
        print("无结果", file=sys.stderr)
        return

    slug = "-".join(re.findall(r"[a-z0-9]+", (args.query[0] if args.query else args.org[0] if args.org else "oss").lower()))[:40] or "oss"
    fetched_at = now_iso()
    records, manifest = [], []

    for idx, r in enumerate(repos, 1):
        full = r["full_name"]
        lic = (r.get("license") or {}).get("spdx_id") or "NOASSERTION"
        readme_md, arch = "", []
        if not args.no_readme:
            try:
                readme_md = http_get("/repos/%s/readme" % full, args.token, raw=True,
                                     accept="application/vnd.github.raw")
                with open(os.path.join(args.out, "raw", "readmes", full.replace("/", "__") + ".md"), "w", encoding="utf-8") as f:
                    f.write(readme_md)
                arch = extract_arch(readme_md)
            except Exception as e:
                print("  [warn] %s readme 失败: %s" % (full, e), file=sys.stderr)
        if lic == "NOASSERTION" and args.license_check:
            try:
                d = http_get("/repos/%s/license" % full, args.token)
                txt = base64.b64decode(d.get("content", "")).decode("utf-8", "replace")
                lic = "NOASSERTION(需人工核对)" if not txt.strip() else "NOASSERTION"
                with open(os.path.join(args.out, "raw", "readmes", full.replace("/", "__") + ".LICENSE.txt"), "w", encoding="utf-8") as f:
                    f.write(txt)
            except Exception as e:
                print("  [warn] %s license 解析失败: %s" % (full, e), file=sys.stderr)

        rec = {
            "name": full,
            "url": r["html_url"],
            "description": r.get("description"),
            "stars": r.get("stargazers_count"),
            "forks": r.get("forks_count"),
            "language": r.get("language"),
            "topics": r.get("topics", []),
            "license": lic,
            "pushed_at": r.get("pushed_at"),
            "archived": r.get("archived"),
            "created_at": r.get("created_at"),
            "fetched_at": fetched_at,
            "readme_path": "raw/readmes/%s.md" % full.replace("/", "__") if readme_md else None,
            "arch_sections": arch,
        }
        records.append(rec)
        manifest.append({"url": r["html_url"], "fetched_at": fetched_at, "license": lic,
                         "worker": "oss-hunter", "raw": rec["readme_path"]})
        time.sleep(0.3)

    with open(os.path.join(args.out, "raw", "repos.json"), "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    # 报告
    lines = ["# 开源项目调研报告：%s" % (args.query or args.org), "",
             "- 查询：`%s`" % q, "- 采集时间：%s" % fetched_at,
             "- 条目：%d（按 Star 降序）" % len(records), "",
             "> 合规：仅采集 GitHub 公开仓库元数据与 README；LICENSE 以仓库声明为准，"
             "`NOASSERTION` 表示 GitHub 未识别，需人工核对，不代表无许可证。", "",
             "## 总览", "", "| 项目 | ★ | 语言 | 协议 | 最近推送 | 简介 |", "|---|---:|---|---|---|---|"]
    for r in records:
        lines.append("| [%s](%s) | %s | %s | %s | %s | %s |" % (
            r["name"], r["url"], r["stars"], md_escape(r["language"]), r["license"],
            (r["pushed_at"] or "")[:10], md_escape(r["description"])))
    lines.append("")
    for r in records:
        lines.append("## %s" % r["name"])
        lines.append("")
        lines.append("- 链接：%s" % r["url"])
        lines.append("- 协议：%s　★ %s　语言：%s　最近推送：%s%s" % (
            r["license"], r["stars"], r["language"], (r["pushed_at"] or "")[:10],
            "　⚠️已归档" if r["archived"] else ""))
        if r["topics"]:
            lines.append("- 主题：%s" % ", ".join(r["topics"][:8]))
        if r["description"]:
            lines.append("- 简介：%s" % r["description"])
        for sec in r["arch_sections"]:
            lines.append("")
            lines.append("### 架构借鉴（摘自 README）")
            lines.append("")
            lines.append("```text")
            lines.append(sec[:2500])
            lines.append("```")
        lines.append("")
    with open(os.path.join(args.out, "reports", "oss.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    with open(os.path.join(args.out, "index.md"), "w", encoding="utf-8") as f:
        f.write("# 采集任务 index\n\n- 主题：%s\n- 采集时间：%s\n- 条目：%d\n- 员工：oss-hunter\n\n"
                "详见 [reports/oss.md](reports/oss.md)。\n" % (args.query or args.org, fetched_at, len(records)))

    with open(os.path.join(args.out, "MANIFEST.json"), "w", encoding="utf-8") as f:
        json.dump({"task": args.query or args.org, "fetched_at": fetched_at, "count": len(records),
                   "license_note": "NOASSERTION = GitHub 未识别，需人工核对", "items": manifest},
                  f, ensure_ascii=False, indent=2)
    print("[完成] %d 条 -> %s" % (len(records), args.out), file=sys.stderr)


if __name__ == "__main__":
    main()
