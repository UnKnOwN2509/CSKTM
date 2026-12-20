#!/usr/bin/env python3
"""TV4 - Biểu đồ 3: thời gian chờ trung bình Wq và xác suất rớt gói P_B theo hệ số tải rho (M/M/1/K).

- Đường liền  = công thức giải tích M/M/1/K (tính trong script này).
- Chấm + thanh sai số = kết quả mô phỏng của TV3 đọc từ results/tv3_queuing/mm1k_comparison.csv
  (cột: K, rho, sim_Wq_ms, sd_Wq_ms, theory_Wq_ms, sim_PB, theory_PB).
- Nếu chưa có file CSV, script chỉ vẽ phần giải tích và ghi chú rõ trên hình (dùng để xem trước).

Quy ước: K = số gói tối đa trong HỆ THỐNG (gồm gói đang phục vụ); mu = 1000 gói/s như mm1.py.
Wq = Lq / lambda_hieu_dung, lambda_hieu_dung = lambda * (1 - P_B).

Chạy:  python scripts/plot_tv4_mm1k.py
Đầu ra: report/figures/tv4_fig3_mm1k.png (300 DPI)
"""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "results" / "tv3_queuing" / "mm1k_comparison.csv"
OUT = ROOT / "report" / "figures" / "tv4_fig3_mm1k.png"

MU = 1000.0  # gói/s, trùng mm1.py (thời gian phục vụ trung bình 1 ms)
K_LIST = [10, 20, 50]
COLORS = {10: "#1D4ED8", 20: "#D97706", 50: "#0F766E"}


def theory(rho: float, k: int, mu: float = MU) -> tuple[float, float]:
    """Trả về (Wq_ms, P_B) của M/M/1/K."""
    lam = rho * mu
    if abs(rho - 1.0) < 1e-9:
        p_k, length, p0 = 1.0 / (k + 1), k / 2.0, 1.0 / (k + 1)
    else:
        d = 1.0 - rho ** (k + 1)
        p0 = (1.0 - rho) / d
        p_k = (1.0 - rho) * rho**k / d
        length = rho / (1.0 - rho) - (k + 1) * rho ** (k + 1) / d
    lq = length - (1.0 - p0)
    return 1000.0 * lq / (lam * (1.0 - p_k)), p_k


def load_sim(path: Path) -> dict[int, list[dict]]:
    data: dict[int, list[dict]] = {}
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            k = int(float(row["K"]))
            data.setdefault(k, []).append({c: float(row[c]) for c in row if c != "K"})
    for k in data:
        data[k].sort(key=lambda r: r["rho"])
    return data


def main() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    sim = load_sim(CSV_PATH) if CSV_PATH.exists() else {}
    ks = sorted(sim) if sim else K_LIST
    rho_grid = np.linspace(0.2, 1.2, 201)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=300)
    fig.subplots_adjust(top=0.83, wspace=0.24, bottom=0.14)

    for k in ks:
        color = COLORS.get(k, "#475569")
        wq = [theory(r, k)[0] for r in rho_grid]
        pb = [theory(r, k)[1] for r in rho_grid]
        ax1.plot(rho_grid, wq, color=color, linewidth=2, label=f"Giải tích, K = {k}")
        ax2.plot(rho_grid, pb, color=color, linewidth=2, label=f"Giải tích, K = {k}")
        if k in sim:
            rows = sim[k]
            ax1.errorbar([r["rho"] for r in rows], [r["sim_Wq_ms"] for r in rows],
                         yerr=[r.get("sd_Wq_ms", 0.0) for r in rows], fmt="o", color=color,
                         markersize=5, capsize=3, label=f"Mô phỏng, K = {k}")
            ax2.plot([r["rho"] for r in rows], [max(r["sim_PB"], 1e-12) for r in rows], "o",
                     color=color, markersize=5, label=f"Mô phỏng, K = {k}")

    for ax in (ax1, ax2):
        ax.axvline(1.0, color="#DC2626", linestyle="--", linewidth=1.3)
        ax.set_xlabel("Hệ số tải ρ = λ/μ", fontsize=10)
        ax.set_xlim(0.2, 1.2)
        ax.grid(True, linestyle=":", alpha=0.55)
        ax.legend(fontsize=8.2, loc="upper left" if ax is ax1 else "lower right", framealpha=0.95)

    ax1.set_ylabel("Thời gian chờ trung bình Wq (ms)", fontsize=10)
    ax1.set_title("A. Độ trễ xếp hàng Wq theo ρ", fontsize=11, fontweight="bold", loc="left")
    ax1.text(1.01, ax1.get_ylim()[1] * 0.04, "ρ = 1", color="#B91C1C", fontsize=8.5)

    ax2.set_yscale("log")
    ax2.set_ylim(1e-5, 1)  # giá trị P_B = 0 của mô phỏng không hiện được trên thang log
    ax2.set_ylabel("Xác suất rớt gói P_B (thang log)", fontsize=10)
    ax2.set_title("B. Xác suất rớt gói P_B theo ρ", fontsize=11, fontweight="bold", loc="left")

    fig.suptitle("Biểu đồ 3. Hàng đợi hữu hạn M/M/1/K: Wq và P_B theo hệ số tải ρ", fontsize=13,
                 fontweight="bold", y=0.97)
    if sim:
        sub = "Đường liền: công thức giải tích. Chấm: mô phỏng (TV3), thanh sai số = độ lệch chuẩn giữa các lần chạy."
    else:
        sub = "CHƯA CÓ DỮ LIỆU MÔ PHỎNG (results/tv3_queuing/mm1k_comparison.csv) – bản xem trước chỉ gồm đường giải tích."
    fig.text(0.5, 0.90, sub, ha="center", fontsize=9, color="#B91C1C" if not sim else "#475569")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=300)
    print("Saved", OUT, "(có dữ liệu mô phỏng)" if sim else "(chỉ giải tích)")


if __name__ == "__main__":
    sys.exit(main())
