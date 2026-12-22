# Thư mục Mô hình Hàng đợi (Phụ trách: Thành viên 3)

## 1. Tệp hiện có (Bản nền từ lab mẫu)
- [`mm1.py`](./mm1.py): Sao chép nguyên gốc từ `Lab a Đức/mm1.py`, mô phỏng hàng đợi FCFS $M/M/1$ với giai đoạn làm ấm (`--warmup`) và nhiều lần lặp độc lập (`--reps`), xuất CSV gồm `rho,mean_Wq_ms,sd_across_runs_ms,theory_Wq_ms`.

## 2. Nhiệm vụ mở rộng của Thành viên 3
Mở rộng `mm1.py` thành `src/queuing/mm1_k.py` cho mô hình hàng đợi hữu hạn **$M/M/1/K$** (dung lượng hệ thống $K$, hoặc kích thước hàng đợi $K-1$ gói, ghi rõ quy ước sử dụng trong code và báo cáo):
1. Bổ sung tham số `--K` (kích thước bộ đệm hữu hạn, ví dụ khảo sát $K \in \{10, 20, 50\}$) và dải tải $\rho \in [0.2, 1.2]$ (bao gồm cả vùng $\rho \ge 1.0$ vì hàng đợi hữu hạn vẫn ổn định thống kê nhờ cơ chế rớt gói).
2. Tính toán bằng mô phỏng và đối chiếu với công thức giải tích $M/M/1/K$:
   - Độ trễ xếp hàng trung bình $W_q$ (ms).
   - Xác suất mất/tràn gói $P_B = P_K$ (tỷ lệ gói bị từ chối khi hệ thống đầy).
3. Xuất dữ liệu CSV vào thư mục `results/tv3_queuing/` (khuyến nghị `results/tv3_queuing/mm1k_comparison.csv`) với các cột tối thiểu:
   `K,rho,sim_Wq_ms,sd_Wq_ms,theory_Wq_ms,sim_PB,theory_PB`

## 3. Kiểm tra nhanh môi trường hiện tại
```powershell
python src\queuing\mm1.py --n 20000 --warmup 2000 --reps 5
```

## 4. Chạy mô phỏng M/M/1/K

Từ thư mục gốc của repo, chạy bằng Python 3.8+ (chỉ dùng thư viện chuẩn).

```powershell
python src/queuing/mm1_k.py
python src/queuing/mm1_k.py --K 10 20 --rho 0.5 1 1.2 --n 20000 --warmup 2000 --reps 3 --output results/tv3_queuing/quick.csv
```

Lệnh đầu tái tạo `results/tv3_queuing/mm1k_comparison.csv`. Mặc định quét K = 10, 20, 50 và ρ từ 0,2 đến 1,2 bước 0,1. Tốc độ phục vụ `--mu` là 1.000 gói/s, tốc độ đến λ = ρμ. Từ `--seed 100`, chương trình sinh hạt giống riêng cho từng lần chạy theo thứ tự quét. Mỗi cấu hình chạy 5 lần, mỗi lần bỏ qua 10.000 lượt đến đầu nhưng giữ trạng thái hệ thống, sau đó đo 100.000 lượt đến.

K tính cả gói đang phục vụ, nên chỉ có K−1 chỗ chờ. Gói đến khi đầy bị loại ngay. Mỗi lần chạy tính xác suất chặn bằng số gói bị loại chia cho số lượt đến sau làm ấm. Thời gian chờ chỉ tính cho gói được nhận, từ lúc đến tới lúc bắt đầu phục vụ. CSV ghi trung bình của các lần chạy và độ lệch chuẩn mẫu giữa các lần chạy cho Wq. PB là xác suất từ 0 đến 1.

Với dòng đến Poisson, các gói đến thấy phân bố dừng của số gói trong hệ thống (PASTA). Trọng số trạng thái i là ρ^i nên

- PB = ρ^K / ∑(ρ^i), với i từ 0 đến K.
- Wq (ms) = (1000/μ) × ∑(iρ^i) / ∑(ρ^i), cả hai tổng từ 0 đến K−1 vì chỉ xét gói được nhận. Do thời gian phục vụ mũ có tính không nhớ, mỗi gói phía trước làm tăng thời gian chờ kỳ vọng thêm 1/μ giây.
- Khi ρ = 1, các trạng thái đồng xác suất, PB = 1/(K+1) và Wq = 1000(K−1)/(2μ) ms.

Ví dụ với K = 20, ρ = 1, bộ dữ liệu mặc định cho Wq = 9,592 ms và PB = 4,944%, so với 9,5 ms và 4,762% theo lý thuyết. Ở tải thấp, mô phỏng có thể không quan sát được lần tràn nào dù PB lý thuyết dương. Gần ρ = 1, nên tăng số lượt đến và số lần lặp để giảm dao động.
