# ĐÁNH GIÁ ĐỘ NHẠY TẢI, LỰA CHỌN ĐƯỜNG ĐI THEO TRỌNG SỐ VÀ KHẢ NĂNG HỘI TỤ KHI ĐỨT LIÊN KẾT TRONG ĐỊNH TUYẾN ĐA NHÁNH

**Học phần:** Cơ sở Kỹ thuật Mạng (CSKTM) – Trường Điện - Điện tử, Đại học Bách khoa Hà Nội  
**Phạm vi tài liệu:** Phần báo cáo phụ trách bởi **Thành viên 1 (Nhóm trưởng – Môi trường & Kịch bản nền)** phục vụ ghép quyển báo cáo chung.

---

## Thông tin Nhóm thực hiện (04 Thành viên)

| Thành viên | Vai trò phụ trách | Họ và tên / MSSV | Phạm vi đóng góp chính |
| :--- | :--- | :--- | :--- |
| **Thành viên 1** | Nhóm trưởng – Môi trường & Kịch bản nền | **Thành** `[Họ và tên / MSSV]` | Điều phối kho mã nguồn chung; cài đặt & biên dịch `ns-3.47`; chuẩn hóa `routing_lab.cc`; chạy bộ kịch bản cơ sở (`lowerCost`, `upperCost`, `ECMP`, ngắt liên kết `t = 10 s`); viết mục Tổng quan & Mô hình mạng. |
| **Thành viên 2** | Mở rộng mô phỏng & Tự động hóa đo đạc | `[Họ và tên / MSSV]` | Mở rộng `routing_lab.cc` theo `--rate`, `--queue`, `--transport` (`UDP`/`TCP`); viết script sweep `1–12 Mbps` và xuất log thống kê. |
| **Thành viên 3** | Mô hình hàng đợi & Đối chiếu lý thuyết | `[Họ và tên / MSSV]` | Mở rộng `mm1.py` sang `mm1_k.py` ($M/M/1/K$); soạn Cơ sở lý thuyết và đối chiếu giải tích – mô phỏng ($W_q$, $P_B$). |
| **Thành viên 4** | Trực quan hóa, Phân tích & Biên tập báo cáo | `[Họ và tên / MSSV]` | Vẽ 03 biểu đồ từ CSV; phân tích nguyên nhân kỹ thuật; tổng hợp quyển báo cáo và slide bảo vệ. |

---

## 1. Tổng quan đề tài

### 1.1. Đặt vấn đề
Trong các mạng chuyển mạch gói IP hiện đại, lưu lượng giữa cặp nút nguồn – đích thường có nhiều hơn một đường đi vật lý nhằm tăng độ tin cậy và tận dụng tài nguyên truyền dẫn. Khi xuất hiện các tuyến song song có độ trễ lan truyền và trọng số định tuyến (metric/cost) khác nhau, hành vi của mạng phụ thuộc đồng thời vào ba yếu tố cốt lõi:
1. **Chính sách định tuyến theo trọng số (Metric/Cost & ECMP):** quyết định lưu lượng dồn vào nhánh chính trễ thấp, đi theo nhánh dự phòng hay chia tải đồng chi phí.
2. **Độ nhạy tải và tắc nghẽn cục bộ ở tầng hàng đợi – giao vận:** khi tốc độ nguồn tăng vượt ngưỡng dung lượng liên kết cổ chai, lưu lượng không kiểm soát tắc nghẽn (UDP) gây tràn bộ đệm và rớt gói hàng loạt, trong khi TCP tự điều chỉnh cửa sổ tắc nghẽn để ổn định thông lượng.
3. **Khả năng tái hội tụ và phục hồi khi xảy ra sự cố liên kết trục:** khi một liên kết trên nhánh chính bị đứt giữa phiên truyền, bảng định tuyến cần tính toán lại để chuyển hướng lưu lượng sang nhánh dự phòng, kéo theo biến động thông lượng tức thời (goodput) và độ trễ đầu-cuối.

