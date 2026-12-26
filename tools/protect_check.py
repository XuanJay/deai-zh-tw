#!/usr/bin/env python3
"""protect_check.py：比對原文和改寫版，看事實有沒有被改壞。

    python protect_check.py 原文.txt 改寫版.txt
    python protect_check.py 原文.txt 改寫版.txt --quiet     # 只印有問題的類別

會擋（回傳 1）：數字、網址、程式碼與指令旗標不見了，或憑空多出來。
只提醒：數字順序或單位變了、引號內的原話、表示「不確定」的詞變多或變少。
查不到：專有名詞被換掉、立場變了、沒帶數字的事實被改。這些要自己看。
"""
import argparse
import collections
import pathlib
import re
import sys
import unicodedata
from decimal import Decimal

URL = re.compile(r"https?://[^\s，。、）」』】＞>）\]]+")
LIST_NO = re.compile(r"^[ \t]*(?:\d{1,2}[.)、]|[一二三四五六七八九十]{1,3}、|第[一二三四五六七八九十]{1,3}(?:個|點|件|項)?[，、：:])(?!\d)", re.M)     # 條列編號，不是內容
CODE = re.compile(r"```.*?```|`[^`\n]+`|(?<![\w-])--[a-z][a-z0-9-]{2,}", re.S)
QUOTE = re.compile(r"「([^「」\n]+)」|『([^『』\n]+)』|“([^”\n]+)”")
QUOTE_MIN = 12      # 短的「」多半是強調，不是引述；全列會太吵

_UNITS = ("個半小時|個小時|小時|分鐘|秒鐘|秒|個月|月|星期|禮拜|週|周|天|日|年|歲|點|"
          "公斤|公里|公分|公尺|萬元|美元|元|塊|人|名額|名|位|次|倍|台|臺|支|篇|條|件|項|頁|步|種|"
          "家|堂|則|張|本|集|期|組|題|關|階|個|px|ms|fps|[kKmMgGtT][bB]|%|％")
_CN = "零〇一二兩三四五六七八九十百千萬億"
_ARABIC = re.compile(
    r"(?P<n>\d+(?:\.\d+){2,}|\d[\d,]*(?:\.\d+)?)\s*(?P<m>萬|億|千)?\s*(?P<u>" + _UNITS + r"|成|折)?")
# 中文數字一定要跟著單位才算，否則「一起、萬一、千萬不要」都會被當成數字
_CHINESE = re.compile(
    rf"(?P<pct>百分之)(?P<p>[{_CN}]+)|(?P<n>[{_CN}]+|半)(?P<u>{_UNITS}|成|折)(?P<half>半)?")
_DIGIT = {c: i for i, c in enumerate("零一二三四五六七八九")} | {"〇": 0, "兩": 2}
# 「一個、一次」常常只是口語的冠詞，拿掉不算改數字
_ARTICLE_UNITS = {"個", "種", "次", "位", "件", "條", "項", "家", "名", "支", "篇", "張", "則",
                  "本", "組", "台", "臺", "步", "題", "點", "頁", "關", "集", "期", "堂", "階", "天", "日"}

# 少了，可能是「可能」被改成「一定」；多了，可能是替作者加了他沒說的保留
HEDGES = ("可能", "也許", "或許", "大約", "大概", "約", "至少", "最多", "以上", "以下", "超過", "不到",
          "尚未", "還沒", "預計", "計畫", "打算", "據說", "目前", "除非", "只有", "不一定", "不保證")


def cn_value(s: str) -> Decimal:
    if s == "半":
        return Decimal("0.5")
    if not re.search("[十百千萬億]", s):                     # 二〇二六 這種逐位念法
        return Decimal("".join(str(_DIGIT[c]) for c in s))
    total = section = num = 0
    for c in s:
        if c in _DIGIT:
            num = _DIGIT[c]
        elif c in "十百千":
            section += (num or 1) * {"十": 10, "百": 100, "千": 1000}[c]
            num = 0
        else:
            total = (total + section + num or 1) * {"萬": 10**4, "億": 10**8}[c]
            section = num = 0
    return Decimal(total + section + num)


