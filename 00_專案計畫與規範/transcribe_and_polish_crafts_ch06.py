# -*- coding: utf-8 -*-
"""
《百工之巔》第 06 章 Faster-Whisper 語音轉錄與自然呼吸律精修腳本
"""
import sys
import time
import re
from pathlib import Path
import opencc
from faster_whisper import WhisperModel

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', line_buffering=True)

BASE_DIR = Path(r"d:\Antigravity\科技歷史\臺灣史")
CRAFTS_DIR = BASE_DIR / "百工之巔" / "02_泥火淬鍊與器物重生"

cc = opencc.OpenCC('s2twp')

CH06_PROMPT = (
    "百工之巔, 金門砲彈鋼刀, 八二三砲戰, 單打雙不打, 宣傳彈, 金合利, 吳朝熙, 吳增棟, "
    "珍愛和平, 銅門番刀, 花蓮秀林, 銅門部落, 太魯閣族, 鄉野鐵店, 連茂鐵店, 彈簧鋼, "
    "士林刀, 八芝蘭, 郭合記, 郭合, 茄柄竹葉刀, 三層夾鋼, 鐵包鋼, 硼砂, 淬火, 回火, 麻田散鐵, 奧氏體"
)

CORRECTIONS = [
    (r"[臺台]灣", "臺灣"),
    (r"全[臺台]", "全臺"),
    (r"在[臺台]", "在臺"),
    (r"[臺台]北", "臺北"),
    (r"砲[彈蛋]", "砲彈"),
    (r"宣傳[彈蛋]", "宣傳彈"),
    (r"金合[利力]", "金合利"),
    (r"吳增[棟動]", "吳增棟"),
    (r"吳朝[熙希]", "吳朝熙"),
    (r"[銅同]門刀", "銅門刀"),
    (r"[銅同]門部落", "銅門部落"),
    (r"太魯[閣格]族", "太魯閣族"),
    (r"彈簧[鋼剛]", "彈簧鋼"),
    (r"士林[刀到]", "士林刀"),
    (r"郭合[記計]", "郭合記"),
    (r"茄[柄秉]竹葉刀", "茄柄竹葉刀"),
    (r"三層夾[鋼剛]", "三層夾鋼"),
    (r"鐵包[鋼剛]", "鐵包鋼"),
    (r"[淬脆]火", "淬火"),
    (r"[回會]火", "回火"),
    (r"麻田[散三]鐵", "麻田散鐵"),
    (r"奧氏[體體]", "奧氏體"),
    (r"[硼朋]砂", "硼砂"),
]

def apply_corrections(text):
    t = cc.convert(text)
    for pat, rep in CORRECTIONS:
        t = re.sub(pat, rep, t)
    return t

def format_timestamp(seconds):
    ms = int(round(seconds * 1000))
    hrs = ms // 3600000
    ms %= 3600000
    mins = ms // 60000
    ms %= 60000
    secs = ms // 1000
    ms %= 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"

def count_cjk(text):
    return len(re.sub(r'[\s，。！？、：；「」『』（）(),.!?:;"\'-]', '', text))

def split_long_sentence(text, words, start_t, end_t, max_chars=17):
    if count_cjk(text) <= max_chars or not words:
        return [{'start': start_t, 'end': end_t, 'text': text}]
    parts = re.split(r'([，、：；！？])', text)
    clauses = []
    buf = ""
    for p in parts:
        buf += p
        if p in '，、：；！？':
            if buf.strip():
                clauses.append(buf.strip())
            buf = ""
    if buf.strip():
        clauses.append(buf.strip())
    if len(clauses) > 1:
        total_c = sum(count_cjk(c) for c in clauses) or 1
        res = []
        cur_t = start_t
        dur = max(0.2, end_t - start_t)
        acc = ""
        acc_start = cur_t
        for cl in clauses:
            cl_c = count_cjk(cl)
            cl_dur = dur * (cl_c / total_c)
            if acc and count_cjk(acc) + cl_c > max_chars:
                res.append({'start': acc_start, 'end': cur_t, 'text': acc.rstrip('，、：；')})
                acc = cl
                acc_start = cur_t
            else:
                acc = acc + cl if acc else cl
            cur_t += cl_dur
        if acc:
            res.append({'start': acc_start, 'end': end_t, 'text': acc.rstrip('，、：；')})
        return res
    mid = len(words) // 2
    w_left = "".join(w['word'] for w in words[:mid])
    w_right = "".join(w['word'] for w in words[mid:])
    t_mid = words[mid]['start'] if mid < len(words) else (start_t + end_t) / 2
    return [
        {'start': start_t, 'end': t_mid, 'text': apply_corrections(w_left).strip('，、。')},
        {'start': t_mid, 'end': end_t, 'text': apply_corrections(w_right).strip('，、。')}
    ]

