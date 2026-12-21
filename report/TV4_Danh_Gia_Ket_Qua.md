# Đánh giá Kết quả và Giải thích Nguyên nhân Kỹ thuật (TV4)

> Trạng thái: **Biểu đồ 1 đã có số liệu thật** (từ `results/tv1_baseline/`). **Biểu đồ 2 và 3 còn chỗ trống `[ĐIỀN]`**
> chờ dữ liệu TV2 (`results/tv2_sweep/sweep_load_summary.csv`) và TV3 (`results/tv3_queuing/mm1k_comparison.csv`).
> Các nhận định ghi "giả thuyết" là dự đoán lý thuyết cần đối chiếu với số liệu thật trước khi đưa vào báo cáo cuối.

## 1. Biểu đồ 1: Diễn biến goodput quanh sự cố ngắt liên kết n1–n3 (t = 10 s)

**Cách đọc.** Nguồn UDP 1 Mbps, gói 1000 byte, nên mỗi 0,1 s có 12,5 gói. Số gói mỗi ô chỉ là 12 hoặc 13, tương ứng goodput 0,96 hoặc 1,04 Mbps.
Dao động này là hiệu ứng lượng tử hóa của việc đếm gói, không phải mất gói. Vì vậy biểu đồ vẽ số gói mỗi ô thay vì Mbps.

**Kết quả (số liệu thật).**

| Kịch bản | Hành vi quanh t = 10 s | Bảng định tuyến t = 2 s → t = 11 s |
|---|---|---|
| `lc3_fail` (upper=1, lower=3) | Có đúng 1 ô bất thường: **t = 10,1 s chỉ nhận 11 gói**, ô sau về lại 12–13 gói | nhánh trên (if1) → nhánh dưới (if2) |
| `lc1_ecmp_fail` (ECMP) | Không có ô bất thường sau t = 10 s. Có 7 ô 11 gói rải rác (2,6; 2,8; 4,2; 4,7; 5,7; 7,6; 9,0 s) và **tất cả nằm trước sự cố** | 2 nhánh (if1, if2) → chỉ còn nhánh dưới |
| `uc3_lc1_fail` (upper=3, lower=1) | Không có ô bất thường nào, vì đã đi nhánh dưới từ đầu, link n1–n3 đứt không ảnh hưởng đường đi | nhánh dưới (if2) → nhánh dưới (if2) |

Tổng số gói nhận được trong CSV là **2499 ở cả 11 kịch bản**, kể cả các kịch bản không ngắt link (`*_nofail`). Nguồn phát 20 s × 125 gói/s = 2500 gói theo lý thuyết.
Số gói **phát** thực tế cũng là 2499, không phải 2500: trong `routing_lab.cc`, `OnOffHelper` phát gói đầu tiên sau một khoảng 8 ms kể từ lúc bắt đầu (t = 1,008 s; khớp với ô đo đầu tiên 1,0–1,1 s chỉ có 11 gói) và dừng ở t = 21 s, nên có 2499 gói từ 1,008 s đến 20,992 s. Vậy **nhận 2499 trên 2499 gói phát: không mất gói nào ở cả 11 kịch bản**, kể cả khi đứt link.

**Giải thích nguyên nhân.**

1. *Ô 11 gói của `lc3_fail`:* sau khi đổi sang nhánh dưới, tổng trễ truyền dẫn tăng. Nhánh trên có 2 chặng × 2 ms, nhánh dưới có 2 chặng × 8 ms, nên chênh khoảng 12 ms.
   Gói gửi ngay trước và sau thời điểm đổi đường tới đích lệch pha so với nhịp bình thường, nên một gói rơi sang ô đo kế tiếp. Đó là **gói bị trễ chứ không bị mất**, vì tổng số gói không đổi so với kịch bản không đứt link.
2. *ECMP có ô 11 gói trước sự cố:* ECMP ngẫu nhiên chia gói qua hai nhánh có trễ khác nhau (2 ms/chặng so với 8 ms/chặng), nên gói đến đích không đều nhịp. Sau khi n1–n3 đứt, chỉ còn một nhánh nên dao động này biến mất.
   Đây là cái giá của chia tải ngẫu nhiên: băng thông tốt hơn nhưng **jitter lớn hơn** khi các nhánh có trễ chênh nhau.
3. *`uc3_lc1_fail` không đổi:* đặt `upperCost=3` làm nhánh dưới (tổng cost 2) rẻ hơn nhánh trên (tổng cost 6), nên lưu lượng đã đi nhánh dưới từ đầu và sự cố ở nhánh trên không tác động.
   Đây là cách **chủ động chọn đường dự phòng để tránh gián đoạn**, đổi lại là dùng đường trễ cao (≈ 17 ms một chiều) ngay cả khi mạng bình thường.

