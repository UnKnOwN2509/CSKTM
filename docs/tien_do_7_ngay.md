# Kế hoạch Điều phối & Theo dõi Tiến độ 07 Ngày

## 1. Bảng phân công nhiệm vụ 04 thành viên

| Thành viên & Vai trò | Họ tên / MSSV | Nhiệm vụ chuyên môn cụ thể | Đầu ra phụ trách chính | Trạng thái |
| :--- | :--- | :--- | :--- | :---: |
| **Thành viên 1**<br>Nhóm trưởng – Môi trường & Kịch bản nền | **Thành** `[Họ và tên / MSSV]` | Điều phối tiến độ, quản lý kho mã nguồn chung; cài đặt & biên dịch `ns-3.47`; chuẩn hóa `routing_lab.cc`; chạy kịch bản cơ sở `lowerCost`, `upperCost`, `ECMP`, sự cố `t = 10 s`, xuất `-tables.txt` và `-goodput.csv`; viết mục Tổng quan & Mô hình mạng. | Kho Git chuẩn; `src/ns3/routing_lab.cc`; `docs/spec_tham_so_kich_ban.md`; `results/tv1_baseline/`; `report/TV1_Tong_Quan_Va_Mo_Hinh_Mang.md/.docx` + sơ đồ topology. | **Đã hoàn thành** |
| **Thành viên 2**<br>Mở rộng mô phỏng & Tự động hóa đo đạc | `[Họ và tên / MSSV]` | Mở rộng `routing_lab.cc` từ các hook của TV1 để thay đổi `--rate`, `--queue`, `--transport` (`udp`/`tcp`), đếm gói rớt & độ trễ; viết script tự động sweep mức tải `1–12 Mbps`. | Mã nguồn mở rộng hoàn chỉnh; script sweep tự động; bộ CSV trong `results/tv2_sweep/`. | Chờ bàn giao nền TV1 |
| **Thành viên 3**<br>Mô hình hàng đợi & Đối chiếu lý thuyết | `[Họ và tên / MSSV]` | Mở rộng `src/queuing/mm1.py` sang `mm1_k.py` ($M/M/1/K$) tính $W_q$ và $P_B$ theo $\rho$; soạn phần Cơ sở lý thuyết (Chương 2, 3, 4, 5) và bảng đối chiếu giải tích – mô phỏng. | `src/queuing/mm1_k.py`; CSV trong `results/tv3_queuing/`; phần Cơ sở lý thuyết & Kiểm chứng số liệu. | Chờ triển khai |
| **Thành viên 4**<br>Trực quan hóa, Phân tích & Biên tập báo cáo | `[Họ và tên / MSSV]` | Viết script vẽ 03 biểu đồ từ CSV (`report/figures/`); phân tích nguyên nhân kỹ thuật; tổng hợp quyển báo cáo (8–12 trang) và làm slide bảo vệ. | Bộ 03 biểu đồ 300 DPI; phần Đánh giá kết quả; Quyển báo cáo hoàn chỉnh & Slide bảo vệ. | Chờ dữ liệu TV1–3 |

---

## 2. Lộ trình 07 ngày & Checklist bàn giao

| Giai đoạn | Nội dung trọng tâm | Checklist kiểm tra | Trạng thái |
| :--- | :--- | :--- | :---: |
| **Ngày 1 – 2**<br>Thiết lập & Chốt kịch bản | Cài đặt, biên dịch `ns-3.47` (Windows MSYS2 UCRT64 / Ubuntu); chạy kiểm tra `mm1.py`; chốt thông số Topology và bộ tham số quét 3 kịch bản. | - [x] Cài & biên dịch `ns-3.47`<br>- [x] Khởi tạo repo `BTL_CSKTM`<br>- [x] Chốt `docs/spec_tham_so_kich_ban.md`<br>- [x] Kiểm tra chạy `mm1.py` | **TV1 hoàn thành** |
| **Ngày 3 – 4**<br>Mở rộng code & Chạy thực nghiệm | Chạy trọn bộ kịch bản cơ sở TV1 (`-tables.txt`, `-goodput.csv`); TV2 mở rộng `rate`, `queue`, `UDP/TCP` & sweep; TV3 hoàn thiện `mm1_k.py`. | - [x] Chạy 11 kịch bản nền TV1 (`summary_tv1_baseline.csv`)<br>- [ ] TV2 mở rộng & sweep `1–12 Mbps`<br>- [ ] TV3 hoàn thiện `mm1_k.py` | TV1 xong, TV2–3 tiếp tục |
| **Ngày 5 – 6**<br>Vẽ biểu đồ & Viết báo cáo | TV1 xuất mục Tổng quan & Mô hình mạng + sơ đồ topology; TV3 viết Cơ sở lý thuyết; TV4 vẽ 03 biểu đồ & ghép quyển báo cáo 8–12 trang. | - [x] Sơ đồ `topology_5nodes.png`<br>- [x] Bản thảo phần TV1 (`.md` & `.docx`)<br>- [ ] Bộ 03 biểu đồ & bản thảo ghép | TV1 xong phần phụ trách |
| **Ngày 7**<br>Rà soát & Chuẩn bị bảo vệ | Chạy tái hiện toàn bộ script từ đầu; đối chiếu khớp 100% số liệu CSV – biểu đồ – báo cáo; hoàn thiện slide bảo vệ và câu hỏi phản biện. | - [ ] Kiểm thử chéo toàn nhóm<br>- [ ] Đóng gói nộp & Slide bảo vệ | Chưa bắt đầu |
