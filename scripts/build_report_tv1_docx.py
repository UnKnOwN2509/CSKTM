#!/usr/bin/env python3
"""Sinh tệp Word (.docx) chuẩn cho phần báo cáo của Thành viên 1 (Thành),
đọc động dữ liệu từ results/tv1_baseline/summary_tv1_baseline.csv và *-tables.txt
để bảo đảm khớp số liệu 100% giữa CSV, Markdown và Word.
"""
import csv
import re
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table, border_color: str = "CBD5E1") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def set_row_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))


def format_run(run, font_name="Times New Roman", size_pt=12.5, bold=False, italic=False, color=None):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_body_para(doc: Document, text: str, bold_prefix: str = "", space_after: float = 5.0) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.18
    p.paragraph_format.space_after = Pt(space_after)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        format_run(r_pre, bold=True)
    r_txt = p.add_run(text)
    format_run(r_txt)


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(3.5)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        format_run(r_pre, bold=True)
    r_txt = p.add_run(text)
    format_run(r_txt)


def add_heading_custom(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(text)
        format_run(r, size_pt=14.5, bold=True, color=RGBColor(0x1E, 0x3A, 0x8A))
    else:
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        format_run(r, size_pt=13.0, bold=True, color=RGBColor(0x0F, 0x17, 0x2A))


def add_code_block(doc: Document, code_text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "F8FAFC")
    set_table_borders(tbl, "CBD5E1")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(code_text.strip())
    format_run(r, font_name="Consolas", size_pt=9.0, color=RGBColor(0x1E, 0x29, 0x3B))
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float] | None = None,
    font_size_pt: float = 10.0,
    center_cols: set[int] | None = None,
) -> None:
    center_cols = center_cols or set()
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    set_row_header(hdr_row)
    set_row_cant_split(hdr_row)
    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        set_cell_shading(cell, "1E3A8A")
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(h_text)
        format_run(r, size_pt=font_size_pt, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[c_idx])

    for r_idx, row_data in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        set_row_cant_split(row)
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            set_cell_shading(cell, bg)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2.5)
            p.paragraph_format.space_after = Pt(2.5)
            r = p.add_run(str(val))
            format_run(r, size_pt=font_size_pt)
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[c_idx])

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(4)


def extract_node0_target_routes(tables_path: Path) -> tuple[str, str]:
    text = tables_path.read_text(encoding="utf-8", errors="replace")
    blocks = re.split(r"(?=Node:\s*0\b)", text)
    t2_lines, t11_lines = [], []
    for block in blocks:
        if not block.startswith("Node: 0"):
            continue
        m = re.search(r"Time:\s*([+-]?\d+(?:\.\d+)?)\s*s", block)
        if not m:
            continue
        t_val = float(m.group(1))
        n0_only = block.split("Node: 1")[0]
        matched = [ln.rstrip() for ln in n0_only.splitlines() if ln.strip().startswith("10.2.5.0")]
        if abs(t_val - 2.0) < 0.2:
            t2_lines = matched
        elif abs(t_val - 11.0) < 0.2:
            t11_lines = matched
    return "\n".join(t2_lines), "\n".join(t11_lines)


