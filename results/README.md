# results/

Kết quả thí nghiệm dạng JSON, tên `<exp>__<model>__<condition>.json`. **Có commit.**

Mọi con số trong báo cáo và slide lấy từ đây. Kết quả xấu vẫn giữ, không xóa.

## Dữ liệu mẫu A2

Ba file `X1__stub_classifier__*.json` minh họa cùng một mô hình trên ba điều kiện:
`clean`, `evaded_strip_diacritic`, `evaded_strip_diacritic_decoded`.
Chúng có đủ trường theo kế hoạch, bổ sung `is_mock: true` và `notes` để ghi rõ nguồn.
`git_commit` là `mock`, `data_manifest_sha256` là `null` vì chưa chạy mô hình hay đọc dữ liệu.
Thời gian và các metric đều là ví dụ; không dùng làm số liệu báo cáo.

Script dựng bảng có thể đọc chúng ở chế độ demo; khi tổng hợp kết quả thực nghiệm,
lọc bỏ bản ghi có `record.get("is_mock", False)` là `True`. Kết quả thật không được
dùng mô hình `stub_classifier` hoặc nguồn dữ liệu giả.
