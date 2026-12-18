# Thư mục Phân tích & Trực quan hóa (Phụ trách: Thành viên 4)

Thư mục này chứa các script Python vẽ biểu đồ (dùng `matplotlib`) và tổng hợp số liệu phục vụ báo cáo kỹ thuật.

## Nguồn dữ liệu đầu vào chuẩn
1. **Biểu đồ 1 – Diễn biến Goodput theo thời gian khi đứt liên kết (`t = 10 s`)**:
   - Đọc từ `results/tv1_baseline/*-goodput.csv` (có sẵn cả bản 1 s và bản 0.1 s `*_fine01s-goodput.csv`) cùng log định tuyến `results/tv1_baseline/*-tables.txt`.
   - Khuyến nghị so sánh: `lc3_fail` (nhánh trên đứt chuyển sang nhánh dưới), `lc1_ecmp_fail` (chia tải ECMP), và `uc3_lc1_fail` (ưu tiên nhánh dự phòng từ đầu).
2. **Biểu đồ 2 – Thông lượng và tỷ lệ mất gói theo mức tải đầu vào (`1 – 12 Mbps`)**:
   - Đọc từ `results/tv2_sweep/` do Thành viên 2 xuất sau khi chạy sweep UDP & TCP.
3. **Biểu đồ 3 – Độ trễ xếp hàng trung bình $W_q$ và xác suất rớt gói $P_B$ theo hệ số tải $\rho$**:
   - Đọc từ `results/tv3_queuing/` do Thành viên 3 xuất từ `mm1_k.py` (đối chiếu đường cong mô phỏng với công thức giải tích $M/M/1/K$).

## Quy ước đầu ra
- Lưu toàn bộ biểu đồ phân giải cao (`>= 300 DPI`, định dạng `.png`) vào `report/figures/`.
- Tham khảo script vẽ hình chuẩn đã có của TV1 tại `scripts/draw_topology.py` để đồng bộ phong cách màu sắc và phông chữ tiếng Việt.
