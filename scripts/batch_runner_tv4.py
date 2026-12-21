#!/usr/bin/env python3
"""TV4 - Batch runner: chạy hàng loạt mô phỏng TV2 qua dải tham số, nhiều seed, xuất CSV chuẩn hóa.

Chạy tất cả tổ hợp (thuật toán x rho x seed) bằng NetworkSimulator trong tv2_python/tv2.py, rồi ghi:
  results/tv4_batch/batch_raw.csv      mỗi dòng = 1 lần chạy (kèm seed)
  results/tv4_batch/batch_summary.csv  mỗi dòng = 1 cấu hình, gồm trung bình, độ lệch chuẩn, khoảng tin cậy 95%
                                        của trễ đầu cuối, thông lượng, tỷ lệ mất gói, tỷ lệ đảo thứ tự gói

Cách kiểm tra:
  python scripts/batch_runner_tv4.py --dry-run   # chỉ in số lần chạy, không chạy
  python scripts/batch_runner_tv4.py --verify    # chạy seed 42 và so với tv2_python/outputs/metrics_summary.csv
  python scripts/batch_runner_tv4.py --seeds 10  # chạy thật

Mặc định tìm tv2.py ở <repo>/tv2_python (cần gộp nhánh TV2_doducthien của Thiện), đổi bằng --tv2-dir.
"""
import argparse
import csv
import importlib.util
import json
import math
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TV2_DIR = ROOT / "tv2_python"
DEFAULT_OUT = ROOT / "results" / "tv4_batch"

ALGOS = ["dijkstra", "ecmp", "wcmp", "queue_aware"]
RHOS = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2]
METRICS = ["avg_delay_ms", "throughput_mbps", "loss_rate", "reordering_rate"]

# t-Student hai phía 95% theo bậc tự do 1..29 (ngoài bảng dùng 1.96)
T95 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145,
       2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045]


def load_tv2(tv2_dir: Path):
    path = tv2_dir / "tv2.py"
    if not path.exists():
        sys.exit(f"Không thấy {path}. Hãy gộp nhánh TV2_doducthien (git merge origin/TV2_doducthien) "
                 f"hoặc chỉ đường dẫn bằng --tv2-dir.")
    spec = importlib.util.spec_from_file_location("tv2_module", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with (tv2_dir / "topology.json").open(encoding="utf-8") as f:
        topo = json.load(f)
    return mod, topo


def mean_sd_ci(values):
    n = len(values)
    m = statistics.fmean(values)
    if n < 2:
        return m, 0.0, 0.0
    sd = statistics.stdev(values)
    t = T95[n - 2] if n - 2 < len(T95) else 1.96
    return m, sd, t * sd / math.sqrt(n)


def run_all(mod, topo, algos, rhos, seeds, sim_time, delta_t, log=print):
    rows = []
    total = len(algos) * len(rhos) * len(seeds)
    done, t0 = 0, time.time()
    for algo in algos:
        for rho in rhos:
            for seed in seeds:
                sim = mod.NetworkSimulator(topo, algo=algo, rho=rho, sim_time=sim_time, drain_time=0.5,
                                           delta_t=delta_t, alpha=1.0, seed=seed)
                r = sim.run()
                r["seed"] = seed
                rows.append(r)
                done += 1
            log(f"  [{done}/{total}] {algo} rho={rho} xong ({time.time() - t0:.1f}s)")
    return rows


def write_raw(path: Path, rows):
    cols = ["algo", "rho", "seed", "offered_rate_mbps", "sent", "received", "dropped"] + METRICS + \
           ["dup3_risk_rate", "weight_flips", "weight_variation"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write_summary(path: Path, rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["algo"], r["rho"]), []).append(r)
    cols = ["algo", "rho", "offered_rate_mbps", "n_seeds"]
    for m in METRICS:
        cols += [f"{m}_mean", f"{m}_sd", f"{m}_ci95"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for (algo, rho), rs in groups.items():
            line = [algo, rho, rs[0]["offered_rate_mbps"], len(rs)]
            for m in METRICS:
                mean, sd, ci = mean_sd_ci([r[m] for r in rs])
                line += [round(mean, 5), round(sd, 5), round(ci, 5)]
            w.writerow(line)


def verify(mod, topo, tv2_dir: Path, sim_time, delta_t):
    ref_path = tv2_dir / "outputs" / "metrics_summary.csv"
    if not ref_path.exists():
        sys.exit(f"Thiếu {ref_path} để đối chiếu.")
    with ref_path.open(encoding="utf-8") as f:
        ref = {(r["algo"], float(r["rho"])): r for r in csv.DictReader(f)}
    rows = run_all(mod, topo, ALGOS, RHOS, [42], sim_time, delta_t, log=lambda *_: None)
    bad = 0
    for r in rows:
        ref_row = ref.get((r["algo"], r["rho"]))
        if ref_row is None:
            continue
        for m in ("avg_delay_ms", "throughput_mbps", "loss_rate", "sent", "received", "dropped"):
            if abs(float(ref_row[m]) - float(r[m])) > 1e-9:
                bad += 1
                print(f"KHÁC: {r['algo']} rho={r['rho']} {m}: runner={r[m]} metrics_summary={ref_row[m]}")
    print(f"Đã đối chiếu {len(rows)} cấu hình với {ref_path.name}: " + ("TẤT CẢ KHỚP" if bad == 0 else f"{bad} giá trị lệch"))
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tv2-dir", type=Path, default=DEFAULT_TV2_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--algos", nargs="+", default=ALGOS)
    ap.add_argument("--rhos", nargs="+", type=float, default=RHOS)
    ap.add_argument("--seeds", type=int, default=10, help="số seed cho mỗi cấu hình (seed = 42, 43, ...)")
    ap.add_argument("--sim-time", type=float, default=6.0)
    ap.add_argument("--delta-t", type=float, default=0.01)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify", action="store_true", help="chạy seed 42 và đối chiếu metrics_summary.csv của TV2")
    args = ap.parse_args()

    seeds = [42 + i for i in range(args.seeds)]
    total = len(args.algos) * len(args.rhos) * len(seeds)
    if args.dry_run:
        print(f"Sẽ chạy {total} lần = {len(args.algos)} thuật toán x {len(args.rhos)} mức rho x {len(seeds)} seed")
        print("algos:", args.algos, "\nrho:", args.rhos, "\nseeds:", seeds, "\nsim_time:", args.sim_time)
        print("Đầu ra:", args.out_dir / "batch_raw.csv", "và", args.out_dir / "batch_summary.csv")
        return 0

    mod, topo = load_tv2(args.tv2_dir)
    if args.verify:
        return verify(mod, topo, args.tv2_dir, args.sim_time, args.delta_t)

    print(f"Chạy {total} lần mô phỏng...")
    rows = run_all(mod, topo, args.algos, args.rhos, seeds, args.sim_time, args.delta_t)
    write_raw(args.out_dir / "batch_raw.csv", rows)
    write_summary(args.out_dir / "batch_summary.csv", rows)
    print("Đã ghi", args.out_dir / "batch_raw.csv", "và", args.out_dir / "batch_summary.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
