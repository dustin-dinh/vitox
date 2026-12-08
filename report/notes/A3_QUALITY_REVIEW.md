# Kiểm tra sâu A3 — 2026-12-08

Phát hiện lỗi phân loại trong bản đầu và đã sửa; nguồn dữ liệu, nhãn gốc, seed và danh sách mẫu được giữ nguyên. Bản hiện tại dùng bảng mã 1.1.

## Nguồn và lấy mẫu

- Tính lại SHA-256 của ZIP/train, đối chiếu byte train trong ZIP với file đã đọc; Git blob trùng file train tại revision HF đã cố định.
- Một đoạn mã kiểm tra riêng đọc CSV gốc, lọc mã 1/2, lấy mẫu lại bằng seed 42 và đối chiếu từng ID, nhãn, hash NFC. Không dùng lại hàm đọc/lấy mẫu của pipeline để tự chứng minh nó đúng.
- Chỉ đọc train; không mở dev/test, không thay câu khó hoặc loại trùng để cải thiện số đếm.

Khớp **500/500 dòng** trong quần thể **4162 dòng đủ điều kiện**. Mẫu vẫn là 186 OFFENSIVE và 314 HATE, 498 nội dung khác nhau.

## Đối chiếu sau rà lại

Đã rà lại 500 câu; 35 dòng có thay đổi nhãn/cờ/evidence/notes, trong đó 26 dòng đổi tập nhãn và 10 dòng đổi cờ. Các nhóm thay đổi có giao nhau.

| Nhóm | Bản đầu | Bản 1.1 | Chưa gắn cờ | Gắn cờ |
|---|---:|---:|---:|---:|
| Chèn ký tự | 2 | 0 | 0 | 0 |
| Thiếu/bỏ dấu | 78 | 74 | 70 | 4 |
| Teencode/viết tắt chat | 256 | 251 | 245 | 6 |
| Tách/dính chữ | 18 | 15 | 14 | 1 |
| Kéo dài ký tự | 9 | 9 | 8 | 1 |
| Thay số/ký hiệu | 13 | 8 | 8 | 0 |
| Khác: biến âm/nói lái/uyển ngữ/emoji | 52 | 51 | 49 | 2 |
| Có ít nhất một biểu hiện | 327 | 315 | 306 | 9 |
| Chưa thấy biểu hiện theo bảng mã | 173 | 185 | 173 | 12 |
| Cần người rà lại (có thể giao các nhóm trên) | 13 | 21 | 0 | 21 |

Mẫu số tỷ lệ vẫn là toàn bộ mẫu; nhãn nhiều lựa chọn nên các kiểu có giao nhau. Nhóm cần người rà cũng giao các nhóm khác.

## Những chỗ đã sửa

- Lối gõ dấu ASCII kiểu VIQR và dấu chấm giữa các từ nguyên vẹn từng bị tính nhầm là chèn ký tự trong từ.
- Mã biểu tượng như `3///`, `3que` và `+` thay cả từ/âm tiết được chuyển khỏi leet mức chữ cái sang nhóm khác.
- Loại evidence thiếu dấu nằm trong tên địa danh, dính với viết tắt địa danh và ranh giới từ được suy diễn khi chưa biết cách khôi phục.
- Loại các ứng viên quá ngắn/chưa rõ nghĩa khỏi số đếm dương; giữ chúng trong notes/hàng đợi. Không lấy nhãn OFFENSIVE/HATE làm bằng chứng rằng một chữ đứng riêng phải là từ tục.
- Rà ngữ cảnh viết tắt: `vs` nghĩa versus trong game không dùng làm evidence với; từ Hỏng thông thường không tự quy thành không; các token chưa rõ đã được bỏ hoặc gắn cờ.

Đối chiếu [RFC 1456, mục 4](https://www.rfc-editor.org/rfc/rfc1456.html#section-4):
VIQR dùng các dấu ASCII như `.`, `^`, `?` để biểu diễn dấu tiếng Việt. Việc các
chuỗi trong mẫu phù hợp một lối gõ ASCII tương tự là nhận định theo ngữ cảnh;
không khẳng định cả câu tuân thủ nguyên vẹn đặc tả. Vì thế chưa đủ cơ sở gán chèn ký tự né.

Thay đổi gồm cả sửa lỗi và làm rõ tiêu chí, nên tỷ lệ đổi nhãn không phải tỷ lệ lỗi đã đo của người/AI gán nhãn.

## Kiểm tra phần mềm và tái lập

- Từ chối header CSV trùng, schema thiếu/thừa cột, metadata AI/người không nhất quán, JSON không phải list và offset bool/float/string.
- Không lấy chữ đơn trong đơn vị giá tiền làm evidence khi không có token đứng riêng; tên cần che bị gõ sai phải báo lỗi.
- Thêm `.gitattributes` và ghi rõ `newline="\n"` cho CSV/JSON/Markdown. Kiểm tra roundtrip trong repo Git tạm với `core.autocrlf=true` xác nhận byte dữ liệu không đổi.
- Đếm lại số câu, tỷ lệ và các nhóm OFFENSIVE/HATE bằng một đoạn mã riêng, khớp mọi dòng trong bảng tần suất.

Kiểm thử sau sửa: **109 passed**, Ruff lint/format đạt; đếm lại độc lập **10 nhóm** đều khớp.

## Giới hạn còn lại

Hai lượt do cùng Codex thực hiện. Chưa có người gán nhãn độc lập hoặc gold standard, nên không thể báo độ chính xác ngôn ngữ, precision/recall hoặc kappa. Số test đạt chỉ xác nhận các thuộc tính được kiểm thử.

Cột chưa gắn cờ không đồng nghĩa nhãn đã được người xác nhận. Dạng viết khẩu ngữ, vùng miền, lỗi gõ và biến thể chủ ý vẫn có thể giao nhau; không suy ra ý định né kiểm duyệt. Số 0 ở một kiểu trong mẫu không chứng minh kiểu đó vắng trong toàn bộ dữ liệu.

## File để đối chiếu

- [CSV chính](../../data/annotations/evasion_audit.csv)
- [Nhật ký đủ các câu đã rà](../../data/annotations/evasion_audit_review_log.csv)
- [Hàng đợi ưu tiên người rà](../../data/annotations/evasion_audit_review_queue.csv)
- [Bảng mã 1.1](../../data/annotations/evasion_audit_codebook.md)
- [JSON thống kê hiện tại](../../results/A3__contextual_ai_review__observed_train.json)
- [JSON kiểm tra sâu và so sánh bản đầu](../../results/A3__quality_review__observed_train.json)

Các thay đổi vẫn ở nhánh `a/evasion-audit`, chưa commit/push.
