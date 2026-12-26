#!/usr/bin/env python3
"""跑 cases/ 裡程式驗得到的部分：python tests/run_cases.py [-v]

只驗 machine 欄。expect 是人的判斷，程式驗不了。
"""
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import lint  # noqa: E402
import textrules as T  # noqa: E402

CASES = pathlib.Path(__file__).resolve().parent / "cases"


def _term(kind):
    return lambda p, lines: any(h[1] == kind for h in lint.terms(lines))


CHECKS = {
    "套話": _term("套話"),
    "商業黑話": _term("商業黑話"),
    "中國用語": _term("中國用語"),
    "Markdown 殘留": lambda p, lines: bool(lint.markdown(p)),
    "句子太長": lambda p, lines: bool(lint.long_sentences(lines)),
    "英文詞沒解釋": lambda p, lines: bool(lint.unexplained(lines)),
}


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    verbose = "-v" in sys.argv
    ran = manual = 0
    bad = []
    files = sorted(f for f in CASES.rglob("*.md") if f.name != "README.md")
    for f in files:
        rel = f.relative_to(CASES).as_posix()
        m = re.match(r"---\n(.*?)\n---\n(.*)", f.read_text(encoding="utf-8"), re.S)
        fm = dict(re.findall(r"^(\w+):\s*(.*)$", m.group(1), re.M)) if m else {}
        missing = [k for k in ("rule", "expect", "machine", "why") if k not in fm]
        if missing:
            bad.append(f"{rel}：缺 {missing}")
            continue
        if fm["machine"] == "n/a":
            manual += 1
            continue
        if fm["rule"] not in CHECKS:
            bad.append(f"{rel}：沒有「{fm['rule']}」這個檢查")     # 不能默默跳過
            continue
        body = m.group(2)
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / ("a.html" if body.lstrip().startswith("<") else "a.txt")
            p.write_text(body, encoding="utf-8")
            got = "flag" if CHECKS[fm["rule"]](p, T.prose_lines(p, lint.is_html(p))) else "pass"
        ran += 1
        if got != fm["machine"]:
            bad.append(f"{rel}：應為 {fm['machine']}，實際 {got}")
        elif verbose:
            print(f"✅ {rel}" + ("　（程式會列，人會放行）" if got != fm["expect"] else ""))
    print(f"案例 {len(files)}｜程式驗 {ran}｜只能人判 {manual}｜不符 {len(bad)}")
    for b in bad:
        print("  ❌ " + b)
    return 1 if bad or not ran else 0


if __name__ == "__main__":
    sys.exit(main())
