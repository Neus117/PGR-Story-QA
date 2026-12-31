"""战双剧情问答 —— 启动入口。

    python app.py                 启动并打开浏览器
    python app.py --no-browser    只起服务
    python app.py --port 9000     指定端口
    python app.py --keep-alive    页面关掉后也不退出

便携版（冻结版）首次运行、还没有 data/pgr.db 时，会自动拉起同目录的
「初始化语料.exe」：从 wiki 抓取 → 解析 → 建索引，完成后继续启动。
默认行为：最后一个页面关闭后约 3 秒自动退出，不静默常驻。
日志写在 logs/app.log（1 MB 轮转）。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pgr import server  # noqa: E402
from pgr.logfile import setup as setup_log  # noqa: E402


def _msgbox(msg: str) -> None:
    """冻结版没有控制台，需要让用户看到的话用系统弹窗。"""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, msg, "战双剧情问答", 0x40)
    except Exception:
        pass


def _first_run_bootstrap() -> int:
    """便携版首次启动：拉起同目录的「初始化语料.exe」，等它完成。"""
    boot = Path(sys.executable).resolve().parent / "初始化语料.exe"
    if not boot.exists():
        msg = "找不到「初始化语料.exe」。请确认便携包已完整解压，再重新双击本程序。"
        print(msg, flush=True)
        _msgbox(msg)
        return 1
    print("首次运行：先抓取并建立本地剧情库（约 6~8 分钟，需要联网）……", flush=True)
    rc = subprocess.call([str(boot)])
    if rc != 0:
        msg = "剧情库初始化没有完成（可能是网络中断或被站点限流）。再双击本程序会从断点继续。"
        print(msg, flush=True)
        _msgbox(msg)
        return 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="战双剧情问答本地服务")
    ap.add_argument("--port", type=int, default=8712, help="监听端口（默认 8712）")
    ap.add_argument("--no-browser", action="store_true", help="不要自动打开浏览器")
    ap.add_argument("--keep-alive", action="store_true",
                    help="页面全关后也不退出（调试/后台常驻时用）")
    args = ap.parse_args()
    setup_log()

    from pgr.paths import DATA, FROZEN
    if not (DATA / "pgr.db").exists():
        if FROZEN:
            rc = _first_run_bootstrap()
            if rc != 0:
                return rc
        else:
            print("缺少 data/pgr.db，请先运行:  python scripts\\bootstrap.py", flush=True)
            return 1

    return server.main(port=args.port, open_browser=not args.no_browser,
                       keep_alive=args.keep_alive)


if __name__ == "__main__":
    raise SystemExit(main())
