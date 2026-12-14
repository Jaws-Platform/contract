"""The label that names an image's check."""

import hashlib
import json
import unittest

from test_examples import EXAMPLES


def parse_label(raw):
    """Apply the label grammar in docs/image-check.md. Raise ValueError when malformed."""
    if len(raw.encode()) > 512:
        raise ValueError("longer than 512 bytes")
    argv = json.loads(raw)
    if type(argv) is not list or not 1 <= len(argv) <= 16:
        raise ValueError("expected an array of 1 to 16 strings")
    for arg in argv:
        if type(arg) is not str or not arg or any(not 0x20 <= ord(c) <= 0x7E for c in arg):
            raise ValueError("expected nonempty strings of printable ASCII")
    return argv


class ImageCheck(unittest.TestCase):
    def test_label_vectors(self):
        vectors = json.loads((EXAMPLES / "image-check" / "labels.json").read_text())
        for case in vectors["accept"]:
            with self.subTest(accept=case["name"]):
                self.assertEqual(parse_label(case["label"]), case["argv"])
                digest = hashlib.sha256(case["label"].encode()).hexdigest()
                self.assertEqual(case["argv_sha256"], "sha256:" + digest)
        for case in vectors["reject"]:
            with self.subTest(reject=case["name"]), self.assertRaises(ValueError):
                parse_label(case["label"])


if __name__ == "__main__":
    unittest.main()
