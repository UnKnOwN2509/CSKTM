#!/usr/bin/env python3
"""TV4 - Chạy mô phỏng 1 liên kết (mô hình TV2) để đối chiếu M/M/1/K, nhiều K, nhiều rho, nhiều seed.

Dùng lại NetworkSimulator trong tv2_python/tv2.py với topo 2 nút, cùng cách dựng như
run_mm1k_sanity_check của Thiện (10 Mbps, gói 8000 bit => mu = 1250 gói/s).
Đầu ra: results/tv4_batch/mm1k_py.csv  (K, rho, seed, loss_rate, avg_delay_ms)
Chạy: python scripts/batch_mm1k_tv4.py [--seeds 5] [--sim-time 20]
"""
import argparse, csv, importlib.util, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KS = [10, 20, 50]
RHOS = [0.2, 0.4, 0.6, 0.8, 0.9, 1.0, 1.1, 1.2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--sim-time", type=float, default=20.0)
    ap.add_argument("--tv2-dir", default=str(ROOT / "tv2_python"))
    ap.add_argument("--out", default=str(ROOT / "results" / "tv4_batch" / "mm1k_py.csv"))
    a = ap.parse_args()
    path = Path(a.tv2_dir) / "tv2.py"
    if not path.exists():
        sys.exit(f"Không thấy {path}")
    spec = importlib.util.spec_from_file_location("tv2_module", path)
    tv2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(tv2)
    rows, t0 = [], time.time()
    for k in KS:
        topo = {"source": "S", "ingress": "S", "egress": "D", "dest": "D", "packet_size_bits": 8000,
                "fail_edge": None, "nodes": ["S", "D"],
                "edges": [{"u": "S", "v": "D", "cap_mbps": 10.0, "prop_ms": 0.0, "k": k}]}
        for rho in RHOS:
            for i in range(a.seeds):
                seed = 42 + i
                r = tv2.NetworkSimulator(topo, algo="dijkstra", rho=rho, sim_time=a.sim_time,
                                         drain_time=0.5, seed=seed).run()
                rows.append({"K": k, "rho": rho, "seed": seed, "loss_rate": r["loss_rate"],
                             "avg_delay_ms": r["avg_delay_ms"]})
        print(f"K={k} xong ({time.time()-t0:.0f}s)")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("Đã ghi", out, len(rows), "dòng")


if __name__ == "__main__":
    main()
