---
rule: 英文詞沒解釋
expect: pass
machine: flag
why: 寫給工程師看的說明，API、SDK 不用解釋。機器不知道讀者是誰，所以只能提醒。
---
這個 SDK 會自動重試失敗的 API 請求。
