# data/derived/

Dữ liệu sinh ra từ dữ liệu gốc, ví dụ tập test bị né do `perturb()` tạo (bước A7). **Không commit**; tạo lại được bằng script.

A7: khi có manifest C1 hoàn tất, chạy
`python -m vitox.evasion.build_test_sets` để tạo `a7/` với 14 file JSONL,
manifest từng dòng và SHA-256. Kiểm chứng bằng cùng lệnh thêm `--verify`.
Hiện chưa có bundle test thật vì chưa có C1. Xem
[hướng dẫn A7](../../docs/A7_SINH_TAP_TEST.md).