### 1.2. Mục tiêu và Phạm vi thực hiện
Đề tài được triển khai theo lộ trình thu gọn thực hành 07 ngày, kế thừa trực tiếp hai tệp lab mẫu của trợ giảng (`routing_lab.cc` và `mm1.py`) nhằm đạt các mục tiêu:
- Thiết lập môi trường mô phỏng sự kiện rời rạc **`ns-3.47`** và chuẩn hóa kho mã nguồn chung phục vụ 04 thành viên phát triển song song.
- Khảo sát và kiểm chứng định lượng ảnh hưởng của trọng số liên kết (`lowerCost`, `upperCost`), cơ chế chia tải đồng chi phí (`RandomEcmpRouting`) và phản ứng hội tụ khi ngắt liên kết `n1–n3` tại thời điểm $t = 10\text{ s}$ trên cấu trúc mạng 05 nút bất đối xứng.
- Tạo nền mã nguồn mở rộng (`[TV2 EXTENSION HOOK]`) và giao ước schema CSV chuẩn để Thành viên 2 khảo sát độ nhạy tải `1–12 Mbps` (UDP vs TCP), Thành viên 3 đối chiếu lý thuyết hàng đợi $M/M/1/K$, và Thành viên 4 trực quan hóa 03 biểu đồ báo cáo.

### 1.3. Nền tảng công cụ & So sánh môi trường triển khai
- **Trình mô phỏng mạng:** `ns-3.47` (mã nguồn gốc từ `gitlab.com/nsnam/ns-3-dev`, nhánh tag `ns-3.47`), biên dịch bằng CMake 4.0.2 + Ninja 1.12.1 và trình biên dịch GCC 15.1.0 (`MSYS2 UCRT64`) với các module: `core`, `network`, `internet`, `point-to-point`, `applications`, `flow-monitor`, `traffic-control`.
- **Công cụ Python:** Python 3.14 chạy độc lập cho tự động hóa kịch bản (`scripts/run_tv1_baseline.py`), mô hình hàng đợi (`src/queuing/mm1.py`), trực quan hóa (`matplotlib`) và xuất báo cáo (`python-docx`).
- **Đối chiếu môi trường Windows (MSYS2 UCRT64) vs Ubuntu Linux:** Việc biên dịch thuần C++ `ns-3.47` trên MSYS2 UCRT64 cho kết quả mô phỏng sự kiện rời rạc và bảng định tuyến **giống nhau 100%** so với Ubuntu/WSL2 do dùng chung lõi C++ `ns-3.47`, không phụ thuộc máy ảo hay WSL2. Hạn chế duy nhất của MSYS2 (không chạy `mininet_lab.py`, `TAP/EMU` hay `cppyy`) không ảnh hưởng đến phạm vi đề tài.

---

## 2. Mô hình mạng và Thiết kế thực nghiệm

### 2.1. Cấu trúc Topology 05 nút bất đối xứng
Cấu trúc mạng mô phỏng kế thừa trực tiếp từ `routing_lab.cc` gồm 05 nút (`n0`–`n4`) kết nối điểm–điểm (`PointToPointHelper`), tạo thành 02 nhánh lõi song song bất đối xứng về độ trễ lan truyền giữa nút nguồn `n0` và nút hợp lưu `n3`, nối tiếp ra nút đích `n4` qua liên kết truy nhập `n3–n4`.

![Sơ đồ cấu trúc mạng 05 nút hai nhánh bất đối xứng](figures/topology_5nodes.png)

*Hình 1: Sơ đồ cấu trúc mạng 05 nút hai nhánh bất đối xứng và vị trí tiêm sự cố đứt liên kết `n1–n3` lúc $t = 10\text{ s}$.*

### 2.2. Bảng phân hoạch Subnet, Địa chỉ IP và Tham số liên kết

| Liên kết | Subnet | Đầu A (IP) | Đầu B (IP) | Băng thông | Trễ lan truyền | Trọng số mặc định | Vai trò trong mô hình |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `n0 – n1` | `10.2.1.0/24` | `n0`: `10.2.1.1` | `n1`: `10.2.1.2` | `10 Mbps` | `2 ms` | `upperCost = 1` | Chặng 1 nhánh chính (trễ thấp) |
| `n1 – n3` | `10.2.2.0/24` | `n1`: `10.2.2.1` | `n3`: `10.2.2.2` | `10 Mbps` | `2 ms` | `upperCost = 1` | Chặng 2 nhánh chính; bị `SetDown` lúc $t = 10\text{ s}$ |
| `n0 – n2` | `10.2.3.0/24` | `n0`: `10.2.3.1` | `n2`: `10.2.3.2` | `10 Mbps` | `8 ms` | `lowerCost = 3` | Chặng 1 nhánh dự phòng (trễ cao) |
| `n2 – n3` | `10.2.4.0/24` | `n2`: `10.2.4.1` | `n3`: `10.2.4.2` | `10 Mbps` | `8 ms` | `lowerCost = 3` | Chặng 2 nhánh dự phòng (trễ cao) |
| `n3 – n4` | `10.2.5.0/24` | `n3`: `10.2.5.1` | `n4`: `10.2.5.2` | `10 Mbps` | `1 ms` | `1` | Liên kết truy nhập tới nút đích `n4` |

