"""一键重建全部本地数据：枚举 → 抓取 → 解析 → 建索引 → 残留门禁。

源码运行：python scripts\\bootstrap.py
便携版：双击「初始化语料.exe」（打包自仓库根的 bootstrap_app.py，走同一个流程）
"""
from __future__ import annotations

import sys
import time

from . import enumerate as enum_mod
from . import fetch_all, index, parse
from .markup_check import fatal_total, scan
from .paths import DATA


def _step(name: str, fn) -> bool:
    print(f"\n=== {name} ===", flush=True)
    t0 = time.time()
    try:
        rc = fn()
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 1
    except Exception as e:
        print(f"失败: {type(e).__name__}: {e}", flush=True)
        return False
    ok = (rc in (0, None))
    print(f"=== {name}: {'OK' if ok else 'FAILED'}  ({time.time()-t0:.0f}s) ===", flush=True)
    return ok


def residue_gate() -> int:
    """语料残留门禁：有维基源码漏进正文就返回 1。"""
    path = DATA / "dialogue.jsonl"
    if not path.exists():
        print(f"找不到 {path}")
        return 2
    r = scan(path)
    print(f"关卡 {r['stages']}  ·  {path}")
    for name, (n, s, samples) in r["fatal"].items():
        if n:
            print(f"  [残留] {name:10} {n:5} 处 / {s} 关")
            for title, ctx in samples[:3]:
                print(f"           [{title}] {ctx}")
    for name, (n, s) in r["info"].items():
        if n:
            print(f"  [提示] {name:10} {n:5} 处 / {s} 关（可能是内容，不判失败）")
    bad = fatal_total(r)
    if bad == 0:
        print("残留检查：通过（0 处）")
        return 0
    print(f"残留检查：发现 {bad} 处源码残留")
    return 1


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    skip_fetch = "--skip-fetch" in argv
    if not skip_fetch:
        if not _step("1/5 枚举章节（SMW 查询）", enum_mod.main):
            return 1
        if not _step("2/5 抓取关卡原文", fetch_all.main):
            return 1
    else:
        print("跳过抓取，直接使用 data/raw/ 现有内容")
    if not _step("3/5 解析 wikitext 并清洗", parse.main):
        return 1
    if not _step("4/5 建立检索索引", index.main):
        return 1
    if not _step("5/5 语料残留门禁", residue_gate):
        return 1
    if getattr(sys, "frozen", False):
        print("\n完成。现在可以双击「战双剧情问答.exe」启动。", flush=True)
    else:
        print("\n完成。启动：python app.py", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
