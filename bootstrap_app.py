"""便携版「初始化语料.exe」的入口：从 wiki 抓取语料 → 解析 → 建索引。

打包命令见 scripts/build_portable.py（--onefile --console）。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pgr.bootstrap import main  # noqa: E402

if __name__ == "__main__":
    print("战双剧情问答 · 初始化本地剧情库", flush=True)
    print("从 wiki 抓取关卡原文 → 清洗 → 建索引（约 6~8 分钟，需要联网；中途关掉可续跑）\n", flush=True)
    raise SystemExit(main())
