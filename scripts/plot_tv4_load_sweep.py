#!/usr/bin/env python3
"""TV4 - Biểu đồ 2: thông lượng (goodput), tỷ lệ mất gói và độ trễ theo tốc độ nguồn 1-12 Mbps, UDP vs TCP.

Đọc results/tv2_sweep/sweep_load_summary.csv do TV2 xuất, cột:
transport, rate_Mbps, queue_packets, tx_packets, rx_packets, loss_rate_pct, goodput_Mbps, mean_delay_ms, queue_drops

Quy ước hình: màu = giao thức (UDP xanh dương, TCP cam); kiểu nét = kích thước hàng đợi (nét liền = nhỏ nhất,
nét đứt = lớn hơn). Đường chấm xám = lý tưởng (goodput = tốc độ nguồn); đường đỏ = nút cổ chai 10 Mbps.

Chạy:  python scripts/plot_tv4_load_sweep.py
       python scripts/plot_tv4_load_sweep.py --csv <file> --out <png> --watermark "DỮ LIỆU GIẢ"   (chỉ để thử)
Đầu ra mặc định: report/figures/tv4_fig2_load_sweep.png (300 DPI)
"""
import argparse
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "results" / "tv2_sweep" / "sweep_load_summary.csv"
DEFAULT_OUT = ROOT / "report" / "figures" / "tv4_fig2_load_sweep.png"
BOTTLENECK_MBPS = 10.0
COLORS = {"udp": "#1D4ED8", "tcp": "#D97706"}
LINESTYLES = ["-", "--", ":", "-."]


def load(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "transport": r["transport"].strip().lower(),
                "rate": float(r["rate_Mbps"]),
                "queue": int(float(r["queue_packets"])),
                "loss": float(r["loss_rate_pct"]),
                "goodput": float(r["goodput_Mbps"]),
                "delay": float(r["mean_delay_ms"]),
            })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--watermark", default="")
    args = ap.parse_args()
    if not args.csv.exists():
        print(f"Chưa có {args.csv}. Chờ TV2 xuất dữ liệu sweep rồi chạy lại.", file=sys.stderr)
        return 1

    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    rows = load(args.csv)
    queues = sorted({r["queue"] for r in rows})
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2), dpi=300)
    fig.subplots_adjust(top=0.80, bottom=0.14, wspace=0.27, left=0.055, right=0.985)
    ax_g, ax_l, ax_d = axes

    for tr in ("udp", "tcp"):
        for qi, q in enumerate(queues):
            sub = sorted((r for r in rows if r["transport"] == tr and r["queue"] == q), key=lambda r: r["rate"])
            if not sub:
                continue
            x = [r["rate"] for r in sub]
            kw = dict(color=COLORS[tr], linestyle=LINESTYLES[qi % 4], marker="o", markersize=4.5, linewidth=1.9,
                      label=f"{tr.upper()}, hàng đợi {q} gói")
            ax_g.plot(x, [r["goodput"] for r in sub], **kw)
            ax_l.plot(x, [r["loss"] for r in sub], **kw)
            ax_d.plot(x, [r["delay"] for r in sub], **kw)

    xs = [r["rate"] for r in rows]
    lo, hi = min(xs), max(xs)
    ax_g.plot([lo, hi], [lo, hi], color="#94A3B8", linestyle=":", linewidth=1.5, label="Lý tưởng (goodput = tốc độ nguồn)")
    for ax in axes:
        ax.axvline(BOTTLENECK_MBPS, color="#DC2626", linestyle="--", linewidth=1.3)
        ax.set_xlabel("Tốc độ nguồn (Mbps)", fontsize=10)
        ax.set_xlim(lo - 0.3, hi + 0.3)
        ax.grid(True, linestyle=":", alpha=0.55)
    ax_g.text(BOTTLENECK_MBPS + 0.1, 0.4, "nút cổ chai 10 Mbps", color="#B91C1C", fontsize=8.5, rotation=90, va="bottom")

    ax_g.set_ylabel("Goodput nhận được (Mbps)", fontsize=10)
    ax_g.set_title("A. Thông lượng theo tải", fontsize=11, fontweight="bold", loc="left")
    ax_l.set_ylabel("Tỷ lệ mất gói (%)", fontsize=10)
    ax_l.set_title("B. Mất gói theo tải", fontsize=11, fontweight="bold", loc="left")
    ax_d.set_ylabel("Độ trễ trung bình (ms)", fontsize=10)
    ax_d.set_title("C. Độ trễ theo tải", fontsize=11, fontweight="bold", loc="left")
    ax_g.legend(fontsize=7.8, loc="upper left", framealpha=0.95)

    fig.suptitle("Biểu đồ 2. Độ nhạy tải: thông lượng, mất gói và độ trễ khi tăng tốc độ nguồn (UDP vs TCP)",
                 fontsize=13, fontweight="bold", y=0.965)
    if args.watermark:
        fig.text(0.5, 0.5, args.watermark, ha="center", va="center", fontsize=42, color="#DC2626", alpha=0.18,
                 rotation=20, fontweight="bold")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=300)
    print("Saved", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
