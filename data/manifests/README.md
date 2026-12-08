# data/manifests/

Danh sách id theo split và sha256 của từng file dữ liệu (bước C1). **Có commit** để cả nhóm dùng cùng một cách chia.

A3 bổ sung `vihsd_audit_source.json` (nguồn, revision, checksum, mã nhãn) và
`evasion_audit_sample.csv` (500 ID train được lấy mẫu, nhãn, seed, hash câu NFC).
Đây là manifest **mẫu khảo sát**, chưa phải manifest chia split cuối của C1.
ID tạm dựa trên chỉ số bản ghi gốc, không tự loại trùng hoặc thay đổi train/dev/test.
