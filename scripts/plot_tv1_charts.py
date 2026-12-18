#!/usr/bin/env python3
"""Vẽ 02 biểu đồ phân giải cao (300 DPI) từ dữ liệu thật của TV1 trong results/tv1_baseline/."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def configure_style() -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def load_goodput_csv(path: Path) -> tuple[list[float], list[float]]:
    ts, vals = [], []
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ts.append(float(row["time_s"]))
            vals.append(float(row["goodput_Mbps"]))
    return ts, vals


def load_summary_csv(path: Path) -> dict[str, dict]:
    out = {}
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["scenario"]] = row
    return out


def plot_goodput_failover(data_dir: Path, out_path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 7.8), dpi=300)
    fig.subplots_adjust(hspace=0.34)

    # Panel A: Toàn phiên 0-22 s (chu kỳ 1.0 s)
    series_a = [
        ("lc3_nofail", "lc3_nofail (upper=1, lower=3, không ngắt)", "#64748B", "--", "none", 1.8, 2),
        ("lc3_fail", "lc3_fail (upper=1, lower=3, ngắt n1–n3 lúc 10 s)", "#1D4ED8", "-", "o", 2.2, 4),
        ("lc1_ecmp_fail", "lc1_ecmp_fail (upper=1, lower=1, ECMP=true)", "#D97706", "-", "s", 1.9, 3),
        ("uc3_lc1_fail", "uc3_lc1_fail (upper=3, lower=1, ưu tiên nhánh dưới)", "#0F766E", "-", "^", 1.9, 3),
    ]
    for sc, label, color, ls, marker, lw, z in series_a:
        ts, vals = load_goodput_csv(data_dir / f"{sc}-goodput.csv")
        ax1.plot(ts, vals, label=label, color=color, linestyle=ls, marker=marker, markersize=4.2, linewidth=lw, zorder=z)

    ax1.axvline(10.0, color="#DC2626", linestyle="--", linewidth=1.6, zorder=2)
    ax1.text(10.18, 1.09, "Sự cố ngắt n1–n3 (t = 10 s)", color="#B91C1C", fontsize=8.8, fontweight="bold", va="center")

    ax1.annotate(
        "uc3_lc1_fail (t = 2 s): 0.9760 Mbps\n(nhánh dưới trễ 17 ms nên 2 gói đến trễ hơn)",
        xy=(2.0, 0.976),
        xytext=(2.6, 0.50),
        fontsize=8.3,
        color="#0F766E",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#F0FDFA", edgecolor="#5EEAD4"),
        arrowprops=dict(arrowstyle="->", color="#0F766E", lw=1.2),
    )
    ax1.annotate(
        "lc3_fail (t = 11 s): 0.9840 Mbps\n(thiếu 2 gói do bước nhảy trễ +12 ms)",
        xy=(11.0, 0.984),
        xytext=(11.7, 0.54),
        fontsize=8.3,
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#EFF6FF", edgecolor="#93C5FD"),
        arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.2),
    )
    ax1.annotate(
        "t = 22 s: 0.0160 Mbps (2 gói cuối\ndịch pha sau khi đổi sang nhánh dưới)",
        xy=(22.0, 0.016),
        xytext=(15.4, 0.22),
        fontsize=8.3,
        color="#334155",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#F8FAFC", edgecolor="#CBD5E1"),
        arrowprops=dict(arrowstyle="->", color="#475569", lw=1.2),
    )

    ax1.set_title("A. Diễn biến Goodput toàn phiên (0–22 s, chu kỳ lấy mẫu Δt = 1.0 s)", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax1.set_xlabel("Thời gian mô phỏng (s)", fontsize=9.8)
    ax1.set_ylabel("Goodput (Mbps)", fontsize=9.8)
    ax1.set_xlim(0.5, 22.5)
    ax1.set_ylim(-0.06, 1.18)
    ax1.set_xticks(range(1, 23))
    ax1.grid(True, linestyle=":", alpha=0.55)
    ax1.legend(loc="lower left", fontsize=8.4, framealpha=0.95)

    # Panel B: Zoom 9.0 - 11.5 s (chu kỳ 0.1 s)
    series_b = [
        ("lc3_fail_fine01s", "lc3_fail_fine01s (nhánh trên → nhánh dưới tại 10 s)", "#1D4ED8", "-", "o", 2.2, 4),
        ("lc1_ecmp_fail_fine01s", "lc1_ecmp_fail_fine01s (ECMP 2 nhánh → nhánh dưới)", "#D97706", "-", "s", 1.8, 3),
        ("uc3_lc1_fail_fine01s", "uc3_lc1_fail_fine01s (ưu tiên nhánh dưới từ đầu)", "#0F766E", "--", "^", 1.8, 3),
    ]
    ax2.axhspan(0.96, 1.04, color="#E2E8F0", alpha=0.55, zorder=1, label="Vùng lượng tử ổn định (12–13 gói / 0.1 s)")

    for sc, label, color, ls, marker, lw, z in series_b:
        ts, vals = load_goodput_csv(data_dir / f"{sc}-goodput.csv")
        sub = [(t, v) for t, v in zip(ts, vals) if 9.0 - 1e-6 <= t <= 11.5 + 1e-6]
        ax2.plot(
            [p[0] for p in sub],
            [p[1] for p in sub],
            label=label,
            color=color,
            linestyle=ls,
            marker=marker,
            markersize=4.5,
            linewidth=lw,
            zorder=z,
        )

    ax2.axvline(10.0, color="#DC2626", linestyle="--", linewidth=1.6, zorder=2)
    ax2.text(10.03, 1.075, "Ngắt n1–n3 (t = 10.0 s)", color="#B91C1C", fontsize=8.8, fontweight="bold", va="center")

    ax2.annotate(
        "t = 10.1 s: sụt ngắn xuống 0.8800 Mbps (11 gói)\ndo nhảy trễ +12 ms khi đổi nhánh; hồi phục ngay tại 10.2 s",
        xy=(10.1, 0.88),
        xytext=(10.35, 0.848),
        fontsize=8.4,
        fontweight="semibold",
        color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#EFF6FF", edgecolor="#3B82F6"),
        arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.3),
        zorder=5,
    )

    ax2.set_title("B. Phóng đại vùng hội tụ quanh sự cố (9.0–11.5 s, chu kỳ lấy mẫu mịn Δt = 0.1 s)", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax2.set_xlabel("Thời gian mô phỏng (s)", fontsize=9.8)
    ax2.set_ylabel("Goodput (Mbps)", fontsize=9.8)
    ax2.set_xlim(8.95, 11.55)
    ax2.set_ylim(0.82, 1.11)
    ax2.grid(True, linestyle=":", alpha=0.55)
    ax2.legend(loc="lower left", fontsize=8.2, framealpha=0.95)

    fig.suptitle(
        "Diễn biến Goodput khi chuyển hướng định tuyến và ngắt liên kết n1–n3 lúc t = 10 s (ns-3.47 – TV1)",
        fontsize=13.0,
        fontweight="bold",
        color="#0F172A",
        y=0.985,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_routing_summary(data_dir: Path, out_path: Path) -> None:
    summary = load_summary_csv(data_dir / "summary_tv1_baseline.csv")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 7.2), dpi=300, gridspec_kw={"height_ratios": [1.0, 1.15]})
    fig.subplots_adjust(hspace=0.38)

    # Panel A: Timeline chọn đường theo thời gian
    timelines = [
        ("uc3_lc1_fail\n(upper=3, lower=1)", [(0, 22, "#0F766E", "Nhánh dưới cố định: 10.2.3.2 (17 ms) – miễn nhiễm sự cố")]),
        (
            "lc1_ecmp_fail\n(upper=1, lower=1, ECMP)",
            [
                (0, 10, "#D97706", "ECMP 2 nhánh (10.2.1.2 | 10.2.3.2)"),
                (10, 12, "#0F766E", "Hội tụ nhánh dưới: 10.2.3.2 (17 ms)"),
            ],
        ),
        (
            "lc3_fail / lc5_fail\n(upper=1, lower=3 hoặc 5)",
            [
                (0, 10, "#2563EB", "Nhánh trên: 10.2.1.2 (5 ms)"),
                (10, 12, "#0F766E", "Tái hội tụ → nhánh dưới: 10.2.3.2 (17 ms)"),
            ],
        ),
        ("lc3_nofail\n(upper=1, lower=3, no fail)", [(0, 22, "#1D4ED8", "Nhánh trên liên tục: n0→n1→n3→n4 | next-hop 10.2.1.2 (5 ms)")]),
    ]

    for idx, (ylabel, segments) in enumerate(timelines):
        y_center = idx * 10 + 5
        for start, dur, color, text in segments:
            ax1.broken_barh([(start, dur)], (y_center - 3.1, 6.2), facecolors=color, edgecolors="#FFFFFF", linewidth=1.2, alpha=0.92)
            ax1.text(
                start + dur / 2.0,
                y_center,
                text,
                ha="center",
                va="center",
                color="#FFFFFF",
                fontsize=8.1,
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.18", facecolor=color, edgecolor="none", alpha=0.96),
                zorder=6,
            )

    ax1.axvline(10.0, color="#DC2626", linestyle="--", linewidth=2.0, zorder=5)
    ax1.text(10.15, 39.2, "t = 10 s: SetDown(n1–n3) + RecomputeRoutingTables()", color="#B91C1C", fontsize=8.7, fontweight="bold")
    ax1.set_yticks([5, 15, 25, 35])
    ax1.set_yticklabels([t[0] for t in timelines], fontsize=8.8)
    ax1.set_xlim(0, 22)
    ax1.set_ylim(0, 42)
    ax1.set_xlabel("Thời gian mô phỏng (s)", fontsize=9.8)
    ax1.set_title("A. Trạng thái chọn tuyến tại Node 0 trước (t = 2 s) và sau sự cố (t = 11 s)", fontsize=11.3, fontweight="bold", loc="left", pad=8)
    ax1.grid(axis="x", linestyle=":", alpha=0.55)

    # Panel B: Bar chart min_around_10s_Mbps
    ordered = [
        ("lc3_fail_fine01s", "lc3_fail (Δt = 0.1 s)", "#1D4ED8"),
        ("lc1_ecmp_fail_fine01s", "lc1_ecmp_fail (Δt = 0.1 s)", "#D97706"),
        ("uc3_lc1_fail_fine01s", "uc3_lc1_fail (Δt = 0.1 s)", "#0F766E"),
        ("lc3_fail", "lc3_fail (Δt = 1.0 s)", "#3B82F6"),
        ("lc1_ecmp_fail", "lc1_ecmp_fail (Δt = 1.0 s)", "#F59E0B"),
        ("uc3_lc1_fail", "uc3_lc1_fail (Δt = 1.0 s)", "#14B8A6"),
        ("lc3_nofail", "lc3_nofail (Δt = 1.0 s)", "#64748B"),
    ]

    labels = [x[1] for x in ordered]
    vals = [float(summary[x[0]]["min_around_10s_Mbps"]) for x in ordered]
    colors = [x[2] for x in ordered]
    y_pos = list(range(len(ordered)))

    bars = ax2.barh(y_pos, vals, color=colors, height=0.62, edgecolor="#0F172A", linewidth=0.6, alpha=0.92)
    ax2.axvline(1.0, color="#475569", linestyle=":", linewidth=1.2)
    for bar, sc_key, val in zip(bars, [x[0] for x in ordered], vals):
        row = summary[sc_key]
        changed = row["route_t2s"] != row["route_t11s"]
        note = "chuyển tuyến" if changed else "giữ nguyên tuyến"
        ax2.text(
            val + 0.004,
            bar.get_y() + bar.get_height() / 2.0,
            f"{val:.4f} Mbps  ({note}; tổng Rx = {int(row['total_rx_bytes']):,} B)",
            va="center",
            ha="left",
            fontsize=8.3,
            color="#0F172A",
            fontweight="semibold",
        )

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(labels, fontsize=8.8)
    ax2.set_xlim(0.80, 1.155)
    ax2.set_xlabel("Goodput nhỏ nhất trong đoạn t từ 10 đến 11 s (Mbps) — trục bắt đầu từ 0.80 Mbps để làm rõ chênh lệch", fontsize=9.4)
    ax2.set_title("B. So sánh mức sụt Goodput tối thiểu quanh thời điểm sự cố (10–11 s)", fontsize=11.3, fontweight="bold", loc="left", pad=8)
    ax2.grid(axis="x", linestyle=":", alpha=0.55)

    fig.suptitle(
        "Tổng hợp hành vi định tuyến và độ ổn định thông lượng theo cấu hình trọng số (TV1)",
        fontsize=13.0,
        fontweight="bold",
        color="#0F172A",
        y=0.985,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    configure_style()
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "results" / "tv1_baseline"
    fig_dir = root / "report" / "figures"

    p1 = fig_dir / "tv1_goodput_failover.png"
    p2 = fig_dir / "tv1_routing_summary.png"
    plot_goodput_failover(data_dir, p1)
    plot_routing_summary(data_dir, p2)
    print(f"Saved charts:\n- {p1}\n- {p2}")
