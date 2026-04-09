"""
chaoxing/collect_points.py
坐标采集工具

使用方法：
    python collect_points.py

会引导你一步步手动采集模拟器区域、章节前缀等配置。
"""

import os
import json
import time
import pyautogui

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")


def load_existing():
    if os.path.exists(CONFIG_FILE):
        try:
            return json.load(open(CONFIG_FILE, encoding="utf-8"))
        except Exception:
            pass
    return {}


def countdown(sec=3, msg=""):
    print(msg)
    for i in range(sec, 0, -1):
        print(f"  {i}...")
        time.sleep(1)


def wait_region(name, tip):
    print(f"\n=== [{name}] ===")
    print(tip)
    print("左上角 -> Enter -> 右下角 -> Enter")

    input("把鼠标移到 左上角，按 Enter...")
    countdown(3, "读取左上角")
    x1, y1 = pyautogui.position()
    print(f"  左上角: ({x1}, {y1})")

    input("把鼠标移到 右下角，按 Enter...")
    countdown(3, "读取右下角")
    x2, y2 = pyautogui.position()
    print(f"  右下角: ({x2}, {y2})")

    left = min(x1, x2)
    top = min(y1, y2)
    width = abs(x2 - x1)
    height = abs(y2 - y1)
    region = [left, top, width, height]
    print(f"  region: {region}")
    return region


def main():
    print("=" * 50)
    print("学习通刷课 - 坐标采集")
    print("=" * 50)
    print()
    print("请先把 MuMu 模拟器摆好，进入章节列表页。")
    print()

    cfg = load_existing()

    # 1. 模拟器区域
    print("=== 步骤 1：框选模拟器区域 ===")
    skip = input("是否跳过 emu_region 采集，使用已有值？[N/y]: ").strip().lower()
    if skip != "y":
        cfg["emu_region"] = wait_region(
            "emu_region",
            "框出 MuMu 安卓画面有效区域（不含模拟器外壳）"
        )
    else:
        print(f"  保留已有值: {cfg.get('emu_region')}")

    # 2. 章节前缀
    print("\n=== 步骤 2：章节前缀 ===")
    prefix = input(f"章节前缀（只刷 {cfg.get('chapter_prefix','1')}.x 则输入数字）[当前]: ").strip()
    if prefix:
        cfg["chapter_prefix"] = prefix
    else:
        cfg.setdefault("chapter_prefix", "1")

    # 3. 超时分钟
    print("\n=== 步骤 3：超时设置 ===")
    tout = input(f"视频超时（分钟）[30]: ").strip()
    cfg["video_timeout_minutes"] = int(tout) if tout else 30

    # 4. 滚动步数
    print("\n=== 步骤 4：滚动步数 ===")
    scroll = input("每次滚动章节列表的量 [5]: ").strip()
    cfg["scroll_steps"] = int(scroll) if scroll else 5

    # 保存
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)

    print(f"\n已保存: {CONFIG_FILE}")
    print(json.dumps(cfg, ensure_ascii=False, indent=2))

    # 保存调试截图
    debug_path = os.path.join(SCRIPT_DIR, "debug_emu_region.png")
    x, y, w, h = cfg["emu_region"]
    pyautogui.screenshot(region=(x, y, w, h)).save(debug_path)
    print(f"\n模拟器截图已保存: {debug_path}")

    print()
    print("=" * 50)
    print("下一步：")
    print("1. 运行 capture_templates.py 截取模板图片")
    print("2. 运行 main.py 开始刷课")
    print("=" * 50)


if __name__ == "__main__":
    main()
