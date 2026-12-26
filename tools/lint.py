#!/usr/bin/env python3
"""lint.py：列出文案裡值得回頭看的地方。只列，不改，也不判對錯。

    python lint.py 文案.txt

命中不代表寫錯；沒命中也不代表寫得好。找到東西仍回傳 0，只有檔案讀不到才回 2。
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import textrules as T  # noqa: E402

LONG = 60          # 一句超過這個字數，手機上通常要讀兩次（經驗值，不是研究結論）
_CJK = re.compile(r"[\u4e00-\u9fff]")
_LATIN = re.compile(r"(?<![\w./@#-])[A-Za-z][A-Za-z0-9.+-]*(?: [A-Z][A-Za-z0-9.+-]*)*")
# 一般讀者都認得，不用解釋
KNOWN = {"ai", "ig", "fb", "line", "google", "youtube", "threads", "email", "pdf", "app", "excel", "word"}
# 英文詞後面接這些，視為作者有解釋
_GLOSS = re.compile(r"^[」』）)]?\s*(?:（|\(|＝|=|：|，?(?:就是|也就是|意思是|指的是|是指|是一))")


def is_html(p: pathlib.Path) -> bool:
    return p.suffix.lower() in (".html", ".htm")


def terms(lines):
    """套話、商業黑話、中國用語。回傳 [(行號, 類別, 命中, 建議)]。"""
    out = []
    for ln, s in lines:
        out += [(ln, "套話", w, "換成具體動作") for w in T.FILLER_VERBS if w in s]
        out += [(ln, "商業黑話", m.group(0), fix) for rx, fix in T.CN_TERMS for m in rx.finditer(s)]
        rest = s
        for w, fix in T.TW_TERMS.items():
            if w in rest:
                out.append((ln, "中國用語", w, fix))
                rest = rest.replace(w, " " * len(w))    # 「短視頻」算過就不再算「視頻」
    return out


def markdown(p: pathlib.Path):
    if is_html(p) or p.suffix.lower() == ".md":
        return []
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    return [(ln, label, m.group(0), fix) for ln, s in enumerate(text.splitlines(), 1)
            for rx, label, fix in T.MD_RESIDUE for m in rx.finditer(s)]


def long_sentences(lines, limit=LONG):
    out = []
    for ln, s in lines:
        for sent in re.split(r"[。！？!?]", s):
            sent = sent.strip()
            n = len(re.sub(r"\s", "", sent))
            if n > limit and _CJK.search(sent):
                out.append((ln, n, sent))
    return out


def unexplained(lines):
    """英文詞第一次出現時，後面沒有看到解釋。大家都懂的名字可以略過。"""
    seen, out = set(), []
    for ln, s in lines:
        if not _CJK.search(s):
            continue
        for m in _LATIN.finditer(s):
            w = m.group(0).rstrip(".")
            if len(w) < 2 or w.lower() in seen | KNOWN:
                continue
            seen.add(w.lower())
            if not _GLOSS.match(s[m.end():]):
                out.append((ln, w))
    return out


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="列出文案裡值得回頭看的地方（只列不改）")
    ap.add_argument("file", type=pathlib.Path)
    a = ap.parse_args()
    if not a.file.is_file():
        print(f"找不到檔案：{a.file}")
        return 2
    lines = T.prose_lines(a.file, is_html(a.file))
    found = False
    hard = long_sentences(lines)
    if hard:
        found = True
        print(f"【太長，可能要讀兩次】超過 {LONG} 字：{len(hard)} 句")
        for ln, n, s in hard:
            print(f"  L{ln}（{n} 字）{s[:42]}…")
    un = unexplained(lines)
    if un:
        found = True
        print("【英文詞第一次出現沒看到解釋】讀者都認得的可以略過")
        print("  " + "、".join(f"{w}(L{ln})" for ln, w in un))
    for title, hits in (("用詞", terms(lines)), ("會原樣露出來的符號", markdown(a.file))):
        if hits:
            found = True
            print(f"【{title}】")
            for ln, kind, w, fix in hits:
                print(f"  L{ln} {kind}「{w[:30]}」→ {fix}")
    print("\n以上只是候選，請逐條判斷。引用別人的話、正在討論那個詞，都可以保留。"
          if found else "沒有列出候選。這只代表機器抓得到的項目沒中，仍要自己讀一遍。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
