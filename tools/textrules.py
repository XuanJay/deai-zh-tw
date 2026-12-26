"""deai 的機器判準：詞表、樣式，以及「只留讀者看得到的字」。

只有這一份。`lint.py` 用它，別的程式要用也請 import，不要複製詞表。
這裡全部只負責「找出來」，不負責判對錯：同一個詞可能是套話，也可能是在討論那個詞。
"""
import pathlib
import re

# 講了等於沒講的動詞。命中後要換成具體動作，不是換同義詞。
FILLER_VERBS = ("賦能", "打造", "解鎖", "顛覆", "煥新", "無縫", "引領", "一站式", "全新升級", "重新定義")

# 貼到不支援 Markdown 的地方（IG、Threads、FB、LINE）會原樣露出來的符號。
# 行首「- 」不列：讀者看到的就是正常條列。
MD_RESIDUE = (
    (re.compile(r"\*\*[^*\n]+\*\*"), "Markdown 粗體 `**…**`", "拿掉 `**`（IG 沒有粗體）"),
    (re.compile(r"(?<![*\w])\*[^\s*][^*\n]*\*(?![*\w])"), "Markdown 斜體 `*…*`", "拿掉 `*`"),
    (re.compile(r"`[^`\n]+`"), "Markdown 行內碼 `` ` ``", "改全形引號「」"),
    (re.compile(r"\[[^\]\n]+\]\([^)\n]+\)"), "Markdown 連結 `[文字](網址)`", "改成裸網址或拿掉"),
    (re.compile(r"^#{1,6} ", re.M), "Markdown 標題 `#`", "改成空行分段"),
)

# 商業黑話。這幾個多半要整句重寫，換個詞沒有用。
# 刻意不收「落地、優化、沉澱」：台灣也常用，收了幾乎每篇都亮，最後沒人看。
# 括號裡的排除是避免「抓手機」「打法律戰」這種跨詞誤抓。
CN_TERMS = (
    (re.compile(r"抓手(?![機臂把腕])"), "施力點、切入點（多半整句重寫）"),
    (re.compile(r"閉環"), "整句重寫：具體說「從哪裡到哪裡接起來」"),
    (re.compile(r"顆粒度"), "細緻度、細節程度"),
    (re.compile(r"打法(?!律)"), "做法、策略"),
    (re.compile(r"復盤"), "檢討、回顧"),
)

# 中國用語 → 台灣用語。只收幾乎沒有歧義的；「質量、支持、水平、默認」要看上下文，交給人判。
# 對照取自 Raymondhou0917/speak-human-tw（MIT），見 THIRD_PARTY_NOTICES.md。
TW_TERMS = {
    "短視頻": "短影音", "視頻": "影片", "軟件": "軟體", "硬件": "硬體", "網絡": "網路",
    "數據庫": "資料庫", "服務器": "伺服器", "屏幕": "螢幕", "鼠標": "滑鼠",
    "性價比": "CP 值", "兼容": "相容", "博主": "創作者", "接地氣": "生活化、貼近日常",
}

# 程式碼塊：`<pre>`，以及 class 帶 term／quote 的元素（裡面是要逐字保留的內容）。
_CODEBLOCK_OPEN = re.compile(r'<(\w+)[^>]*\bclass="[^"]*\b(?:term|quote)\b[^"]*"[^>]*>')
_PRE_OPEN = re.compile(r"<(pre)\b[^>]*>", re.I)
_URLISH = re.compile(r"https?://\S+|\b[\w.\-]+\.(?:com|org|net|io|ai|dev|co|app|blog|xyz)/\S*")


def _keep_newlines(m):
    return re.sub(r"[^\n]", " ", m.group(0))


def blank_span(text: str, open_re: re.Pattern) -> str:
    """把開標籤到「配對的」閉標籤之間挖成空白，保留換行，行號才不會跑掉。

    用深度計數而不是非貪婪比對：裡面有同名子層時，非貪婪會停在第一個內層閉標籤。
    """
    out = text
    for m in list(open_re.finditer(text)):
        tag = m.group(1)
        i, depth = m.end(), 1
        close_re = re.compile(rf"</?{re.escape(tag)}\b", re.I)
        while depth:
            mm = close_re.search(out, i)
            if not mm:
                i = len(out)
                break
            depth += -1 if mm.group(0).startswith("</") else 1
            i = mm.end()
        out = out[:m.start()] + re.sub(r"[^\n]", " ", out[m.start():i]) + out[i:]
    return out


def prose_lines(path: pathlib.Path, is_html: bool):
    """回傳 [(行號, 這一行讀者看得到的字)]。程式碼塊、標籤、註解、網址都挖空。"""
    t = path.read_text(encoding="utf-8-sig", errors="replace")
    if is_html:
        t = re.sub(r"<head\b.*?</head>", _keep_newlines, t, flags=re.S | re.I)
        t = re.sub(r"<!--.*?-->", _keep_newlines, t, flags=re.S)
        t = re.sub(r"/\*.*?\*/", _keep_newlines, t, flags=re.S)
        t = blank_span(t, _CODEBLOCK_OPEN)
        t = blank_span(t, _PRE_OPEN)
        t = re.sub(r"<[^>]+>", _keep_newlines, t)
    t = _URLISH.sub(_keep_newlines, t)
    return list(enumerate(t.splitlines(), 1))
