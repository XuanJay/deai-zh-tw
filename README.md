# deai-zh-tw

把中文文案改得**好懂、像人寫的**，而且**檢查事實有沒有被改壞**。

給 Claude Code、Codex 和 ChatGPT 用，以繁體中文、台灣用語為主。

> 請 AI 潤稿，語氣順了，價格卻不見了。這個 skill 就是為了抓這種事。

> **早期版本（0.1.0）**：只在一台 Windows 電腦上，用兩篇稿完整測過 Claude Code 和 Codex。
> **還沒測**：ChatGPT、macOS、Linux。改完請自己再讀一遍，遇到問題歡迎開 issue。

## 它做什麼

1. **鎖住事實**：先記下數字、日期、網址、原話和「可能」這類條件
2. **改到看得懂**：重點放前面、一句講一件事、術語補上白話
3. **去 AI 味**：拿掉套話、暖場和空泛結尾
4. **核對事實**：用程式比對改寫前後有沒有少掉或多出東西

**改寫前**

> 在這個快速變化的時代，我們的課程將賦能你的工作流。原價 3,200 元，早鳥只要 2,400 元，12 月 31 日截止，名額可能會提早額滿。

**改寫後**

> 這堂課早鳥價 2,400 元，原價 3,200 元。12 月 31 日截止，名額可能提早額滿。

如果改寫時漏了原價，又多寫一句「已有 500 人報名」，程式會這樣說：

```
❌ 數字
   ・不見了：3,200 元
   ・改寫版才出現：500 人
```

## 安裝

需要 Git。核對事實的程式另外需要 Python 3.9 以上；沒有 Python 也能改寫，只是要自己核對。

### Claude Code

```
git clone https://github.com/XuanJay/deai-zh-tw.git "$HOME/.claude/skills/deai"
```

重新開啟 Claude Code，輸入：

```
/deai 貼上你的文案
```

### Codex（CLI 或編輯器外掛）

```
git clone https://github.com/XuanJay/deai-zh-tw.git "$HOME/.agents/skills/deai"
```

重新開啟 Codex，輸入：

```
$deai 貼上你的文案
```

安裝指令在 Windows 測過。macOS 和 Linux 照理可以用同一行，**但還沒實測**。

**Windows 上的 Codex 可能找不到 Python**，因為它在隔離環境裡執行，看不到只裝給你自己帳號的 Python。改寫照樣能用，它會寫「程式核對：沒有執行」。這時請自己在終端機跑[核對程式](#單獨使用核對程式)。

### ChatGPT

打開 [chatgpt-prompt.md](chatgpt-prompt.md)，整份複製貼進對話，再貼上你的文案。不用安裝，但不會跑核對程式。**這個做法還沒實測。**

ChatGPT 叫 skill 是用 `@`，不是 `$`。官方文件說桌面版可以用單獨的 skill，**這個做法也還沒實測**。

### 更新和移除

更新：進到安裝的資料夾執行 `git pull`。移除：刪掉那個資料夾。

## 可以怎麼說

| 想做的事 | 這樣說 |
|---|---|
| 直接改寫 | `/deai 文案` |
| 只看問題 | `/deai 只標不要改：文案` |
| 改檔案 | `/deai post.txt`（會先列出要改的地方，等你同意） |
| 更像你 | 另外貼 3 到 6 篇你自己寫的舊文 |

## 單獨使用核對程式

不用 AI 也能跑，不會連網，也不會改你的檔案：

```
python tools/protect_check.py 原文.txt 改寫版.txt
python tools/lint.py 文案.txt
```

「三個小時」改成「3 小時」會放行，改成「五個小時」會擋。

## 做不到的事

- 不能判斷文章是不是 AI 寫的，也不保證通過 AI 偵測器
- 程式查不到專有名詞被換掉、立場改變，或沒帶數字的事實被改。這些要自己看
- 不查證原文對不對
- 數字格式很多，難免誤判。遇到請開 issue，附上前後兩句話

## 測試

```
python tests/run_cases.py -v
python tests/test_tools.py
```

## 授權

MIT。參考了哪些專案、各用了什麼，見 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
