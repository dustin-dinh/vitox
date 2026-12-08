# Ghi chú người A

## A1 — Dựng repo (2026-12-08)

- Giữ cấu trúc thư mục và tài liệu có sẵn; bổ sung cấu hình Ruff/pytest trong pyproject.toml.
- Cố định pytest 9.0.2 và Ruff 0.14.10; thư viện mô hình sẽ thêm khi triển khai để môi trường A1 gọn.
- Thêm package vitox và kiểm thử import từ src/; chưa triển khai hợp đồng hoặc stub của A2.
- Thêm CI Python 3.12 chạy lint, format và pytest; mở rộng .gitignore và README cài đặt/tái lập.
- Local Python 3.12.12: pip check, Ruff lint/format, pytest (1 passed) đều đạt; quy tắc bỏ qua dữ liệu/cache đã kiểm tra. Nhánh a/repo-setup chưa push, chưa có kết quả GitHub Actions hoặc merge vào main.

## A2 — Hợp đồng và bản giả (2026-12-08)

- Thêm Span, Perturbed, Decoded đúng trường đã mô tả; dùng Protocol để ghi rõ chữ ký bốn hàm.
- Stub bỏ dấu có ánh xạ và seed cục bộ; decoder giữ nguyên; classifier trả xác suất cố định; tagger trả span rỗng.
- Thêm ba JSON có is_mock=true, minh họa ba điều kiện để thử bảng, tuyệt đối không dùng làm kết quả thật.
- Bổ sung cài editable bằng setuptools cố định phiên bản để A/B/C import vitox.stubs ngoài thư mục repo; CI cài package trước khi test.
- Local Python 3.12.12: 64 test đạt, gồm import ngoài repo bằng Python độc lập, offset Unicode, seed và JSON mẫu; Ruff lint/format đạt. Nhánh a/contracts-stubs chưa push hoặc merge main.
