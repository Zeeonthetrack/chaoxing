"""
模板截图说明 - 超星学习通自动刷课
运行此脚本后，手动截取以下模板图片，保存到 templates/ 目录
"""
import os, shutil

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(SCRIPT_DIR, "templates")
os.makedirs(TEMPLATE_DIR, exist_ok=True)

print("=" * 50)
print("超星刷课 - 模板截图说明")
print("=" * 50)
print("\n需要截取的模板图片（共4个）：\n")
print("┌─────────────────┬───────────────────────────────────┐")
print("│  文件名           │  截取内容                          │")
print("├─────────────────┼───────────────────────────────────┤")
print("│  course_card.png │  课程卡片（只截名字那块）          │")
print("│  play_btn.png    │  播放三角按钮                      │")
print("│  quit_btn.png    │  视频播完左上角的退出按钮           │")
print("│  completed.png   │  绿色"任务点已完成"标识             │")
print("└─────────────────┴───────────────────────────────────┘")
print(f"\n保存路径: {{TEMPLATE_DIR}}")
print("\n截好后运行: python main.py --test")
