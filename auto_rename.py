"""
自动识别截图中的章节编号并重命名
使用 cv2.imdecode 处理中文文件名
"""
import os, re, glob
import cv2
import numpy as np
import shutil

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(SCRIPT_DIR, "templates")

LOWER_GRAY = np.array([0, 0, 80])
UPPER_GRAY = np.array([180, 50, 200])

def imread_unicode(path):
    """支持中文路径的 imread"""
    with open(path, 'rb') as f:
        data = np.fromfile(f, dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)

def extract_chapter_from_image(img_path):
    img = imread_unicode(img_path)
    if img is None:
        return None

    hsv  = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    mask = cv2.inRange(hsv, LOWER_GRAY, UPPER_GRAY)
    mask = cv2.erode(mask, np.ones((2, 2)), iterations=1)
    mask = cv2.dilate(mask, np.ones((2, 2)), iterations=2)

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
    ih, iw = img.shape[:2]

    candidates = []

    for i in range(1, num_labels):
        x, y, w, h, area = stats[i]
        if area < 300 or area > 20000:
            continue
        if h < 8 or h > 120:
            continue
        if y < 30 or y > ih - 100:
            continue

        roi = gray[y:y+h, x:x+w]
        _, binary = cv2.threshold(roi, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue

        char_blocks = sorted([(cv2.boundingRect(c)[0], cv2.boundingRect(c))
                              for c in contours], key=lambda t: t[0])

        digits_text = ""
        for _, (bx, by, bw, bh) in char_blocks:
            if bw * bh < 20:
                continue
            roi_char = binary[by:by+bh, bx:bx+bw]
            d = classify_digit(roi_char)
            if d:
                digits_text += d

        matches = re.findall(r'(\d+)\.(\d+)', digits_text)
        for n1, n2 in matches:
            n1, n2 = int(n1), int(n2)
            if n2 in [1, 2, 3] and 1 <= n1 <= 12:
                candidates.append((f"{n1}.{n2}", area))

    if candidates:
        return max(candidates, key=lambda t: t[1])[0]
    return None

def classify_digit(roi):
    """基于宽高比分类数字/符号"""
    h, w = roi.shape[:2]
    if h == 0 or w == 0:
        return None
    aspect = w / h
    if aspect < 0.2:
        return '.'  # 点号很扁
    elif aspect < 0.45:
        return '1'
    elif aspect < 0.55:
        return '7'
    else:
        return '?'  # 其他数字不关键，只要有点号就行

def rename_screenshots():
    pattern = os.path.join(TEMPLATE_DIR, "屏幕截图*.png")
    files = glob.glob(pattern)

    if not files:
        print("No unnamed screenshots found.")
        return

    # 按修改时间排序
    files.sort(key=os.path.getmtime)

    print(f"Found {len(files)} screenshots. Analyzing...\n")

    results = []
    for f in files:
        fname = os.path.basename(f)
        chapter = extract_chapter_from_image(f)
        results.append((f, fname, chapter))

    # 打印结果
    for _, fname, chapter in results:
        status = "[OK]" if chapter else "[??]"
        print(f"  {fname}  ->  {chapter or 'unknown'}  {status}")

    # 重命名
    renamed = 0
    for old_path, old_name, chapter in results:
        if not chapter:
            continue
        ext = ".png"
        new_name = f"{chapter}{ext}"
        new_path = os.path.join(TEMPLATE_DIR, new_name)

        if os.path.exists(new_path):
            base = chapter
            cnt = 1
            while os.path.exists(new_path):
                new_path = os.path.join(TEMPLATE_DIR, f"{base}_{cnt}{ext}")
                cnt += 1
            new_name = os.path.basename(new_path)

        shutil.move(old_path, new_path)
        print(f"  -> renamed: {new_name}")
        renamed += 1

    print(f"\nDone. Renamed {renamed}/{len(results)} files.")

    # 列出最终所有文件
    print("\n--- Final templates/ contents ---")
    for f in sorted(os.listdir(TEMPLATE_DIR)):
        print(f"  {f}")

if __name__ == "__main__":
    rename_screenshots()
