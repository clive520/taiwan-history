# -*- coding: utf-8 -*-
"""
《百工之巔》第 12 章 YouTube 雙軌排程自動上架發布腳本
- 說明短片排程：2026-12-24 17:30
- 播客長片排程：2026-12-24 19:30
- 官方清單：百工之巔
- 自動更新 js/data-crafts.js
"""
import sys
import re
import subprocess
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', line_buffering=True)

PYTHON_EXE = r"C:\Users\admin\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe"
BASE_DIR = Path(r"d:\Antigravity\科技歷史\臺灣史")
UPLOADER_SCRIPT = BASE_DIR / "00_專案計畫與規範" / "youtube_api_uploader.py"
CRAFTS_DIR = BASE_DIR / "百工之巔" / "03_山海纖維與天然染色"
THUMB_DIR = BASE_DIR / "assets" / "images" / "crafts_ch12"

def run_cmd(cmd):
    print(f"\n[EXEC] {' '.join(cmd)}", flush=True)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', bufsize=1)
    full_output = []
    for line in iter(p.stdout.readline, ''):
        print(line, end='', flush=True)
        full_output.append(line)
    p.stdout.close()
    ret = p.wait()
    return ret, ''.join(full_output)

def update_databases(v1_id, v2_id):
    db_path = BASE_DIR / "js" / "data-crafts.js"
    if not db_path.exists():
        return
    c = db_path.read_text(encoding='utf-8')
    pattern = r'("id":\s*"crafts_ch12",[\s\S]*?"status":\s*)"planned"'
    replacement = rf'\1"published",\n    "youtube": "{v1_id}",\n    "podcastYoutube": "{v2_id}",\n    "audioFile": "第12章_經緯之間的祖靈圖騰_雙人對談.m4a"'
    c_new = re.sub(pattern, replacement, c)
    db_path.write_text(c_new, encoding='utf-8')
    print(f"✅ 已更新資料庫: {db_path.name} (crafts_ch12 published, v1={v1_id}, v2={v2_id})")

def main():
    v1_file = CRAFTS_DIR / "第12章_經緯之間的祖靈圖騰_說明影片.mp4"
    v1_title = "【百工之巔 EP12】經緯之間的祖靈圖騰：泰雅水平背帶地織機、排灣琉璃珠與原民織繡密碼（4K說明短片）"
    v1_desc = BASE_DIR / "crafts_ch12_desc.txt"
    v1_thumb = THUMB_DIR / "crafts_ch12_youtube_thumbnail.jpg"
    v1_srt = CRAFTS_DIR / "第12章_經緯之間的祖靈圖騰_說明影片.srt"

    v2_file = CRAFTS_DIR / "第12章_經緯之間的祖靈圖騰_播客深度對談.mp4"
    v2_title = "【深度播客】身體織機與烈焰琉璃的對話：象鼻野桐工坊、三地門蜻蜓珠與霧台百步蛇十字繡（雙人深度對談）"
    v2_desc = BASE_DIR / "crafts_ch12_podcast_desc.txt"
    v2_thumb = THUMB_DIR / "crafts_ch12_podcast_thumbnail.jpg"
    v2_srt = CRAFTS_DIR / "第12章_經緯之間的祖靈圖騰_雙人對談.srt"

    tags = "臺灣歷史,百工之巔,泰雅族,地織機,水平背帶織機,尤瑪達陸,野桐工坊,苧麻,薯榔,祖靈之眼,排灣族,古琉璃珠,蜻蜓雅築,施秀菊,魯凱族,十字繡,百步蛇,ProjectFormosaCrafts,臺灣工藝史,播客,Podcast"
    playlist_name = "百工之巔"

    if not v1_file.exists():
        print(f"❌ 說明短片不存在：{v1_file}")
        sys.exit(1)
    if not v2_file.exists():
        print(f"❌ 播客影片不存在：{v2_file}")
        sys.exit(1)

    print("🚀 開始執行《百工之巔》第 12 章 YouTube 雙軌排程上傳...")

    cmd_v1 = [
        PYTHON_EXE, str(UPLOADER_SCRIPT),
        "--video", str(v1_file),
        "--title", v1_title,
        "--desc-file", str(v1_desc),
        "--tags", tags,
        "--schedule", "2026-12-24 17:30",
        "--playlist", playlist_name,
        "--thumbnail", str(v1_thumb),
        "--srt", str(v1_srt)
    ]
    ret1, out1 = run_cmd(cmd_v1)
    if ret1 != 0:
        print("❌ 說明短片上傳失敗！")
        sys.exit(1)
    m1 = re.search(r"Video ID:\s*([a-zA-Z0-9_-]{11})", out1)
    v1_id = m1.group(1) if m1 else ""
    print(f"\n🎉 說明短片上傳成功！Video ID: {v1_id}")

    cmd_v2 = [
        PYTHON_EXE, str(UPLOADER_SCRIPT),
        "--video", str(v2_file),
        "--title", v2_title,
        "--desc-file", str(v2_desc),
        "--tags", tags,
        "--schedule", "2026-12-24 19:30",
        "--playlist", playlist_name,
        "--thumbnail", str(v2_thumb),
        "--srt", str(v2_srt)
    ]
    ret2, out2 = run_cmd(cmd_v2)
    if ret2 != 0:
        print("❌ 播客長片上傳失敗！")
        sys.exit(1)
    m2 = re.search(r"Video ID:\s*([a-zA-Z0-9_-]{11})", out2)
    v2_id = m2.group(1) if m2 else ""
    print(f"\n🎉 播客長片上傳成功！Video ID: {v2_id}")

    if v1_id and v2_id:
        print("\n📦 同步更新前端資料庫...")
        update_databases(v1_id, v2_id)
        print(f"\n🏆《百工之巔》第 12 章已全規格發布排程完工！(v1={v1_id}, v2={v2_id})")

if __name__ == "__main__":
    main()
