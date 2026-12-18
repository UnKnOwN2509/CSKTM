#!/usr/bin/env python3
"""Tự động biên dịch src/ns3/routing_lab.cc trên ns-3.47 và chạy toàn bộ
11 kịch bản cơ sở của Thành viên 1 (TV1 - Thành), lưu kết quả vào results/tv1_baseline/.
Hỗ trợ chạy trên cả Windows (MSYS2 UCRT64) và Linux (Ubuntu/WSL).
"""
import argparse
import csv
import os
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

SCENARIOS = [
    {"name": "lc1_nofail", "upperCost": 1, "lowerCost": 1, "ecmp": False, "fail": False, "sampleInterval": 1.0},
    {"name": "lc1_fail", "upperCost": 1, "lowerCost": 1, "ecmp": False, "fail": True, "sampleInterval": 1.0},
    {"name": "lc3_nofail", "upperCost": 1, "lowerCost": 3, "ecmp": False, "fail": False, "sampleInterval": 1.0},
    {"name": "lc3_fail", "upperCost": 1, "lowerCost": 3, "ecmp": False, "fail": True, "sampleInterval": 1.0},
    {"name": "lc5_nofail", "upperCost": 1, "lowerCost": 5, "ecmp": False, "fail": False, "sampleInterval": 1.0},
    {"name": "lc5_fail", "upperCost": 1, "lowerCost": 5, "ecmp": False, "fail": True, "sampleInterval": 1.0},
    {"name": "lc1_ecmp_fail", "upperCost": 1, "lowerCost": 1, "ecmp": True, "fail": True, "sampleInterval": 1.0},
    {"name": "uc3_lc1_fail", "upperCost": 3, "lowerCost": 1, "ecmp": False, "fail": True, "sampleInterval": 1.0},
    {"name": "lc3_fail_fine01s", "upperCost": 1, "lowerCost": 3, "ecmp": False, "fail": True, "sampleInterval": 0.1},
    {"name": "lc1_ecmp_fail_fine01s", "upperCost": 1, "lowerCost": 1, "ecmp": True, "fail": True, "sampleInterval": 0.1},
    {"name": "uc3_lc1_fail_fine01s", "upperCost": 3, "lowerCost": 1, "ecmp": False, "fail": True, "sampleInterval": 0.1},
]


def build_env(ns3_dir: Path) -> dict:
    env = os.environ.copy()
    extra_paths = [str(ns3_dir / "build" / "lib")]
    if os.name == "nt":
        for p in ("C:\\msys64\\ucrt64\\bin", "C:\\msys64\\usr\\bin"):
            if Path(p).is_dir():
                extra_paths.append(p)
        env["MSYSTEM"] = "UCRT64"
    else:
        lib_dir = str(ns3_dir / "build" / "lib")
        env["LD_LIBRARY_PATH"] = lib_dir + os.pathsep + env.get("LD_LIBRARY_PATH", "")
    env["PATH"] = os.pathsep.join(extra_paths) + os.pathsep + env.get("PATH", "")
    return env


def find_routing_binary(ns3_dir: Path) -> Path:
    scratch_build = ns3_dir / "build" / "scratch"
    if not scratch_build.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục build/scratch tại {scratch_build}")
    candidates = []
    for p in scratch_build.iterdir():
        if not p.is_file():
            continue
        if "routing_lab" not in p.name:
            continue
        if os.name == "nt":
            if p.suffix.lower() == ".exe":
                candidates.append(p)
        else:
            if p.suffix == "" and os.access(p, os.X_OK):
                candidates.append(p)
    if not candidates:
        raise FileNotFoundError(f"Không tìm thấy tệp thực thi routing_lab trong {scratch_build}")
    candidates.sort(key=lambda x: len(x.name))
    return candidates[0]


def parse_tables(tables_path: Path) -> tuple[str, str]:
    """Trích xuất các đường đi trên Node 0 tới subnet đích 10.2.5.0 tại t=2s và t=11s."""
    text = tables_path.read_text(encoding="utf-8", errors="replace")
    node0_blocks = re.split(r"(?=Node:\s*0\b)", text)
    route_t2 = []
    route_t11 = []
    for block in node0_blocks:
        if not block.startswith("Node: 0"):
            continue
        m_time = re.search(r"Time:\s*([+-]?\d+(?:\.\d+)?)\s*s", block)
        if not m_time:
            continue
        t_val = float(m_time.group(1))
        # Chỉ đọc đến trước Node: 1
        block_n0 = block.split("Node: 1")[0]
        routes = []
        for line in block_n0.splitlines():
            if line.strip().startswith("10.2.5.0"):
                parts = line.split()
                if len(parts) >= 8:
                    gw = parts[1]
                    flags = parts[3]
                    iface = parts[7]
                    routes.append(f"{gw} (if{iface},{flags})")
        summary = " | ".join(routes) if routes else "NO_ROUTE"
        if abs(t_val - 2.0) < 0.2:
            route_t2 = routes
        elif abs(t_val - 11.0) < 0.2:
            route_t11 = routes
    return (
        " | ".join(route_t2) if route_t2 else "NO_ROUTE",
        " | ".join(route_t11) if route_t11 else "NO_ROUTE",
    )


