# 超星学习通自动刷课

基于模板匹配的自动化刷课脚本，支持章节识别、判断题答题、进度保存。

## 文件结构

```
项目目录/
├── main.py               主脚本
├── collect_points.py     坐标采集（第一步运行）
├── capture_templates.py  模板截图说明（第二步运行）
├── set_progress.py       进度设置工具
├── reset_progress.py     进度重置工具
├── auto_rename.py        截图批量重命名工具
├── config.json           模拟器区域配置（自动生成）
├── progress.json         刷课进度（自动生成）
└── templates/            UI 元素模板
    ├── feat_*.png        状态特征图
    ├── play_btn.png      播放按钮
    ├── quit_btn.png      退出按钮
    ├── completed.png     任务点已完成标识
    ├── course_card.png   课程卡片
    ├── quiz_*.png        判断题模板
    └── video_retry.png   视频重试按钮
```

## 使用流程

### 第一步：采集坐标

```
python collect_points.py
```

按提示框选模拟器区域。

### 第二步：截取模板

```
python capture_templates.py
```

打开模拟器到对应页面，截取模板图片（模板说明见脚本输出）。

### 第三步：测试识别

```
python main.py --test
```

检查章节识别和模板匹配是否正常。

### 第四步：开刷

```
python main.py
```

按 `Ctrl+C` 停止，进度自动保存。

## 配置

`config.json`（自动生成，无需手动编辑）：

```json
{
  "emu_region": [x, y, width, height],
  "chapter_prefix": "1",
  "video_timeout_minutes": 30,
  "scroll_steps": 1
}
```

- `emu_region`：模拟器画面区域坐标
- `chapter_prefix`：章节前缀，如 "1" 表示只刷 1.1~1.x
- `video_timeout_minutes`：单视频超时，超时强制退出
- `scroll_steps`：每次滚动章节列表的步数

## 进度管理

```bash
# 查看当前进度
type progress.json

# 设置进度（设为 3.2 则下次从 3.3 开始）
python set_progress.py 3.2

# 重置到初始状态
python reset_progress.py
```

## 依赖

```
pip install opencv-python numpy pyautogui
```
