import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from prepare import demo, groups, prepare, pd

class Checks(unittest.TestCase):
    def test_near(self):
        a = " ".join(f"word{i}" for i in range(80))
        x,y,z = groups([a, a+" today", "different posting"])
        self.assertEqual(x,y)
        self.assertNotEqual(x,z)

    def test_bad_label(self):
        raw = demo()
        raw.loc[0,"fraudulent"] = 2
        with self.assertRaisesRegex(ValueError,"labels"):
            prepare(raw, Path("unused"))

    def test_split(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            prepare(demo(), path)
            parts = [pd.read_csv(path / (s+".csv")) for s in ("train","validation","test")]
            self.assertEqual(sum(map(len,parts)), 30)
            for i, part in enumerate(parts):
                self.assertEqual(set(part.fraudulent), {0,1})
                for other in parts[:i]:
                    self.assertTrue(set(part.group).isdisjoint(other.group))
