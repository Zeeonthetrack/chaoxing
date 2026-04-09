"""进度设置工具 - 直接修改 progress.json
用法: python set_progress.py <章节号>
示例: python set_progress.py 3.3
"""
import json, time, os, sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROGRESS_FILE = os.path.join(SCRIPT_DIR, "progress.json")

if len(sys.argv) < 2:
    print("用法: python set_progress.py <章节号>")
    print("示例: python set_progress.py 3.3")
    sys.exit(1)

chapter = sys.argv[1]
with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
    json.dump({"current": chapter, "updated": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False)

print(f"进度已设为 {chapter}，下次将从下一章开始")