**Nhận xét đặc tính trễ đường đi (Propagation-only One-way Delay):**
- **Qua nhánh trên (`n0 → n1 → n3 → n4`):** $2 + 2 + 1 = 5\text{ ms}$ (phần lõi $4\text{ ms}$).
- **Qua nhánh dưới (`n0 → n2 → n3 → n4`):** $8 + 8 + 1 = 17\text{ ms}$ (phần lõi $16\text{ ms}$).
- Độ chênh lệch trễ truyền dẫn một chiều giữa hai nhánh là **$\Delta d = +12\text{ ms}$**.

### 2.3. Cấu hình lưu lượng, Kịch bản tiêm sự cố và Nâng cấp mã nguồn nền
Trong cấu hình cơ sở của Thành viên 1 (`src/ns3/routing_lab.cc`):
- **Đích nhận (`PacketSink` tại `n4`):** lắng nghe tại `10.2.5.2:9000` (giao thức UDP) trong khoảng $t \in [0, 23]\text{ s}$.
- **Nguồn phát (`OnOffHelper` tại `n0`):** phát lưu lượng hằng `1 Mbps`, kích thước gói `1000 bytes` (tương ứng $125\text{ gói/s}$, chu kỳ phát trung bình $8\text{ ms/gói}$) trong khoảng $t \in [1, 21]\text{ s}$.
- **Tiêm sự cố (`--fail=true`):** tại $t = 10\text{ s}$, hàm `FailAndRecompute()` gọi `SetDown()` trên cả hai giao diện đầu cuối của liên kết `n1–n3` (`n1:if2` và `n3:if1`) và kích hoạt ngay `Ipv4GlobalRoutingHelper::RecomputeRoutingTables()`.
- **Nâng cấp so với bản gốc của `Lab a Đức` (giữ nguyên 100% tương thích các cờ cũ):**
  - `--upperCost` (mặc định `1`): cho phép điều chỉnh chi phí nhánh trên (`n0–n1–n3`) để khảo sát thêm trường hợp ưu tiên nhánh dự phòng ngay từ đầu (`upperCost=3, lowerCost=1`).
  - `--ecmp` (mặc định `false`): cấu hình `ns3::Ipv4GlobalRouting::RandomEcmpRouting` **trước** `InternetStackHelper::Install()`, giúp kích hoạt chia tải ngẫu nhiên khi hai nhánh có tổng trọng số bằng nhau (`upperCost = lowerCost = 1`).
  - `--sampleInterval` (mặc định `1.0 s`): cho phép thu nhỏ chu kỳ lấy mẫu xuống `0.1 s` để quan sát mịn diễn biến goodput ngay quanh mốc đứt liên kết $t = 10\text{ s}$.
  - `--pcap` (mặc định `false`): tắt ghi `.pcap` mặc định để giữ sạch kho mã nguồn, chỉ bật khi cần phân tích gói tin chi tiết.

### 2.4. Ma trận 03 Kịch bản chung và Bộ 11 Kịch bản cơ sở của Thành viên 1
Theo kế hoạch chung của nhóm, bộ thực nghiệm chia làm 03 kịch bản lớn:
1. **Kịch bản 1 – Ảnh hưởng của trọng số định tuyến:** Khảo sát `lowerCost ∈ {1, 3, 5}`, bổ sung cấu hình ECMP và cấu hình ưu tiên nhánh dự phòng (`upperCost=3, lowerCost=1`).
2. **Kịch bản 2 – Khảo sát độ nhạy tải & nghẽn cục bộ (TV2 mở rộng):** Quét tốc độ `1–12 Mbps` với UDP và TCP, thay đổi kích thước hàng đợi nút cổ chai.
3. **Kịch bản 3 – Tiêm sự cố ngắt liên kết trục tại $t = 10\text{ s}$:** So sánh bảng định tuyến tại $t = 2\text{ s}$ vs $t = 11\text{ s}$ và diễn biến goodput trước/trong/sau sự cố.

