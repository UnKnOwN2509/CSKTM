# Đánh giá Kết quả và Giải thích Nguyên nhân Kỹ thuật (TV4)

> Trạng thái: **Biểu đồ 1 (ns-3) và Biểu đồ 1b, 2 (mô hình Python của TV2) đã có số liệu thật.** Biểu đồ 3 chỉ có phần giải tích, chờ `mm1k_comparison.csv` của TV3.
> Nhóm **chưa chốt** dùng mô hình ns-3 (TV1) hay mô hình Python (TV2) làm kết quả chính. Hai mô hình có mạng khác nhau (ns-3: các nhánh đều 10 Mbps; Python: nhánh trên 10 Mbps, nhánh dưới 2 Mbps), nên số liệu không so sánh trực tiếp được.
> Các nhận định ghi "giả thuyết" là dự đoán cần đối chiếu số liệu trước khi đưa vào báo cáo cuối.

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

## 1b. Biểu đồ 1b: Đứt liên kết n1–n3 trong mô hình Python của TV2 (ρ = 0,65, độ trễ mặt điều khiển 50 ms)

Tải đưa vào 7,8 Mbps (0,65 × 12 Mbps tổng dung lượng hai nhánh). Số liệu lấy từ `tv2_python/outputs/timeseries_fail.csv`, trung bình các ô 0,1 s.

| Thuật toán | Thông lượng trước (5–10 s) | Thông lượng sau (12–22 s) | Mất gói trước | Mất gói sau | Trễ trước | Trễ sau |
|---|---|---|---|---|---|---|
| Dijkstra | 7,77 Mbps | 1,97 Mbps | 0,3% | 74,6% | 13,1 ms | 140,5 ms |
| ECMP | 5,72 Mbps | 1,94 Mbps | 26,5% | 75,0% | 53,4 ms | 139,7 ms |
| WCMP | 7,80 Mbps | 1,94 Mbps | 0,1% | 75,0% | 16,1 ms | 136,8 ms |
| Queue-aware | 7,82 Mbps | 1,92 Mbps | 0,0% | 75,1% | 15,9 ms | 140,5 ms |

**Nhận xét.**

1. **Dung lượng mới là yếu tố quyết định, không phải tốc độ hội tụ.** Sau khi n1–n3 đứt chỉ còn nhánh dưới 2 Mbps (giảm từ 12 Mbps còn 2 Mbps, mất khoảng 83% dung lượng). Cả 4 thuật toán đều rơi về cùng một trạng thái: thông lượng khoảng 1,9–2,0 Mbps (bằng dung lượng nhánh dưới), mất gói khoảng 75% (gần với 1 − 2/7,8 ≈ 74%), trễ khoảng 137–141 ms do hàng đợi nhánh dưới (20 gói) luôn đầy.
2. **Khoảnh khắc đầu khác nhau.** Ở ô 0,1 s ngay sau sự cố, Dijkstra chỉ nhận 0,48 Mbps, còn ECMP, WCMP, queue-aware nhận khoảng 1,9–2,3 Mbps. Lý do: nhiều đường thì một phần lưu lượng đã đi sẵn trên nhánh dưới nên không bị gián đoạn, còn Dijkstra phải chờ mặt điều khiển tính lại (50 ms) và gói gửi vào link chết bị rớt. Từ ô kế tiếp (khoảng 0,1–0,2 s sau sự cố) mọi thuật toán đã ổn định.
3. **Đa đường giúp chịu lỗi ở khoảnh khắc đầu, nhưng không bù được thiếu dung lượng dự phòng.** Bài học thiết kế: nhánh dự phòng phải có dung lượng đủ lớn so với tải, nếu không thì đứt link vẫn gây quá tải dù hội tụ nhanh.
4. Trước sự cố, ECMP chia đều 50/50 lên hai nhánh có dung lượng chênh nhau 5 lần nên đã mất 26,5% gói và đạt thông lượng thấp nhất (5,72 Mbps).

## 2. Biểu đồ 2: Độ nhạy tải của 4 cách chọn đường (mô hình Python của TV2, 10 seed)

Dữ liệu: `results/tv4_batch/batch_summary.csv` do `scripts/batch_runner_tv4.py` tạo (440 lần chạy: 4 thuật toán × 11 mức ρ × 10 seed). Thanh sai số là khoảng tin cậy 95%.

| Thuật toán | ρ | Tải vào (Mbps) | Thông lượng (Mbps) | Mất gói | Trễ (ms) | Gói đảo thứ tự |
|---|---|---|---|---|---|---|
| Dijkstra | 0,6 | 7,2 | 7,17 | 0,1% | 12,0 | 0% |
| Dijkstra | 1,0 | 12,0 | 9,50 | 20,3% | 26,9 | 0% |
| ECMP | 0,6 | 7,2 | 5,49 | 23,6% | 52,4 | 35,1% |
| ECMP | 1,0 | 12,0 | 7,86 | 34,1% | 41,5 | 24,3% |
| WCMP | 0,6 | 7,2 | 7,18 | 0,0% | 15,0 | 16,8% |
| WCMP | 1,0 | 12,0 | 11,12 | 6,8% | 33,8 | 16,9% |
| Queue-aware | 0,6 | 7,2 | 7,18 | 0,0% | 15,1 | 17,9% |
| Queue-aware | 1,0 | 12,0 | 11,18 | 6,3% | 34,7 | 17,0% |

