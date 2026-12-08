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

## A3 — Khảo sát kiểu né từ dữ liệu thật, bản đầu (2026-12-08)

- Tải ZIP công khai trong repo tác giả ViHSD vì HF đang gated; chỉ đọc train, kiểm SHA-256 và xác nhận Git blob trùng bản train HF. Ghi nguồn và giấy phép/điều kiện nghiên cứu trong data/README.md.
- Lấy mẫu đều không hoàn lại 500/4.162 dòng OFFENSIVE/HATE bằng seed 42: 186 OFFENSIVE, 314 HATE, 498 câu NFC khác nhau. Không loại trùng hay nhìn dev/test để tránh thay đổi quần thể.
- Codex đọc và gán nhãn từng câu bằng AI, ghi evidence/offset, notes, cờ chưa chắc và tên/handle đã che. Có 13 câu ưu tiên người rà lại; chưa giả là gán nhãn thủ công bởi người.
- CSV, bảng mã, manifest và bảng tần suất được lưu; 327 câu có biểu hiện, gồm 256 teencode, 78 thiếu dấu, 18 tách/dính, 13 leet, 9 kéo dài, 2 chèn ký tự, 52 nhóm khác (nhiều lựa chọn). Không kết luận ý định né và chưa chốt A4.
- Python 3.12.12: 81 test đạt, Ruff đạt; công cụ prepare/summarize không cần thư viện mới. Nhánh a/evasion-audit chưa commit/push, chờ duyệt theo yêu cầu của người dùng.

## A3 — Kiểm tra sâu và sửa nhãn (2026-12-08)

- Đọc lại đủ 500 câu bằng cùng AI, giữ nguyên ID/seed/mẫu số. Đây không phải người gán nhãn thứ hai độc lập và không đo được độ chính xác nhãn.
- Nhật ký có 35 dòng thay đổi nhãn/cờ/evidence/notes, gồm 26 dòng đổi tập nhãn và 10 dòng đổi cờ chưa chắc (các tập có giao nhau). Làm rõ VIQR, dấu ở biên từ, leet mức chữ so với mã thay từ và loại trừ tên riêng.
- Bản 1.1: 315 câu có biểu hiện (306 chưa gắn cờ, 9 gắn cờ); 251 teencode, 74 thiếu dấu, 15 tách/dính, 9 kéo dài, 8 leet, 0 chèn, 51 khác. Có 21 câu ưu tiên người rà; không thay câu để làm số đẹp.
- Tăng xác thực schema/nguồn gán nhãn, kiểu offset int, JSON list và header; ngăn lấy chữ trong đơn vị giá tiền làm evidence. Cố định LF khi ghi file và checkout để hash không đổi trên Windows.
- 109 kiểm thử đạt, Ruff đạt; kiểm tra CSV độc lập khớp 500/500 dòng và 10/10 nhóm thống kê; Git CRLF/LF roundtrip đạt. Chi tiết ở A3_QUALITY_REVIEW.md, nhánh chưa commit/push.

## Kiểu né

### A4 — Đề xuất cụ thể, chờ A3 hoàn tất theo quy trình (2026-12-08)

**Chưa đánh dấu A4 đã chốt.** A3 đã đủ CSV 500 câu, manifest, bảng tần suất,
JSON, notes và kiểm thử local; nhưng thay đổi A3 chưa commit/push/merge vào `main`.
Mục 9 của [kế hoạch](../../docs/KE_HOACH_HE_THONG.md) quy định bước chỉ xong khi
"Code đã merge vào `main`, CI xanh". Bản đề xuất dưới đây chuẩn bị để duyệt sau khi
điều kiện A3 được đáp ứng; không thay thế điều kiện người dùng yêu cầu.

### Căn cứ A3 và sáu kiểu giữ trong giao diện

