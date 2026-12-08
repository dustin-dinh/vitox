# data/annotations/

Nhãn do nhóm tự gán. **Có commit.**

- `evasion_audit.csv` — thống kê kiểu né trên 500 câu thật (A3)
- `manual_65.csv` — phân tích tay 65 mẫu (A9)

Không ghi tên người dùng, link cá nhân.

## A3 đã có

- [evasion_audit.csv](evasion_audit.csv): 500 dòng OFFENSIVE/HATE train ViHSD,
  seed 42, nhãn nhiều lựa chọn, evidence và offset NFC gốc. Câu hiển thị đã che
  các định danh nhận ra được; cột `human_reviewed=0` ghi rõ đây là khảo sát AI.
- [evasion_audit_frequencies.csv](evasion_audit_frequencies.csv): số câu và tỷ lệ
  trên toàn mẫu, có tách số đếm OFFENSIVE/HATE; một câu được tính ở nhiều kiểu.
- [evasion_audit_codebook.md](evasion_audit_codebook.md): định nghĩa nhãn, quy tắc
  loại trừ, schema và giới hạn. Bản 1.1 có 21 dòng `uncertain=1` để người rà lại ưu tiên.
- [evasion_audit_review_log.csv](evasion_audit_review_log.csv): nhật ký lượt rà thứ hai
  trên đủ 500 câu; cùng AI rà, không phải người gán nhãn độc lập.
- [evasion_audit_review_queue.csv](evasion_audit_review_queue.csv): đủ 21 dòng được
  gắn cờ, sinh lại tự động từ CSV chính để nhóm kiểm tra.

Lệnh tạo lại mẫu và bảng nằm trong [data/README.md](../README.md).
Không chỉnh tay bảng tần suất: sửa nhãn có evidence rồi chạy lại `summarize`.
