#!/usr/bin/env python3
"""TV4 - Biểu đồ 3 (bản Python): trễ trong hệ thống T và xác suất rớt gói P_B theo rho, M/M/1/K.

Đường liền = giải tích M/M/1/K (mu = 1250 gói/s như mô hình TV2: 10 Mbps, gói 8000 bit).
Chấm + thanh sai số = trung bình và độ lệch chuẩn giữa các seed, đọc từ results/tv4_batch/mm1k_py.csv
(tạo bằng scripts/batch_mm1k_tv4.py). K = số gói tối đa trong hệ thống (gồm gói đang phục vụ).
T = Wq + 1/mu (mô phỏng của TV2 đo trễ cả thời gian phục vụ).
Chạy: python scripts/plot_tv4_mm1k_py.py   ->  report/figures/tv4_fig3_mm1k_tv2.png
"""
import csv, statistics
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "results" / "tv4_batch" / "mm1k_py.csv"
OUT = ROOT / "report" / "figures" / "tv4_fig3_mm1k_tv2.png"
MU = 1250.0
COLORS = {10: "#1D4ED8", 20: "#D97706", 50: "#0F766E"}


def theory(rho, k, mu=MU):
    lam = rho * mu
    if abs(rho - 1) < 1e-9:
        pk, n = 1 / (k + 1), k / 2
    else:
        d = 1 - rho ** (k + 1)
        pk = (1 - rho) * rho ** k / d
        n = rho / (1 - rho) - (k + 1) * rho ** (k + 1) / d
    return 1000 * n / (lam * (1 - pk)), pk  # T (ms), P_B


def main():
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    data = {}
    with CSV_PATH.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            data.setdefault((int(r["K"]), float(r["rho"])), []).append((float(r["avg_delay_ms"]), float(r["loss_rate"])))
    ks = sorted({k for k, _ in data})
    grid = np.linspace(0.2, 1.2, 201)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=300)
    fig.subplots_adjust(top=0.83, wspace=0.24, bottom=0.14)
    for k in ks:
        c = COLORS.get(k, "#475569")
        a1.plot(grid, [theory(r, k)[0] for r in grid], color=c, lw=2, label=f"Giải tích, K = {k}")
        a2.plot(grid, [theory(r, k)[1] for r in grid], color=c, lw=2, label=f"Giải tích, K = {k}")
        rhos = sorted(r for kk, r in data if kk == k)
        m = [statistics.mean(x[0] for x in data[(k, r)]) for r in rhos]
        s = [statistics.stdev(x[0] for x in data[(k, r)]) if len(data[(k, r)]) > 1 else 0 for r in rhos]
        p = [statistics.mean(x[1] for x in data[(k, r)]) for r in rhos]
        a1.errorbar(rhos, m, yerr=s, fmt="o", color=c, ms=5, capsize=3, label=f"Mô phỏng, K = {k}")
        a2.plot(rhos, [max(v, 1e-12) for v in p], "o", color=c, ms=5, label=f"Mô phỏng, K = {k}")
    for ax in (a1, a2):
        ax.axvline(1.0, color="#DC2626", ls="--", lw=1.3)
        ax.set_xlabel("Hệ số tải ρ = λ/μ", fontsize=10); ax.set_xlim(0.2, 1.2)
        ax.grid(True, ls=":", alpha=.55)
    a1.legend(fontsize=8, loc="upper left", framealpha=.95)
    a2.legend(fontsize=8, loc="lower right", framealpha=.95)
    a1.set_ylabel("Thời gian trong hệ thống T = Wq + 1/μ (ms)", fontsize=10)
    a1.set_title("A. Trễ T theo ρ", fontsize=11, fontweight="bold", loc="left")
    a2.set_yscale("log"); a2.set_ylim(1e-4, 1)
    a2.set_ylabel("Xác suất rớt gói P_B (thang log)", fontsize=10)
    a2.set_title("B. Xác suất rớt gói P_B theo ρ", fontsize=11, fontweight="bold", loc="left")
    fig.suptitle("Biểu đồ 3. Hàng đợi hữu hạn M/M/1/K: giải tích và mô phỏng (mô hình TV2)", fontsize=13, fontweight="bold", y=0.97)
    n = len(next(iter(data.values())))
    fig.text(0.5, 0.90, f"Đường liền: giải tích. Chấm: trung bình {n} seed, thanh sai số = độ lệch chuẩn. "
             "P_B mô phỏng bằng 0 không hiện trên thang log.", ha="center", fontsize=9, color="#475569")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=300); print("Saved", OUT)

    print("rho K  T_sim  T_lt  err%  PB_sim  PB_lt")
    for k in ks:
        for r in sorted(rr for kk, rr in data if kk == k):
            t, pb = theory(r, k)
            ts = statistics.mean(x[0] for x in data[(k, r)]); ps = statistics.mean(x[1] for x in data[(k, r)])
            print(f"{r:.1f} {k:2d} {ts:7.3f} {t:7.3f} {abs(ts-t)/t*100:5.1f} {ps:.4f} {pb:.4f}")


if __name__ == "__main__":
    main()