def parse_goodput(csv_path: Path) -> tuple[float, float, float]:
    rows = []
    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append((float(r["time_s"]), float(r["goodput_Mbps"])))

    before = [g for t, g in rows if 2.0 - 1e-6 <= t <= 10.0 + 1e-6]
    around = [g for t, g in rows if 10.0 - 1e-6 <= t <= 11.0 + 1e-6]
    after = [g for t, g in rows if 12.0 - 1e-6 <= t <= 21.0 + 1e-6]

    return (
        round(statistics.fmean(before), 4) if before else 0.0,
        round(min(around), 4) if around else 0.0,
        round(statistics.fmean(after), 4) if after else 0.0,
    )


def main() -> int:
    default_ns3 = Path("C:/ns-3.47") if os.name == "nt" else Path.home() / "ns-3.47"
    parser = argparse.ArgumentParser(description="Chạy bộ kịch bản cơ sở TV1 trên ns-3.47")
    parser.add_argument("--ns3-dir", type=Path, default=default_ns3, help="Đường dẫn thư mục ns-3.47")
    parser.add_argument("--skip-build", action="store_true", help="Bỏ qua bước biên dịch scratch_routing_lab")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    src_cc = repo_root / "src" / "ns3" / "routing_lab.cc"
    out_dir = repo_root / "results" / "tv1_baseline"
    out_dir.mkdir(parents=True, exist_ok=True)

    ns3_dir = args.ns3_dir.resolve()
    cmake_cache = ns3_dir / "cmake-cache"
    if not ns3_dir.is_dir() or not cmake_cache.is_dir():
        print(f"[ERROR] Không tìm thấy ns-3.47 đã cấu hình tại: {ns3_dir}", file=sys.stderr)
        return 1

    env = build_env(ns3_dir)

    if not args.skip_build:
        dst_cc = ns3_dir / "scratch" / "routing_lab.cc"
        shutil.copy2(src_cc, dst_cc)
        print(f"[1/3] Đã chép {src_cc.name} -> {dst_cc}")
        print("[2/3] Đang biên dịch target scratch_routing_lab...")
        build_cmd = ["cmake", "--build", str(cmake_cache), "--target", "scratch_routing_lab", "-j"]
        res = subprocess.run(build_cmd, cwd=str(ns3_dir), env=env, text=True)
        if res.returncode != 0:
            print("[ERROR] Biên dịch routing_lab.cc thất bại.", file=sys.stderr)
            return res.returncode

    binary = find_routing_binary(ns3_dir)
    print(f"[3/3] Sử dụng binary: {binary}")

    summary_rows = []
    for idx, sc in enumerate(SCENARIOS, start=1):
        cmd = [
            str(binary),
            f"--upperCost={sc['upperCost']}",
            f"--lowerCost={sc['lowerCost']}",
            f"--ecmp={'true' if sc['ecmp'] else 'false'}",
            f"--fail={'true' if sc['fail'] else 'false'}",
            f"--sampleInterval={sc['sampleInterval']}",
            "--pcap=false",
            f"--prefix={sc['name']}",
        ]
        print(f"  ({idx:02d}/{len(SCENARIOS)}) Chạy {sc['name']} ...")
        proc = subprocess.run(cmd, cwd=str(out_dir), env=env, capture_output=True, text=True)
        if proc.returncode != 0:
            print(f"[ERROR] Kịch bản {sc['name']} lỗi:\n{proc.stderr}", file=sys.stderr)
            return proc.returncode

        total_rx_bytes = 0
        for line in proc.stdout.splitlines():
            if line.startswith("SUMMARY,"):
                m = re.search(r"totalRxBytes=(\d+)", line)
                if m:
                    total_rx_bytes = int(m.group(1))

        tables_file = out_dir / f"{sc['name']}-tables.txt"
        goodput_file = out_dir / f"{sc['name']}-goodput.csv"
        if not tables_file.is_file() or tables_file.stat().st_size == 0:
            print(f"[ERROR] Thiếu hoặc rỗng tệp {tables_file}", file=sys.stderr)
            return 1
        if not goodput_file.is_file() or goodput_file.stat().st_size == 0:
            print(f"[ERROR] Thiếu hoặc rỗng tệp {goodput_file}", file=sys.stderr)
            return 1

        route_t2, route_t11 = parse_tables(tables_file)
        mean_before, min_around, mean_after = parse_goodput(goodput_file)

        summary_rows.append(
            {
                "scenario": sc["name"],
                "upperCost": sc["upperCost"],
                "lowerCost": sc["lowerCost"],
                "ecmp": str(sc["ecmp"]).lower(),
                "fail": str(sc["fail"]).lower(),
                "sampleInterval": sc["sampleInterval"],
                "total_rx_bytes": total_rx_bytes,
                "mean_before_10s_Mbps": f"{mean_before:.4f}",
                "min_around_10s_Mbps": f"{min_around:.4f}",
                "mean_after_10s_Mbps": f"{mean_after:.4f}",
                "route_t2s": route_t2,
                "route_t11s": route_t11,
            }
        )

    summary_csv = out_dir / "summary_tv1_baseline.csv"
    fieldnames = [
        "scenario",
        "upperCost",
        "lowerCost",
        "ecmp",
        "fail",
        "sampleInterval",
        "total_rx_bytes",
        "mean_before_10s_Mbps",
        "min_around_10s_Mbps",
        "mean_after_10s_Mbps",
        "route_t2s",
        "route_t11s",
    ]
    with summary_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)

    print(f"\nHoàn thành toàn bộ {len(SCENARIOS)} kịch bản!")
    print(f"Bảng tổng hợp đã lưu tại: {summary_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
