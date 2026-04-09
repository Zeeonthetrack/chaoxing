import json, time, os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROGRESS_FILE = os.path.join(SCRIPT_DIR, "progress.json")

chapter = "1.3"
with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
    json.dump({"current": chapter, "updated": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False)

print(f"进度已重置为 {chapter}，下次将从 2.1 开始")
