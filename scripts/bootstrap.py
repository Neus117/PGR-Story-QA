"""一键重建全部本地数据：枚举 → 抓取 → 解析 → 建索引（首次约 6~8 分钟）。

    python scripts/bootstrap.py              # 全流程
    python scripts/bootstrap.py --skip-fetch # 已有 data/raw/ 时只重解析并建索引（约 1 分钟）

流程本体在 pgr/bootstrap.py：便携版的「初始化语料.exe」走的是同一份代码。
"""
from __future__ import annotations

import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))

from pgr.bootstrap import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
