"""Enumerate every stage page carrying the 剧情分类 property and save it as JSON.

分页口径（2026-12 实测）：SMW 的 ask 一次返回整个结果集。limit=5000 时响应约
3.2 MB、服务端耗时 8 秒，边缘节点会直接掐断连接（Remote end closed connection
without response）。改成每页 1000 条（约 0.9 秒）往后翻，直到返回不足一页。

注意：query.meta.count 是「本页返回条数」，不是总数，不能拿它判断是否取完。
"""
from __future__ import annotations

import json
import os

from .wiki import Wiki
from .paths import DATA as _DATA

OUT = str(_DATA)
ASK_QUERY = "[[剧情分类::+]]|?标题|?章节|?序号|?分类"
PAGE_LIMIT = 1000
MAX_BATCHES = 100          # 10 万条上限，接口异常时不死循环


def fetch_stage_map(w: Wiki, progress=None) -> dict[str, dict]:
    """分页枚举当前全部关卡。任何一页失败都抛异常，不返回半份结果。"""
    rows: dict[str, dict] = {}
    offset = 0
    for _ in range(MAX_BATCHES):
        res = w.ask(ASK_QUERY, limit=PAGE_LIMIT, offset=offset)
        if "error" in res:
            raise RuntimeError("SMW 查询失败: " + json.dumps(res["error"], ensure_ascii=False)[:800])
        results = (res.get("query") or {}).get("results") or {}
        before = len(rows)
        for title, data in results.items():
            po = data.get("printouts", {})
            cats = [c.get("fulltext", "").replace("分类:", "") for c in po.get("分类", []) if isinstance(c, dict)]
            rows[title] = {
                "title": title,
                "title_prop": (po.get("标题") or [""])[0] if po.get("标题") else "",
                "chapter": (po.get("章节") or [""])[0] if po.get("章节") else "",
                "seq": (po.get("序号") or [None])[0] if po.get("序号") else None,
                "cats": cats,
            }
        if progress:
            progress(f"枚举关卡 offset={offset} 本页 {len(results)} 累计 {len(rows)}")
        if len(results) < PAGE_LIMIT:
            return rows
        if len(rows) == before:
            raise RuntimeError(f"SMW 枚举没有前进：offset={offset} 的 {len(results)} 条全是重复项")
        offset += len(results)
    raise RuntimeError(f"SMW 枚举超过 {MAX_BATCHES} 页仍未结束（已取 {len(rows)} 条）")


def main() -> None:
    w = Wiki(min_interval=4.0)
    rows = fetch_stage_map(w)

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "stages.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sorted(rows.values(), key=lambda r: (r["seq"] is None, r["seq"] or 0, r["title"])), f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    print(f"wrote {path}: {len(rows)} stages", flush=True)

    from collections import Counter
    print("\nby chapter count:", len({r['chapter'] for r in rows.values()}))
    for name, n in Counter(c for r in rows.values() for c in r["cats"]).most_common(30):
        print(f"  {name}: {n}")


if __name__ == "__main__":
    main()
