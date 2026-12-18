#!/usr/bin/env python3
"""Sinh Dashboard HTML tương tác chạy offline hoàn toàn cho phần việc Thành viên 1 (Thành).
Nhúng toàn bộ dữ liệu thật từ results/tv1_baseline/ và kết quả kiểm chứng src/queuing/mm1.py.
"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path


def parse_node0_global_table(tables_path: Path) -> dict[str, list[dict]]:
    text = tables_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"(?=Node:\s*0\b)", text)
    out = {"t2": [], "t11": []}
    for block in blocks:
        if not block.startswith("Node: 0"):
            continue
        m_time = re.search(r"Time:\s*([+-]?\d+(?:\.\d+)?)\s*s", block)
        if not m_time:
            continue
        t_val = float(m_time.group(1))
        n0_part = block.split("Node: 1")[0]
        if "Ipv4GlobalRouting table" not in n0_part:
            continue
        global_sec = n0_part.split("Ipv4GlobalRouting table", 1)[1]
        rows = []
        for line in global_sec.splitlines():
            s = line.strip()
            if not s or s.startswith("Destination"):
                continue
            parts = s.split()
            if len(parts) >= 8:
                rows.append(
                    {
                        "dest": parts[0],
                        "gw": parts[1],
                        "mask": parts[2],
                        "flags": parts[3],
                        "iface": parts[7],
                        "highlight": parts[0] in ("10.2.5.0", "10.2.5.2"),
                    }
                )
        if abs(t_val - 2.0) < 0.2:
            out["t2"] = rows
        elif abs(t_val - 11.0) < 0.2:
            out["t11"] = rows
    return out


def run_mm1_check(mm1_script: Path) -> list[dict]:
    proc = subprocess.run(
        [sys.executable, str(mm1_script), "--n", "20000", "--warmup", "2000", "--reps", "5"],
        capture_output=True,
        text=True,
        check=True,
    )
    rows = []
    for row in csv.DictReader(proc.stdout.splitlines()):
        rows.append(
            {
                "rho": float(row["rho"]),
                "mean_Wq_ms": round(float(row["mean_Wq_ms"]), 4),
                "sd_ms": round(float(row["sd_across_runs_ms"]), 4),
                "theory_Wq_ms": round(float(row["theory_Wq_ms"]), 4),
            }
        )
    return rows


def build_payload(repo_root: Path) -> dict:
    baseline_dir = repo_root / "results" / "tv1_baseline"
    summary_path = baseline_dir / "summary_tv1_baseline.csv"
    mm1_path = repo_root / "src" / "queuing" / "mm1.py"

    scenarios = []
    series_map = {}
    tables_map = {}

    with summary_path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name = row["scenario"]
            sc_obj = {
                "scenario": name,
                "upperCost": int(row["upperCost"]),
                "lowerCost": int(row["lowerCost"]),
                "ecmp": row["ecmp"].lower() == "true",
                "fail": row["fail"].lower() == "true",
                "sampleInterval": float(row["sampleInterval"]),
                "total_rx_bytes": int(row["total_rx_bytes"]),
                "mean_before_10s_Mbps": float(row["mean_before_10s_Mbps"]),
                "min_around_10s_Mbps": float(row["min_around_10s_Mbps"]),
                "mean_after_10s_Mbps": float(row["mean_after_10s_Mbps"]),
                "route_t2s": row["route_t2s"],
                "route_t11s": row["route_t11s"],
            }
            scenarios.append(sc_obj)

            gp_path = baseline_dir / f"{name}-goodput.csv"
            pts = []
            with gp_path.open("r", encoding="utf-8") as gf:
                for gr in csv.DictReader(gf):
                    pts.append([round(float(gr["time_s"]), 4), round(float(gr["goodput_Mbps"]), 4)])
            series_map[name] = pts
            tables_map[name] = parse_node0_global_table(baseline_dir / f"{name}-tables.txt")

    mm1_rows = run_mm1_check(mm1_path)
    return {
        "scenarios": scenarios,
        "series": series_map,
        "tables": tables_map,
        "mm1": mm1_rows,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Dashboard Thành viên 1 (Thành) – CSKTM ns-3.47</title>
<style>
  :root {
    --bg: #f1f5f9;
    --card: #ffffff;
    --text: #0f172a;
    --muted: #475569;
    --border: #cbd5e1;
    --blue: #1d4ed8;
    --blue-soft: #dbeafe;
    --teal: #0f766e;
    --teal-soft: #ccfbf1;
    --amber: #d97706;
    --amber-soft: #fef3c7;
    --red: #dc2626;
    --red-soft: #fee2e2;
    --navy: #1e3a8a;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: "Segoe UI", Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.45;
  }
  .container {
    max-width: 1360px;
    margin: 0 auto;
    padding: 18px 20px 36px;
  }
  header.hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #0f766e 100%);
    color: #fff;
    border-radius: 14px;
    padding: 20px 24px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
    margin-bottom: 16px;
  }
  .hero-top {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
  }
  .hero h1 {
    margin: 0 0 6px;
    font-size: 1.38rem;
    letter-spacing: -0.01em;
  }
  .hero p {
    margin: 0;
    color: #cbd5e1;
    font-size: 0.92rem;
  }
  .badge-group {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    background: rgba(255,255,255,0.14);
    border: 1px solid rgba(255,255,255,0.22);
    color: #fff;
  }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }
  .kpi-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
    box-shadow: 0 2px 8px rgba(15,23,42,0.04);
  }
  .kpi-label { font-size: 0.78rem; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; }
  .kpi-val { font-size: 1.28rem; font-weight: 700; color: var(--navy); margin: 4px 0; }
  .kpi-sub { font-size: 0.80rem; color: var(--muted); }

  .controls-bar {
    position: sticky;
    top: 8px;
    z-index: 20;
    background: rgba(255,255,255,0.96);
    backdrop-filter: blur(8px);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px 16px;
    box-shadow: 0 6px 18px rgba(15,23,42,0.08);
    margin-bottom: 16px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .ctrl-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }
  .preset-btns { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  button, select {
    font-family: inherit;
    font-size: 0.84rem;
    border-radius: 8px;
    border: 1px solid var(--border);
    background: #fff;
    color: var(--text);
    padding: 6px 11px;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  button:hover { background: #f8fafc; border-color: #94a3b8; }
  button.active {
    background: var(--blue);
    color: #fff;
    border-color: var(--blue);
    font-weight: 600;
  }
  button.btn-danger {
    background: var(--red-soft);
    color: #991b1b;
    border-color: #fca5a5;
    font-weight: 600;
  }
  button.btn-primary {
    background: var(--navy);
    color: #fff;
    border-color: var(--navy);
    font-weight: 600;
  }
  .slider-wrap {
    display: flex;
    flex: 1;
    min-width: 280px;
    align-items: center;
    gap: 10px;
  }
  input[type="range"] { flex: 1; accent-color: var(--blue); cursor: pointer; }
  .time-badge {
    min-width: 96px;
    text-align: center;
    font-family: Consolas, monospace;
    font-weight: 700;
    font-size: 0.92rem;
    background: #0f172a;
    color: #38bdf8;
    padding: 5px 10px;
    border-radius: 8px;
  }

  .grid-2 {
    display: grid;
    grid-template-columns: 1.55fr 1fr;
    gap: 14px;
    margin-bottom: 16px;
  }
  .panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    box-shadow: 0 2px 8px rgba(15,23,42,0.04);
    margin-bottom: 16px;
  }
  .grid-2 .panel { margin-bottom: 0; }
  .panel-header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 8px;
  }
  .panel-title {
    font-size: 1.02rem;
    font-weight: 700;
    color: var(--navy);
    margin: 0;
  }
  .panel-sub { font-size: 0.80rem; color: var(--muted); }

  .telemetry-list { display: grid; gap: 9px; }
  .tele-item {
    border: 1px solid #e2e8f0;
    border-radius: 9px;
    padding: 9px 12px;
    background: #f8fafc;
  }
  .tele-k { font-size: 0.76rem; color: var(--muted); font-weight: 600; }
  .tele-v { font-size: 0.96rem; font-weight: 700; margin-top: 2px; }
  .status-ok { color: var(--teal); }
  .status-alert { color: var(--red); }
  .status-ecmp { color: var(--amber); }

  .chart-toolbar {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 10px;
  }
  .chk-group { display: flex; flex-wrap: wrap; gap: 12px; font-size: 0.83rem; }
  .chk-group label { display: inline-flex; align-items: center; gap: 5px; cursor: pointer; font-weight: 600; }
  .dot-swatch { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }

  .chart-wrap { position: relative; width: 100%; }
  .tooltip {
    position: absolute;
    pointer-events: none;
    background: rgba(15, 23, 42, 0.94);
    color: #fff;
    padding: 8px 11px;
    border-radius: 8px;
    font-size: 0.78rem;
    box-shadow: 0 6px 16px rgba(0,0,0,0.22);
    display: none;
    z-index: 15;
    min-width: 175px;
  }

  .tables-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }
  .rt-card {
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    overflow: hidden;
  }
  .rt-head {
    background: #f8fafc;
    padding: 8px 12px;
    font-weight: 700;
    font-size: 0.86rem;
    border-bottom: 1px solid #cbd5e1;
    display: flex;
    justify-content: space-between;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.81rem;
  }
  th, td {
    padding: 6px 8px;
    border-bottom: 1px solid #e2e8f0;
    text-align: left;
  }
  th {
    background: #1e3a8a;
    color: #fff;
    font-weight: 600;
    font-size: 0.78rem;
  }
  .rt-table th { background: #334155; }
  tr.hl-target { background: #dbeafe; font-weight: 700; }
  tr.clickable { cursor: pointer; transition: background 0.12s; }
  tr.clickable:hover { background: #eff6ff; }
  tr.selected-row { background: #dbeafe !important; outline: 2px solid var(--blue); }

  .mono { font-family: Consolas, monospace; }
  .tag {
    display: inline-block;
    padding: 2px 7px;
    border-radius: 6px;
    font-size: 0.74rem;
    font-weight: 700;
  }
  .tag-blue { background: var(--blue-soft); color: #1e3a8a; }
  .tag-teal { background: var(--teal-soft); color: #115e59; }
  .tag-amber { background: var(--amber-soft); color: #92400e; }
  .tag-red { background: var(--red-soft); color: #991b1b; }

  .bottom-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }
  .bar-bg {
    width: 100%;
    height: 8px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 3px;
  }
  .bar-fill { height: 100%; background: var(--blue); border-radius: 999px; }

  @media (max-width: 1024px) {
    .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    .grid-2, .tables-grid, .bottom-grid { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<div class="container">
  <header class="hero">
    <div class="hero-top">
      <div>
        <h1>Dashboard Trực quan hóa Thành viên 1 (Thành – Nhóm trưởng)</h1>
        <p>Đánh giá lựa chọn đường đi theo trọng số, ECMP và khả năng hội tụ khi đứt liên kết n1–n3 trên mô hình <b>ns-3.47 (routing_lab.cc)</b></p>
      </div>
      <div class="badge-group">
        <span class="pill">ĐHBK Hà Nội – Trường Điện - Điện tử</span>
        <span class="pill">ns-3.47 | MSYS2 UCRT64</span>
        <span class="pill">GitHub: UnKnOwN2509/CSKTM</span>
      </div>
    </div>
  </header>

  <section class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">Hạ tầng mô phỏng</div>
      <div class="kpi-val">ns-3.47 (377 targets)</div>
      <div class="kpi-sub">Biên dịch GCC 15.1.0 (MSYS2 UCRT64), khớp 100% lõi C++ Ubuntu</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Thực nghiệm cơ sở TV1</div>
      <div class="kpi-val">11 / 11 kịch bản</div>
      <div class="kpi-sub">2,499,000 bytes nhận (0 gói mất ở tải 1 Mbps)</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Tái hội tụ sự cố t = 10 s</div>
      <div class="kpi-val">10.2.1.2 → 10.2.3.2</div>
      <div class="kpi-sub">Nhảy trễ +12 ms (sụt ngắn 0.8800 Mbps tại t = 10.1 s, Δt = 0.1 s)</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Kiểm chứng & Bàn giao</div>
      <div class="kpi-val">mm1.py + Hook TV2</div>
      <div class="kpi-sub">Khớp lý thuyết M/M/1; sẵn sàng repo, CSV & báo cáo Word</div>
    </div>
  </section>

  <section class="controls-bar">
    <div class="ctrl-row">
      <div class="preset-btns">
        <span style="font-size:0.82rem;font-weight:700;color:#475569;margin-right:4px;">Kịch bản nhanh:</span>
        <button class="preset-btn active" data-sc="lc3_fail">lc3_fail (Mặc định + sự cố)</button>
        <button class="preset-btn" data-sc="lc1_ecmp_fail">lc1_ecmp_fail (ECMP 2 nhánh)</button>
        <button class="preset-btn" data-sc="uc3_lc1_fail">uc3_lc1_fail (Ưu tiên nhánh dưới)</button>
        <button class="preset-btn" data-sc="lc3_nofail">lc3_nofail (Không ngắt)</button>
      </div>
      <div style="display:flex;align-items:center;gap:8px;">
        <label for="scenarioSelect" style="font-size:0.82rem;font-weight:700;color:#475569;">Tất cả 11 kịch bản:</label>
        <select id="scenarioSelect"></select>
      </div>
    </div>
    <div class="ctrl-row">
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
        <button id="playBtn" class="btn-primary">▶ Phát hoạt họa</button>
        <button id="resetBtn">↺ Về t = 0 s</button>
        <button id="jumpFailBtn" class="btn-danger">⚡ Nhảy tới t = 9.5 s (Cận sự cố)</button>
        <span style="font-size:0.8rem;color:#475569;margin-left:6px;">Tốc độ:</span>
        <button class="speed-btn" data-speed="0.5">0.5x</button>
        <button class="speed-btn active" data-speed="1">1x</button>
        <button class="speed-btn" data-speed="2">2x</button>
      </div>
      <div class="slider-wrap">
        <span style="font-size:0.8rem;font-weight:600;color:#475569;">0 s</span>
        <input id="timeSlider" type="range" min="0" max="22" step="0.05" value="2.0" />
        <span style="font-size:0.8rem;font-weight:600;color:#475569;">22 s</span>
        <div id="timeBadge" class="time-badge">t = 2.00 s</div>
      </div>
    </div>
  </section>

  <!-- Góc nhìn 1: Topology hoạt họa + Telemetry -->
  <section class="grid-2">
    <div class="panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">1. Mô phỏng trực quan Topology 5 nút & Chuyển hướng gói tin</h2>
          <div class="panel-sub">Quan sát tuyến lưu lượng trước và sau thời điểm SetDown(n1–n3) lúc t = 10 s</div>
        </div>
        <span id="topoModeBadge" class="tag tag-blue">Đang tải...</span>
      </div>
      <svg id="topoSvg" viewBox="0 0 860 390" style="width:100%;height:auto;display:block;background:#f8fafc;border-radius:10px;border:1px solid #e2e8f0;">
        <!-- Links -->
        <line id="link-01" x1="115" y1="195" x2="345" y2="85" stroke="#94a3b8" stroke-width="6" stroke-linecap="round" />
        <line id="link-13" x1="345" y1="85" x2="575" y2="195" stroke="#94a3b8" stroke-width="6" stroke-linecap="round" />
        <line id="link-02" x1="115" y1="195" x2="345" y2="305" stroke="#94a3b8" stroke-width="6" stroke-linecap="round" />
        <line id="link-23" x1="345" y1="305" x2="575" y2="195" stroke="#94a3b8" stroke-width="6" stroke-linecap="round" />
        <line id="link-34" x1="575" y1="195" x2="765" y2="195" stroke="#334155" stroke-width="6" stroke-linecap="round" />

        <!-- Link label boxes -->
        <g font-size="11.5" font-weight="600" text-anchor="middle">
          <rect x="148" y="88" width="136" height="40" rx="6" fill="#fff" stroke="#bfdbfe" />
          <text x="216" y="105" fill="#1e3a8a">10.2.1.0/24 (2 ms)</text>
          <text id="lbl-uc1" x="216" y="121" fill="#1d4ed8">upperCost = 1</text>

          <rect x="405" y="138" width="136" height="40" rx="6" fill="#fff" stroke="#fecaca" />
          <text x="473" y="155" fill="#991b1b">10.2.2.0/24 (2 ms)</text>
          <text id="lbl-uc2" x="473" y="171" fill="#dc2626">upperCost = 1</text>

          <rect x="148" y="264" width="136" height="40" rx="6" fill="#fff" stroke="#99f6e4" />
          <text x="216" y="281" fill="#115e59">10.2.3.0/24 (8 ms)</text>
          <text id="lbl-lc1" x="216" y="297" fill="#0f766e">lowerCost = 3</text>

          <rect x="425" y="264" width="136" height="40" rx="6" fill="#fff" stroke="#99f6e4" />
          <text x="493" y="281" fill="#115e59">10.2.4.0/24 (8 ms)</text>
          <text id="lbl-lc2" x="493" y="297" fill="#0f766e">lowerCost = 3</text>

          <rect x="612" y="126" width="124" height="38" rx="6" fill="#fff" stroke="#cbd5e1" />
          <text x="674" y="142" fill="#1e293b">10.2.5.0/24 (1 ms)</text>
          <text x="674" y="157" fill="#475569">cost = 1 (Truy nhập)</text>
        </g>

        <!-- Cut marker on n1-n3 -->
        <g id="cutMarker" style="display:none;">
          <circle cx="460" cy="140" r="18" fill="#fee2e2" stroke="#dc2626" stroke-width="2.5" />
          <line x1="450" y1="130" x2="470" y2="150" stroke="#b91c1c" stroke-width="4" stroke-linecap="round" />
          <line x1="470" y1="130" x2="450" y2="150" stroke="#b91c1c" stroke-width="4" stroke-linecap="round" />
          <rect x="495" y="72" width="215" height="34" rx="7" fill="#fee2e2" stroke="#dc2626" />
          <text x="602" y="93" text-anchor="middle" font-size="11.5" font-weight="700" fill="#991b1b">ĐỨT n1–n3 (t ≥ 10 s) → Recompute!</text>
        </g>

        <!-- Animated packets layer -->
        <g id="packetsLayer"></g>

        <!-- Nodes -->
        <g font-family="Segoe UI, Arial, sans-serif" text-anchor="middle">
          <rect x="52" y="160" width="126" height="70" rx="12" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2.5" />
          <text x="115" y="187" font-size="14" font-weight="700" fill="#0f172a">n0 (Nguồn)</text>
          <text x="115" y="206" font-size="11" fill="#1e3a8a">UDP 1 Mbps</text>
          <text x="115" y="221" font-size="10.5" fill="#334155">10.2.1.1 / 10.2.3.1</text>

          <rect x="285" y="50" width="120" height="70" rx="12" fill="#e0f2fe" stroke="#0369a1" stroke-width="2.5" />
          <text x="345" y="78" font-size="14" font-weight="700" fill="#0f172a">n1</text>
          <text x="345" y="96" font-size="11" fill="#0369a1">Router nhánh trên</text>
          <text x="345" y="111" font-size="10.5" fill="#334155">10.2.1.2 / 10.2.2.1</text>

          <rect x="285" y="270" width="120" height="70" rx="12" fill="#ccfbf1" stroke="#0f766e" stroke-width="2.5" />
          <text x="345" y="298" font-size="14" font-weight="700" fill="#0f172a">n2</text>
          <text x="345" y="316" font-size="11" fill="#0f766e">Router nhánh dưới</text>
          <text x="345" y="331" font-size="10.5" fill="#334155">10.2.3.2 / 10.2.4.1</text>

          <rect x="515" y="160" width="120" height="70" rx="12" fill="#e2e8f0" stroke="#334155" stroke-width="2.5" />
          <text x="575" y="188" font-size="14" font-weight="700" fill="#0f172a">n3</text>
          <text x="575" y="206" font-size="11" fill="#334155">Router hợp lưu</text>
          <text x="575" y="221" font-size="10.5" fill="#475569">10.2.2.2 / 10.2.4.2</text>

          <rect x="705" y="160" width="126" height="70" rx="12" fill="#ffedd5" stroke="#9a3412" stroke-width="2.5" />
          <text x="768" y="187" font-size="14" font-weight="700" fill="#0f172a">n4 (Đích)</text>
          <text x="768" y="205" font-size="11" fill="#9a3412">PacketSink :9000</text>
          <text x="768" y="220" font-size="10.5" fill="#334155">10.2.5.2</text>
        </g>
      </svg>
    </div>

    <div class="panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">Trạng thái tức thời theo thời gian t</h2>
          <div class="panel-sub">Đồng bộ trực tiếp với CSV và bảng định tuyến của kịch bản</div>
        </div>
      </div>
      <div class="telemetry-list">
        <div class="tele-item">
          <div class="tele-k">Kịch bản đang xem</div>
          <div id="teleScenario" class="tele-v mono" style="color:#1e3a8a;">lc3_fail</div>
          <div id="teleParams" style="font-size:0.78rem;color:#475569;margin-top:2px;"></div>
        </div>
        <div class="tele-item">
          <div class="tele-k">Trạng thái phiên truyền & sự cố</div>
          <div id="teleState" class="tele-v status-ok">Đang truyền ổn định</div>
        </div>
        <div class="tele-item">
          <div class="tele-k">Tuyến đường hoạt động tại Node 0</div>
          <div id="teleRoute" class="tele-v mono" style="font-size:0.90rem;">n0 → n1 → n3 → n4 (next-hop 10.2.1.2)</div>
        </div>
        <div class="tele-item">
          <div class="tele-k">Độ trễ lan truyền 1 chiều (Propagation Delay)</div>
          <div id="teleDelay" class="tele-v">5 ms (lõi 4 ms + truy nhập 1 ms)</div>
        </div>
        <div class="tele-item">
          <div class="tele-k">Goodput đo từ CSV quanh thời điểm t</div>
          <div id="teleGoodput" class="tele-v" style="color:#1d4ed8;">1.0000 Mbps</div>
        </div>
      </div>
    </div>
  </section>

  <!-- Góc nhìn 2: Biểu đồ Goodput tương tác -->
  <section class="panel">
    <div class="panel-header">
      <div>
        <h2 class="panel-title">2. Biểu đồ Goodput tương tác từ dữ liệu CSV thật (1.0 s & Zoom 0.1 s)</h2>
        <div class="panel-sub">Rê chuột lên đồ thị để đọc giá trị từng mốc; đường đứng màu xanh nhạt chạy đồng bộ theo thanh trượt thời gian</div>
      </div>
      <div style="display:flex;gap:6px;">
        <button id="modeFullBtn" class="active">Toàn phiên 0–22 s (Δt = 1.0 s)</button>
        <button id="modeZoomBtn">Zoom cận cảnh 9.0–11.5 s (Δt = 0.1 s)</button>
      </div>
    </div>
    <div class="chart-toolbar">
      <div id="chartCheckboxes" class="chk-group"></div>
      <div style="font-size:0.79rem;color:#991b1b;font-weight:700;">— — Vạch đỏ đứt: Thời điểm ngắt liên kết n1–n3 (t = 10.0 s)</div>
    </div>
    <div class="chart-wrap">
      <svg id="goodputSvg" viewBox="0 0 1120 340" style="width:100%;height:auto;display:block;background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;"></svg>
      <div id="chartTooltip" class="tooltip"></div>
    </div>
  </section>

  <!-- Góc nhìn 3: So sánh Bảng định tuyến Node 0 -->
  <section class="panel">
    <div class="panel-header">
      <div>
        <h2 class="panel-title">3. Đối chiếu Bảng định tuyến Node 0 (Ipv4GlobalRouting) trước & sau sự cố</h2>
        <div class="panel-sub">Dữ liệu trích trực tiếp từ tệp <span class="mono">-tables.txt</span>; các dòng tô xanh là tuyến hướng tới mạng đích <span class="mono">10.2.5.0/24</span> và <span class="mono">10.2.5.2</span></div>
      </div>
      <span id="routeDiffBadge" class="tag tag-blue">Đang đối chiếu...</span>
    </div>
    <div class="tables-grid">
      <div class="rt-card">
        <div class="rt-head">
          <span>Trước sự cố: t = 2.0 s</span>
          <span id="rtSummaryT2" class="mono" style="color:#1d4ed8;"></span>
        </div>
        <div style="max-height:290px;overflow:auto;">
          <table class="rt-table">
            <thead><tr><th>Destination</th><th>Gateway</th><th>Genmask</th><th>Flags</th><th>Iface</th></tr></thead>
            <tbody id="rtBodyT2"></tbody>
          </table>
        </div>
      </div>
      <div class="rt-card">
        <div class="rt-head">
          <span>Sau sự cố: t = 11.0 s</span>
          <span id="rtSummaryT11" class="mono" style="color:#0f766e;"></span>
        </div>
        <div style="max-height:290px;overflow:auto;">
          <table class="rt-table">
            <thead><tr><th>Destination</th><th>Gateway</th><th>Genmask</th><th>Flags</th><th>Iface</th></tr></thead>
            <tbody id="rtBodyT11"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- Góc nhìn 4: Bảng 11 kịch bản + Kiểm chứng mm1.py + Checklist bàn giao -->
  <section class="panel">
    <div class="panel-header">
      <div>
        <h2 class="panel-title">4. Tổng hợp 11 kịch bản cơ sở TV1 (Bấm chọn một hàng để xem trên Dashboard)</h2>
        <div class="panel-sub">Dữ liệu đọc từ <span class="mono">results/tv1_baseline/summary_tv1_baseline.csv</span></div>
      </div>
    </div>
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr>
            <th>Kịch bản</th><th>upCost</th><th>lowCost</th><th>ECMP</th><th>Fail 10s</th><th>Δt (s)</th>
            <th>Tổng Rx (B)</th><th>TB 2–10s</th><th>Min 10–11s</th><th>TB 12–21s</th>
            <th>Tuyến t = 2 s</th><th>Tuyến t = 11 s</th>
          </tr>
        </thead>
        <tbody id="summaryTbody"></tbody>
      </table>
    </div>
  </section>

  <section class="bottom-grid">
    <div class="panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">Kiểm chứng mô hình hàng đợi nền (mm1.py)</h2>
          <div class="panel-sub">Chạy thực tế: <span class="mono">python src/queuing/mm1.py --n 20000 --warmup 2000 --reps 5</span></div>
        </div>
      </div>
      <table>
        <thead><tr><th>Tải ρ</th><th>Mô phỏng Wq (ms)</th><th>Độ lệch chuẩn (ms)</th><th>Lý thuyết Wq (ms)</th><th>Đối chiếu</th></tr></thead>
        <tbody id="mm1Tbody"></tbody>
      </table>
    </div>

    <div class="panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">Bảng kiểm bàn giao Nhóm trưởng TV1 (Lộ trình 7 ngày)</h2>
          <div class="panel-sub">Sẵn sàng cho Thành viên 2, 3, 4 nhân bản từ repo <span class="mono">UnKnOwN2509/CSKTM</span></div>
        </div>
      </div>
      <table>
        <thead><tr><th>Thành viên</th><th>Hạng mục phụ trách</th><th>Trạng thái</th></tr></thead>
        <tbody>
          <tr><td><b>TV1 – Thành</b></td><td>Cài & build ns-3.47; nâng cấp routing_lab.cc; chạy 11 kịch bản nền; Dashboard + Báo cáo Word</td><td><span class="tag tag-teal">Hoàn thành</span></td></tr>
          <tr><td><b>TV2</b></td><td>Kế thừa <span class="mono">[TV2 EXTENSION HOOK]</span> thêm --rate, --queue, --transport (UDP/TCP) & sweep 1–12 Mbps</td><td><span class="tag tag-blue">Sẵn sàng nhận bàn giao</span></td></tr>
          <tr><td><b>TV3</b></td><td>Mở rộng <span class="mono">src/queuing/mm1.py</span> sang <span class="mono">mm1_k.py</span> (M/M/1/K: Wq & PB) + Cơ sở lý thuyết</td><td><span class="tag tag-blue">Sẵn sàng nhận bàn giao</span></td></tr>
          <tr><td><b>TV4</b></td><td>Vẽ 03 biểu đồ từ CSV; ghép mục Tổng quan của TV1 (.docx) vào quyển báo cáo & slide</td><td><span class="tag tag-blue">Sẵn sàng nhận bàn giao</span></td></tr>
        </tbody>
      </table>
    </div>
  </section>
</div>

<script>
const DATA = __PAYLOAD_JSON__;

const SERIES_META = {
  full: [
    { key: "lc3_nofail", label: "lc3_nofail (không ngắt)", color: "#64748b", dash: "6,4" },
    { key: "lc3_fail", label: "lc3_fail (mặc định + ngắt 10s)", color: "#1d4ed8", dash: "" },
    { key: "lc1_ecmp_fail", label: "lc1_ecmp_fail (ECMP + ngắt 10s)", color: "#d97706", dash: "" },
    { key: "uc3_lc1_fail", label: "uc3_lc1_fail (ưu tiên nhánh dưới)", color: "#0f766e", dash: "" }
  ],
  zoom: [
    { key: "lc3_fail_fine01s", label: "lc3_fail_fine01s (Δt = 0.1 s)", color: "#1d4ed8", dash: "" },
    { key: "lc1_ecmp_fail_fine01s", label: "lc1_ecmp_fail_fine01s (Δt = 0.1 s)", color: "#d97706", dash: "" },
    { key: "uc3_lc1_fail_fine01s", label: "uc3_lc1_fail_fine01s (Δt = 0.1 s)", color: "#0f766e", dash: "5,3" }
  ]
};

const state = {
  scenario: "lc3_fail",
  t: 2.0,
  playing: false,
  speed: 1.0,
  chartMode: "full",
  visibleSeries: {
    lc3_nofail: true, lc3_fail: true, lc1_ecmp_fail: true, uc3_lc1_fail: true,
    lc3_fail_fine01s: true, lc1_ecmp_fail_fine01s: true, uc3_lc1_fail_fine01s: true
  },
  packets: [],
  lastTs: null,
  spawnAcc: 0
};

function getScenarioMeta(name) {
  return DATA.scenarios.find(s => s.scenario === name) || DATA.scenarios[0];
}

function getRouteModeAt(sc, t) {
  const linkCut = sc.fail && t >= 10.0;
  if (linkCut) {
    return { mode: "lower", cut: true, text: "n0 → n2 → n3 → n4 (next-hop 10.2.3.2)", delay: "17 ms (nhánh dưới 16 ms + truy nhập 1 ms)" };
  }
  if (sc.upperCost > sc.lowerCost) {
    return { mode: "lower", cut: false, text: "n0 → n2 → n3 → n4 (next-hop 10.2.3.2)", delay: "17 ms (nhánh dưới 16 ms + truy nhập 1 ms)" };
  }
  if (sc.upperCost === sc.lowerCost && sc.ecmp) {
    return { mode: "ecmp", cut: false, text: "ECMP 2 nhánh: 10.2.1.2 (n1) | 10.2.3.2 (n2)", delay: "5 ms (nhánh trên) & 17 ms (nhánh dưới)" };
  }
  return { mode: "upper", cut: false, text: "n0 → n1 → n3 → n4 (next-hop 10.2.1.2)", delay: "5 ms (nhánh trên 4 ms + truy nhập 1 ms)" };
}

function lookupGoodput(scName, t) {
  const pts = DATA.series[scName] || [];
  if (!pts.length) return 0;
  if (t <= pts[0][0]) return pts[0][1];
  for (let i = 0; i < pts.length; i++) {
    if (pts[i][0] >= t) return pts[i][1];
  }
  return pts[pts.length - 1][1];
}

function initSelectors() {
  const sel = document.getElementById("scenarioSelect");
  DATA.scenarios.forEach(s => {
    const opt = document.createElement("option");
    opt.value = s.scenario;
    opt.textContent = `${s.scenario} (up=${s.upperCost}, low=${s.lowerCost}, ecmp=${s.ecmp}, fail=${s.fail}, Δt=${s.sampleInterval}s)`;
    sel.appendChild(opt);
  });
  sel.value = state.scenario;
  sel.addEventListener("change", () => selectScenario(sel.value));

  document.querySelectorAll(".preset-btn").forEach(btn => {
    btn.addEventListener("click", () => selectScenario(btn.dataset.sc));
  });

  document.querySelectorAll(".speed-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      state.speed = parseFloat(btn.dataset.speed);
      document.querySelectorAll(".speed-btn").forEach(b => b.classList.toggle("active", b === btn));
    });
  });

  document.getElementById("playBtn").addEventListener("click", togglePlay);
  document.getElementById("resetBtn").addEventListener("click", () => {
    state.playing = false;
    state.t = 0.0;
    state.packets = [];
    updatePlayBtn();
    renderAll();
  });
  document.getElementById("jumpFailBtn").addEventListener("click", () => {
    state.t = 9.5;
    state.packets = [];
    state.playing = true;
    updatePlayBtn();
    renderAll();
  });
  document.getElementById("timeSlider").addEventListener("input", e => {
    state.t = parseFloat(e.target.value);
    renderDynamicOnly();
  });

  document.getElementById("modeFullBtn").addEventListener("click", () => switchChartMode("full"));
  document.getElementById("modeZoomBtn").addEventListener("click", () => switchChartMode("zoom"));
}

function selectScenario(name) {
  state.scenario = name;
  state.packets = [];
  const sc = getScenarioMeta(name);
  state.chartMode = sc.sampleInterval < 0.5 ? "zoom" : "full";
  document.getElementById("scenarioSelect").value = name;
  document.querySelectorAll(".preset-btn").forEach(b => b.classList.toggle("active", b.dataset.sc === name));
  renderAll();
}

function switchChartMode(mode) {
  state.chartMode = mode;
  renderChartCheckboxes();
  renderGoodputChart();
  document.getElementById("modeFullBtn").classList.toggle("active", mode === "full");
  document.getElementById("modeZoomBtn").classList.toggle("active", mode === "zoom");
}

function updatePlayBtn() {
  const btn = document.getElementById("playBtn");
  btn.textContent = state.playing ? "⏸ Tạm dừng" : "▶ Phát hoạt họa";
}

function togglePlay() {
  if (state.t >= 22.0) state.t = 0.0;
  state.playing = !state.playing;
  updatePlayBtn();
}

function renderSummaryTable() {
  const tbody = document.getElementById("summaryTbody");
  tbody.innerHTML = "";
  DATA.scenarios.forEach(s => {
    const tr = document.createElement("tr");
    tr.className = "clickable" + (s.scenario === state.scenario ? " selected-row" : "");
    tr.innerHTML = `
      <td class="mono"><b>${s.scenario}</b></td>
      <td>${s.upperCost}</td>
      <td>${s.lowerCost}</td>
      <td>${s.ecmp}</td>
      <td>${s.fail}</td>
      <td>${s.sampleInterval}</td>
      <td class="mono">${s.total_rx_bytes.toLocaleString("en-US")}</td>
      <td class="mono">${s.mean_before_10s_Mbps.toFixed(4)}</td>
      <td class="mono"><b>${s.min_around_10s_Mbps.toFixed(4)}</b></td>
      <td class="mono">${s.mean_after_10s_Mbps.toFixed(4)}</td>
      <td class="mono" style="font-size:0.74rem;">${s.route_t2s}</td>
      <td class="mono" style="font-size:0.74rem;">${s.route_t11s}</td>
    `;
    tr.addEventListener("click", () => selectScenario(s.scenario));
    tbody.appendChild(tr);
  });
}

function renderMm1Table() {
  const tbody = document.getElementById("mm1Tbody");
  tbody.innerHTML = "";
  const maxW = Math.max(...DATA.mm1.map(r => Math.max(r.mean_Wq_ms, r.theory_Wq_ms)));
  DATA.mm1.forEach(r => {
    const pct = Math.min(100, (r.mean_Wq_ms / maxW) * 100);
    const errPct = ((r.mean_Wq_ms - r.theory_Wq_ms) / r.theory_Wq_ms * 100).toFixed(1);
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td class="mono"><b>${r.rho}</b></td>
      <td class="mono">${r.mean_Wq_ms.toFixed(4)}</td>
      <td class="mono">${r.sd_ms.toFixed(4)}</td>
      <td class="mono">${r.theory_Wq_ms.toFixed(4)}</td>
      <td>
        <div style="font-size:0.74rem;color:#475569;">Sai lệch ${errPct}%</div>
        <div class="bar-bg"><div class="bar-fill" style="width:${pct.toFixed(1)}%;"></div></div>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function renderRoutingTables() {
  const sc = getScenarioMeta(state.scenario);
  const tb = DATA.tables[state.scenario] || { t2: [], t11: [] };

  const fillBody = (elId, rows) => {
    const tbody = document.getElementById(elId);
    tbody.innerHTML = "";
    rows.forEach(r => {
      const tr = document.createElement("tr");
      if (r.highlight) tr.className = "hl-target";
      tr.innerHTML = `<td class="mono">${r.dest}</td><td class="mono">${r.gw}</td><td class="mono">${r.mask}</td><td class="mono">${r.flags}</td><td class="mono">${r.iface}</td>`;
      tbody.appendChild(tr);
    });
  };
  fillBody("rtBodyT2", tb.t2);
  fillBody("rtBodyT11", tb.t11);

  document.getElementById("rtSummaryT2").textContent = sc.route_t2s;
  document.getElementById("rtSummaryT11").textContent = sc.route_t11s;

  const badge = document.getElementById("routeDiffBadge");
  if (sc.route_t2s !== sc.route_t11s) {
    badge.className = "tag tag-red";
    badge.textContent = "Đổi tuyến khi đứt n1–n3: " + sc.route_t2s + " → " + sc.route_t11s;
  } else {
    badge.className = "tag tag-teal";
    badge.textContent = "Tuyến không đổi giữa t = 2 s và t = 11 s";
  }
}

function renderTopologyState() {
  const sc = getScenarioMeta(state.scenario);
  const info = getRouteModeAt(sc, state.t);

  document.getElementById("lbl-uc1").textContent = `upperCost = ${sc.upperCost}`;
  document.getElementById("lbl-uc2").textContent = `upperCost = ${sc.upperCost}`;
  document.getElementById("lbl-lc1").textContent = `lowerCost = ${sc.lowerCost}`;
  document.getElementById("lbl-lc2").textContent = `lowerCost = ${sc.lowerCost}`;

  const l01 = document.getElementById("link-01");
  const l13 = document.getElementById("link-13");
  const l02 = document.getElementById("link-02");
  const l23 = document.getElementById("link-23");
  const l34 = document.getElementById("link-34");
  const cutMarker = document.getElementById("cutMarker");

  const activeUpper = info.mode === "upper" || info.mode === "ecmp";
  const activeLower = info.mode === "lower" || info.mode === "ecmp";

  l01.setAttribute("stroke", activeUpper ? "#2563eb" : "#cbd5e1");
  l01.setAttribute("stroke-width", activeUpper ? "6.5" : "4");

  if (info.cut) {
    l13.setAttribute("stroke", "#dc2626");
    l13.setAttribute("stroke-dasharray", "9,7");
    l13.setAttribute("stroke-width", "4.5");
    cutMarker.style.display = "block";
  } else {
    l13.setAttribute("stroke", activeUpper ? "#2563eb" : "#cbd5e1");
    l13.removeAttribute("stroke-dasharray");
    l13.setAttribute("stroke-width", activeUpper ? "6.5" : "4");
    cutMarker.style.display = "none";
  }

  l02.setAttribute("stroke", activeLower ? "#0f766e" : "#cbd5e1");
  l02.setAttribute("stroke-width", activeLower ? "6.5" : "4");
  l23.setAttribute("stroke", activeLower ? "#0f766e" : "#cbd5e1");
  l23.setAttribute("stroke-width", activeLower ? "6.5" : "4");
  l34.setAttribute("stroke", state.t >= 1.0 && state.t <= 21.1 ? "#1e293b" : "#94a3b8");

  const badge = document.getElementById("topoModeBadge");
  if (info.cut) {
    badge.className = "tag tag-red";
    badge.textContent = "Sự cố n1–n3 ĐỨT → Chuyển nhánh dự phòng";
  } else if (info.mode === "ecmp") {
    badge.className = "tag tag-amber";
    badge.textContent = "ECMP: Chia tải song song 2 nhánh";
  } else if (info.mode === "lower") {
    badge.className = "tag tag-teal";
    badge.textContent = "Ưu tiên nhánh dưới (17 ms)";
  } else {
    badge.className = "tag tag-blue";
    badge.textContent = "Ưu tiên nhánh trên (5 ms)";
  }

  document.getElementById("timeSlider").value = state.t.toFixed(2);
  document.getElementById("timeBadge").textContent = `t = ${state.t.toFixed(2)} s`;
  document.getElementById("teleScenario").textContent = sc.scenario;
  document.getElementById("teleParams").textContent =
    `upperCost=${sc.upperCost} | lowerCost=${sc.lowerCost} | ecmp=${sc.ecmp} | fail=${sc.fail} | Δt=${sc.sampleInterval}s`;

  const teleState = document.getElementById("teleState");
  if (state.t < 1.0) {
    teleState.className = "tele-v";
    teleState.textContent = "Khởi tạo (nguồn bắt đầu phát tại t = 1.0 s)";
  } else if (state.t > 21.05) {
    teleState.className = "tele-v";
    teleState.textContent = "Kết thúc phát (2,499,000 B đã nhận)";
  } else if (info.cut && state.t < 10.6) {
    teleState.className = "tele-v status-alert";
    teleState.textContent = "SỰ CỐ: SetDown(n1–n3) & Tái hội tụ bảng định tuyến!";
  } else if (info.cut) {
    teleState.className = "tele-v status-ok";
    teleState.textContent = "Đã phục hồi – lưu lượng ổn định trên nhánh dưới";
  } else if (info.mode === "ecmp") {
    teleState.className = "tele-v status-ecmp";
    teleState.textContent = "Đang chia tải ECMP qua cả hai nhánh";
  } else {
    teleState.className = "tele-v status-ok";
    teleState.textContent = "Đang truyền ổn định (1 Mbps UDP)";
  }

  document.getElementById("teleRoute").textContent = info.text;
  document.getElementById("teleDelay").textContent = info.delay;
  const gp = lookupGoodput(sc.scenario, state.t);
  document.getElementById("teleGoodput").textContent = `${gp.toFixed(4)} Mbps`;
}

function renderChartCheckboxes() {
  const wrap = document.getElementById("chartCheckboxes");
  wrap.innerHTML = "";
  const list = SERIES_META[state.chartMode];
  list.forEach(item => {
    const lbl = document.createElement("label");
    const chk = document.createElement("input");
    chk.type = "checkbox";
    chk.checked = !!state.visibleSeries[item.key];
    chk.addEventListener("change", () => {
      state.visibleSeries[item.key] = chk.checked;
      renderGoodputChart();
    });
    const sw = document.createElement("span");
    sw.className = "dot-swatch";
    sw.style.background = item.color;
    lbl.appendChild(chk);
    lbl.appendChild(sw);
    lbl.appendChild(document.createTextNode(item.label));
    wrap.appendChild(lbl);
  });
}

function renderGoodputChart() {
  const svg = document.getElementById("goodputSvg");
  const W = 1120, H = 340;
  const pad = { l: 64, r: 24, t: 24, b: 42 };
  const pw = W - pad.l - pad.r;
  const ph = H - pad.t - pad.b;

  const isZoom = state.chartMode === "zoom";
  const xMin = isZoom ? 9.0 : 0.5;
  const xMax = isZoom ? 11.5 : 22.5;
  const yMin = isZoom ? 0.82 : -0.05;
  const yMax = isZoom ? 1.10 : 1.14;

  const xPx = x => pad.l + ((x - xMin) / (xMax - xMin)) * pw;
  const yPx = y => pad.t + (1 - (y - yMin) / (yMax - yMin)) * ph;

  let html = "";
  // Grid & axes
  const yTicks = isZoom ? [0.85, 0.90, 0.96, 1.00, 1.04, 1.08] : [0.0, 0.2, 0.4, 0.6, 0.8, 1.0];
  if (isZoom) {
    const yTop = yPx(1.04), yBot = yPx(0.96);
    html += `<rect x="${pad.l}" y="${yTop}" width="${pw}" height="${yBot - yTop}" fill="#e2e8f0" opacity="0.55" />`;
    html += `<text x="${pad.l + 8}" y="${yTop + 13}" font-size="11" fill="#475569" font-weight="600">Vùng lượng tử ổn định (12–13 gói / 0.1 s)</text>`;
  }

  yTicks.forEach(yv => {
    const yp = yPx(yv);
    html += `<line x1="${pad.l}" y1="${yp}" x2="${W - pad.r}" y2="${yp}" stroke="#e2e8f0" stroke-dasharray="3,3" />`;
    html += `<text x="${pad.l - 8}" y="${yp + 4}" text-anchor="end" font-size="11" fill="#475569">${yv.toFixed(2)}</text>`;
  });

  const xTicks = isZoom ? [9.0, 9.5, 10.0, 10.5, 11.0, 11.5] : [1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22];
  xTicks.forEach(xv => {
    const xp = xPx(xv);
    html += `<line x1="${xp}" y1="${pad.t}" x2="${xp}" y2="${H - pad.b}" stroke="#f1f5f9" />`;
    html += `<text x="${xp}" y="${H - pad.b + 18}" text-anchor="middle" font-size="11" fill="#475569">${isZoom ? xv.toFixed(1) : xv} s</text>`;
  });

  html += `<rect x="${pad.l}" y="${pad.t}" width="${pw}" height="${ph}" fill="none" stroke="#94a3b8" stroke-width="1.2" />`;
  html += `<text x="16" y="${pad.t + ph / 2}" transform="rotate(-90 16 ${pad.t + ph / 2})" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">Goodput (Mbps)</text>`;

  // Red failure line at t = 10 s
  const xFail = xPx(10.0);
  html += `<line x1="${xFail}" y1="${pad.t}" x2="${xFail}" y2="${H - pad.b}" stroke="#dc2626" stroke-width="2" stroke-dasharray="6,4" />`;
  html += `<text x="${xFail + 6}" y="${pad.t + 14}" font-size="11" font-weight="700" fill="#b91c1c">t = 10 s: Ngắt n1–n3</text>`;

  // Plot series
  const activeSeries = SERIES_META[state.chartMode].filter(s => state.visibleSeries[s.key]);
  const baseName = state.scenario.replace("_fine01s", "");
  activeSeries.forEach(s => {
    const pts = (DATA.series[s.key] || []).filter(p => p[0] >= xMin - 1e-6 && p[0] <= xMax + 1e-6);
    if (!pts.length) return;
    const isSelected = s.key === state.scenario || s.key === baseName || s.key === baseName + "_fine01s";
    const dStr = pts.map((p, idx) => `${idx === 0 ? "M" : "L"}${xPx(p[0]).toFixed(1)},${yPx(p[1]).toFixed(1)}`).join(" ");
    const dashAttr = s.dash ? `stroke-dasharray="${s.dash}"` : "";
    html += `<path d="${dStr}" fill="none" stroke="${s.color}" stroke-width="${isSelected ? 3.0 : 2.1}" ${dashAttr} opacity="${isSelected ? 1 : 0.82}" />`;
    pts.forEach(p => {
      html += `<circle cx="${xPx(p[0]).toFixed(1)}" cy="${yPx(p[1]).toFixed(1)}" r="${isSelected ? 3.8 : 2.8}" fill="${s.color}" />`;
    });
  });

  // Current time cursor synced with slider
  if (state.t >= xMin && state.t <= xMax) {
    const xt = xPx(state.t);
    html += `<line id="cursorLine" x1="${xt}" y1="${pad.t}" x2="${xt}" y2="${H - pad.b}" stroke="#0284c7" stroke-width="2.2" />`;
    html += `<rect x="${xt - 24}" y="${H - pad.b + 2}" width="48" height="17" rx="4" fill="#0284c7" />`;
    html += `<text x="${xt}" y="${H - pad.b + 14}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#fff">${state.t.toFixed(1)}s</text>`;
  }

  // Hover overlay
  html += `<line id="hoverLine" x1="0" y1="${pad.t}" x2="0" y2="${H - pad.b}" stroke="#475569" stroke-width="1" stroke-dasharray="3,3" style="display:none;" />`;
  html += `<rect id="hoverZone" x="${pad.l}" y="${pad.t}" width="${pw}" height="${ph}" fill="transparent" style="cursor:crosshair;" />`;

  svg.innerHTML = html;

  const hoverZone = document.getElementById("hoverZone");
  const hoverLine = document.getElementById("hoverLine");
  const tooltip = document.getElementById("chartTooltip");

  hoverZone.addEventListener("mousemove", ev => {
    const rect = svg.getBoundingClientRect();
    const scaleX = W / rect.width;
    const mx = (ev.clientX - rect.left) * scaleX;
    const tHover = xMin + ((mx - pad.l) / pw) * (xMax - xMin);

    if (!activeSeries.length) return;
    // Snap to nearest point in first active series
    const refPts = (DATA.series[activeSeries[0].key] || []).filter(p => p[0] >= xMin - 1e-6 && p[0] <= xMax + 1e-6);
    if (!refPts.length) return;
    let nearest = refPts[0][0];
    let bestD = Infinity;
    refPts.forEach(p => {
      const d = Math.abs(p[0] - tHover);
      if (d < bestD) { bestD = d; nearest = p[0]; }
    });

    const snapX = xPx(nearest);
    hoverLine.setAttribute("x1", snapX);
    hoverLine.setAttribute("x2", snapX);
    hoverLine.style.display = "block";

    let tipHtml = `<div style="font-weight:700;color:#38bdf8;margin-bottom:4px;">t = ${nearest.toFixed(isZoom ? 1 : 0)} s</div>`;
    activeSeries.forEach(s => {
      const pts = DATA.series[s.key] || [];
      const found = pts.find(p => Math.abs(p[0] - nearest) < 0.01);
      if (found) {
        tipHtml += `<div style="display:flex;justify-content:space-between;gap:10px;">
          <span style="color:#e2e8f0;"><span style="color:${s.color};">●</span> ${s.key}</span>
          <b class="mono">${found[1].toFixed(4)} Mbps</b>
        </div>`;
      }
    });
    tooltip.innerHTML = tipHtml;
    tooltip.style.display = "block";
    const pxLeft = (ev.clientX - rect.left) + 14;
    const pxTop = Math.max(8, (ev.clientY - rect.top) - 20);
    tooltip.style.left = (pxLeft + 210 > rect.width ? pxLeft - 225 : pxLeft) + "px";
    tooltip.style.top = pxTop + "px";
  });

  hoverZone.addEventListener("mouseleave", () => {
    hoverLine.style.display = "none";
    tooltip.style.display = "none";
  });
}

function animateStep(ts) {
  if (state.lastTs === null) state.lastTs = ts;
  const dtReal = Math.min(0.08, (ts - state.lastTs) / 1000.0);
  state.lastTs = ts;

  const sc = getScenarioMeta(state.scenario);
  if (state.playing) {
    state.t += dtReal * state.speed * 1.4;
    if (state.t >= 22.0) {
      state.t = 22.0;
      state.playing = false;
      updatePlayBtn();
    }
    renderDynamicOnly();
  }

  // Packet animation when traffic is active (1 s -> 21 s)
  const info = getRouteModeAt(sc, state.t);
  const layer = document.getElementById("packetsLayer");
  if (state.t >= 1.0 && state.t <= 21.1) {
    const rate = state.playing ? state.speed : 0.85;
    state.spawnAcc += dtReal * rate;
    if (state.spawnAcc >= 0.42) {
      state.spawnAcc = 0;
      let pathType = info.mode;
      if (pathType === "ecmp") {
        pathType = Math.random() < 0.5 ? "upper" : "lower";
      }
      state.packets.push({ path: pathType, p: 0.0 });
    }
  }

  const ptsUpper = [[115, 195], [345, 85], [575, 195], [768, 195]];
  const ptsLower = [[115, 195], [345, 305], [575, 195], [768, 195]];

  const nextPackets = [];
  let pktSvg = "";
  state.packets.forEach(pk => {
    // Upper path is faster visually than lower path (reflecting 5 ms vs 17 ms)
    const speedFactor = pk.path === "upper" ? 0.58 : 0.36;
    pk.p += dtReal * speedFactor * (state.playing ? Math.max(0.7, state.speed) : 0.9);
    // Drop packet visual if link n1-n3 gets cut mid-flight on upper edge 1->2
    if (info.cut && pk.path === "upper" && pk.p >= 0.33 && pk.p <= 0.67) {
      return;
    }
    if (pk.p <= 1.0) {
      nextPackets.push(pk);
      const pts = pk.path === "upper" ? ptsUpper : ptsLower;
      const seg = Math.min(2, Math.floor(pk.p * 3));
      const frac = pk.p * 3 - seg;
      const x = pts[seg][0] + frac * (pts[seg + 1][0] - pts[seg][0]);
      const y = pts[seg][1] + frac * (pts[seg + 1][1] - pts[seg][1]);
      const col = pk.path === "upper" ? "#1d4ed8" : "#0f766e";
      pktSvg += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="6.2" fill="${col}" stroke="#ffffff" stroke-width="2" />`;
    }
  });
  state.packets = nextPackets;
  layer.innerHTML = pktSvg;

  requestAnimationFrame(animateStep);
}

function renderDynamicOnly() {
  renderTopologyState();
  renderGoodputChart();
}

function renderAll() {
  document.getElementById("modeFullBtn").classList.toggle("active", state.chartMode === "full");
  document.getElementById("modeZoomBtn").classList.toggle("active", state.chartMode === "zoom");
  renderTopologyState();
  renderChartCheckboxes();
  renderGoodputChart();
  renderRoutingTables();
  renderSummaryTable();
}

initSelectors();
renderMm1Table();
renderAll();
requestAnimationFrame(animateStep);
</script>
</body>
</html>
"""


def build_dashboard(repo_root: Path) -> Path:
    payload = build_payload(repo_root)
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", payload_json)
    out_path = repo_root / "dashboard" / "tv1_dashboard.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"Saved interactive dashboard to: {out_path} ({out_path.stat().st_size:,} bytes)")
    return out_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_dashboard(root)