def build_docx(repo_root: Path) -> Path:
    summary_csv = repo_root / "results" / "tv1_baseline" / "summary_tv1_baseline.csv"
    topology_png = repo_root / "report" / "figures" / "topology_5nodes.png"
    goodput_png = repo_root / "report" / "figures" / "tv1_goodput_failover.png"
    routing_summary_png = repo_root / "report" / "figures" / "tv1_routing_summary.png"
    out_docx = repo_root / "report" / "TV1_Tong_Quan_Va_Mo_Hinh_Mang.docx"

    with summary_csv.open("r", encoding="utf-8") as f:
        summary_rows = list(csv.DictReader(f))

    lc3_t2, lc3_t11 = extract_node0_target_routes(repo_root / "results" / "tv1_baseline" / "lc3_fail-tables.txt")
    ecmp_t2, ecmp_t11 = extract_node0_target_routes(repo_root / "results" / "tv1_baseline" / "lc1_ecmp_fail-tables.txt")
    uc3_t2, uc3_t11 = extract_node0_target_routes(repo_root / "results" / "tv1_baseline" / "uc3_lc1_fail-tables.txt")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.3)
    sec.right_margin = Cm(1.8)

    # Tiêu đề báo cáo
    p_org = doc.add_paragraph()
    p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_org.paragraph_format.space_after = Pt(2)
    r_org = p_org.add_run("ĐẠI HỌC BÁCH KHOA HÀ NỘI – TRƯỜNG ĐIỆN - ĐIỆN TỬ\nHỌC PHẦN: CƠ SỞ KỸ THUẬT MẠNG")
    format_run(r_org, size_pt=11.5, bold=True, color=RGBColor(0x47, 0x55, 0x69))

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(6)
    r_title = p_title.add_run(
        "ĐÁNH GIÁ ĐỘ NHẠY TẢI, LỰA CHỌN ĐƯỜNG ĐI THEO TRỌNG SỐ\n"
        "VÀ KHẢ NĂNG HỘI TỤ KHI ĐỨT LIÊN KẾT TRONG ĐỊNH TUYẾN ĐA NHÁNH"
    )
    format_run(r_title, size_pt=15.0, bold=True, color=RGBColor(0x1E, 0x3A, 0x8A))

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(10)
    r_sub = p_sub.add_run("Phần phụ trách: Thành viên 1 (Thành – Nhóm trưởng: Môi trường, Kịch bản nền, Tổng quan & Mô hình mạng)")
    format_run(r_sub, size_pt=11.5, italic=True, color=RGBColor(0x33, 0x41, 0x55))

    # Bảng phân công nhóm
    add_styled_table(
        doc,
        headers=["Thành viên", "Vai trò", "Họ và tên / MSSV", "Đầu ra phụ trách chính"],
        rows=[
            [
                "Thành viên 1",
                "Nhóm trưởng – Môi trường & Kịch bản nền",
                "Thành [Họ và tên / MSSV]",
                "Kho mã nguồn chung; ns-3.47 & routing_lab.cc nền; dữ liệu -tables.txt & -goodput.csv cơ sở; mục Tổng quan & Mô hình mạng.",
            ],
            [
                "Thành viên 2",
                "Mở rộng mô phỏng & Tự động hóa đo đạc",
                "[Họ và tên / MSSV]",
                "Mở rộng --rate, --queue, --transport (UDP/TCP); script sweep 1–12 Mbps; bộ CSV sweep.",
            ],
            [
                "Thành viên 3",
                "Mô hình hàng đợi & Đối chiếu lý thuyết",
                "[Họ và tên / MSSV]",
                "Mở rộng mm1.py sang mm1_k.py (M/M/1/K); Cơ sở lý thuyết & đối chiếu giải tích – mô phỏng.",
            ],
            [
                "Thành viên 4",
                "Trực quan hóa, Phân tích & Biên tập",
                "[Họ và tên / MSSV]",
                "Vẽ 03 biểu đồ từ CSV; phân tích kỹ thuật; tổng hợp quyển báo cáo & slide bảo vệ.",
            ],
        ],
        col_widths_cm=[2.6, 3.8, 3.6, 6.9],
        font_size_pt=10.0,
        center_cols={0},
    )

    # Mục 1
    add_heading_custom(doc, "1. Tổng quan đề tài", level=1)
    add_heading_custom(doc, "1.1. Đặt vấn đề", level=2)
    add_body_para(
        doc,
        "Trong mạng chuyển mạch gói IP, việc duy trì nhiều tuyến đường song song giữa cùng một cặp nguồn – đích giúp nâng cao độ tin cậy và tối ưu hóa sử dụng tài nguyên. Tuy nhiên, khi các nhánh song song bất đối xứng về độ trễ lan truyền và trọng số định tuyến (metric/cost), hiệu năng thực tế của luồng dữ liệu chịu tác động đồng thời bởi ba yếu tố: (1) chính sách chọn đường theo trọng số hay chia tải đồng chi phí (ECMP), (2) phản ứng của hàng đợi và giao thức giao vận (UDP vs TCP) khi tải tăng vượt ngưỡng liên kết cổ chai, và (3) khả năng tái hội tụ bảng định tuyến khi xảy ra sự cố đứt liên kết trục.",
    )

    add_heading_custom(doc, "1.2. Mục tiêu và Phạm vi thực hiện", level=2)
    add_body_para(
        doc,
        "Thực hiện theo kế hoạch thu gọn 07 ngày dựa trực tiếp trên hai tệp mã nguồn lab mẫu (routing_lab.cc và mm1.py), đề tài tập trung vào các mục tiêu sau:",
    )
    add_bullet(
        doc,
        "Chuẩn hóa hạ tầng và mã nguồn nền (TV1): ",
        "Cài đặt, biên dịch thành công ns-3.47; tổ chức kho mã nguồn chung BTL_CSKTM kèm tài liệu đặc tả tham số và chạy bộ kịch bản cơ sở về trọng số (lowerCost, upperCost), ECMP và ngắt liên kết lúc t = 10 s.",
    )
    add_bullet(
        doc,
        "Mở rộng khảo sát độ nhạy tải và hàng đợi (TV2 & TV3): ",
        "Tạo sẵn các điểm mở rộng ([TV2 EXTENSION HOOK]) để TV2 khảo sát dải tải 1–12 Mbps (UDP vs TCP) và TV3 mở rộng mm1.py sang M/M/1/K.",
    )
    add_bullet(
        doc,
        "Tổng hợp dữ liệu và trực quan hóa (TV4): ",
        "Xây dựng bộ dữ liệu CSV chuẩn hóa làm đầu vào vẽ 03 biểu đồ và phân tích nguyên nhân kỹ thuật trong quyển báo cáo.",
    )

    add_heading_custom(doc, "1.3. Nền tảng công cụ & Đối chiếu môi trường triển khai", level=2)
    add_body_para(
        doc,
        "Toàn bộ thí nghiệm mạng được mô phỏng trên ns-3.47 (biên dịch bản Release bằng CMake 4.0.2, Ninja 1.12.1 và GCC 15.1.0 trên MSYS2 UCRT64), chỉ bật các module phục vụ đề tài (core, network, internet, point-to-point, applications, flow-monitor, traffic-control). Do dùng chung lõi mô phỏng sự kiện rời rạc C++ của ns-3.47, kết quả tạo ra trên Windows (MSYS2 UCRT64) khớp hoàn toàn 100% với môi trường Ubuntu Linux/WSL2 mà không cần cài máy ảo. Hạn chế duy nhất của MSYS2 (không hỗ trợ mininet_lab.py hay TAP/EMU) không nằm trong phạm vi thực nghiệm của đề tài.",
    )

    # Mục 2
    add_heading_custom(doc, "2. Mô hình mạng và Thiết kế thực nghiệm", level=1)
    add_heading_custom(doc, "2.1. Cấu trúc Topology 05 nút bất đối xứng", level=2)
    add_body_para(
        doc,
        "Cấu trúc mạng kế thừa trực tiếp từ routing_lab.cc gồm 05 nút (n0–n4) nối theo các liên kết điểm–điểm 10 Mbps. Giữa nút nguồn n0 và nút hợp lưu n3 có hai nhánh song song bất đối xứng về độ trễ lan truyền: nhánh trên n0–n1–n3 trễ thấp (2 ms/chặng, tổng lõi 4 ms) và nhánh dưới n0–n2–n3 trễ cao hơn (8 ms/chặng, tổng lõi 16 ms), nối tiếp qua liên kết truy nhập n3–n4 (1 ms) tới nút đích n4.",
    )

    if topology_png.is_file():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.add_run().add_picture(str(topology_png), width=Inches(6.35))

        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_after = Pt(8)
        r_cap = p_cap.add_run("Hình 1: Sơ đồ cấu trúc mạng 05 nút hai nhánh bất đối xứng và vị trí tiêm sự cố tại t = 10 s.")
        format_run(r_cap, size_pt=10.5, italic=True, color=RGBColor(0x33, 0x41, 0x55))

    add_heading_custom(doc, "2.2. Bảng phân hoạch Subnet, Địa chỉ IP và Tham số liên kết", level=2)
    add_styled_table(
        doc,
        headers=["Liên kết", "Subnet", "Đầu A (IP)", "Đầu B (IP)", "Băng thông", "Trễ", "Trọng số mặc định", "Vai trò"],
        rows=[
            ["n0 – n1", "10.2.1.0/24", "10.2.1.1", "10.2.1.2", "10 Mbps", "2 ms", "upperCost = 1", "Nhánh chính (trễ thấp)"],
            ["n1 – n3", "10.2.2.0/24", "10.2.2.1", "10.2.2.2", "10 Mbps", "2 ms", "upperCost = 1", "Bị SetDown tại t = 10 s"],
            ["n0 – n2", "10.2.3.0/24", "10.2.3.1", "10.2.3.2", "10 Mbps", "8 ms", "lowerCost = 3", "Nhánh dự phòng (trễ cao)"],
            ["n2 – n3", "10.2.4.0/24", "10.2.4.1", "10.2.4.2", "10 Mbps", "8 ms", "lowerCost = 3", "Nhánh dự phòng (trễ cao)"],
            ["n3 – n4", "10.2.5.0/24", "10.2.5.1", "10.2.5.2", "10 Mbps", "1 ms", "1", "Truy nhập nút đích n4"],
        ],
        col_widths_cm=[1.7, 2.2, 1.9, 1.9, 1.9, 1.2, 2.5, 3.6],
        font_size_pt=9.5,
        center_cols={0, 4, 5},
    )

    add_body_para(
        doc,
        "Độ trễ lan truyền một chiều từ n0 tới n4 qua nhánh trên là 2 + 2 + 1 = 5 ms, còn qua nhánh dưới là 8 + 8 + 1 = 17 ms (chênh lệch +12 ms).",
    )

    add_heading_custom(doc, "2.3. Thiết kế lưu lượng, Tiêm sự cố và Bộ kịch bản cơ sở TV1", level=2)
    add_body_para(
        doc,
        "Trong kịch bản nền của Thành viên 1, nút n4 chạy PacketSink UDP tại cổng 9000 (0–23 s), nút n0 phát lưu lượng OnOffHelper UDP tốc độ hằng 1 Mbps (kích thước gói 1000 bytes) từ t = 1 s đến t = 21 s. Khi bật --fail=true, tại t = 10 s hai đầu giao diện của liên kết n1–n3 bị ngắt bằng SetDown() và gọi Ipv4GlobalRoutingHelper::RecomputeRoutingTables(). Bảng định tuyến toàn mạng được xuất ra tệp -tables.txt tại hai mốc t = 2 s (trước sự cố) và t = 11 s (sau sự cố).",
    )
    add_body_para(
        doc,
        "Mã nguồn nền src/ns3/routing_lab.cc giữ nguyên 100% các cờ gốc (--fail, --lowerCost, --prefix) đồng thời bổ sung --upperCost (cho phép đảo ưu tiên sang nhánh dự phòng), --ecmp (bật RandomEcmpRouting khi tổng chi phí hai nhánh bằng nhau), --sampleInterval (hỗ trợ lấy mẫu 0.1 s quanh mốc 10 s) và --pcap. Thành viên 1 đã tự động hóa chạy 11 kịch bản nền qua scripts/run_tv1_baseline.py.",
    )

    # Mục 3
    add_heading_custom(doc, "3. Kết quả triển khai và Kiểm chứng kịch bản cơ sở (TV1)", level=1)
    add_heading_custom(doc, "3.1. Bảng tổng hợp kết quả mô phỏng 11 kịch bản cơ sở", level=2)

    tbl_rows = []
    for r in summary_rows:
        rx_fmt = f"{int(r['total_rx_bytes']):,}"
        tbl_rows.append(
            [
                r["scenario"],
                r["upperCost"],
                r["lowerCost"],
                r["ecmp"],
                r["fail"],
                r["sampleInterval"],
                rx_fmt,
                r["mean_before_10s_Mbps"],
                r["min_around_10s_Mbps"],
                r["mean_after_10s_Mbps"],
                r["route_t2s"].replace(" | ", "\n"),
                r["route_t11s"].replace(" | ", "\n"),
            ]
        )

    add_styled_table(
        doc,
        headers=[
            "Kịch bản",
            "upCost",
            "lowCost",
            "ecmp",
            "fail",
            "Δt (s)",
            "Tổng Rx (B)",
            "TB 2-10s",
            "Min 10-11s",
            "TB 12-21s",
            "Tuyến n0 (t=2s)",
            "Tuyến n0 (t=11s)",
        ],
        rows=tbl_rows,
        col_widths_cm=[2.3, 0.9, 1.0, 0.9, 0.8, 0.8, 1.5, 1.2, 1.3, 1.2, 2.5, 2.5],
        font_size_pt=8.0,
        center_cols={1, 2, 3, 4, 5, 6, 7, 8, 9},
    )

    add_heading_custom(doc, "3.2. Đối chiếu bảng định tuyến tại Node 0 trước (t = 2 s) và sau sự cố (t = 11 s)", level=2)
    add_body_para(
        doc,
        "1) Trường hợp mặc định ưu tiên nhánh trên (lc3_fail: upperCost = 1, lowerCost = 3):",
        bold_prefix="",
        space_after=2.0,
    )
    add_code_block(doc, f"[t = 2 s]\n{lc3_t2}\n\n[t = 11 s]\n{lc3_t11}")

    add_body_para(
        doc,
        "Trước sự cố, tổng chi phí nhánh trên (2) nhỏ hơn nhánh dưới (6) nên n0 chuyển gói qua cổng if1 (10.2.1.2). Khi n1–n3 đứt tại t = 10 s, bảng định tuyến tái hội tụ hoàn toàn sang cổng if2 (10.2.3.2) qua nhánh dự phòng n0–n2–n3. Cấu hình lc5_fail cho kết quả tương tự.",
    )

    add_body_para(doc, "2) Trường hợp đồng chi phí và ECMP (lc1_ecmp_fail: upperCost = lowerCost = 1, ecmp = true):", space_after=2.0)
    add_code_block(doc, f"[t = 2 s]\n{ecmp_t2}\n\n[t = 11 s]\n{ecmp_t11}")
    add_body_para(
        doc,
        "Khi tổng metric hai nhánh bằng nhau (= 2), bảng định tuyến của n0 lưu đồng thời cả hai đường. Khi ecmp = false (lc1_fail), ns-3 chỉ dùng tuyến đầu tiên (10.2.1.2); khi ecmp = true (lc1_ecmp_fail), các gói được chia ngẫu nhiên qua cả hai nhánh lệch trễ trước khi hội tụ về 10.2.3.2 sau sự cố.",
    )

    add_body_para(doc, "3) Trường hợp ưu tiên nhánh dự phòng (uc3_lc1_fail: upperCost = 3, lowerCost = 1):", space_after=2.0)
    add_code_block(doc, f"[t = 2 s]\n{uc3_t2}\n\n[t = 11 s]\n{uc3_t11}")
    add_body_para(
        doc,
        "Tuyến đi qua 10.2.3.2 được chọn cố định ngay từ đầu nên sự cố đứt n1–n3 tại t = 10 s không gây thay đổi định tuyến tại nút nguồn.",
    )

    add_heading_custom(doc, "3.3. Giải thích diễn biến Goodput quanh mốc t = 10 s và kiểm chứng mm1.py", level=2)
    for img_path, cap_text in [
        (goodput_png, "Hình 2: Diễn biến Goodput toàn phiên (Δt = 1.0 s) và phóng đại vùng hội tụ quanh sự cố t = 10 s (Δt = 0.1 s)."),
        (routing_summary_png, "Hình 3: Trạng thái chuyển tuyến tại nút nguồn n0 theo thời gian và đối chiếu Goodput nhỏ nhất đoạn 10–11 s."),
    ]:
        if img_path.is_file():
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(4)
            p_img.paragraph_format.space_after = Pt(2)
            p_img.add_run().add_picture(str(img_path), width=Inches(6.35))

            p_cap = doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_after = Pt(7)
            r_cap = p_cap.add_run(cap_text)
            format_run(r_cap, size_pt=10.5, italic=True, color=RGBColor(0x33, 0x41, 0x55))

    add_bullet(
        doc,
        "Hiện tượng dịch pha độ trễ (+12 ms) khi chuyển nhánh: ",
        "Trong cả 11 kịch bản ở tốc độ nguồn 1 Mbps, tổng dữ liệu nhận được luôn là 2,499,000 bytes (0 gói mất) do RecomputeRoutingTables() cập nhật tức thời tại t = 10 s. Tuy nhiên ở lc3_fail, goodput cửa sổ [10, 11] s giảm nhẹ từ 1.0000 xuống 0.9840 Mbps (thiếu 2 gói) và xuất hiện 0.0160 Mbps (2 gói) ở cửa sổ [21, 22] s. Nguyên nhân là bước nhảy độ trễ +12 ms từ nhánh 5 ms sang nhánh 17 ms làm 2 gói tin bị đẩy chậm qua mốc biên đo lường.",
    )
    add_bullet(
        doc,
        "Quan sát mịn ở chu kỳ 0.1 s (*_fine01s): ",
        "Tại tốc độ 1 Mbps (8 ms/gói), mỗi khoảng 0.1 s chứa trung bình 12.5 gói (dao động 0.9600–1.0400 Mbps). Riêng tại t = 10.1 s của lc3_fail_fine01s, goodput giảm xuống 0.8800 Mbps (11 gói) do trễ chuyển nhánh và hồi phục ngay từ t = 10.2 s, trong khi uc3_lc1_fail_fine01s duy trì mức sàn 0.9600 Mbps suốt đoạn 10–11 s.",
    )
    add_bullet(
        doc,
        "Kiểm tra mô hình hàng đợi nền mm1.py & Dashboard tương tác: ",
        "Chạy thử nghiệm với --n 20000 --warmup 2000 --reps 5 cho kết quả mô phỏng sát công thức giải tích (ví dụ rho = 0.2 đạt 0.2491 ms so với lý thuyết 0.2500 ms; rho = 0.6 đạt 1.4759 ms so với 1.5000 ms), sẵn sàng bàn giao cho Thành viên 3. Toàn bộ dữ liệu và hoạt họa chuyển hướng còn được tích hợp trong Dashboard HTML offline tại dashboard/tv1_dashboard.html.",
    )

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_docx)
    print(f"Saved Word report to: {out_docx}")
    return out_docx


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_docx(root)