Dùng bản A3 đã kiểm tra sâu, bảng mã 1.1, không dùng các số của bản đầu:
[JSON thống kê](../../results/A3__contextual_ai_review__observed_train.json),
[JSON kiểm tra sâu](../../results/A3__quality_review__observed_train.json),
[bảng tần suất](../../data/annotations/evasion_audit_frequencies.csv).
Mẫu gồm 500 dòng OFFENSIVE/HATE, seed 42; 21 dòng còn gắn cờ chưa chắc.
Chọn đúng sáu tên trong `contracts.EVASION_KINDS`; `other_variant` giữ riêng cho
phân tích lỗi, chưa chuyển thành một phép sinh vì gộp nhiều hiện tượng khác nhau.

Hai tỷ lệ trong bảng có nghĩa khác nhau:

- **Tỷ trọng trộn**: xác suất chọn một kiểu cho một câu trong tập trộn. Mỗi câu
  được chọn tối đa một kiểu, chưa ghép nhiều kiểu liên tiếp.
- **`rate`**: xác suất chọn một **âm tiết đủ điều kiện** để thực hiện kiểu đã chọn,
  không phải xác suất câu mang kiểu né và không phải phần trăm toàn bộ ký tự.
  Với phép dính, âm tiết được chọn là điểm bắt đầu một cặp liền nhau chưa bị dùng.

| Kiểu và tên API | A3: có biểu hiện /500 | A3: chưa gắn cờ /500 | Tỷ trọng trộn đề xuất | `rate` cho tập thử riêng | Biến đổi và giới hạn |
|---|---:|---:|---:|---:|---|
| Teencode — `teencode` | 251 (50,2%) | 245 (49,0%) | 71,01% | 0,30 | Thay bằng cách viết tương đương nghĩa đã rà, ví dụ không → ko; từ điển chỉ lấy từ train, không suy diễn theo nhãn test. |
| Bỏ dấu — `strip_diacritic` | 74 (14,8%) | 70 (14,0%) | 20,29% | 0,30 | Bỏ dấu trên âm tiết được chọn, gồm đ/Đ → d/D; giữ chữ hoa, dấu câu và khoảng trắng gốc. Không đổi dấu sang một từ khác. |
| Tách/dính — `split_join` | 15 (3,0%) | 14 (2,8%) | 4,06% | 0,10 | Tách chữ trong một âm tiết hoặc dính hai âm tiết Việt liên tiếp; một vị trí không bị dùng cho hai phép dính chồng nhau. |
| Lặp chữ — `repeat` | 9 (1,8%) | 8 (1,6%) | 2,32% | 0,10 | Kéo dài một chữ cuối của âm tiết thêm 1–2 lần; không lặp nguyên từ, emoji hoặc dấu câu. |
| Thay ký hiệu — `leet` | 8 (1,6%) | 8 (1,6%) | 2,32% | 0,10 | Tối đa một vị trí chữ trong âm tiết được thay: ưu tiên che chữ bằng * hoặc i → ! theo dạng đã thấy. Chưa tự thêm bộ thay bằng số/@, vì mẫu A3 chưa xác nhận các dạng đó. |
| Chèn ký tự — `insert_char` | 0 (0,0%) | 0 (0,0%) | 0,00% | 0,10, chỉ tập thử bổ sung | Chèn đúng một dấu . hoặc _ vào giữa chữ trong âm tiết đủ dài; giữ toàn bộ chữ gốc. Không coi VIQR hoặc dấu chấm ở biên từ là bằng chứng A3 cho phép này. |

**Cách tính tỷ trọng trộn:** tổng số lượt hiện diện của sáu kiểu ở các câu chưa
gắn cờ là `245 + 70 + 14 + 8 + 8 + 0 = 345`. Dùng `w[kind] = n_unflagged[kind] / 345`;
các phần trăm trong bảng chỉ làm tròn khi hiển thị, khi chạy dùng tỷ số gốc.
Đây là tỷ trọng thiết kế dựa trên lượt hiện diện nhiều nhãn, không phải ước lượng
phân phối các kiểu độc lập ngoài đời. Không đưa 51 câu nhóm khác vào mẫu số 345.

