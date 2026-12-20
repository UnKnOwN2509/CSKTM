#!/usr/bin/env python3
"""TV4 - Biểu đồ 1: số gói nhận được theo từng khoảng 0.1 s quanh sự cố ngắt n1-n3 (t = 10 s).

Dữ liệu: results/tv1_baseline/*_fine01s-goodput.csv
Nguồn phát 1 Mbps, gói 1000 byte => 125 gói/s => 12.5 gói / 0.1 s, nên số gói mỗi ô chỉ có thể là
số nguyên (12 hoặc 13). Vì vậy goodput 0.96 / 1.04 Mbps chỉ là hiệu ứng lượng tử hóa, không phải mất gói.
Chỉ khi ô đếm xuống 11 gói mới là dấu hiệu thật của việc đổi đường.

Chạy:  python scripts/plot_tv4_failover.py
Đầu ra: report/figures/tv4_fig1_failover.png (300 DPI)
"""
import csv
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "results" / "tv1_baseline"
OUT = ROOT / "report" / "figures" / "tv4_fig1_failover.png"

PKT_PER_MBPS_PER_BIN = 12.5  # 1 Mbps * 0.1 s / (1000 B * 8)
T_FAIL = 10.0

SCENARIOS = [
    ("lc3_fail_fine01s", "lc3_fail: upper=1, lower=3 (đổi từ nhánh trên sang nhánh dưới)", "#1D4ED8"),
    ("lc1_ecmp_fail_fine01s", "lc1_ecmp_fail: upper=1, lower=1, ECMP (2 nhánh -> còn nhánh dưới)", "#D97706"),
    ("uc3_lc1_fail_fine01s", "uc3_lc1_fail: upper=3, lower=1 (đã dùng nhánh dưới từ đầu)", "#0F766E"),
]


def load_packets(name: str) -> tuple[list[float], list[int]]:
    ts, pk = [], []
    with (DATA / f"{name}-goodput.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ts.append(float(row["time_s"]))
            pk.append(round(float(row["goodput_Mbps"]) * PKT_PER_MBPS_PER_BIN))
    return ts, pk


def main() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, axes = plt.subplots(3, 1, figsize=(11, 8.2), sharex=True, dpi=300)
    fig.subplots_adjust(hspace=0.32, top=0.88, bottom=0.09)

    for ax, (name, label, color) in zip(axes, SCENARIOS):
        ts, pk = load_packets(name)
        sub = [(t, p) for t, p in zip(ts, pk) if 9.0 <= t <= 11.5 + 1e-6]
        x = [s[0] for s in sub]
        y = [s[1] for s in sub]
        ax.axhspan(11.5, 13.5, color="#E2E8F0", alpha=0.5, zorder=1)
        ax.step(x, y, where="mid", color=color, linewidth=1.8, zorder=3)
        ax.plot(x, y, "o", color=color, markersize=4.5, zorder=4)
        # đánh dấu ô bất thường (<12 gói)
        for t, p in sub:
            if p < 12 and t > T_FAIL:
                ax.plot(t, p, "o", color="#DC2626", markersize=9, markerfacecolor="none", markeredgewidth=1.8, zorder=5)
                ax.annotate(
                    f"t = {t:.1f} s: {p} gói (thiếu 1 gói so với mức thường)\nđổi nhánh làm trễ tăng ~12 ms nên 1 gói đến muộn sang ô sau",
                    xy=(t, p), xytext=(t + 0.25, 10.75), fontsize=8.6, color="#B91C1C",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEF2F2", edgecolor="#FCA5A5"),
                    arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.2),
                )
        ax.axvline(T_FAIL, color="#DC2626", linestyle="--", linewidth=1.5, zorder=2)
        ax.set_ylim(10.4, 13.9)
        ax.set_yticks([11, 12, 13])
        ax.set_ylabel("Số gói / 0.1 s", fontsize=9.5)
        ax.set_title(label, fontsize=10, fontweight="bold", loc="left", color=color)
        ax.grid(True, linestyle=":", alpha=0.5)

    axes[0].text(T_FAIL + 0.03, 13.65, "Ngắt n1–n3 (t = 10 s)", color="#B91C1C", fontsize=8.8, fontweight="bold", va="center")
    axes[-1].set_xlabel("Thời gian mô phỏng (s)", fontsize=10)
    axes[-1].set_xlim(9.0, 11.5)
    axes[-1].set_xticks([9 + 0.25 * i for i in range(11)])

    fig.suptitle(
        "Biểu đồ 1. Số gói nhận được mỗi 0.1 s quanh sự cố ngắt liên kết (t = 10 s)",
        fontsize=13, fontweight="bold", y=0.975,
    )
    fig.text(
        0.5, 0.925,
        "Vùng xám = 12–13 gói/ô (nguồn 1 Mbps, gói 1000 B => 12.5 gói/0.1 s). Cả 3 kịch bản đều nhận 2499 gói, giống kịch bản không đứt link.",
        ha="center", fontsize=9, color="#475569",
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=300)
    print("Saved", OUT)


if __name__ == "__main__":
    main()
