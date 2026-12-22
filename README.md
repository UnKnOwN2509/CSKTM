# Bài tập lớn CSKTM – Nhóm 04 Thành viên

**Đề tài:** Đánh giá độ nhạy tải, lựa chọn đường đi theo trọng số và khả năng hội tụ khi đứt liên kết trong định tuyến đa nhánh (trên nền `ns-3.47`, kế thừa trực tiếp `routing_lab.cc` và `mm1.py`).

---

## Chạy mô phỏng TV3

Chạy từ thư mục gốc bằng Python 3.10 trở lên. Mô phỏng chỉ dùng thư viện chuẩn.

```powershell
python src/queuing/mm1_k.py
python -m unittest discover -s tests -v
```

Xem [tham số mô phỏng](src/queuing/README.md) và [kết quả kiểm chứng](report/TV3_Kiem_chung.md).

## 1. Cấu trúc kho mã nguồn chung (`BTL_CSKTM`)

```text
BTL_CSKTM/
├── README.md                              # Hướng dẫn cài đặt, build & chạy thử
├── .gitignore
├── docs/
│   ├── spec_tham_so_kich_ban.md           # Đặc tả tham số topology, CLI & schema CSV chuẩn
│   ├── tien_do_7_ngay.md                  # Phân công 4 thành viên & lịch trình 7 ngày
│   └── huong_dan_git_nhom.md              # Quy trình nhánh Git cho nhóm
├── src/
│   ├── ns3/
│   │   ├── routing_lab_original.cc        # Bản gốc từ Lab a Đức (chỉ đọc để đối chiếu)
│   │   └── routing_lab.cc                 # Bản nền TV1 đã chuẩn hóa (có hook cho TV2)
│   ├── queuing/
│   │   ├── mm1.py                         # Bản gốc từ Lab a Đức
│   │   └── README.md                      # Hướng dẫn bàn giao TV3 mở rộng sang M/M/1/K
│   └── analysis/
│       └── README.md                      # Hướng dẫn bàn giao TV4 vẽ 03 biểu đồ
├── scripts/
│   ├── run_tv1_baseline.py                # Tự động build & chạy 11 kịch bản cơ sở TV1
│   ├── draw_topology.py                   # Vẽ sơ đồ topology 5 nút (300 DPI)
│   ├── plot_tv1_charts.py                 # Vẽ 2 biểu đồ Goodput & Định tuyến TV1 (300 DPI)
│   ├── build_tv1_dashboard.py             # Sinh Dashboard HTML tương tác offline TV1
│   └── build_report_tv1_docx.py           # Sinh file Word báo cáo phần TV1
├── dashboard/
│   └── tv1_dashboard.html                 # Dashboard tương tác TV1 (mở trực tiếp trình duyệt)
├── results/
│   ├── tv1_baseline/                      # Dữ liệu -tables.txt, -goodput.csv, summary TV1
│   ├── tv2_sweep/                         # Dữ liệu khảo sát tải & hàng đợi (TV2)
│   └── tv3_queuing/                       # Dữ liệu đối chiếu M/M/1/K (TV3)
└── report/
    ├── figures/
    │   ├── topology_5nodes.png            # Sơ đồ topology dùng cho báo cáo
    │   ├── tv1_goodput_failover.png       # Biểu đồ Goodput 1.0 s & Zoom 0.1 s (TV1)
    │   └── tv1_routing_summary.png        # Biểu đồ tổng hợp tuyến & độ ổn định (TV1)
    ├── TV1_Tong_Quan_Va_Mo_Hinh_Mang.md   # Báo cáo phần TV1 (Markdown)
    └── TV1_Tong_Quan_Va_Mo_Hinh_Mang.docx # Báo cáo phần TV1 (Word để TV4 ghép quyển)
```

> **Lưu ý:** Thư mục `../Lab a Đức` được giữ nguyên toàn vẹn làm tài liệu gốc tham chiếu.

---

## 2. Hướng dẫn Cài đặt & Biên dịch `ns-3.47`

### Phương án A: Windows Native dùng MSYS2 UCRT64 (Đã kiểm chứng trên máy Thành viên 1)
Không cần cài Ubuntu hay WSL2. Nên đặt mã nguồn `ns-3.47` ở đường dẫn **không chứa dấu cách** (ví dụ `C:\ns-3.47`).

1. **Cài MSYS2** (mặc định tại `C:\msys64`) và cài toolchain UCRT64 qua `pacman`:
   ```powershell
   C:\msys64\usr\bin\pacman.exe -S --needed --noconfirm mingw-w64-ucrt-x86_64-toolchain mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-ninja mingw-w64-ucrt-x86_64-pkgconf
   ```