Để làm cơ sở kiểm chứng cho toàn nhóm, Thành viên 1 đã tự động hóa và chạy **11 kịch bản nền** thông qua `scripts/run_tv1_baseline.py`, bao gồm:
- **Nhóm đối chứng trọng số & sự cố (lấy mẫu `1.0 s`):** `lc1_nofail`, `lc1_fail`, `lc3_nofail`, `lc3_fail`, `lc5_nofail`, `lc5_fail`.
- **Nhóm chia tải & ưu tiên nhánh dự phòng (lấy mẫu `1.0 s`):** `lc1_ecmp_fail` (`upperCost=1, lowerCost=1, ecmp=true`), `uc3_lc1_fail` (`upperCost=3, lowerCost=1, ecmp=false`).
- **Nhóm lấy mẫu độ phân giải cao `0.1 s` (soi vùng chuyển tiếp $t = 10\text{ s}$):** `lc3_fail_fine01s`, `lc1_ecmp_fail_fine01s`, `uc3_lc1_fail_fine01s`.

---

## 3. Kết quả triển khai môi trường và Kiểm chứng kịch bản cơ sở (TV1)

### 3.1. Bảng tổng hợp kết quả mô phỏng 11 kịch bản cơ sở (`summary_tv1_baseline.csv`)
Toàn bộ 11 kịch bản đều biên dịch và thực thi thành công trên `ns-3.47`, xuất đủ cặp tệp `-tables.txt` và `-goodput.csv` vào `results/tv1_baseline/`:

| Kịch bản | `upperCost` | `lowerCost` | `ecmp` | `fail` | Chu kỳ mẫu (s) | Tổng byte nhận (`total_rx_bytes`) | Goodput TB $2–10\text{ s}$ (Mbps) | Goodput nhỏ nhất $10–11\text{ s}$ (Mbps) | Goodput TB $12–21\text{ s}$ (Mbps) | Tuyến tại `n0` lúc $t = 2\text{ s}$ | Tuyến tại `n0` lúc $t = 11\text{ s}$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| `lc1_nofail` | 1 | 1 | false | false | 1.0 | 2,499,000 | 0.9991 | 1.0000 | 1.0000 | `10.2.1.2` \| `10.2.3.2` | `10.2.1.2` \| `10.2.3.2` |
| `lc1_fail` | 1 | 1 | false | true | 1.0 | 2,499,000 | 0.9991 | 0.9840 | 1.0000 | `10.2.1.2` \| `10.2.3.2` | `10.2.3.2 (if2,UG)` |
| `lc3_nofail` | 1 | 3 | false | false | 1.0 | 2,499,000 | 0.9991 | 1.0000 | 1.0000 | `10.2.1.2 (if1,UG)` | `10.2.1.2 (if1,UG)` |
| `lc3_fail` | 1 | 3 | false | true | 1.0 | 2,499,000 | 0.9991 | 0.9840 | 1.0000 | `10.2.1.2 (if1,UG)` | `10.2.3.2 (if2,UG)` |
| `lc5_nofail` | 1 | 5 | false | false | 1.0 | 2,499,000 | 0.9991 | 1.0000 | 1.0000 | `10.2.1.2 (if1,UG)` | `10.2.1.2 (if1,UG)` |
| `lc5_fail` | 1 | 5 | false | true | 1.0 | 2,499,000 | 0.9991 | 0.9840 | 1.0000 | `10.2.1.2 (if1,UG)` | `10.2.3.2 (if2,UG)` |
| `lc1_ecmp_fail` | 1 | 1 | true | true | 1.0 | 2,499,000 | 0.9982 | 0.9920 | 1.0000 | `10.2.1.2` \| `10.2.3.2` | `10.2.3.2 (if2,UG)` |
| `uc3_lc1_fail` | 3 | 1 | false | true | 1.0 | 2,499,000 | 0.9973 | 1.0000 | 1.0000 | `10.2.3.2 (if2,UG)` | `10.2.3.2 (if2,UG)` |
| `lc3_fail_fine01s` | 1 | 3 | false | true | 0.1 | 2,499,000 | 1.0005 | 0.8800 | 0.9996 | `10.2.1.2 (if1,UG)` | `10.2.3.2 (if2,UG)` |
| `lc1_ecmp_fail_fine01s` | 1 | 1 | true | true | 0.1 | 2,499,000 | 0.9995 | 0.9600 | 0.9996 | `10.2.1.2` \| `10.2.3.2` | `10.2.3.2 (if2,UG)` |
| `uc3_lc1_fail_fine01s` | 3 | 1 | false | true | 0.1 | 2,499,000 | 0.9995 | 0.9600 | 0.9996 | `10.2.3.2 (if2,UG)` | `10.2.3.2 (if2,UG)` |

