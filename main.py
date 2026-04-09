"""
超星学习通自动刷课脚本 v2
- 章节识别：模板匹配
- 状态检测：全图相似度
- 状态机：[HOME] → [LIST] → [DETAIL] → [PLAYING]
"""
import os, time, json
import cv2
import numpy as np
import pyautogui

# ============ 配置 ============
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
BASE_DIR     = SCRIPT_DIR
CONFIG_FILE  = os.path.join(BASE_DIR, "config.json")
PROGRESS_FILE= os.path.join(BASE_DIR, "progress.json")
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
PLAY_TIMEOUT = 30 * 60
SCREEN_DELAY= 0.8
CLICK_DELAY  = 0.5

# 章节列表（1.1~8.3，共24个）
CHAPTERS = [f"{x}.{y}" for x in range(1, 9) for y in [1, 2, 3]]

# ============ 工具函数 ============

def load_config():
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_progress(chapter):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump({"current": chapter, "updated": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False)

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("current", "0.0")
    return "0.0"

def get_next_chapter(current):
    try:
        idx = CHAPTERS.index(current)
        if idx + 1 < len(CHAPTERS):
            return CHAPTERS[idx + 1]
    except ValueError:
        pass
    return CHAPTERS[0]

def capture(region=None):
    time.sleep(SCREEN_DELAY)
    img = pyautogui.screenshot(region=region)
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

def safe_click(x, y):
    """点击坐标是相对于 emu_region 的局部坐标，需加上区域原点转成绝对坐标"""
    cfg = load_config()
    region = cfg.get("emu_region", [0, 0, 9999, 9999])
    # region 格式: [x, y, width, height]
    ox, oy = region[0], region[1]
    pyautogui.click(ox + x, oy + y)
    time.sleep(CLICK_DELAY)

def safe_press_esc():
    pyautogui.press('esc')
    time.sleep(CLICK_DELAY)

ADB_PATH = r"D:\FGO\BBchannel\adb\33.0.2\adb.exe"
ADB_DEVICE = "emulator-5556"


def adb_ensure_connected():
    import subprocess
    subprocess.run([ADB_PATH, "connect", ADB_DEVICE],
                   capture_output=True, timeout=10)


def adb_roll(dx=0, dy=0):
    """ADB 滚轮事件。dy>0=向下滚，dy<0=向上滚"""
    import subprocess
    cmd = [ADB_PATH, "-s", ADB_DEVICE, "shell", "input", "roll",
           str(dx), str(dy)]
    subprocess.run(cmd, capture_output=True, timeout=10)


def scroll_screen(direction="down", clicks=1):
    """
    用 ADB 滚轮事件滚动章节列表。
    "up"   → dy<0，列表向上滚（显示更大章节）
    "down" → dy>0，列表向下滚（显示更小章节）
    """
    for _ in range(clicks):
        if direction == "up":
            adb_roll(0, -2)
        else:
            adb_roll(0, 2)
        time.sleep(0.3)

# ============ 模板匹配 ============

def find_template(template_name, screenshot, threshold=0.75):
    """在截图中找模板，返回中心坐标"""
    tmpl = cv2.imread(os.path.join(TEMPLATE_DIR, template_name))
    if tmpl is None:
        return None
    result = cv2.matchTemplate(screenshot, tmpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val >= threshold:
        h, w = tmpl.shape[:2]
        return (max_loc[0] + w // 2, max_loc[1] + h // 2)
    return None

def find_all_template_positions(template_name, screenshot, threshold=0.75):
    """返回所有匹配位置的中心坐标列表"""
    tmpl = cv2.imread(os.path.join(TEMPLATE_DIR, template_name))
    if tmpl is None:
        return []
    result = cv2.matchTemplate(screenshot, tmpl, cv2.TM_CCOEFF_NORMED)
    h, w = tmpl.shape[:2]
    loc_y, loc_x = np.where(result >= threshold)
    return [(x + w // 2, y + h // 2) for x, y in zip(loc_x, loc_y)]

def find_completed_indicator(screenshot):
    return find_template("completed.png", screenshot, threshold=0.75) is not None

# ============ 章节识别（模板匹配）============

def find_chapter_positions(screenshot):
    """
    在章节列表页中，用模板匹配找出所有可见章节的位置
    每个章节只保留第一次匹配（避免同一模板重复匹配）
    返回: [(chapter_str, cx, cy), ...] 按Y坐标从上到下排序
    """
    found = {}  # chapter_str -> first position
    for chapter in CHAPTERS:
        template_file = f"{chapter}.png"
        path = os.path.join(TEMPLATE_DIR, template_file)
        if not os.path.exists(path):
            continue
        positions = find_all_template_positions(template_file, screenshot, threshold=0.75)
        if positions and chapter not in found:
            found[chapter] = positions[0]  # 只取第一个匹配

    results = [(ch, cx, cy) for ch, (cx, cy) in found.items()]
    results.sort(key=lambda t: t[2])
    return results

# ============ 状态检测（全图相似度）============

def compute_similarity(img1, img2):
    """计算两张图的相似度（0~1）"""
    if img1.shape != img2.shape:
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))
    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
    score = cv2.matchTemplate(gray1, gray2, cv2.TM_CCOEFF_NORMED)[0][0]
    return float(score)

def is_state_match(state_name, screenshot):
    """检测截图是否匹配指定状态"""
    template_file = f"state_{state_name}.png"
    path = os.path.join(TEMPLATE_DIR, template_file)
    if not os.path.exists(path):
        return False
    tmpl = cv2.imread(path)
    if tmpl is None:
        return False
    # 缩放到截图大小后比较相似度
    tmpl_resized = cv2.resize(tmpl, (screenshot.shape[1], screenshot.shape[0]))
    sim = compute_similarity(tmpl_resized, screenshot)
    return sim > 0.85  # 85%以上相似

def detect_state(screenshot):
    """
    用特征图检测当前页面状态（充要条件）
    feat_*.png 存在 → 该状态
    注意：PLAYING 状态不靠特征图判断，纯靠状态机逻辑
    """
    checks = [
        ("DETAIL", "feat_detail.png",  0.7),
        ("LIST",   "feat_list.png",    0.7),
        ("HOME",   "feat_home.png",    0.7),
    ]
    for state, tmpl, th in checks:
        if find_template(tmpl, screenshot, th) is not None:
            return state
    return "UNKNOWN"

def detect_state_with_retry(region, retries=3, wait_sec=0.5):
    """短暂重试状态检测，避免点击后页面切换未完成导致误判。"""
    state = "UNKNOWN"
    for _ in range(retries):
        state = detect_state(capture(region))
        if state != "UNKNOWN":
            return state
        time.sleep(wait_sec)
    return state

# ============ 状态处理 ============

def on_home(args):
    """[HOME] 首页：点击课程卡片"""
    cfg = load_config()
    region = cfg.get("emu_region")
    print("\n[HOME] 检测到首页，点击课程卡片...")

    for attempt in range(5):
        screenshot = capture(region)
        pos = find_template("course_card.png", screenshot, threshold=0.7)
        if pos:
            cx, cy = pos
            print(f"  课程卡片在 ({cx}, {cy})，点击...")
            safe_click(cx, cy)
            next_state = detect_state_with_retry(region, retries=4, wait_sec=0.5)
            print(f"  点击后状态识别: {next_state}")
            return next_state
        print(f"  [WARN] 未找到课程卡片，3秒后重试 ({attempt+1}/5)...")
        time.sleep(3)

    # 5次都找不到 → 截图保存，等着
    print("  [ERROR] 未找到课程卡片，截图已保存，等待...")
    ts = time.strftime("%H%M%S")
    cv2.imwrite(os.path.join(BASE_DIR, f"_home_fail_{ts}.png"), screenshot)
    return "HOME"

def on_list(args):
    """[LIST] 章节列表页"""
    cfg = load_config()
    region = cfg.get("emu_region")
    current = load_progress()
    target  = get_next_chapter(current)

    print(f"\n[LIST] 当前: {current}  -> 目标: {target}")
    screenshot = capture(region)

    chapters = find_chapter_positions(screenshot)
    print(f"  可见章节: {[c[0] for c in chapters]}")

    # 找目标章节
    for chapter_str, cx, cy in chapters:
        if chapter_str == target:
            print(f"  目标 {target} 在 ({cx}, {cy})，点击...")
            safe_click(cx, cy)
            next_state = detect_state_with_retry(region, retries=4, wait_sec=0.5)
            print(f"  点击后状态识别: {next_state}")
            return next_state

    # 目标不在当前页
    if not chapters:
        print("  未识别到章节，向上滚动...")
        scroll_screen("up", 1)
        return detect_state_with_retry(region)

    min_chapter = min(chapters, key=lambda t: t[0])[0]
    max_chapter = max(chapters, key=lambda t: t[0])[0]

    # 章节列表向上滚 → 显示更大章节；向下滚 → 显示更小章节
    if target > max_chapter:
        print(f"  目标 {target} > 最大可见 {max_chapter}，向下滚...")
        scroll_screen("down", 1)
    elif target < min_chapter:
        print(f"  目标 {target} < 最小可见 {min_chapter}，向上滚...")
        scroll_screen("up", 1)
    else:
        print(f"  目标在可见范围内但未匹配到，向上滚...")
        scroll_screen("up", 1)

    return detect_state_with_retry(region)

def on_detail(args):
    """[DETAIL] 章节详情页"""
    cfg = load_config()
    region = cfg.get("emu_region")
    current = load_progress()
    target = get_next_chapter(current)
    print(f"\n[DETAIL] 检查详情页（目标: {target}）...")

    screenshot = capture(region)

    if find_completed_indicator(screenshot):
        print("  [OK] 任务点已完成，保存进度并返回列表")
        save_progress(target)
        safe_press_esc()
        next_state = detect_state_with_retry(region, retries=4, wait_sec=0.5)
        print(f"  返回后状态识别: {next_state}")
        return next_state

    pos = find_template("play_btn.png", screenshot, threshold=0.75)
    if pos:
        cx, cy = pos
        print(f"  播放按钮在 ({cx}, {cy})，点击...")
        safe_click(cx, cy)
        return "PLAYING"

    print("  未找到播放按钮，按 ESC 返回")
    safe_press_esc()
    next_state = detect_state_with_retry(region, retries=4, wait_sec=0.5)
    print(f"  返回后状态识别: {next_state}")
    return next_state

def on_playing(args):
    """[PLAYING] 视频播放页（正常播放 / 题目 / 加载失败）"""
    cfg = load_config()
    region = cfg.get("emu_region")
    print("\n[PLAYING] 等待播放完成（30分钟超时）...")
    start_time = time.time()

    while True:
        elapsed = time.time() - start_time
        if elapsed > PLAY_TIMEOUT:
            print("  [WARN] 超时，强制退出")
            safe_press_esc()
            time.sleep(1)
            next_state = detect_state_with_retry(region, retries=4, wait_sec=0.5)
            print(f"  超时退出后状态识别: {next_state}")
            return next_state

        screenshot = capture(region)

        # 优先级1: 题目出现（quiz_submit 同时是题目标志）
        submit_pos = find_template("quiz_submit.png", screenshot, threshold=0.7)
        if submit_pos is not None:
            handle_quiz(screenshot, region)
            continue  # 处理完继续轮询

        # 优先级2: 视频加载失败
        retry_pos = find_template("video_retry.png", screenshot, threshold=0.7)
        if retry_pos is not None:
            rx, ry = retry_pos
            print(f"  [WARN] 视频加载失败，点击重试 ({rx}, {ry})...")
            safe_click(rx, ry)
            time.sleep(3)
            continue

        # 优先级3: 播放已结束（quit_btn）
        h, w = screenshot.shape[:2]
        top_left = screenshot[0:h//3, 0:w//3]
        if find_template("quit_btn.png", top_left, threshold=0.7):
            mins = int(elapsed // 60)
            print(f"  [OK] 播放完成！耗时 {mins} 分钟")
            safe_press_esc()
            next_state = detect_state_with_retry(region, retries=4, wait_sec=0.5)
            print(f"  播放结束返回后状态识别: {next_state}")
            return next_state

        # 优先级4: 已离开播放页（被状态特征图检测到）
        observed_state = detect_state(screenshot)
        if observed_state in ("HOME", "LIST", "DETAIL"):
            mins = int(elapsed // 60)
            print(f"  [INFO] 播放中断检测到页面已切换为 {observed_state}（约 {mins} 分钟）")
            return observed_state

        time.sleep(5)


def handle_quiz(screenshot, region):
    """处理判断题：直接匹配A/B选项文字图"""
    # 找选项A和选项B的位置
    pos_a = find_template("quiz_opt_a.png", screenshot, threshold=0.7)
    pos_b = find_template("quiz_opt_b.png", screenshot, threshold=0.7)

    if pos_a is None and pos_b is None:
        print("  [QUIZ] 未找到任何选项，等待...")
        time.sleep(2)
        return

    print(f"  [QUIZ] A={pos_a} B={pos_b}")

    # 优先试A
    if pos_a is not None:
        print(f"  [QUIZ] 点击选项A ({pos_a[0]}, {pos_a[1]})...")
        safe_click(*pos_a)
        time.sleep(0.5)

        ss = capture(region)
        sp = find_template("quiz_submit.png", ss, threshold=0.7)
        if sp:
            print(f"  [QUIZ] 点击提交...")
            safe_click(*sp)
        time.sleep(2)

        # 检测答错
        ss = capture(region)
        if find_template("quiz_wrong.png", ss, threshold=0.7) is not None:
            if pos_b is not None:
                print("  [QUIZ] A错了，切到B...")
                print(f"  [QUIZ] 点击选项B ({pos_b[0]}, {pos_b[1]})...")
                safe_click(*pos_b)
                time.sleep(0.5)
                ss = capture(region)
                sp2 = find_template("quiz_submit.png", ss, threshold=0.7)
                if sp2:
                    print(f"  [QUIZ] 点击提交...")
                    safe_click(*sp2)
                time.sleep(2)
            else:
                print("  [QUIZ] A错了，但找不到B，等待...")
        else:
            # A答对了，或无反馈但 submit 消失
            ss2 = capture(region)
            if find_template("quiz_submit.png", ss2, threshold=0.7) is None:
                print("  [QUIZ] 答题完成，继续播放...")
            else:
                print("  [QUIZ] 无反馈，尝试选项B...")
                if pos_b is not None:
                    print(f"  [QUIZ] 点击选项B ({pos_b[0]}, {pos_b[1]})...")
                    safe_click(*pos_b)
                    time.sleep(0.5)
                    ss = capture(region)
                    sp2 = find_template("quiz_submit.png", ss, threshold=0.7)
                    if sp2:
                        print(f"  [QUIZ] 点击提交...")
                        safe_click(*sp2)
                    time.sleep(2)
    else:
        # 找不到A，只试B
        if pos_b is not None:
            print(f"  [QUIZ] 找不到A，直接试B ({pos_b[0]}, {pos_b[1]})...")
            safe_click(*pos_b)
            time.sleep(0.5)
            ss = capture(region)
            sp = find_template("quiz_submit.png", ss, threshold=0.7)
            if sp:
                print(f"  [QUIZ] 点击提交...")
                safe_click(*sp)
            time.sleep(2)

    print("  [QUIZ] 答题完成，继续播放...")

def on_unknown(args):
    """未知状态：截图保存，并尝试自恢复"""
    cfg = load_config()
    region = cfg.get("emu_region")
    print("\n[UNKNOWN] 未识别到任何状态特征图，开始恢复流程...")
    screenshot = capture(region)
    ts = time.strftime("%H%M%S")
    cv2.imwrite(os.path.join(BASE_DIR, f"_unknown_{ts}.png"), screenshot)

    # 先做短重试，处理页面切换中的短暂空窗
    recovered = detect_state_with_retry(region, retries=2, wait_sec=0.4)
    if recovered != "UNKNOWN":
        print(f"  短重试恢复成功: {recovered}")
        return recovered

    # 若仍未知，按 ESC 尝试退出“等待重试”等异常页
    print("  [WARN] 仍为 UNKNOWN，尝试按 ESC 回退...")
    safe_press_esc()
    recovered = detect_state_with_retry(region, retries=4, wait_sec=0.6)
    print(f"  回退后状态识别: {recovered}")
    return recovered

# ============ 主循环 ============

def main():
    print("=" * 50)
    print("超星学习通自动刷课 v2")
    print(f"章节: {CHAPTERS[0]} -> {CHAPTERS[-1]} ({len(CHAPTERS)}个)")
    print("=" * 50)

    cfg = load_config()
    if not cfg.get("emu_region"):
        print("ERROR: 请先运行 collect_points.py 配置模拟器区域")
        return

    import sys
    if "--test" in sys.argv:
        print("\n[TEST] 测试识别...")
        cfg = load_config()
        region = cfg.get("emu_region")
        screenshot = capture(region)
        state = detect_state(screenshot)
        chapters = find_chapter_positions(screenshot)
        print(f"  State: {state}")
        print(f"  Chapters: {[c[0] for c in chapters]}")
        out = os.path.join(BASE_DIR, "_test.png")
        cv2.imwrite(out, screenshot)
        print(f"  Screenshot: {out}")
        return

    print("\n按 Ctrl+C 停止\n")

    # 连接 ADB
    print("连接 ADB...")
    adb_ensure_connected()

    # 初始状态检测
    cfg = load_config()
    region = cfg.get("emu_region")
    state = detect_state(capture(region))
    print(f"初始状态: {state}")

    try:
        while True:
            print(f"\n[{state}]")
            handler = {
                "HOME":    on_home,
                "LIST":    on_list,
                "DETAIL":  on_detail,
                "PLAYING": on_playing,
                "UNKNOWN": on_unknown,
            }.get(state, on_unknown)
            state = handler(args={})
    except KeyboardInterrupt:
        print("\n已停止，进度已保存。")

if __name__ == "__main__":
    main()
