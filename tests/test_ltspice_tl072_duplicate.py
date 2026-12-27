import unittest

from scripts.check_ltspice_tl072_duplicate import block, compare


class TL072DuplicateTest(unittest.TestCase):
    def test_block_scope(self):
        expected = ".SUBCKT TL072 1 2\nR1 1 2 1k\n.ENDS"
        self.assertEqual(block(["* commentary\n" + expected + "\n.END"]), expected)

    def test_rejects_duplicate_and_unterminated_declarations(self):
        for texts in ([".SUBCKT TL072 1 2"], [".SUBCKT TL072 1 2\n.SUBCKT other 1 2\n.ENDS"],
                      [".SUBCKT TL072 1 2\n.ENDS"] * 2, [".SUBCKT TL072_other 1 2\n.ENDS"]):
            with self.subTest(texts=texts), self.assertRaises(ValueError):
                block(texts)

    def test_rejects_unpinned_inputs(self):
        with self.assertRaisesRegex(ValueError, "exact pinned originals"):
            compare(b"synthetic drawing", b"synthetic symbol", b"synthetic model")