def _fmt(v: Decimal) -> str:
    s = format(v.normalize(), "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def _key(v: Decimal, unit: str) -> str:
    """同一個量不同寫法要得到同一個 key：四成＝40%、八折＝8折、3.5 萬＝35000。"""
    if unit == "成":
        return _fmt(v * 10) + "%"
    if unit in ("%", "％"):
        return _fmt(v) + "%"
    if unit == "折":
        return _fmt(v / 10 if v >= 10 else v) + "折"
    return _fmt(v)


def numbers(text: str):
    """依出現順序回傳 [(key, 單位, 原字串, 是不是冠詞)]。"""
    t = LIST_NO.sub(" ", CODE.sub(" ", URL.sub(" ", text)))
    t = "".join(unicodedata.normalize("NFKC", c) if "０" <= c <= "９" else c for c in t)
    found = []
    for m in _ARABIC.finditer(t):
        raw, unit = m.group("n").rstrip(","), m.group("u") or ""
        if raw.count(".") >= 2:                              # 版本號，整串當文字比
            found.append((m.start(), raw, "", raw, False))
            continue
        v = Decimal(raw.replace(",", "")) * {"萬": 10**4, "億": 10**8, "千": 1000, None: 1}[m.group("m")]
        if unit == "萬元":
            v, unit = v * 10**4, "元"
        found.append((m.start(), _key(v, unit), unit, m.group(0).strip(), False))
    for m in _CHINESE.finditer(t):
        if m.start() and t[m.start() - 1].isdigit():         # 「3 萬元」的萬已經算過
            continue
        if m.group("pct"):
            found.append((m.start(), _key(cn_value(m.group("p")), "%"), "%", m.group(0), False))
            continue
        raw, unit = m.group("n"), m.group("u")
        if re.fullmatch("[十百千萬億]+", raw) and raw != "十":  # 「千萬個」多半是形容很多
            continue
        v = cn_value(raw)
        if m.group("half") or unit == "個半小時":
            v += Decimal("0.5")
        if unit == "萬元":
            v, unit = v * 10**4, "元"
        article = raw == "一" and unit in _ARTICLE_UNITS and (m.start() == 0 or t[m.start() - 1] != "第")
        found.append((m.start(), _key(v, unit), unit, m.group(0), article))
    return [x[1:] for x in sorted(found)]


def check_numbers(before: str, after: str):
    """回傳 (會擋的, 只提醒的)。"""
    b, a = numbers(before), numbers(after)
    solid_b, solid_a = [x for x in b if not x[3]], [x for x in a if not x[3]]
    keys_b, keys_a = {x[0] for x in b}, {x[0] for x in a}
    hard, soft = [], []
    hard += [f"不見了：{x[2]}" for x in _uniq(solid_b) if x[0] not in keys_a]
    hard += [f"改寫版才出現：{x[2]}" for x in _uniq(solid_a) if x[0] not in keys_b]
    cb, ca = (collections.Counter(x[0] for x in s) for s in (solid_b, solid_a))
    soft += [f"次數變少（{cb[k]}→{ca[k]}）：{k}　合併重複句是正常的"
             for k in cb if k in keys_a and ca[k] < cb[k]]
    if not hard and cb == ca and [x[0] for x in solid_b] != [x[0] for x in solid_a]:
        soft.append("數字都在，但順序變了：確認沒有把兩個數字對調")
    units_b, units_a = _units(solid_b), _units(solid_a)
    soft += [f"單位變了：{k}（{'、'.join(sorted(units_b[k]))} → {'、'.join(sorted(units_a[k]))}）"
             for k in units_b if units_a.get(k) and not units_b[k] & units_a[k]]
    return hard, soft


def _uniq(items):
    return list({x[0]: x for x in reversed(items)}.values())[::-1]


def _units(items):
    out = collections.defaultdict(set)
    for key, unit, _raw, _art in items:
        if unit:
            out[key].add(unit.replace("個小時", "小時"))
    return out


def _unwrap(s: str) -> str:
    """只留程式碼內容。貼到 IG 時把 `x` 改成「x」是合理的，內容沒變就不算改。"""
    s = s.strip()
    if s.startswith("```"):
        s = s[3:-3]
        s = s.split("\n", 1)[-1]
    return re.sub(r"\s+", " ", s.strip("`")).strip()


def check_tokens(before: str, after: str, pick):
    fb, fa = (re.sub(r"\s+", " ", x) for x in (before, after))
    tb, ta = pick(before), pick(after)
    return ([f"不見了：{x[:60]}" for x in tb if x not in fa]
            + [f"改寫版才出現：{x[:60]}" for x in ta if x not in fb])


def urls(t):
    return list(dict.fromkeys(URL.findall(t)))


def check_urls(before, after):
    b, a = urls(before), urls(after)          # 比整串：少了網址後半段也算不見
    return [f"不見了：{x[:80]}" for x in b if x not in a] + [f"改寫版才出現：{x[:80]}" for x in a if x not in b]


def codes(t):
    return [x for x in dict.fromkeys(_unwrap(c) for c in CODE.findall(t)) if x]


def quotes(t):
    return [q for m in QUOTE.finditer(t) for q in [re.sub(r"\s+", " ", next(g for g in m.groups() if g)).strip()]
            if len(q) >= QUOTE_MIN]


def check_hedges(before, after):
    out = []
    for w in HEDGES:
        rx = re.compile(r"(?<![大條契合制節])約(?![定會束])" if w == "約" else re.escape(w))
        nb, na = len(rx.findall(before)), len(rx.findall(after))
        if na != nb:
            out.append(f"「{w}」{nb}→{na}　{'變少：有沒有說得太肯定' if na < nb else '變多：有沒有多加原文沒有的保留'}")
    return out


def check(before: str, after: str):
    """回傳 [(類別, 會不會擋, 問題清單)]。"""
    hard, soft = check_numbers(before, after)
    return [
        ("數字", True, hard),
        ("網址", True, check_urls(before, after)),
        ("程式碼與指令旗標", True, check_tokens(before, after, codes)),
        ("數字的順序、次數、單位", False, soft),
        (f"引號內原話（{QUOTE_MIN} 字以上）", False, check_tokens(before, after, quotes)),
        ("表示不確定或條件的詞", False, check_hedges(before, after)),
    ]


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="比對原文和改寫版，看事實有沒有被改壞")
    ap.add_argument("before", type=pathlib.Path)
    ap.add_argument("after", type=pathlib.Path)
    ap.add_argument("--quiet", action="store_true", help="只印有問題的類別")
    a = ap.parse_args()
    for p in (a.before, a.after):
        if not p.is_file():
            print(f"❌ 找不到檔案：{p}")
            return 2
    before, after = (p.read_text(encoding="utf-8-sig", errors="replace") for p in (a.before, a.after))
    failed = False
    for label, blocks, problems in check(before, after):
        if problems or not a.quiet:
            print(("❌" if blocks else "⚠") if problems else "✅", label)
        for x in problems:
            print("   ・" + x)
        failed |= bool(blocks and problems)
    print("\n這三件事機器查不到，請自己看：專有名詞有沒有被換掉、立場有沒有變、沒帶數字的事實有沒有被改。")
    print("❌ 沒過，先修再交稿。" if failed else "✅ 會擋的三類都對得起來。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
