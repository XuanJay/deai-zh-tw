#!/usr/bin/env python3
"""工具測試：python tests/test_tools.py"""
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import lint  # noqa: E402
import protect_check as P  # noqa: E402
import textrules as T  # noqa: E402


def blocked(b, a):
    return any(hard and probs for _, hard, probs in P.check(b, a))


def warned(b, a):
    return any(not hard and probs for _, hard, probs in P.check(b, a))


class Blocks(unittest.TestCase):
    """事實被改壞，一定要擋。"""
    CASES = (
        ("原價 3,200 元，早鳥 2,400 元", "早鳥 2,400 元"),
        ("早鳥 2,400 元", "早鳥 2,400 元，已有 500 人報名"),
        ("上課三個小時", "上課五個小時"),
        ("上課三個小時", "上課 5 小時"),
        ("約四成的人", "超過六成的人"),
        ("成長 42%", "成長超過四成"),
        ("打八折", "打七折"),
        ("兩萬人參加", "三萬人參加"),
        ("百分之三十", "百分之五十"),
        ("第一次就成功", "第三次就成功"),
        ("版本 2.1.341", "版本 2.1.358"),
        ("用 `--force` 重跑", "加強制參數重跑"),
        ("看 https://example.com/a?x=1", "看 https://example.com/a"),
        ("看說明", "看說明 https://example.com"),
        ("上課半小時", "上課一小時"),
        ("1. 要價 500 元", "1. 要價 600 元"),
        ("版本升級", "3.5 版升級"),
    )

    def test_all(self):
        for b, a in self.CASES:
            with self.subTest(b=b, a=a):
                self.assertTrue(blocked(b, a))


class Passes(unittest.TestCase):
    """只是換寫法，不能誤擋。"""
    CASES = (
        ("40 個名額", "40 名"),
        ("三個小時", "3 小時"),
        ("兩個半小時", "2.5 小時"),
        ("四成的人", "40% 的人"),
        ("3.5 萬元", "35,000 元"),
        ("三萬五千元", "35,000 元"),
        ("八折", "8 折"),
        ("12 月 31 日截止", "12 月 31 日前報名"),
        ("這是一個很好用的工具", "這工具很好用"),
        ("千萬不要一起按，萬一壞了", "別同時按，會壞"),
        ("輸入 `git status`", "輸入「git status」"),
        ("二〇二六年", "2026 年"),
        ("１２３元", "123 元"),
        ("先備份。再更新。", "1. 先備份\n2. 再更新"),
        ("先備份。再更新。", "一、先備份\n二、再更新"),
        ("先備份。再更新。", "第一個，先備份\n第二個，再更新"),
    )

    def test_all(self):
        for b, a in self.CASES:
            with self.subTest(b=b, a=a):
                self.assertFalse(blocked(b, a), P.check(b, a))


class Warns(unittest.TestCase):
    """機器分不出好壞的，只提醒。"""
    CASES = (
        ("原價 3200 元，特價 2400 元", "原價 2400 元，特價 3200 元"),
        ("這可能會變快", "這會變快"),
        ("預計下週推出", "下週推出"),
        ("模型會改掉它", "模型可能會改掉它"),
        ("等 3 天", "等 3 週"),
        ("他說「這個方法我用了很久才發現自己做錯了」", "他說這方法做錯了"),
    )

    def test_all(self):
        for b, a in self.CASES:
            with self.subTest(b=b, a=a):
                self.assertTrue(warned(b, a))
                self.assertFalse(blocked(b, a))


class Docs(unittest.TestCase):
    def test_word_lists_match_rules(self):
        """詞表改了，說明文件也要跟著改。"""
        for name in ("SKILL.md", "skill.md", "chatgpt-prompt.md", "public/chatgpt-prompt.md"):
            p = ROOT / name
            if not p.is_file():
                continue
            t = p.read_text(encoding="utf-8")
            for w in (*T.FILLER_VERBS, "抓手", "閉環", "顆粒度", "打法", "復盤"):
                self.assertIn(w, t, f"{name} 缺「{w}」")


class Lint(unittest.TestCase):
    def test_empty_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "a.txt"
            p.write_text("", encoding="utf-8")
            self.assertEqual(lint.long_sentences(T.prose_lines(p, False)), [])

    def test_short_video_counted_once(self):
        self.assertEqual([x[2] for x in lint.terms([(1, "這支短視頻")])], ["短視頻"])


if __name__ == "__main__":
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    unittest.main()