**Về "thời gian hội tụ".** Trong mô phỏng này, hội tụ **tức thời** do cách viết code: tại t = 10 s hàm `FailAndRecompute` đặt hai đầu link n1–n3 xuống (`SetDown`) rồi gọi ngay `RecomputeRoutingTables()` trong cùng một sự kiện (`routing_lab.cc`, dòng 17–24). Bảng định tuyến toàn mạng được tính lại ngay, không có độ trễ phát hiện lỗi như giao thức thật (hello/dead interval), và các gói đang bay trên link vẫn được giao đến nơi. Vì vậy 0 gói mất không có nghĩa mạng thật hội tụ nhanh như vậy; đây là **giới hạn của mô hình**.

## 2. Biểu đồ 2: Độ nhạy tải 1–12 Mbps, UDP và TCP

**Giả thuyết cần đối chiếu với số liệu của TV2.**

- *Điểm bão hòa:* mọi liên kết đều 10 Mbps. Mỗi gói 1000 byte tải trọng cộng thêm tiêu đề UDP, IP và PPP (khoảng 30 byte) nên tốc độ tải trọng tối đa khoảng 10 × 1000/1030 ≈ **9,71 Mbps**.
  Goodput dự kiến phẳng ở khoảng 9,7 Mbps khi tốc độ nguồn vượt ngưỡng này, không phải đúng 10 Mbps.
- *UDP:* không có điều khiển nghẽn, nên phần vượt dung lượng bị rớt ở hàng đợi, tỷ lệ mất gói ≈ 1 − 9,71/tốc độ nguồn. Dự kiến khoảng 19% ở 12 Mbps.
- *TCP:* tự giảm cửa sổ nghẽn khi mất gói, nên mất gói thấp hơn nhiều so với UDP, nhưng độ trễ tăng do hàng đợi đầy.
- *Độ trễ phụ thuộc kích thước hàng đợi:* một gói 1030 byte truyền mất 0,824 ms trên link 10 Mbps, nên hàng đợi đầy 20 gói thêm khoảng 16 ms và 50 gói thêm khoảng 41 ms.

**Kết quả thật:** `[ĐIỀN sau khi có sweep_load_summary.csv: so sánh điểm bão hòa thật với 9,71 Mbps; mất gói UDP thật so với 1 − 9,71/r; TCP khác UDP ở chỗ nào; độ trễ theo hàng đợi 20 và 50 gói]`

## 3. Biểu đồ 3: M/M/1/K, Wq và P_B theo ρ

**Cơ sở lý thuyết (đã kiểm tra bằng mô phỏng độc lập, sai khác chỉ ở mức nhiễu thống kê).** Quy ước: K là số gói tối đa trong hệ thống (kể cả gói đang phục vụ); μ = 1000 gói/s như `mm1.py`.
Wq = Lq / λ_hiệu_dụng, với λ_hiệu_dụng = λ(1 − P_B).

Tại ρ = 1 có công thức rút gọn P_B = 1/(K+1) và Wq = (K−1)/(2μ):

| K | P_B (ρ = 1) | Wq (ρ = 1) |
|---|---|---|
| 10 | 9,09% | 4,5 ms |
| 20 | 4,76% | 9,5 ms |
| 50 | 1,96% | 24,5 ms |

**Nhận xét lý thuyết.**

- Khác với M/M/1 (Wq → ∞ khi ρ → 1), M/M/1/K có Wq **bị chặn** vì hàng đợi đầy thì gói mới bị từ chối. Mất gói là cái giá để giữ độ trễ hữu hạn.
- K càng lớn thì P_B càng thấp nhưng Wq càng cao. Đây là sự đánh đổi **độ trễ so với mất gói** khi chọn kích thước bộ đệm.
- Với ρ < 1 và K đủ lớn, P_B nhỏ hơn nhiều so với 1% và đường cong gần trùng M/M/1.

**Đối chiếu mô phỏng ns-3 và mô phỏng hàng đợi của TV3:** `[ĐIỀN: độ lệch giữa sim_* và theory_*; giải thích sai khác, ví dụ do gói có kích thước cố định trong ns-3 trong khi M/M/1/K giả định thời gian phục vụ phân phối mũ]`

## 4. Hạn chế của đề tài (nên nêu trong báo cáo)

1. Hội tụ tức thời do cập nhật bảng định tuyến tức thời, không mô phỏng thời gian phát hiện lỗi.
2. Kịch bản đứt link dùng nguồn 1 Mbps, quá nhẹ so với dung lượng 10 Mbps, nên chưa thấy tác động của đứt link lên hàng đợi hay mất gói. Có thể đề xuất chạy thêm đứt link ở tải cao (ví dụ 8–9 Mbps).
3. Mỗi cấu hình chỉ chạy một lần nên chưa có khoảng tin cậy. Nếu TV2 dùng `--run`, cần chạy nhiều seed.
