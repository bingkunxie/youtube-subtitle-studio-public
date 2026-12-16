import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import engine
import studio
import translate


class StudioTests(unittest.TestCase):
    def test_video_links(self):
        video = "abcdeFG_123"
        for link in [video, f"https://youtu.be/{video}?t=10", f"youtube.com/watch?v={video}"]:
            self.assertEqual(studio.parse(link), video)
        for link in ["https://example.org/watch?v=" + video, "https://youtu.be/invalid", "../input"]:
            with self.assertRaises(ValueError):
                studio.parse(link)

    def test_combine_fills_gaps_without_overlap(self):
        def segment(a, text):
            return [a, a+1, text, [[a, a+1, text, 1]], -.1, .1]
        first = segment(.2, "こんにちは")
        tail = segment(5, "また明日")
        data = dict(rows=[first, tail], core=[first], duration=7)
        result = studio.combine(data)
        self.assertEqual([r["ja"] for r in result], ["こんにちは", "また明日"])
        self.assertLess(result[0]["b"], result[1]["a"])

    def test_srt_files(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            rows = [dict(a=3700123, b=3702000, ja="元気？", zh="还好吗？")]
            with patch.multiple(engine, CACHE=root, OUT=root):
                engine.export("sample", rows)
            self.assertEqual(engine.read(root / "sample.final.json"), rows)
            self.assertEqual(len(list(root.glob("*.srt"))), 3)
            text = (root / "sample.zh-ja.srt").read_text("utf-8-sig")
            self.assertIn("01:01:40,123 --> 01:01:42,000\n还好吗？\n元気？", text)

    def test_translation_validation(self):
        self.assertTrue(translate.valid("回家吧"))
        self.assertFalse(translate.valid("帰ろう"))
        self.assertFalse(translate.valid(""))


if __name__ == "__main__":
    unittest.main()
