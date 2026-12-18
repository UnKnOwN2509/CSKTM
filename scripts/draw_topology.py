#!/usr/bin/env python3
"""Vẽ sơ đồ Topology 5 nút hai nhánh bất đối xứng cho báo cáo TV1."""
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def draw_topology(output_path: Path) -> None:
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(12.2, 6.6), dpi=300)
    ax.set_xlim(0.0, 11.7)
    ax.set_ylim(0.0, 6.35)
    ax.axis("off")

    # Tiêu đề sơ đồ
    ax.text(
        5.85,
        6.02,
        "Sơ đồ cấu trúc mạng 05 nút hai nhánh bất đối xứng (ns-3.47 – routing_lab.cc)",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#14213D",
    )
    ax.text(
        5.85,
        5.68,
        "Nhánh trên n0–n1–n3 trễ thấp (4 ms lõi) vs Nhánh dự phòng n0–n2–n3 trễ cao (16 ms lõi)  |  Đích: 10.2.5.2:9000",
        ha="center",
        va="center",
        fontsize=9.5,
        color="#475569",
    )

    nodes = {
        "n0": (1.00, 2.95, "n0\nNguồn phát\n(1 Mbps UDP / TCP)", "#1D4ED8", "#DBEAFE"),
        "n1": (4.40, 4.45, "n1\nRouter nhánh trên", "#0369A1", "#E0F2FE"),
        "n2": (4.40, 1.45, "n2\nRouter nhánh dưới", "#0F766E", "#CCFBF1"),
        "n3": (7.80, 2.95, "n3\nRouter hợp lưu", "#334155", "#E2E8F0"),
        "n4": (10.60, 2.95, "n4\nĐích (Sink)\n10.2.5.2:9000", "#7C2D12", "#FFEDD5"),
    }

    def draw_link(p1, p2, color, lw=2.8, ls="-"):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, linewidth=lw, linestyle=ls, zorder=1)

    p0 = nodes["n0"][:2]
    p1 = nodes["n1"][:2]
    p2 = nodes["n2"][:2]
    p3 = nodes["n3"][:2]
    p4 = nodes["n4"][:2]

    draw_link(p0, p1, "#1D4ED8", lw=2.8, ls="-")
    draw_link(p1, p3, "#DC2626", lw=2.6, ls="--")
    draw_link(p0, p2, "#0F766E", lw=2.8, ls="-")
    draw_link(p2, p3, "#0F766E", lw=2.8, ls="-")
    draw_link(p3, p4, "#334155", lw=3.0, ls="-")

    # Đánh dấu sự cố đứt liên kết tại giữa n1-n3
    fx, fy = (p1[0] + p3[0]) / 2.0, (p1[1] + p3[1]) / 2.0
    ax.scatter([fx], [fy], marker="x", s=260, linewidths=3.6, color="#B91C1C", zorder=4)
    ax.annotate(
        "Sự cố ngắt liên kết (SetDown)\ntại t = 10 s (khi --fail=true)",
        xy=(fx + 0.05, fy + 0.06),
        xytext=(7.45, 4.78),
        ha="left",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        color="#991B1B",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEE2E2", edgecolor="#DC2626", lw=1.2),
        arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.5, connectionstyle="arc3,rad=-0.18"),
        zorder=5,
    )

    def label_box(x, y, text, fg="#0F172A", bg="#FFFFFF", ec="#CBD5E1"):
        ax.text(
            x,
            y,
            text,
            ha="center",
            va="center",
            fontsize=8.2,
            color=fg,
            bbox=dict(boxstyle="round,pad=0.30", facecolor=bg, edgecolor=ec, lw=1.0, alpha=0.98),
            zorder=3,
        )

    # Nhãn thông số liên kết đặt tách khỏi dây nối và các nút
    label_box(2.32, 4.30, "10.2.1.0/24\n10 Mbps | 2 ms\ncost = upperCost (1)", fg="#1E3A8A", ec="#93C5FD")
    label_box(5.72, 2.88, "10.2.2.0/24\n10 Mbps | 2 ms\ncost = upperCost (1)", fg="#991B1B", bg="#FFF5F5", ec="#FCA5A5")
    label_box(2.32, 1.56, "10.2.3.0/24\n10 Mbps | 8 ms\ncost = lowerCost (1,3,5)", fg="#115E59", ec="#5EEAD4")
    label_box(6.48, 1.56, "10.2.4.0/24\n10 Mbps | 8 ms\ncost = lowerCost (1,3,5)", fg="#115E59", ec="#5EEAD4")
    label_box(9.20, 3.75, "10.2.5.0/24\n10 Mbps | 1 ms\ncost = 1 (Truy nhập)", fg="#1E293B", ec="#94A3B8")

    # Nhãn địa chỉ IP đặt gọn ngay trên phần dây trống giữa các nút
    def ip_tag(pa, pb, frac, text, dy=0.0):
        x = pa[0] + frac * (pb[0] - pa[0])
        y = pa[1] + frac * (pb[1] - pa[1]) + dy
        ax.text(
            x,
            y,
            text,
            ha="center",
            va="center",
            fontsize=7.4,
            color="#1E293B",
            fontweight="semibold",
            bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="#E2E8F0", lw=0.7),
            zorder=3,
        )

    ip_tag(p0, p1, 0.29, "10.2.1.1")
    ip_tag(p0, p1, 0.72, "10.2.1.2")
    ip_tag(p1, p3, 0.27, "10.2.2.1")
    ip_tag(p1, p3, 0.74, "10.2.2.2")
    ip_tag(p0, p2, 0.29, "10.2.3.1")
    ip_tag(p0, p2, 0.72, "10.2.3.2")
    ip_tag(p2, p3, 0.28, "10.2.4.1")
    ip_tag(p2, p3, 0.71, "10.2.4.2")
    ip_tag(p3, p4, 0.36, "10.2.5.1", dy=-0.26)
    ip_tag(p3, p4, 0.64, "10.2.5.2", dy=-0.26)

    # Vẽ các nút
    for name, (x, y, label, ec, fc) in nodes.items():
        box = patches.FancyBboxPatch(
            (x - 0.65, y - 0.40),
            1.30,
            0.80,
            boxstyle="round,pad=0.05,rounding_size=0.14",
            linewidth=2.0,
            edgecolor=ec,
            facecolor=fc,
            zorder=4,
        )
        ax.add_patch(box)
        ax.text(x, y, label, ha="center", va="center", fontsize=8.4, fontweight="bold", color="#0F172A", zorder=5)

    # Chú thích luồng định tuyến ở phía dưới (dùng ký tự → chuẩn Unicode có trong Segoe UI)
    footer = (
        "Nguyên tắc định tuyến mặc định (upperCost = 1, lowerCost = 3):\n"
        "• Trước sự cố (t < 10 s): tổng cost nhánh trên = 2 < nhánh dưới = 6  →  đi theo n0 → n1 → n3 → n4 (next-hop 10.2.1.2)\n"
        "• Sau sự cố (t ≥ 10 s): n1–n3 ngắt, tái hội tụ bảng định tuyến  →  chuyển sang n0 → n2 → n3 → n4 (next-hop 10.2.3.2)\n"
        "• Khi upperCost = lowerCost = 1 và --ecmp=true: bật chia tải đồng chi phí (ECMP) qua cả hai nhánh."
    )
    ax.text(
        5.85,
        0.52,
        footer,
        ha="center",
        va="center",
        fontsize=8.2,
        color="#1E293B",
        linespacing=1.42,
        bbox=dict(boxstyle="round,pad=0.40", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=1.0),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out = root / "report" / "figures" / "topology_5nodes.png"
    draw_topology(out)
    print(f"Saved topology figure to: {out}")
