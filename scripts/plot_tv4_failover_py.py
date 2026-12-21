#!/usr/bin/env python3
"""TV4 - Biểu đồ đứt link (mô hình Python của TV2): thông lượng, mất gói và trễ theo thời gian quanh t = 10 s.

Đọc tv2_python/outputs/timeseries_fail.csv (rho = 0.65, bin 0.1 s, 4 thuật toán, độ trễ cập nhật mặt điều khiển 50 ms).
Đầu ra: report/figures/tv4_fig1b_failover_tv2.png (300 DPI)

Chạy:  python scripts/plot_tv4_failover_py.py
"""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "tv2_python" / "outputs" / "timeseries_fail.csv"
DEFAULT_OUT = ROOT / "report" / "figures" / "tv4_fig1b_failover_tv2.png"

T_FAIL = 10.0
OFFERED_MBPS = 0.65 * 12.0   # rho x tổng dung lượng 2 nhánh (10 + 2 Mbps)
LOWER_CAP_MBPS = 2.0         # nhánh dưới còn lại sau khi đứt n1-n3
ALGOS = [
    ("dijkstra", "Dijkstra (1 đường)", "#64748B", "-"),
    ("ecmp", "ECMP (chia đều)", "#D97706", "-"),
    ("wcmp", "WCMP (chia theo trọng số)", "#1D4ED8", "-"),
    ("queue_aware", "Queue-aware (trọng số động)", "#0F766E", "--"),
]


def load(path: Path):
    data = {a[0]: {"t": [], "thr": [], "drop": [], "delay": []} for a in ALGOS}
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d = data[r["algo"]]
            d["t"].append(float(r["time_bin"]))
            d["thr"].append(float(r["throughput_bin_mbps"]))
            d["drop"].append(int(r["drop_bin"]))
            d["delay"].append(float(r["avg_delay_bin_ms"]))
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

    fig, axes = plt.subplots(3, 1, figsize=(11.5, 10), sharex=True, dpi=300)
    fig.subplots_adjust(hspace=0.22, top=0.91, bottom=0.07, left=0.08, right=0.97)
    lo, hi = 8.0, 14.0
    for ax, key, ylabel in zip(axes, ("thr", "drop", "delay"),
                               ("Thông lượng nhận (Mbps)", "Gói bị rớt mỗi 0.1 s", "Trễ trung bình (ms)")):
        for algo, label, color, ls in ALGOS:
            d = data[algo]
            xs = [t for t in d["t"] if lo <= t <= hi]
            ys = [v for t, v in zip(d["t"], d[key]) if lo <= t <= hi]
            ax.plot(xs, ys, color=color, linestyle=ls, linewidth=1.9, label=label)
        ax.axvline(T_FAIL, color="#DC2626", linestyle="--", linewidth=1.5)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.grid(True, linestyle=":", alpha=0.55)
        ax.set_xlim(lo, hi)

    a0 = axes[0]
    a0.axhline(OFFERED_MBPS, color="#94A3B8", linestyle=":", linewidth=1.5)
    a0.text(hi - 0.05, OFFERED_MBPS + 0.15, "Tải đưa vào 7,8 Mbps (ρ = 0,65)", ha="right", fontsize=8.6, color="#475569")
    a0.axhline(LOWER_CAP_MBPS, color="#94A3B8", linestyle=":", linewidth=1.5)
    a0.text(lo + 0.05, LOWER_CAP_MBPS - 1.1, "Dung lượng nhánh dưới còn lại: 2 Mbps", ha="left", fontsize=8.6, color="#475569")
    a0.text(T_FAIL + 0.04, 9.4, "Ngắt n1–n3 (t = 10 s)", color="#B91C1C", fontsize=9, fontweight="bold")
    a0.set_ylim(0, 10.2)
    a0.legend(fontsize=8.5, loc="center left", bbox_to_anchor=(0.01, 0.62), framealpha=0.95)
    axes[0].set_title("A. Thông lượng: cả 4 thuật toán rơi về ~2 Mbps, bằng dung lượng nhánh dưới", fontsize=10.5,
                      fontweight="bold", loc="left")
    axes[1].set_title("B. Gói rớt: đỉnh ngắn lúc phát hiện lỗi, sau đó rớt kéo dài vì quá tải nhánh dưới", fontsize=10.5,
                      fontweight="bold", loc="left")
    axes[2].set_title("C. Trễ: hàng đợi nhánh dưới đầy nên trễ tăng vọt", fontsize=10.5, fontweight="bold", loc="left")
    axes[2].set_xlabel("Thời gian mô phỏng (s)", fontsize=10)

    fig.suptitle("Biểu đồ 1b. Đứt liên kết n1–n3 (mô hình Python TV2, độ trễ mặt điều khiển 50 ms)",
                 fontsize=13, fontweight="bold", y=0.975)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=300)
    print("Saved", args.out)


if __name__ == "__main__":
    main()
