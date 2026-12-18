# Đặc tả Tham số & Kịch bản Chuẩn (Deliverable Ngày 1–2)

**Dự án:** Bài tập lớn Cơ sở Kỹ thuật Mạng (CSKTM) – Nhóm 04 thành viên  
**Đề tài:** Đánh giá độ nhạy tải, lựa chọn đường đi theo trọng số và khả năng hội tụ khi đứt liên kết trong định tuyến đa nhánh (nền tảng `ns-3.47`, mở rộng từ `routing_lab.cc` & `mm1.py`).

---

## 1. Kiến trúc Topology mạng 5 nút (`routing_lab.cc`)

Mạng gồm 5 nút (`n0`–`n4`), tổ chức thành 2 nhánh lõi bất đối xứng về trễ truyền dẫn giữa `n0` và `n3`, nối tiếp tới đích `n4` qua liên kết truy nhập `n3–n4`:

```
            10 Mbps, 2 ms (upperCost)         10 Mbps, 2 ms (upperCost)
        +------------------------------- n1 ------------------------------+
        |   10.2.1.0/24                  |                  10.2.2.0/24   |   [ĐỨT TẠI t = 10 s]
  n0 ---+                                                                 +--- n3 ----------- n4
 (Nguồn)|   10.2.3.0/24                                     10.2.4.0/24   |     10.2.5.0/24   (Đích :9000)
        +------------------------------- n2 ------------------------------+     10 Mbps, 1 ms, cost=1
            10 Mbps, 8 ms (lowerCost)         10 Mbps, 8 ms (lowerCost)
```

### Bảng phân hoạch Subnet, Địa chỉ IP và Tham số liên kết

| Liên kết | Subnet | Đầu A (IP) | Đầu B (IP) | Băng thông | Trễ truyền dẫn | Trọng số mặc định | Ghi chú |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `n0 – n1` | `10.2.1.0/24` | `n0`: `10.2.1.1` | `n1`: `10.2.1.2` | `10 Mbps` | `2 ms` | `upperCost = 1` | Nhánh chính (trễ thấp) |
| `n1 – n3` | `10.2.2.0/24` | `n1`: `10.2.2.1` | `n3`: `10.2.2.2` | `10 Mbps` | `2 ms` | `upperCost = 1` | Bị `SetDown` lúc `t = 10 s` khi `fail=true` |
| `n0 – n2` | `10.2.3.0/24` | `n0`: `10.2.3.1` | `n2`: `10.2.3.2` | `10 Mbps` | `8 ms` | `lowerCost = 3` | Nhánh dự phòng (trễ cao) |
| `n2 – n3` | `10.2.4.0/24` | `n2`: `10.2.4.1` | `n3`: `10.2.4.2` | `10 Mbps` | `8 ms` | `lowerCost = 3` | Nhánh dự phòng (trễ cao) |
| `n3 – n4` | `10.2.5.0/24` | `n3`: `10.2.5.1` | `n4`: `10.2.5.2` | `10 Mbps` | `1 ms` | `1` | Liên kết truy nhập nút đích |

### Tham số lưu lượng & thời gian mô phỏng mặc định (Kịch bản nền TV1)
- **Đích nhận (`PacketSink` tại `n4`):** `10.2.5.2:9000`, hoạt động `0 s -> 23 s`.
- **Nguồn phát (`OnOffHelper` UDP tại `n0`):** Constant Rate `1 Mbps`, kích thước gói `1000 bytes`, phát từ `1 s -> 21 s`.
- **Thời gian mô phỏng:** `23 s`.
- **Ảnh chụp bảng định tuyến (`-tables.txt`):** tại `t = 2 s` (trước sự cố) và `t = 11 s` (sau sự cố `t = 10 s`).
- **Chu kỳ lấy mẫu Goodput (`-goodput.csv`):** mặc định `1.0 s` (hỗ trợ `0.1 s` để soi chi tiết vùng hội tụ quanh `t = 10 s`).

---

## 2. Giao ước Tham số CLI (`src/ns3/routing_lab.cc`)

### 2.1. Các cờ TV1 đã triển khai (giữ tương thích 100% cờ gốc của `Lab a Đức`)

| Cờ CLI | Kiểu | Mặc định | Ý nghĩa & Phạm vi |
| :--- | :--- | :---: | :--- |
| `--fail` | `bool` | `true` | Có ngắt liên kết `n1–n3` tại `t = 10 s` và gọi `RecomputeRoutingTables()` hay không |
| `--lowerCost` | `uint32_t` | `3` | Trọng số mỗi chặng nhánh dưới `n0–n2` và `n2–n3` (`1..65535`) |
| `--upperCost` | `uint32_t` | `1` | Trọng số mỗi chặng nhánh trên `n0–n1` và `n1–n3` (`1..65535`) |
| `--ecmp` | `bool` | `false` | Bật/tắt `Ipv4GlobalRouting::RandomEcmpRouting` (chia tải khi 2 nhánh bằng tổng metric) |
| `--sampleInterval` | `double` | `1.0` | Chu kỳ lấy mẫu goodput (giây, `0 < sampleInterval <= 10.0`) |
| `--prefix` | `string` | `"route"` | Tiền tố đường dẫn xuất `<prefix>-tables.txt` và `<prefix>-goodput.csv` |
| `--pcap` | `bool` | `false` | Bật/tắt xuất các tệp `.pcap` (tắt mặc định để tránh rác kho mã nguồn) |

