"""打包便携版：PyInstaller onedir + 控制台版「初始化语料.exe」。

    python scripts/build_portable.py

产物：dist/战双剧情问答/（战双剧情问答.exe + 初始化语料.exe + _internal + config.example.json + 使用说明.txt）

**不打包任何语料**（pgr.db / stages.json / raw / dialogue.jsonl 一律不进包）：
用户拿到包后先运行「初始化语料.exe」，在她自己的电脑上从 wiki 现抓、现解析、现建索引。
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "战双剧情问答"
BOOT = "初始化语料"
DIST = ROOT / "dist"
WORK = ROOT / "build"
APP_DIR = DIST / NAME

README_TXT = """战双剧情问答 · 便携版
=====================================

怎么用
  双击「战双剧情问答.exe」即可，不用装 Python。
  · 第一次运行会弹出黑色窗口，自动从 wiki 抓取关卡原文 → 清洗 → 建索引
    （约 6~8 分钟，需要联网；中途关掉没关系，再双击会从断点接着抓），
    完成后浏览器自动打开；以后每次双击直接进入页面。
  · 第一次想生成回答，需要 DeepSeek API Key：
     在页面右上角点「设置密钥」，粘贴后点「保存并测试」
  · 关掉浏览器窗口，后台会自己退出

本包不含剧情原文（版权原因）。语料由首次运行在你的电脑上现抓现建，只留在本机。

目录说明
  data\\pgr.db        剧情语料库（首次运行自动生成）
  data\\stages.json   关卡清单（同上）
  config.json        你的密钥（第一次保存后才有，不要外发）
  logs\\app.log       运行日志，出问题先看这里
  _internal\\        运行库，不要动
  初始化语料.exe     可选：想重新抓取/重建本地语料时双击它

常见问题
  · 想重新初始化语料：双击「初始化语料.exe」（已抓过的页面会复用，不重复下载）
  · 双击没反应：Windows 可能拦了未签名程序，右键 →「属性」→ 勾「解除锁定」
  · 端口被占用：关掉另一个实例，或命令行运行 exe --port 8713
  · 以后语料有更新：页面右上角「更新语料」（不要频繁点，会触发限流）
  · 升级便携版：解压覆盖到本目录即可；config.json、问答历史、语料库都不会被覆盖
"""


def run(cmd: list[str]) -> int:
    print("$", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(ROOT))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-exe", action="store_true", help="不重新打 exe，只重铺说明/配置")
    args = ap.parse_args()

    app_exe = APP_DIR / (NAME + ".exe")
    boot_exe = APP_DIR / (BOOT + ".exe")

    if not args.skip_exe:
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
               "--windowed", "--name", NAME,
               "--add-data", f"{ROOT / 'web'}{os.pathsep}web",
               "--distpath", str(DIST), "--workpath", str(WORK),
               "--specpath", str(WORK),
               "app.py"]
        ico = ROOT / "PGR-QA.ico"
        if ico.exists():
            cmd += ["--icon", str(ico)]
        rc = run(cmd)
        if rc != 0:
            print("PyInstaller 失败（主程序）")
            return rc

        boot_dist = WORK / "bootdist"
        boot_cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                    "--onefile", "--console", "--name", BOOT,
                    "--distpath", str(boot_dist), "--workpath", str(WORK / "bootwork"),
                    "--specpath", str(WORK), "bootstrap_app.py"]
        rc = run(boot_cmd)
        if rc != 0:
            print("PyInstaller 失败（初始化语料）")
            return rc

    # 先彻底清掉暂存区里的运行残留：history.db / logs / config.json / 任何语料都是本机的。
    # 只保留 PyInstaller 刚生成的 exe 与 _internal。
    keep = {app_exe, APP_DIR / "_internal"}
    if APP_DIR.exists():
        for child in APP_DIR.iterdir():
            if child in keep:
                continue
            shutil.rmtree(child) if child.is_dir() else child.unlink()

    if not args.skip_exe:
        src_boot = WORK / "bootdist" / (BOOT + ".exe")
        if not src_boot.exists():
            print(f"找不到 {src_boot}")
            return 2
        shutil.copy2(src_boot, boot_exe)

    if (ROOT / "config.example.json").exists():
        shutil.copy2(ROOT / "config.example.json", APP_DIR / "config.example.json")
    (APP_DIR / "使用说明.txt").write_text(README_TXT, encoding="utf-8")

    # 出厂校验：任何本机数据、任何语料进包都失败
    bad = []
    allowed_root = {NAME + ".exe", BOOT + ".exe", "_internal", "config.example.json", "使用说明.txt"}
    for child in APP_DIR.iterdir():
        if child.name not in allowed_root:
            bad.append(str(child.relative_to(APP_DIR)))
    forbidden_suffix = {".db", ".jsonl", ".sqlite", ".sqlite3"}
    for f in APP_DIR.rglob("*"):
        if f.is_file() and f.suffix.lower() in forbidden_suffix:
            bad.append(str(f.relative_to(APP_DIR)))
    if not boot_exe.exists():
        bad.append(f"缺少 {BOOT}.exe")
    if bad:
        print("\n!! 包里混进了不该有的东西，已中止：")
        for b in sorted(set(bad)):
            print("   ", b)
        return 2

    total = sum(f.stat().st_size for f in APP_DIR.rglob("*") if f.is_file())
    print(f"\n完成：{APP_DIR}")
    print(f"体积：{total/1024/1024:.0f} MB（不含语料）")
    print("出厂校验：干净（无 config.json / history.db / logs / 语料库）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