*(Ghi chú: Tổng byte phát của nguồn `OnOffHelper` `1 Mbps` trong $20\text{ s}$ với gói `1000 B` là `2,499,000 bytes` tương ứng `2,499` gói tin, không có gói nào bị mất trong các kịch bản tải nhẹ `1 Mbps`.)*

### 3.2. Phân tích bảng định tuyến trước ($t = 2\text{ s}$) và sau sự cố ($t = 11\text{ s}$)
Trích xuất trực tiếp từ tệp log `Ipv4GlobalRouting` tại nút nguồn `Node: 0` hướng tới mạng đích `10.2.5.0/24` (và host đích `10.2.5.2`):

- **Trường hợp 1 – Mặc định ưu tiên nhánh trên (`lc3_fail`: `upperCost = 1, lowerCost = 3`):**
  - Tại $t = 2\text{ s}$ (tổng cost nhánh trên = $2$ < nhánh dưới = $6$):
    ```text
    10.2.5.0        10.2.1.2        255.255.255.0   UG    -   -   -   1
    ```
    Lưu lượng đi qua cổng `if1` tới `n1` (`10.2.1.2`).
  - Tại $t = 11\text{ s}$ (sau khi `n1–n3` bị `SetDown` lúc $t = 10\text{ s}$ và tính lại bảng định tuyến):
    ```text
    10.2.5.0        10.2.3.2        255.255.255.0   UG    -   -   -   2
    ```
    `Node: 0` loại bỏ tuyến qua `10.2.1.2` và hội tụ hoàn toàn sang cổng `if2` qua `n2` (`10.2.3.2`). Đồng thời tại `Node: 1`, tuyến định tuyến rút gọn chỉ còn default route `0.0.0.0 -> 10.2.1.1`.
  - Với `lowerCost = 5` (`lc5_fail`, tổng cost nhánh dưới = $10$), hành vi chọn tuyến hoàn toàn tương đồng với `lowerCost = 3` vì cả hai đều thỏa mãn $\text{cost}_{\text{trên}} < \text{cost}_{\text{dưới}}$.

- **Trường hợp 2 – Đồng chi phí và ECMP (`lc1_fail` vs `lc1_ecmp_fail`: `upperCost = lowerCost = 1`):**
  - Tại $t = 2\text{ s}$, bảng `Ipv4GlobalRouting` của `Node: 0` ghi nhận **cả hai tuyến song song** tới `10.2.5.0/24`:
    ```text
    10.2.5.0        10.2.1.2        255.255.255.0   UG    -   -   -   1
    10.2.5.0        10.2.3.2        255.255.255.0   UG    -   -   -   2
    ```
  - Khi `--ecmp=false` (`lc1_fail`), `ns-3` luôn chọn mục đầu tiên (`10.2.1.2`) nên ứng xử giống hệt `lc3_fail`. Khi `--ecmp=true` (`lc1_ecmp_fail`), từng gói tin được phân bổ ngẫu nhiên giữa hai nhánh (trễ $5\text{ ms}$ và $17\text{ ms}$), khiến goodput từng khoảng $1\text{ s}$ trước sự cố dao động nhẹ trong dải `0.9920–1.0080 Mbps`. Sau $t = 10\text{ s}$, tuyến qua `10.2.1.2` biến mất, chỉ còn `10.2.3.2 (if2,UG)`.

- **Trường hợp 3 – Ưu tiên nhánh dự phòng ngay từ đầu (`uc3_lc1_fail`: `upperCost = 3, lowerCost = 1`):**
  - Do nhánh dưới có tổng chi phí $2 < 6$, `Node: 0` trỏ thẳng tới `10.2.3.2 (if2,UG)` ở **cả hai mốc $t = 2\text{ s}$ và $t = 11\text{ s}$**, hoàn toàn miễn nhiễm trước sự cố đứt `n1–n3`.

### 3.3. Phân tích diễn biến Goodput quanh thời điểm sự cố $t = 10\text{ s}$

![Diễn biến Goodput khi chuyển hướng định tuyến và ngắt liên kết lúc t = 10 s](figures/tv1_goodput_failover.png)

