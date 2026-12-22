"""Run from repository root with python -m unittest discover -s tests."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


from src.queuing.mm1_k import simulate, theory

ROOT = Path(__file__).resolve().parents[1]


class QueueTests(unittest.TestCase):
    def test_no_waiting_room(self):
        for rho in (0.2, 1, 1.2):
            wait, loss = theory(rho, 1000, 1)
            self.assertEqual(wait, 0)
            self.assertAlmostEqual(loss, rho / (1 + rho))
            self.assertEqual(simulate(rho, 1000, 1, 5000, 100, 12)[0], 0)

    def test_uniform_occupancy(self):
        # Admitted arrivals see 0..K-1 customers, each equally likely.
        for k in (2, 10, 50):
            wait, loss = theory(1, 500, k)
            self.assertAlmostEqual(wait, k - 1)
            self.assertAlmostEqual(loss, 1 / (k + 1))

    def test_overload_and_reproducibility(self):
        args = (1.2, 1000, 10, 100000, 2000, 42)
        observed = simulate(*args)
        self.assertEqual(observed, simulate(*args))
        wait, loss = theory(*args[:3])
        self.assertAlmostEqual(observed[0], wait, delta=0.25)
        self.assertAlmostEqual(observed[1], loss, delta=0.015)


class PipelineTests(unittest.TestCase):
    def test_csv_sweep(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            queue = base / "tv3_queuing/mm1k_comparison.csv"
            queue.parent.mkdir()
            subprocess.run([sys.executable, "src/queuing/mm1_k.py", "--n", "2000",
                            "--warmup", "200", "--reps", "3", "--output", str(queue)],
                           cwd=ROOT, check=True)
            with queue.open(encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            self.assertTrue({10, 20, 50} <= {int(r["K"]) for r in rows})
            self.assertTrue({0.2, 1, 1.2} <= {float(r["rho"]) for r in rows})
