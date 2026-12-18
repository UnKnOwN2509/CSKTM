# Hướng dẫn Quản lý Kho mã nguồn Git cho Nhóm 04 Thành viên

## 1. Cấu trúc nhánh khuyến nghị
- **`main`**: Nhánh ổn định, luôn chạy được toàn bộ script cơ sở và chứa báo cáo đã duyệt. Không commit trực tiếp dữ liệu nháp lên `main`.
- **`tv1/thanh`**: Thành viên 1 – Hạ tầng `ns-3.47`, `routing_lab.cc` nền, kịch bản cơ sở và phần Tổng quan.
- **`tv2/mo-rong`**: Thành viên 2 – Mở rộng `--rate`, `--queue`, `--transport` (`UDP/TCP`), script sweep `1–12 Mbps`.
- **`tv3/hang-doi`**: Thành viên 3 – Mô hình `mm1_k.py` ($M/M/1/K$) và cơ sở lý thuyết.
- **`tv4/bao-cao`**: Thành viên 4 – Script vẽ 03 biểu đồ, tổng hợp báo cáo và slide.

## 2. Đẩy kho local lên GitHub lần đầu (Nhóm trưởng TV1 thực hiện)
Sau khi tạo một repository trống trên GitHub (ví dụ `https://github.com/<username>/BTL_CSKTM.git`), chạy tại thư mục `BTL_CSKTM`:

```powershell
git remote add origin https://github.com/<username>/BTL_CSKTM.git
git push -u origin main
```

## 3. Quy trình làm việc cho TV2, TV3, TV4
1. **Clone và tạo nhánh riêng:**
   ```bash
   git clone https://github.com/<username>/BTL_CSKTM.git
   cd BTL_CSKTM
   git checkout -b tv2/mo-rong   # Đổi tên nhánh theo thành viên
   ```
2. **Đồng bộ mới nhất từ `main` trước khi làm việc mỗi ngày:**
   ```bash
   git checkout main
   git pull origin main
   git checkout tv2/mo-rong
   git merge main
   ```
3. **Commit theo quy chuẩn ngắn gọn:**
   - `feat(tv2): add --rate, --queue and --transport flags to routing_lab.cc`
   - `feat(tv3): implement M/M/1/K simulation in mm1_k.py`
   - `docs(tv4): add 3 matplotlib charts and analysis section`
4. **Quy tắc giữ sạch repo:**
   - Không xóa hoặc sửa các tệp gốc trong `Lab a Đức/` hay `src/ns3/routing_lab_original.cc`.
   - Không commit các tệp `.pcap`, thư mục build (`cmake-cache/`, `build/`) hoặc tệp tạm `~$*.docx` (đã có trong `.gitignore`).