### 2.2. Các cờ mở rộng chuẩn bị cho TV2 (`[TV2 EXTENSION HOOK]`)
Để tránh xung đột giao diện giữa các thành viên, TV2 cần giữ nguyên các cờ ở mục 2.1 và bổ sung thêm:
- `--transport`: `"udp"` (mặc định, `OnOffHelper`) hoặc `"tcp"` (`BulkSendHelper`).
- `--rate`: Tốc độ phát ứng dụng UDP, ví dụ `"1Mbps"`..`"12Mbps"` (mặc định `"1Mbps"`).
- `--queue`: Kích thước hàng đợi `DropTailQueue<Packet>` tính theo gói tại các thiết bị mạng (ví dụ `20`, `50`, `100` gói; lưu ý gỡ root queue disc nếu đo hàng đợi thiết bị thuần theo mẫu `network_lab.cc`).
- `--run`: Chỉ số `RngSeedManager::SetRun(run)` để lặp thống kê khi cần.

---

## 3. Ma trận 03 Kịch bản Trọng tâm & Bộ Kịch bản Cơ sở TV1

| Kịch bản | Mục tiêu kỹ thuật | Tham số quét chuẩn | Đầu ra & Trách nhiệm |
| :--- | :--- | :--- | :--- |
| **KB1 – Trọng số định tuyến & Chia tải** | So sánh nhánh chính vs nhánh dự phòng vs chia tải đồng chi phí | `lowerCost={1,3,5}`, `upperCost={1,3}`, `ecmp={false,true}`, `fail=false/true` | TV1 (`results/tv1_baseline/`) |
| **KB2 – Độ nhạy tải & Nghẽn cục bộ** | Khảo sát bão hòa thông lượng, rớt gói và độ trễ xếp hàng khi tải tăng | `rate={1,2,4,6,8,9,10,11,12} Mbps`, `transport={udp,tcp}`, `queue={20,50}` | TV2 (`results/tv2_sweep/`) |
| **KB3 – Tiêm sự cố ngắt liên kết (`t = 10 s`)** | Đo mức sụt goodput, thời gian tái hội tụ và bảng định tuyến trước/sau đứt | `fail=true`, `sampleInterval={1.0, 0.1}`, đối chiếu UDP vs TCP | TV1 (nền UDP) + TV2 (đối chiếu TCP/UDP) |

### Danh sách 11 lần chạy chuẩn của TV1 (`scripts/run_tv1_baseline.py`)
1. `lc1_nofail`: `upperCost=1, lowerCost=1, ecmp=false, fail=false, sampleInterval=1.0`
2. `lc1_fail`: `upperCost=1, lowerCost=1, ecmp=false, fail=true, sampleInterval=1.0`
3. `lc3_nofail`: `upperCost=1, lowerCost=3, ecmp=false, fail=false, sampleInterval=1.0`
4. `lc3_fail`: `upperCost=1, lowerCost=3, ecmp=false, fail=true, sampleInterval=1.0`
5. `lc5_nofail`: `upperCost=1, lowerCost=5, ecmp=false, fail=false, sampleInterval=1.0`
6. `lc5_fail`: `upperCost=1, lowerCost=5, ecmp=false, fail=true, sampleInterval=1.0`
7. `lc1_ecmp_fail`: `upperCost=1, lowerCost=1, ecmp=true, fail=true, sampleInterval=1.0`
8. `uc3_lc1_fail`: `upperCost=3, lowerCost=1, ecmp=false, fail=true, sampleInterval=1.0`
9. `lc3_fail_fine01s`: `upperCost=1, lowerCost=3, ecmp=false, fail=true, sampleInterval=0.1`
10. `lc1_ecmp_fail_fine01s`: `upperCost=1, lowerCost=1, ecmp=true, fail=true, sampleInterval=0.1`
11. `uc3_lc1_fail_fine01s`: `upperCost=3, lowerCost=1, ecmp=false, fail=true, sampleInterval=0.1`

---

## 4. Quy ước Định dạng Dữ liệu & Schema CSV

1. **`<prefix>-goodput.csv` (TV1 & TV2):**
   - Cột: `time_s,goodput_Mbps`
2. **`<prefix>-tables.txt` (TV1):**
   - Xuất trực tiếp từ `Ipv4GlobalRoutingHelper::PrintRoutingTableAllAt` tại `2.0 s` và `11.0 s`.
3. **`results/tv1_baseline/summary_tv1_baseline.csv` (TV1):**
   - Cột: `scenario,upperCost,lowerCost,ecmp,fail,sampleInterval,total_rx_bytes,mean_before_10s_Mbps,min_around_10s_Mbps,mean_after_10s_Mbps,route_t2s,route_t11s`
4. **`results/tv2_sweep/sweep_load_summary.csv` (Đề xuất cho TV2):**
   - Cột: `transport,rate_Mbps,queue_packets,tx_packets,rx_packets,loss_rate_pct,goodput_Mbps,mean_delay_ms,queue_drops`
5. **`results/tv3_queuing/mm1k_comparison.csv` (Đề xuất cho TV3):**
   - Cột: `K,rho,sim_Wq_ms,sd_Wq_ms,theory_Wq_ms,sim_PB,theory_PB`

---

## 5. Danh mục 03 Biểu đồ Trọng tâm (TV4)
1. **Biểu đồ 1:** Diễn biến Goodput theo thời gian quanh sự cố đứt liên kết `t = 10 s` (so sánh `lowerCost` và ECMP).
2. **Biểu đồ 2:** Thông lượng đạt được & tỷ lệ mất gói theo tốc độ nguồn (`1 – 12 Mbps`) đối chiếu UDP vs TCP.
3. **Biểu đồ 3:** Độ trễ xếp hàng trung bình $W_q$ và xác suất rớt gói $P_B$ theo hệ số tải $\rho$ (mô phỏng `mm1_k.py` vs giải tích $M/M/1/K$).