*Hình 2: Diễn biến Goodput toàn phiên ($\Delta t = 1.0\text{ s}$) và phóng đại vùng hội tụ quanh mốc sự cố $t = 10\text{ s}$ ($\Delta t = 0.1\text{ s}$).*

![Tổng hợp hành vi định tuyến và độ ổn định thông lượng TV1](figures/tv1_routing_summary.png)

*Hình 3: Trạng thái chuyển tuyến tại nút nguồn `n0` theo thời gian và đối chiếu Goodput nhỏ nhất trong đoạn $t \in [10, 11]\text{ s}$.*

1. **Cơ chế sụt nhẹ Goodput dù không mất gói (`lc3_fail` vs `lc3_nofail`):**
   - Trong `lc3_nofail`, cửa sổ $[10, 11]\text{ s}$ đạt `1.0000 Mbps` và cửa sổ $[21, 22]\text{ s}$ là `0.0000 Mbps` (gói cuối đến đích trước $t = 21\text{ s}$).
   - Trong `lc3_fail`, cửa sổ $[10, 11]\text{ s}$ giảm xuống `0.9840 Mbps` (`123` gói thay vì `125` gói), còn cửa sổ $[21, 22]\text{ s}$ xuất hiện `0.0160 Mbps` (`2` gói) trong khi `total_rx_bytes` vẫn là `2,499,000 bytes`.
   - **Giải thích kỹ thuật:** `RecomputeRoutingTables()` cập nhật bảng định tuyến tức thời tại $t = 10\text{ s}$ nên không rớt gói, nhưng việc chuyển từ nhánh $5\text{ ms}$ sang nhánh $17\text{ ms}$ tạo ra bước nhảy độ trễ $+12\text{ ms}$ ($\approx 1.5$ chu kỳ gói $8\text{ ms}$). Hệ quả là $02$ gói tin bị dịch pha vượt qua ranh giới đo tại $t = 11\text{ s}$ và dồn ra phần đuôi sau $t = 21\text{ s}$.
2. **Quan sát ở độ phân giải mịn `0.1 s` (`*_fine01s`):**
   - Ở tốc độ `1 Mbps` (1 gói/8 ms), mỗi cửa sổ `0.1 s` chứa $12.5$ gói nên trạng thái ổn định tự nhiên dao động giữa `12` gói (`0.9600 Mbps`) và `13` gói (`1.0400 Mbps`).
   - Tại thời điểm `t = 10.1 s` của `lc3_fail_fine01s`, goodput tụt xuống **`0.8800 Mbps`** (`11` gói) phản ánh trực tiếp khoảng trễ truyền dẫn $+12\text{ ms}$ khi chuyển nhánh; ngay từ `t = 10.2 s` trở đi, lưu lượng hồi phục ổn định về dải `0.9600–1.0400 Mbps`.
   - Trái lại, `uc3_lc1_fail_fine01s` giữ nguyên mức sàn `0.9600 Mbps` trong toàn bộ đoạn $t \in [10, 11]\text{ s}$, khẳng định tuyến `n0–n2–n3` không chịu tác động của sự cố `n1–n3`.

### 3.4. Kiểm tra môi trường hàng đợi nền `mm1.py` & Trực quan hóa tương tác
- **Kiểm tra `mm1.py`:** Kết quả chạy kiểm tra `python src\queuing\mm1.py --n 20000 --warmup 2000 --reps 5` cho thấy độ trễ xếp hàng trung bình mô phỏng bám sát giá trị giải tích $W_q = \frac{\rho}{\mu - \lambda}$ (với $\mu = 1000\text{ gói/s}$): ví dụ tại $\rho = 0.2$ đạt `0.2491 ms` (lý thuyết `0.2500 ms`), tại $\rho = 0.6$ đạt `1.4759 ms` (lý thuyết `1.5000 ms`), sẵn sàng cho Thành viên 3 mở rộng sang $M/M/1/K$.
- **Dashboard tương tác TV1:** Toàn bộ 11 kịch bản thực nghiệm, hoạt họa chuyển hướng gói tin trên topology 5 nút, đồ thị zoom `0.1 s` và bảng định tuyến `Node: 0` đã được đóng gói thành ứng dụng web offline tại [`dashboard/tv1_dashboard.html`](../dashboard/tv1_dashboard.html) phục vụ trình chiếu bảo vệ.
