# -*- coding: utf-8 -*-
"""语料枚举/最近修改的离线回归检查（不联网，只模拟 Wiki 的返回）。

守三件事：
  1. SMW 枚举按页取（每页 ≤1000），不足一页才停；恰好整页时多要一页发现结束；
  2. 中途失败必须抛出，不返回半份清单；服务端重复同一页时不原地打转；
  3. recentchanges 翻完全部 continuation，不截到 500 条（截断丢的是最近的编辑）。
"""
from __future__ import annotations

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

import sys

from pgr import enumerate as E
from pgr import update as U

FAILS = 0


def check(name: str, cond: bool, detail="") -> None:
    global FAILS
    print(("PASS " if cond else "FAIL ") + name + (" | " + str(detail) if detail else ""))
    if not cond:
        FAILS += 1


class FakeWiki:
    """按 limit/offset 吐出 total 条结果；可配置在某页网络失败或重复同一页。"""

    def __init__(self, total: int, fail_at=None, repeat: bool = False):
        self.total = total
        self.fail_at = fail_at
        self.repeat = repeat
        self.calls: list[tuple[int, int]] = []

    def ask(self, query: str, limit: int = 5000, offset: int = 0) -> dict:
        self.calls.append((limit, offset))
        if self.fail_at is not None and offset == self.fail_at:
            raise RuntimeError("Remote end closed connection without response")
        n = min(limit, self.total - offset)
        if n <= 0:
            return {"query": {"results": {}, "meta": {"count": 0, "offset": offset}}}
        start = 0 if self.repeat else offset
        keys = [f"T{start + i}" for i in range(n)]
        results = {k: {"printouts": {"标题": [k], "章节": ["c"], "序号": [1],
                                     "分类": [{"fulltext": "分类:剧情"}]}} for k in keys}
        return {"query": {"results": results, "meta": {"count": n, "offset": offset}}}


def main() -> int:
    check("每页上限 1000（不是 5000）", E.PAGE_LIMIT == 1000, E.PAGE_LIMIT)

    w = FakeWiki(2000)
    rows = E.fetch_stage_map(w)
    check("2000 条（恰好两整页）取完", len(rows) == 2000, len(rows))
    check("恰好整页时多问一页才停", [c[1] for c in w.calls] == [0, 1000, 2000], w.calls)

    w = FakeWiki(2400)
    rows = E.fetch_stage_map(w)
    check("2400 条取完（3 页）", len(rows) == 2400 and len(w.calls) == 3, w.calls)

    w = FakeWiki(2400, fail_at=1000)
    try:
        E.fetch_stage_map(w)
        check("中途失败要抛出", False)
    except RuntimeError as e:
        check("中途失败要抛出", "closed connection" in str(e), e)

    w = FakeWiki(2400, repeat=True)
    try:
        E.fetch_stage_map(w)
        check("服务端重复同一页不自旋", False)
    except RuntimeError as e:
        check("服务端重复同一页不自旋", "没有前进" in str(e), e)

    class FakeApiWiki:
        def __init__(self):
            self.seen: list[dict] = []

        def api_json(self, params: dict) -> dict:
            self.seen.append(dict(params))
            if "rccontinue" not in params:
                return {"query": {"recentchanges": [{"title": "A"}]},
                        "continue": {"rccontinue": "20261108|123"}}
            return {"query": {"recentchanges": [{"title": "B"}]}}

    fw = FakeApiWiki()
    titles = [r["title"] for r in U._recent_edits(fw, "2026-11-08T01:36:48+08:00")]
    check("recentchanges 翻完全部 continuation", titles == ["A", "B"], titles)
    check("rcstart 原样交给 api()（由 urlencode 处理 +08:00）",
          fw.seen[0]["rcstart"] == "2026-11-08T01:36:48+08:00", fw.seen[0])

    # 超过 500 条时不能截断：造 3 页 1500 条
    class ManyPages:
        def __init__(self):
            self.n = 0

        def api_json(self, params: dict) -> dict:
            if self.n >= 3:
                return {"query": {"recentchanges": []}}
            self.n += 1
            rows = [{"title": f"T{self.n}_{i}"} for i in range(500)]
            return {"query": {"recentchanges": rows}, "continue": {"rccontinue": f"c{self.n}"}}

    mp = ManyPages()
    got = U._recent_edits(mp, "2026-11-08T01:36:48+08:00")
    check("1500 条编辑全部拿到（不截到 500）", len(got) == 1500, len(got))

    print("OK" if FAILS == 0 else f"{FAILS} FAILED")
    return 0 if FAILS == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
