---
rule: 英文詞沒解釋
expect: flag
machine: flag
why: 沒做過的人不知道 sub-agent、memory 是什麼。第一次出現要補一句白話，或乾脆不用這個詞。
---
先做上下文隔離，再加 sub-agent 和 memory。
