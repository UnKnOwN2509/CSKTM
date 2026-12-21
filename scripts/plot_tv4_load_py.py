#!/usr/bin/env python3
"""TV4 - Biểu đồ 2 (mô hình Python TV2): thông lượng, mất gói và trễ theo tải, 4 thuật toán, 10 seed.

Đọc results/tv4_batch/batch_summary.csv do scripts/batch_runner_tv4.py tạo (trung bình và khoảng tin cậy 95%).
Đầu ra: report/figures/tv4_fig2_load_tv2.png (300 DPI)

Chạy:  python scripts/plot_tv4_load_py.py
"""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "results" / "tv4_batch" / "batch_summary.csv"
DEFAULT_OUT = ROOT / "report" / "figures" / "tv4_fig2_load_tv2.png"

ALGOS = [
    ("dijkstra", "Dijkstra (1 đường)", "#64748B", "o"),
    ("ecmp", "ECMP (chia đều)", "#D97706", "s"),
    ("wcmp", "WCMP (theo trọng số)", "#1D4ED8", "^"),
    ("queue_aware", "Queue-aware (trọng số động)", "#0F766E", "D"),
]


def load(path: Path):
    data = {a[0]: [] for a in ALGOS}
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            data[r["algo"]].append({k: (float(v) if k != "algo" else v) for k, v in r.items()})
    for rows in data.values():
        rows.sort(key=lambda r: r["rho"])
    return data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    data = load(args.csv)
    n_seeds = int(next(iter(data.values()))[0]["n_seeds"])

    fig, axes = plt.subplots(1, 3, figsize=(17, 5.4), dpi=300)
    fig.subplots_adjust(top=0.80, bottom=0.14, left=0.05, right=0.99, wspace=0.26)
    ax_t, ax_l, ax_d = axes
    for algo, label, color, marker in ALGOS:
        rows = data[algo]
        x = [r["offered_rate_mbps"] for r in rows]
        for ax, key, scale in ((ax_t, "throughput_mbps", 1.0), (ax_l, "loss_rate", 100.0), (ax_d, "avg_delay_ms", 1.0)):
            ax.errorbar(x, [r[f"{key}_mean"] * scale for r in rows], yerr=[r[f"{key}_ci95"] * scale for r in rows],
                        color=color, marker=marker, markersize=4.5, linewidth=1.8, capsize=2.5, label=label)

    xs = [r["offered_rate_mbps"] for r in data["dijkstra"]]
    ax_t.plot([min(xs), max(xs)], [min(xs), max(xs)], color="#94A3B8", linestyle=":", linewidth=1.5, label="Lý tưởng (nhận = gửi)")
    for ax in axes:
        ax.axvline(10.0, color="#DC2626", linestyle="--", linewidth=1.0, alpha=0.8)
        ax.axvline(12.0, color="#DC2626", linestyle=":", linewidth=1.0, alpha=0.8)
        ax.set_xlabel("Tải đưa vào (Mbps)", fontsize=10)
        ax.grid(True, linestyle=":", alpha=0.55)
    ax_t.text(10.08, 2.4, "10 Mbps: nhánh trên", color="#B91C1C", fontsize=8, rotation=90, va="bottom")
    ax_t.text(12.08, 2.4, "12 Mbps: tổng 2 nhánh", color="#B91C1C", fontsize=8, rotation=90, va="bottom")
    ax_t.set_ylabel("Thông lượng nhận (Mbps)", fontsize=10)
    ax_t.set_title("A. Thông lượng theo tải", fontsize=11, fontweight="bold", loc="left")
    ax_t.legend(fontsize=8.2, loc="upper left", framealpha=0.95)
    ax_l.set_ylabel("Tỷ lệ mất gói (%)", fontsize=10)
    ax_l.set_title("B. Mất gói theo tải", fontsize=11, fontweight="bold", loc="left")
    ax_d.set_ylabel("Trễ trung bình đầu cuối (ms)", fontsize=10)
    ax_d.set_title("C. Trễ theo tải", fontsize=11, fontweight="bold", loc="left")

    fig.suptitle("Biểu đồ 2. Độ nhạy tải của 4 cách chọn đường (mô hình Python TV2)", fontsize=13,
                 fontweight="bold", y=0.96)
    fig.text(0.5, 0.88, f"Điểm = trung bình {n_seeds} seed, thanh sai số = khoảng tin cậy 95%. Mạng: nhánh trên 10 Mbps, nhánh dưới 2 Mbps.",
             ha="center", fontsize=9.2, color="#475569")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=300)
    print("Saved", args.out)


if __name__ == "__main__":
    main()
