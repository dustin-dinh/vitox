# vitox — Độc hại trá hình

Đồ án CS221: phát hiện bình luận độc hại tiếng Việt khi người viết cố tình né kiểm duyệt (teencode, bỏ dấu, chèn ký tự).

- Ý tưởng tổng quan: `docs/De_xuat_do_an_CS221.pdf`
- Kế hoạch chi tiết + **quy chuẩn chung bắt buộc**: `docs/KE_HOACH_HE_THONG.md`
- Phân công và hợp đồng giao diện: `docs/PHAN_CONG.md`

## Cấu trúc

| Thư mục | Nội dung | Phụ trách |
|---|---|---|
| `data/` | Dữ liệu (gốc và sinh ra không commit), manifest, nhãn tự gán | C (A: annotations) |
| `src/vitox/` | Mã nguồn chính | cả nhóm, theo thư mục con |
| `experiments/` | Script chạy thí nghiệm | C, B |
| `results/` | Kết quả JSON — nguồn duy nhất cho số trong báo cáo | cả nhóm |
| `notebooks/` | EDA, ví dụ minh họa | cả nhóm |
| `app/` | Demo Streamlit | A |
| `tests/` | pytest | cả nhóm |
| `report/` | Báo cáo, ghi chú từng người, bảng, hình | A |
| `docs/` | Tài liệu đề xuất, kế hoạch, phân công | A |

## Cài đặt và chạy

Sẽ bổ sung ở bước A1 (requirements.txt, pyproject.toml, CI).
