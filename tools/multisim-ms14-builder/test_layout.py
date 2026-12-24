import unittest
from pathlib import Path
import build
import ms14
import msedit


class LayoutTests(unittest.TestCase):
    def test_eight_switches_fit_centered_with_keys(self):
        c = msedit.Circuit(ms14.decode(Path(build.HERE, "base_clean.ms14").read_bytes()))
        c.delete("S2")
        c.delete("S3")
        for i in range(2, 9):
            c.clone("S1", "S%d" % i)
        for i in range(8):
            build.set_key(c, "S%d" % (i + 1), chr(65 + i))
        build.arrange_wired(c, {"switches": 8, "parts": [], "nets": {}})
        boxes = [build.display_extent(c, n) for n in c.components()]
        x0, y0 = min(e[0] for e in boxes), min(e[1] for e in boxes)
        x1, y1 = max(e[2] for e in boxes), max(e[3] for e in boxes)
        self.assertGreaterEqual(x0, build.SHEET[0])
        self.assertGreaterEqual(y0, build.SHEET[1])
        self.assertLessEqual(x1, build.SHEET[2])
        self.assertLessEqual(y1, build.SHEET[3])
        self.assertAlmostEqual((x0 + x1) / 2, 480, delta=4.5)
        self.assertAlmostEqual((y0 + y1) / 2, 360, delta=4.5)
        for i in range(8):
            it = c.components()["S%d" % (i + 1)]
            self.assertEqual(it[0].find(".//CiaParamList/strings/Item").get("Value"), "&ASC" + chr(65 + i))


if __name__ == "__main__":
    unittest.main()
