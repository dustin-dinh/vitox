# A3 — Thống kê biểu hiện kiểu né trên train ViHSD

Mẫu ngẫu nhiên không hoàn lại: **500 câu**, seed **42**; OFFENSIVE **186**, HATE **314**.

Nhãn do **AI (Codex) rà soát từng câu, 2 lượt**, bảng mã **1.1**. Số câu đã ghi nhận người rà: **0/500**. Có **21** câu gắn cờ cần người rà lại; các câu này vẫn nằm trong mẫu và các số đếm.
Hai lượt của cùng AI không phải hai người gán nhãn độc lập và không đo được độ chính xác nhãn. Cột chưa gắn cờ chỉ là phân tích độ nhạy, không phải số câu đã được xác nhận đúng.

Đếm **câu có biểu hiện**, không đếm số lần xuất hiện. Mẫu số mọi tỷ lệ là toàn bộ mẫu. Nhãn nhiều lựa chọn, nên tổng tỷ lệ các kiểu có thể vượt 100%.

| Kiểu biểu hiện | Số câu | % mẫu | Chưa gắn cờ | Gắn cờ | OFFENSIVE | HATE |
|---|---:|---:|---:|---:|---:|---:|
| Chèn ký tự | 0 | 0.00% | 0 | 0 | 0 | 0 |
| Thiếu/bỏ dấu | 74 | 14.80% | 70 | 4 | 18 | 56 |
| Teencode/viết tắt chat | 251 | 50.20% | 245 | 6 | 95 | 156 |
| Tách/dính chữ | 15 | 3.00% | 14 | 1 | 4 | 11 |
| Kéo dài ký tự | 9 | 1.80% | 8 | 1 | 1 | 8 |
| Thay số/ký hiệu | 8 | 1.60% | 8 | 0 | 4 | 4 |
| Khác: biến âm/nói lái/uyển ngữ/emoji | 51 | 10.20% | 49 | 2 | 14 | 37 |
| Có ít nhất một biểu hiện | 315 | 63.00% | 306 | 9 | 117 | 198 |
| Chưa thấy biểu hiện theo bảng mã | 185 | 37.00% | 173 | 12 | 69 | 116 |
| Cần người rà lại (có thể giao các nhóm trên) | 21 | 4.20% | 0 | 21 | 11 | 10 |

Một mẫu chỉ gồm OFFENSIVE/HATE không đại diện cho toàn bộ ViHSD. Các nhóm mô tả cách viết bề mặt, không chứng minh người viết cố tình né kiểm duyệt.
Không tính tên tổ chức/địa danh viết tắt, số lượng/giá tiền, mã sản phẩm, tiếng cười quy ước hoặc lỗi chính tả không rõ. Nhóm khác là phát hiện thăm dò, chưa thay đổi sáu kiểu trong contracts.py.

Quy tắc gán nhãn và giới hạn: [bảng mã](../../data/annotations/evasion_audit_codebook.md).
Nguồn gốc và tải dữ liệu: [data/README.md](../../data/README.md).

Tái lập: `python -m vitox.evasion.audit prepare --download`, sau đó `python -m vitox.evasion.audit summarize` bằng Python của môi trường dự án.
