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