**Nhận xét.**

1. **Dijkstra** (một đường) bão hòa ở khoảng 9,5 Mbps, tức dung lượng nhánh trên 10 Mbps. Nó không bao giờ dùng nhánh 2 Mbps nên bỏ phí 2 Mbps, và bắt đầu mất gói khi tải vượt khoảng 9 Mbps. Đổi lại, không có gói nào bị đảo thứ tự.
2. **ECMP** chia đều 50/50 bất chấp nhánh dưới chỉ có 2 Mbps. Nhánh dưới quá tải khi tải tổng vượt khoảng 4 Mbps (mất 9,9% gói ngay ở 4,8 Mbps), nên ECMP có thông lượng **thấp nhất** từ ρ = 0,4 và thấp hơn cả Dijkstra. ECMP chỉ hợp lý khi các nhánh có dung lượng bằng nhau. Tỷ lệ gói đảo thứ tự cao (21–45%) vì hai nhánh có trễ truyền khác nhau (2,5 + 2,5 ms so với 8,5 + 8,5 ms).
3. **WCMP và queue-aware** chia tải theo dung lượng (khoảng 10:2), bám sát đường lý tưởng đến ρ ≈ 0,8 và bão hòa ở khoảng 11,1–11,4 Mbps, sát tổng dung lượng 12 Mbps. Ở ρ = 1,2 chúng mất khoảng 20% gói (so với mức tối thiểu lý thuyết 1 − 12/14,4 ≈ 16,7%). Chênh lệch giữa WCMP và queue-aware nhỏ ở các mức tải đã chạy; cần kiểm tra khoảng tin cậy trước khi kết luận thuật toán nào tốt hơn.
4. **Giá của đa đường:** WCMP và queue-aware có khoảng 17% gói đảo thứ tự (Dijkstra là 0%), và trễ cao hơn Dijkstra ở tải thấp (15 ms so với 12 ms ở ρ = 0,6) do một phần gói đi nhánh dưới chậm hơn. Với TCP, đảo thứ tự có thể kích hoạt ACK trùng lặp và làm giảm cửa sổ nghẽn không đáng có (xem cột `dup3_risk_rate` trong dữ liệu).
5. *(Giả thuyết)* Trễ của ECMP giảm khi tải tăng vì trễ chỉ tính trên gói được giao, và gói rớt nhiều làm lệch mẫu này. Cần kiểm chứng.

### 2b. Nếu nhóm dùng mô hình ns-3 (giả thuyết, chờ dữ liệu `sweep_load_summary.csv`)

- *Điểm bão hòa:* mọi liên kết 10 Mbps. Mỗi gói 1000 byte tải trọng cộng thêm tiêu đề UDP, IP và PPP (khoảng 30 byte) nên tốc độ tải trọng tối đa khoảng 10 × 1000/1030 ≈ **9,71 Mbps**.
- *UDP:* không có điều khiển nghẽn, nên phần vượt dung lượng bị rớt, tỷ lệ mất gói ≈ 1 − 9,71/tốc độ nguồn (khoảng 19% ở 12 Mbps). *TCP:* tự giảm cửa sổ nghẽn nên mất gói thấp hơn nhưng trễ tăng.
- *Trễ theo hàng đợi:* một gói 1030 byte truyền mất 0,824 ms trên link 10 Mbps, nên hàng đợi đầy 20 gói thêm khoảng 16 ms và 50 gói thêm khoảng 41 ms.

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
2. Kịch bản đứt link của mô hình ns-3 dùng nguồn 1 Mbps, quá nhẹ so với dung lượng 10 Mbps, nên chưa thấy tác động của đứt link lên hàng đợi hay mất gói. Có thể đề xuất chạy thêm đứt link ở tải cao (ví dụ 8–9 Mbps).
3. Mô hình ns-3 mỗi cấu hình chỉ chạy một lần nên chưa có khoảng tin cậy. Mô hình Python đã chạy 10 seed nhờ `batch_runner_tv4.py`.
4. Hai mô hình có mạng khác nhau (xem đầu tài liệu), nên cần nhóm thống nhất mô hình chính trước khi viết báo cáo cuối.
5. Mô hình Python là chương trình tự viết, chưa được kiểm chứng độc lập ngoài phép đối chiếu M/M/1/K ở 4 mức ρ (sai lệch trễ dưới 4%, file `sanity_check_mm1k.csv`).