2. **Tải mã nguồn `ns-3.47`:**
   ```powershell
   git -c core.longpaths=true clone --branch ns-3.47 --depth 1 https://gitlab.com/nsnam/ns-3-dev.git C:\ns-3.47
   ```
3. **Cấu hình và biên dịch các module phục vụ BTL bằng CMake + Ninja (PowerShell):**
   ```powershell
   $env:MSYSTEM = "UCRT64"
   $env:PATH = "C:\msys64\ucrt64\bin;C:\msys64\usr\bin;" + $env:PATH
   cd C:\ns-3.47
   cmake -B cmake-cache -G Ninja `
     -DCMAKE_BUILD_TYPE=Release `
     -DNS3_WARNINGS_AS_ERRORS=OFF `
     -DNS3_EXAMPLES=OFF `
     -DNS3_TESTS=OFF `
     -DNS3_PYTHON_BINDINGS=OFF `
     -DNS3_ENABLED_MODULES="core;network;internet;point-to-point;applications;flow-monitor;traffic-control"
   cmake --build cmake-cache -j
   ```

### Phương án B: Ubuntu / WSL2 Linux (Dành cho thành viên dùng Linux)
```bash
sudo apt update && sudo apt install -y g++ cmake ninja-build python3 git
git clone --branch ns-3.47 --depth 1 https://gitlab.com/nsnam/ns-3-dev.git ~/ns-3.47
cd ~/ns-3.47
cmake -B cmake-cache -G Ninja -DCMAKE_BUILD_TYPE=Release -DNS3_WARNINGS_AS_ERRORS=OFF \
  -DNS3_EXAMPLES=OFF -DNS3_TESTS=OFF -DNS3_PYTHON_BINDINGS=OFF \
  -DNS3_ENABLED_MODULES="core;network;internet;point-to-point;applications;flow-monitor;traffic-control"
cmake --build cmake-cache -j
```

### So sánh nhanh Windows MSYS2 UCRT64 vs Ubuntu Linux
| Tiêu chí | Windows (MSYS2 UCRT64) | Ubuntu Linux / WSL2 |
| :--- | :--- | :--- |
| **Kết quả mô phỏng C++ (`routing_lab.cc`)** | **Giống nhau 100%** (cùng bộ sự kiện rời rạc & bộ định tuyến) | **Giống nhau 100%** |
| **Tốc độ cài đặt trên máy Windows** | Nhanh, chạy trực tiếp không cần VM/WSL2 | Cần bật ảo hóa & cài thêm Ubuntu rootfs |
| **Giới hạn của MSYS2** | Không hỗ trợ `mininet_lab.py`, `TAP/EMU`, Python bindings (`cppyy`) | Hỗ trợ đầy đủ tất cả module Linux-only |
| **Mức độ phù hợp với BTL rút gọn** | Đáp ứng **100%** (BTL chỉ chạy thuần C++ `ns-3.47` và Python rời) | Đáp ứng 100% |

---

## 3. Chạy kiểm tra nhanh các thành phần nền

1. **Tự động build & chạy toàn bộ 11 kịch bản cơ sở của TV1:**
   ```powershell
   python scripts\run_tv1_baseline.py --ns3-dir C:\ns-3.47
   ```
   *(Trên Linux: `python3 scripts/run_tv1_baseline.py --ns3-dir ~/ns-3.47`)*
   > **Mẹo khi chạy tay binary `ns3.47-routing_lab`:** `ns-3::CommandLine` tách chuỗi tại khoảng trắng, nên nếu thư mục dự án chứa dấu cách (ví dụ `Lab CSKTM`), hãy `cd` vào thư mục đích và truyền `--prefix` tương đối không có dấu cách (VD: `--prefix=test_run`), giống cách `scripts/run_tv1_baseline.py` đang thực hiện.
2. **Kiểm tra mô phỏng hàng đợi nền `mm1.py`:**
   ```powershell
   python src\queuing\mm1.py --n 20000 --warmup 2000 --reps 5
   ```
3. **Sinh lại sơ đồ topology, biểu đồ, Dashboard tương tác và báo cáo Word TV1:**
   ```powershell
   python scripts\draw_topology.py
   python scripts\plot_tv1_charts.py
   python scripts\build_tv1_dashboard.py
   python scripts\build_report_tv1_docx.py
   ```
   Mở trực tiếp `dashboard\tv1_dashboard.html` bằng trình duyệt (Chrome/Edge) để xem hoạt họa topology 5 nút, đồ thị zoom `0.1 s` và bảng định tuyến tương tác (không cần server hay mạng).