def process_audio_to_srt(model, media_path, srt_path):
    print(f"\n🎙️ 開始轉錄：{media_path.name}")
    t0 = time.time()
    segments, info = model.transcribe(
        str(media_path),
        language="zh",
        initial_prompt=CH06_PROMPT,
        word_timestamps=True,
        beam_size=2,
        vad_filter=True
    )
    print(f"   音訊長度：{info.duration:.1f} 秒")
    raw_subs = []
    for seg in segments:
        txt = apply_corrections(seg.text.strip())
        if not txt:
            continue
        words = [{'word': w.word, 'start': w.start, 'end': w.end} for w in seg.words] if seg.words else []
        for p in split_long_sentence(txt, words, seg.start, seg.end, max_chars=17):
            p['text'] = re.sub(r'[。．]+$', '', p['text'].strip())
            if p['text']:
                raw_subs.append(p)
    merged = []
    for item in raw_subs:
        if not merged:
            merged.append(item)
            continue
        prev = merged[-1]
        gap = item['start'] - prev['end']
        if (count_cjk(prev['text']) <= 3 or count_cjk(item['text']) <= 3) and gap < 0.30 and (count_cjk(prev['text']) + count_cjk(item['text']) <= 16):
            if not prev['text'].endswith(('？', '！', '?', '!')):
                prev['text'] = prev['text'] + '，' + item['text']
                prev['end'] = item['end']
                continue
        merged.append(item)
    for i in range(len(merged) - 1):
        if merged[i]['end'] > merged[i+1]['start']:
            merged[i]['end'] = merged[i+1]['start']
    with open(srt_path, 'w', encoding='utf-8-sig') as f:
        for idx, sub in enumerate(merged, 1):
            f.write(f"{idx}\n{format_timestamp(sub['start'])} --> {format_timestamp(sub['end'])}\n{sub['text']}\n\n")
    (BASE_DIR / srt_path.name).write_text(srt_path.read_text(encoding='utf-8-sig'), encoding='utf-8-sig')
    print(f"   ✅ 完成轉錄與精修 ({time.time()-t0:.1f}s)：{srt_path.name} 共 {len(merged)} 條字幕")

def main():
    vid_mp4 = CRAFTS_DIR / "第06章_戰火鑄就的鋼鐵鋒芒_說明影片.mp4"
    pod_m4a = CRAFTS_DIR / "第06章_戰火鑄就的鋼鐵鋒芒_雙人對談.m4a"
    vid_srt = CRAFTS_DIR / "第06章_戰火鑄就的鋼鐵鋒芒_說明影片.srt"
    pod_srt = CRAFTS_DIR / "第06章_戰火鑄就的鋼鐵鋒芒_雙人對談.srt"
    print("⏳ 載入 Faster-Whisper medium 模型...")
    model = WhisperModel("medium", device="cpu", compute_type="int8")
    if vid_mp4.exists() and not vid_srt.exists():
        process_audio_to_srt(model, vid_mp4, vid_srt)
    if pod_m4a.exists() and not pod_srt.exists():
        process_audio_to_srt(model, pod_m4a, pod_srt)

if __name__ == "__main__":
    main()
