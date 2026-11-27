"""Round-trip tests for bpe.py. Run from this folder: python3 -m unittest -v test_bpe"""
import os
import unittest

from bpe import BPETokenizer, merge

CORPUS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus.txt")
SAMPLES = [
    "",
    "分词器把文本切成 token：Hello, 世界！🙂",
    "Wait... 1000 个 aaa",
    "Hmm...",  # regression: the first merge() returned "Hmm.."
    "👋🏽 与 👩‍💻：一个字形，好几个码位",
    "é 与 é 看起来一样，字节不同",
]


class RoundTripTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CORPUS, encoding="utf-8") as f:
            cls.tok = BPETokenizer()
            cls.tok.train(f.read(), 512)

    def test_merge_overlapping_run(self):
        self.assertEqual(merge([97, 97, 97], (97, 97), 256), [256, 97])

    def test_round_trip(self):
        for text in SAMPLES:
            with self.subTest(text=text):
                self.assertEqual(self.tok.decode(self.tok.encode(text)), text)

    def test_merges_shorten_text(self):
        text = SAMPLES[1]
        self.assertLess(len(self.tok.encode(text)), len(text.encode("utf-8")))

    def test_vocab_size_below_256(self):
        with self.assertRaises(ValueError):
            BPETokenizer().train("abc", 100)


if __name__ == "__main__":
    unittest.main()
