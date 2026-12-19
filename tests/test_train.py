import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
import numpy as np
from train import run, evaluate, choose


class TrainingTests(unittest.TestCase):
    def test_holdout(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = Path(__file__).resolve().parents[1] / "results" / "FICTIONAL"
            for name in ["train.csv", "validation.csv"]:
                shutil.copy(source / name, folder)
            info = run(folder, demo=True)  # test file deliberately absent
            self.assertEqual(set(info["metrics"]), {"forest", "logistic"})
            shutil.copy(source / "validation.csv", folder / "test.csv")
            with self.assertRaisesRegex(ValueError, "Leakage"):
                run(folder, demo=True, final=True)
            shutil.copy(source / "test.csv", folder)
            self.assertEqual(run(folder, True, True)["selected"], info["selected"])
            with self.assertRaisesRegex(ValueError, "already recorded"):
                run(folder, True, True)

    def test_metrics(self):
        m = evaluate([0,0,1,1,1], np.array([.1,.7,.2,.8,.9]), .7)
        self.assertEqual(m["confusion_matrix"], [[1,1],[1,2]])
        self.assertAlmostEqual(m["recall"], 2/3)

    def test_preference(self):
        self.assertEqual(choose({"logistic":{"f2":.7},"forest":{"f2":.705}}), "logistic")
        self.assertEqual(choose({"logistic":{"f2":.7},"forest":{"f2":.8}}), "forest")
