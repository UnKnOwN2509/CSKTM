# Đánh giá Kết quả và Giải thích Nguyên nhân Kỹ thuật (TV4)

> Mô hình chính của báo cáo: **mô hình Python của TV2** (`tv2_python/tv2.py`), nhóm đã thống nhất. Mạng gồm nhánh trên 10 Mbps, nhánh dưới 2 Mbps, độ trễ mặt điều khiển 50 ms. Mọi số liệu trong mục 1–3 chạy 10 seed (biểu đồ 3: 5 seed), có khoảng tin cậy hoặc độ lệch chuẩn.
> Kết quả ns-3 của TV1 (mạng đối xứng, hội tụ tức thì) được giữ ở Phụ lục A để đối chiếu.
> Các nhận định ghi "giả thuyết" là dự đoán chưa kiểm chứng.

## 1. Biểu đồ 1: Đứt liên kết n1–n3 trong mô hình Python của TV2 (ρ = 0,65, độ trễ mặt điều khiển 50 ms)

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

## 3. Biểu đồ 3: Kiểm chứng mô hình bằng lý thuyết hàng đợi M/M/1/K

Mục đích: kiểm tra bộ mô phỏng Python cho kết quả đúng ở trường hợp đơn giản nhất (một liên kết, hàng đợi hữu hạn) mà công thức giải tích đã biết. Dữ liệu: `results/tv4_batch/mm1k_py.csv`, tạo bằng `scripts/batch_mm1k_tv4.py` (K = 10, 20, 50; ρ = 0,2–1,2; 5 seed; 20 s mô phỏng). Tham số: 10 Mbps, gói 8000 bit nên μ = 1250 gói/s; K là số gói tối đa trong hệ thống. Trễ mô phỏng đo cả thời gian phục vụ nên so với T = Wq + 1/μ.

| K | ρ | P_B mô phỏng | P_B giải tích | T mô phỏng (ms) | T giải tích (ms) | Sai lệch T |
|---|---|---|---|---|---|---|
| 10 | 0,8 | 2,35% | 2,35% | 3,00 | 3,04 | 1,1% |
| 10 | 1,0 | 9,20% | 9,09% | 4,44 | 4,40 | 0,8% |
| 20 | 0,8 | 0,23% | 0,23% | 3,79 | 3,81 | 0,7% |
| 20 | 1,0 | 4,92% | 4,76% | 8,53 | 8,40 | 1,5% |
| 50 | 1,0 | 2,23% | 1,96% | 21,4 | 20,4 | 5,1% |
| 50 | 1,2 | 16,85% | 16,67% | 36,0 | 36,0 | 0,1% |

**Nhận xét.**

1. Trong 24 cặp (K, ρ) đã chạy, sai lệch của T nhỏ hơn 2% ở 23 cặp. Cặp lệch nhiều nhất là K = 50, ρ = 1 (5,1%). Điều này hợp lý: ở ρ = 1 với hàng đợi dài, hệ thống cần rất lâu mới đạt trạng thái dừng nên 20 s mô phỏng còn bị ảnh hưởng của giai đoạn khởi động (giả thuyết, chưa chạy lại với thời gian dài hơn để kiểm chứng).
2. Khác với M/M/1 (trễ tiến tới vô hạn khi ρ → 1), M/M/1/K có trễ **bị chặn** vì hàng đợi đầy thì gói mới bị từ chối. Mất gói là cái giá để giữ trễ hữu hạn.
3. **K càng lớn thì mất gói càng thấp nhưng trễ càng cao.** Ở ρ = 1: K = 10 mất 9,1% với trễ 4,4 ms; K = 50 mất 2,0% với trễ 20,4 ms. Đây là sự đánh đổi trễ và mất gói khi chọn kích thước bộ đệm, và giải thích vì sao ở biểu đồ 1 trễ sau sự cố lên tới khoảng 140 ms (hàng đợi nhánh dưới luôn đầy).
4. **Phạm vi kết luận:** mô hình Python lấy thời gian phục vụ phân phối mũ (`expovariate`), trong khi gói thực tế có kích thước cố định. Vì vậy sự khớp này chứng tỏ bộ mô phỏng cài đặt đúng giả thiết M/M/1/K, không chứng tỏ nó mô tả chính xác mạng thật. Kết quả định tuyến nhiều nhánh ở mục 1–2 vẫn phụ thuộc vào giả thiết này.

## 4. Hạn chế của đề tài (nên nêu trong báo cáo)

1. Chỉ có một cấu hình mạng (nhánh trên 10 Mbps, nhánh dưới 2 Mbps). Kết luận "dung lượng nhánh dự phòng quyết định kết quả sau sự cố" gắn với cấu hình này; nhánh dưới lớn hơn có thể cho kết quả khác. Nên đề xuất chạy thêm với các dung lượng khác.
2. Đứt liên kết chỉ chạy ở ρ = 0,65 và một vị trí sự cố (n1–n3), nên chưa biết độ nhạy của kết luận theo tải.
3. Mô hình Python là chương trình tự viết, chỉ được đối chiếu với M/M/1/K (mục 3), chưa so với ns-3 trên cùng một mạng.
4. Chênh lệch giữa WCMP và queue-aware nhỏ; chưa kiểm định thống kê để kết luận thuật toán nào tốt hơn.
5. Mô hình đo gói đảo thứ tự nhưng chưa mô phỏng TCP, nên tác động thực tế của đảo thứ tự lên thông lượng TCP mới là suy đoán.


## Phụ lục A. Kết quả mô hình ns-3 của TV1 (đối chiếu)

Mạng ns-3 đối xứng (các nhánh 10 Mbps, nguồn 1 Mbps) với hội tụ tức thì. Phần dưới là biểu đồ 1 cũ (`tv4_fig1_failover.png`). Không so sánh số trực tiếp với mô hình Python vì hai mạng khác nhau.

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

