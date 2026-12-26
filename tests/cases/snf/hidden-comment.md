---
rule: 商業黑話
expect: pass
machine: pass
why: 讀者看不到 CSS 註解，不該列出來。
---
<style>
  /* 把關鍵詞變成可掃描的抓手 */
  .it .k { color: red; }
</style>