`rate=0,30` và `rate=0,10` là **mức tác động kỹ thuật khởi đầu**, chọn nhẹ để hạn chế
phá nghĩa; A3 chỉ thống kê số câu, không đo tỷ lệ từ/ký tự bị đổi nên không ước lượng
được các `rate` này từ tần suất trên. Mức 30% dùng cho hai kiểu có nhiều bằng chứng;
10% dùng cho các kiểu dễ làm câu khó đọc hơn. Chưa gọi các mức này là tối ưu hoặc
đã được người đọc xác nhận; A6 phải kiểm tra khả năng hiểu trước khi sinh A7 chính thức.

### Các điểm cần giữ khi triển khai A5–A7

1. Với `split_join`, tập thử riêng phải có cả hai hướng tách/dính và ghi hướng đã
   áp dụng. Giữ hai hướng riêng khi báo cáo nếu chưa chốt tỷ trọng nội bộ; không
   lấy toàn bộ 4,06% làm tỷ lệ tách chữ vì phần lớn bằng chứng A3 là dính chữ.
2. `insert_char` vẫn thuộc sáu kiểu đã có trong hợp đồng, nhưng chỉ là phép thử
   bổ sung theo kế hoạch: không tuyên bố được A3 xác nhận, không cấp trọng số
   dương giả cho tập trộn bám A3. Mỗi kiểu có một tập thử riêng với cùng dữ liệu
   đầu vào; số 0 trong mẫu không chứng minh kiểu đó không tồn tại ngoài mẫu.
3. Chỉ sửa đơn vị đủ điều kiện cho phép tương ứng: có dấu để bỏ, có mục từ để
   teencode, có chữ thay được để leet, hoặc có đủ chữ/cặp âm tiết để tách/dính.
   Không sửa tên/handle nhận ra được, URL, email, số điện thoại, mã sản phẩm hay emoji.
4. Dùng RNG cục bộ theo seed 42. Không ép đổi ít nhất một âm tiết, không chọn lại
   kiểu khi thiếu đơn vị hợp lệ hoặc khi lần lấy mẫu không chọn đơn vị nào.
   Giữ câu không đổi, ghi `changed=false`, số đơn vị hợp lệ và số đơn vị đã sửa;
   báo tỷ lệ câu thực sự thay đổi theo kiểu thay vì gọi toàn bộ câu đầu ra là bị né.
5. Áp dụng cùng quy tắc cho mọi nhãn, không chọn vị trí bằng nhãn đích hoặc dự đoán
   mô hình. Giữ văn bản gốc, ánh xạ `to_orig` và offset code point; không tự NFC hay
   lowercase lại trong bộ sinh. Stub A2 chỉ dùng ghép giao diện, chưa thực hiện
   ngữ nghĩa `rate` ở mức âm tiết cho thí nghiệm A5.
6. Dùng train để định nghĩa luật/từ điển, dev để kiểm tra tham số và mẫu A6; không
   nhìn kết quả test để điều chỉnh tỷ trọng hay `rate`. Nếu A6 thấy sai nghĩa/đổi
   nhãn hoặc khó hiểu, sửa luật/giảm mức trên dev, ghi quyết định rồi khóa cấu hình
   trước A7. Chưa dùng tập trộn này để mô tả tấn công nhiều kiểu đồng thời.

**Điều kiện chuyển bản này sang "đã chốt":** A3 đạt định nghĩa hoàn thành của kế
hoạch (merge `main`, CI xanh và đủ artifact/notes), sau đó duyệt cấu hình trên.
Các nhãn A3 vẫn do cùng AI rà hai lượt, không phải gold do người xác nhận; dùng
cột chưa gắn cờ chỉ là cách giảm ảnh hưởng câu đang nghi vấn, không bảo đảm đúng nhãn.
