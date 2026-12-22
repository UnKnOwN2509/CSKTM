# Kiểm chứng hàng đợi và phân tích kết quả

## Chương 2–3 · Tải, thời gian chờ và mất gói

Trong mô hình FCFS M/M/1/K, gói đến theo quá trình Poisson với tốc độ λ,
thời gian phục vụ độc lập có phân phối mũ với trung bình 1/μ.
K tính cả gói đang phục vụ. Đặt ρ = λ/μ. Cân bằng giữa hai trạng thái
kề nhau cho πᵢ₊₁ = ρπᵢ, nên πᵢ = ρⁱ / ∑ⱼ₌₀ᴷ ρʲ.
Gói đến thấy hệ thống đầy với xác suất P_B = π_K. Tốc độ được nhận
là λ(1 − P_B). Với i < K gói trong hệ thống, thời gian chờ kỳ vọng
là i/μ do tính không nhớ của phân phối mũ. Vì vậy Wq là trung bình
của i/μ theo các trọng số πᵢ đã chuẩn hóa trên i = 0,…,K−1.
Ở ρ = 1, các trạng thái đồng xác suất, P_B = 1/(K+1) và Wq = (K−1)/(2μ).

[CSV 33 cấu hình](../results/tv3_queuing/mm1k_comparison.csv) dùng μ = 1.000 gói/s.
Mỗi cấu hình gồm 5 lần chạy, mỗi lần loại 10.000 lượt đến đầu rồi đo 100.000 lượt.

| ρ | K | Wq mô phỏng (ms) | Wq lý thuyết (ms) | P_B mô phỏng (%) | P_B lý thuyết (%) |
|---|---|---:|---:|---:|---:|
| 1,0 | 10 | 4,50 | 4,50 | 9,16 | 9,09 |
| 1,0 | 20 | 9,59 | 9,50 | 4,94 | 4,76 |
| 1,0 | 50 | 23,67 | 24,50 | 1,78 | 1,96 |
| 1,2 | 10 | 5,93 | 5,93 | 19,15 | 19,26 |
| 1,2 | 20 | 14,58 | 14,54 | 17,10 | 17,04 |
| 1,2 | 50 | 44,17 | 44,01 | 17,03 | 16,67 |

Ở ρ = 1,2, tăng K từ 20 lên 50 chỉ giảm tỷ lệ mất khoảng 0,07 điểm
phần trăm trong mẫu, trong khi thời gian chờ tăng gấp ba. Khi đầu vào
liên tục vượt công suất, bộ đệm lớn giữ thêm gói chờ nhưng tốc độ phục vụ
vẫn giới hạn ở μ. Sai khác giữa các lần chạy có thể lớn hơn mức giảm nhỏ này.
