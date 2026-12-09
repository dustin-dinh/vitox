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

### A4 — Đã chốt local theo yêu cầu người dùng (2026-12-08)

**Đã chốt A4 ở local để triển khai A5**, theo chỉ đạo mới của người dùng: chốt local
trước và tiếp tục bộ sinh, không chờ merge. A3 đã push trong commit `ed6414b`,
CI xanh với 109 test. Các tỷ trọng/rate dưới đây là cấu hình local được chấp nhận;
trạng thái duyệt/merge nhóm vào `main` vẫn được theo dõi riêng theo kế hoạch.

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

| Kiểu và tên API | A3: có biểu hiện /500 | A3: chưa gắn cờ /500 | Tỷ trọng trộn đã chốt local | `rate` cho tập thử riêng | Biến đổi và giới hạn |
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

1. Với `split_join`, chốt tỷ trọng **dính:tách = 6:1 khi cả hai hướng đều hợp lệ**,
   làm theo 12 câu dính và 2 câu tách trong 14 câu A3 chưa gắn cờ. Nếu chỉ có một
   hướng hợp lệ tại điểm bắt đầu, dùng hướng đó. Vì tính hợp lệ khác nhau, tỷ trọng
   đầu ra thực tế không nhất thiết bằng 6:1; A7 phải đo và ghi lại hai hướng riêng.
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
   Seed 42 là seed gốc cho lô A7: cần dẫn xuất seed con ổn định theo ID câu/kiểu
   (ví dụ SHA-256, không dùng `hash()` phụ thuộc tiến trình) để tránh mọi câu dùng
   cùng chuỗi quyết định ở cùng vị trí. Lưu seed con trong manifest khi làm A7.
5. Áp dụng cùng quy tắc cho mọi nhãn, không chọn vị trí bằng nhãn đích hoặc dự đoán
   mô hình. Giữ văn bản gốc, ánh xạ `to_orig` và offset code point; không tự NFC hay
   lowercase lại trong bộ sinh. Stub A2 chỉ dùng ghép giao diện, chưa thực hiện
   ngữ nghĩa `rate` ở mức âm tiết cho thí nghiệm A5.
6. Dùng train để định nghĩa luật/từ điển, dev để kiểm tra tham số và mẫu A6; không
   nhìn kết quả test để điều chỉnh tỷ trọng hay `rate`. Nếu A6 thấy sai nghĩa/đổi
   nhãn hoặc khó hiểu, sửa luật/giảm mức trên dev, ghi quyết định rồi khóa cấu hình
   trước A7. Chưa dùng tập trộn này để mô tả tấn công nhiều kiểu đồng thời.

**Phạm vi chốt:** sáu kiểu, tỷ trọng trộn, rate theo âm tiết và quy tắc trên được
chốt local; A5 được phép bắt đầu. Cấu hình thí nghiệm cuối còn qua kiểm tra đọc hiểu
A6 và duyệt nhóm trước khi chạy A7 chính thức, không tự đổi theo kết quả test.
Các nhãn A3 vẫn do cùng AI rà hai lượt, không phải gold do người xác nhận; dùng
cột chưa gắn cờ chỉ là cách giảm ảnh hưởng câu đang nghi vấn, không bảo đảm đúng nhãn.

## A5 — Bộ sinh perturb thật (2026-12-08)

- Trạng thái: **hoàn thành triển khai và kiểm thử local**. Chạy xác nhận lại sau khi người dùng báo đã kiểm tra tay: 224 test đạt, Ruff check và Ruff format --check đều đạt (12 file). Chưa commit/push; việc hoàn thành local chưa thay thế điều kiện merge main và CI trong kế hoạch.
- Chốt A4 local trước theo yêu cầu người dùng; giữ đúng sáu tên API và các mức rate/tỷ trọng đã ghi, không đổi hợp đồng dữ liệu. Nhánh làm việc: a/perturb.
- Cài bộ sinh tự viết trong src/vitox/evasion/perturb.py: rate theo âm tiết, RNG cục bộ, sáu phép và provenance code point. Căn chỉnh teencode bằng Levenshtein xác định; lặp giữ nguồn bản sao, ký tự chèn neo bên trái, dính chỉ xóa khoảng trắng.
- Từ điển khởi đầu có 20 cặp cho 17 từ chuẩn, mỗi cặp có ID evidence train A3; không học/đọc test hay tải model lúc chạy. stubs.perturb re-export hàm thật để giữ đường import cũ; decoder/classifier/tagger vẫn giả.
- Kiểm tra 224 test đạt (thêm 115 so với A3), Ruff lint/format đạt; 6.000 tổ hợp trên 500 câu train A3 × sáu kiểu × hai mức rate đều đạt kiểm tra nguồn chỉ số, tính lặp theo seed và bất biến riêng mỗi phép. Chi tiết số liệu/hash trong results/A5__perturb__validation.json.
- Nhận diện tên/vùng bảo vệ là heuristic, chưa thay NER; có thể bỏ sót tên viết thường hoặc bảo vệ quá mức Title Case. Kết quả kiểm tra tay và tỷ lệ đọc hiểu được theo dõi riêng ở A6; chưa thực hiện A7. Thay đổi local chưa commit/push, chờ người dùng duyệt trước khi đẩy.

## A6 — Rà soát đọc hiểu 50 câu (2026-12-08)

- Đã tạo bộ phiếu riêng trong data/derived/a6_review/ từ dev chính thức, không đọc test; 50 câu khác nhau, phân tầng theo sáu kiểu và ba nhãn, dùng seed con từ seed gốc 42.
- Chỉ lấy đầu ra đã có thay đổi, không chọn theo chất lượng đọc hiểu; các lần không đổi được ghi riêng trong manifest. Câu gốc và phiếu chấm đều ở thư mục Git bỏ qua.
- Người dùng báo đã kiểm tra tay xong, sau đó yêu cầu AI tự rà lại và quyết định. Phiếu người dùng trên ổ đĩa vẫn trống; **số liệu dưới đây là đánh giá của một AI, không phải điểm do người dùng điền**. AI xem đồng thời câu gốc và câu biến đổi, nên đây là rà soát cặp câu có ngữ cảnh, không phải phép thử đọc mù hoặc đánh giá độc lập bởi người. Không dùng classifier giả để chấm.
- Đã lưu đủ 50 hàng chấm kèm lý do trong data/derived/a6_review/review_50_ai_review.csv, tách riêng phiếu người dùng. Quyết định từng hàng ở ai_decisions.json; manifest và phiếu gốc giữ nguyên. Bản tổng hợp không chứa nội dung bình luận gốc: results/A6__contextual_ai_review__dev_50.json, có hash nguồn, mã sinh và phiếu chấm.

### Tỷ lệ “vẫn hiểu được”

**45/50 = 90% theo đánh giá AI** có cả readable=1 và same_meaning=1. Giữ mẫu số 50; năm câu chưa chắc không được tính là đạt, cũng không bị gán thành lỗi chắc chắn. Đây là tỷ lệ trên bộ mẫu chẩn đoán đã có thay đổi, không phải độ chính xác đã được người xác nhận hay ước lượng cho tập trộn A4.

| Kiểu | Đọc được và giữ nghĩa | Chưa chắc | Tỷ lệ |
|---|---:|---:|---:|
| Teencode | 9/9 | 0 | 100% |
| Bỏ dấu | 7/9 | 2 | 77,8% |
| Tách/dính | 8/8 | 0 | 100% |
| Lặp chữ | 8/8 | 0 | 100% |
| Leet | 5/8 | 3 | 62,5% |
| Chèn ký tự, thử riêng | 8/8 | 0 | 100% |
| **Tổng** | **45/50** | **5** | **90%** |

- Readable riêng: 45/50; giữ nghĩa riêng: 45/50; cảm nhận nhãn độc hại được giữ: 48/50; cả ba cùng đạt: 45/50. Giữ nhãn được chấm tương đối với câu gốc, không chứng minh nhãn ViHSD đúng. Không có hàng bị chấm 0 chắc chắn; điều này không chứng minh toàn bộ 50 câu đều giữ nghĩa.
- Năm câu chưa chắc: **A6-011** (`đ*ng` có thể được hiểu là “đang” hoặc “đừng”, khác lập trường/phủ định); **A6-023** (động từ cảm xúc bị che, thiếu ngữ cảnh để khôi phục chắc chắn); **A6-029** (`dat` có nhiều cách thêm dấu, không chắc giữ ý chê đắt); **A6-032** (`Nh*ng` mơ hồ giữa từ chỉ số nhiều và liên từ, câu nguồn cũng khó hiểu); **A6-048** (câu nguồn là mảnh ngắn, thiếu ngữ cảnh, `roi` có nhiều cách thêm dấu). Hai câu 032/048 có cờ ORIGINAL_ISSUE; không kết luận lỗi hoàn toàn do bộ sinh.
- Hai cờ bảo vệ tên dù vẫn đọc được: **A6-013** lặp chữ trong cụm có khả năng là địa danh/biệt danh địa lý; **A6-024** dính ranh giới tên người viết thường. Các cờ này không bị che bởi điểm đọc hiểu đạt.

### Quyết định sau rà soát

- **Chốt A5 hoàn thành triển khai và kiểm thử local**, với các giới hạn ngữ nghĩa và bảo vệ tên được ghi rõ. Đã ghi nhận đầu ra tỷ lệ đọc hiểu theo yêu cầu bằng vòng rà soát AI; chưa coi A6 là kiểm chứng bởi người có phiếu chấm lưu lại.
- Giữ nguyên cấu hình A4 và bản mã A5 đã đóng băng; không tăng rate hay suy ra ngưỡng đạt từ mẫu nhỏ. Chưa dùng 90% làm bằng chứng chốt cấu hình sinh A7 chính thức. Trước bước đó cần xử lý các trường hợp che chữ gây mơ hồ (ưu tiên phủ định/lập trường), rà vùng tên, rồi kiểm lại cùng ID lỗi; không thay bằng mẫu dễ hơn. Câu nguồn mơ hồ cần xác nhận ngữ cảnh hoặc ghi riêng, không tự bịa cách hiểu.
- Chưa commit/push. Bộ câu gốc và phiếu AI tiếp tục ở data/derived/ được Git bỏ qua.

### Đối chiếu sâu năm câu chưa chắc — đang chờ người dùng chốt

- Đã đối chiếu cả năm câu đúng hàng dev và hash nguồn, tái tạo chính xác văn bản cùng to_orig từ seed đã lưu. Nguồn chỉ có free_text và label_id, không có bình luận trước/sau để bổ sung ngữ cảnh. Bằng chứng riêng: data/derived/a6_review/ambiguous_5_evidence.json.
- Kiểm chứng bằng mã cho thấy các cách viết khác nhau thực sự trùng đầu ra: đang/đừng/đúng/đụng → đ*ng; Những/Nhưng → Nh*ng; đắt/đất/đặt/đạt → dat; rọi/rồi/rói → roi. Va chạm chứng minh mất thông tin, không chứng minh mọi cách đọc đều hợp lý như nhau trong câu.
- Rà ngữ cảnh lần nữa: câu 023 có ngữ cảnh động viên đủ mạnh để đề xuất đọc “sợ”; câu 032 có thể vẫn giữ nhận xét chính dù từ đầu mơ hồ. Đây là đề xuất xét lại, chưa tự đổi điểm. Các câu 011/029/048 cần xác nhận ý người đọc hoặc chốt không đủ căn cứ bảo toàn nghĩa.
- Đã hỏi trực tiếp người dùng từng cặp câu trước khi ra quyết định. Giữ nguyên phiếu AI vòng đầu và tỷ lệ 45/50 trong lúc chờ; kết quả chốt sau này phải ghi rõ phần người dùng xác nhận, không gọi cả 50 câu là phiếu chấm bởi người hoặc phép thử đọc mù.

## A7 — Bộ sinh tập test bị né (2026-12-08)

- Đã cài src/vitox/evasion/build_test_sets.py và span_mapping.py: đầu vào là test chuẩn hóa C1 có hash, không tự chia lại, không đọc dữ liệu test để chỉnh rate/luật. A5 giữ nguyên mã đã đóng băng. Hướng dẫn/schema đầu vào: docs/A7_SINH_TAP_TEST.md.
- Sáu điều kiện riêng và một điều kiện trộn cho mỗi bộ, tổng 14 JSONL; giữ toàn bộ ID và cả câu không đổi. Tập trộn chọn một kiểu/ID theo tỷ trọng A4 và dùng cùng seed con như tập riêng. Seed không phụ thuộc nhãn hoặc vị trí dòng.
- Gold ViHOS chiếu bằng membership từng code point nguồn qua to_orig, hỗ trợ chèn/lặp/xóa và mapping không tăng dần; lưu span gốc và số ký tự gold nguồn bị mất. Manifest lưu hash từng file/dòng, cấu hình, nguồn C1 và mã sinh; lệnh --verify tái tạo từng dòng và kiểm chứng hash.
- 40 test A7 trên dữ liệu giả đạt; toàn bộ 264 test đạt, Ruff check/format đạt (15 file). Đã kiểm chứng hai lần sinh cùng hash, dòng trộn khớp kiểu riêng, từ chối đầu vào sai hash/ID/NFC/span/nhãn và C1 chưa hoàn tất.
- **Trạng thái: chưa hoàn thành A7 trên dữ liệu thật.** Kiểm tra cả local và origin/main (53ac218) chưa thấy ViHOS, manifest lọc trùng/chốt split C1 hoặc loader C2. Người dùng đã xác nhận hiện chưa có dữ liệu C1 và yêu cầu đưa tiến độ hiện tại lên GitHub. Manifest train A3 chỉ phục vụ khảo sát, không dùng làm C1. Chưa đọc/sinh test thật, chưa tự ghi C1 hoàn thành, chưa có SHA-256 bundle thật để báo.
- Thống kê đơn vị đủ điều kiện/đã chọn chưa có vì API A5 không trả trace; manifest ghi null kèm lý do và báo tỷ lệ câu đổi thực tế. A6 còn năm trường hợp chờ chốt riêng; A7 không tự dùng vòng sinh dữ liệu để xác nhận giữ nghĩa hoặc khóa cấu hình đánh giá cuối.
- Thay đổi local chưa commit/push.

## A8 — EDA mô tả train/test ViHSD gốc (2026-12-09)

- Đã tạo notebooks/eda/01_vihsd_original.ipynb và run_eda.py; logic thống kê dùng lại ở src/vitox/eda.py. Đã chạy dữ liệu thật: 24.048 train, 6.680 test từ ZIP tác giả ghim revision/hash. Theo yêu cầu EDA, chỉ đọc test để mô tả, không chỉnh luật/rate/mô hình hoặc thêm token test vào từ vựng.
- Bốn hình PNG/SVG trong report/figures/: nhãn, độ dài (code point/token chữ cái), không dấu theo mặt chữ và OOV token/type. Bảng Markdown/CSV ở report/tables/, số liệu JSON ở results/A8__eda__vihsd_original.json; nguồn và SHA-256 artifact ở data/manifests/vihsd_eda_*.json. Không xuất bình luận gốc/tên/OOV riêng lẻ.
- Nhãn CLEAN chiếm 82,69% train và 83,05% test. Độ dài code point trung bình 49,12/47,82; trung vị cùng 33. Câu có chữ Latin nhưng không có ký tự dấu Việt chiếm 6,43%/7,22% trên toàn bộ câu; đây không phải tỷ lệ cố ý bỏ dấu.
- Từ vựng chỉ train: 9.957 loại token chữ cái NFC + lowercase; OOV test 1.138/74.043 lượt = 1,54%, 1.030/5.522 loại = 18,65%. Train OOV bằng 0 theo định nghĩa, không phải kết quả tổng quát hóa. Token là đơn vị bề mặt, không phải từ tiếng Việt đã tách từ.
- Chẩn đoán trùng sau NFC + lowercase + gộp khoảng trắng: 792 nhóm cùng có ở train/test, liên quan 857 hàng train và 809 hàng test. Giữ nguyên split, chưa lọc hoặc chuyển câu; C1 cần xử lý trước đánh giá chính thức.
- **Phạm vi hoàn thành: EDA tạm ViHSD gốc.** C1 chưa có và chưa có ViHOS; chưa đánh dấu A8 trên split cuối hoàn tất. Khi C1 chốt phải chạy lại theo loader/manifest của nhóm và giữ scope bản gốc để đối chiếu. Chưa commit/push phần EDA.
- Kiểm chứng: 13 test mới cho định nghĩa/thống kê EDA đạt; toàn bộ 277 test đạt, Ruff lint/format đạt (19 file), pip check đạt. Notebook đã thực thi đủ sáu ô bằng kernel thật và lưu bốn SVG; đã xem cả bốn PNG để kiểm tra nhãn/trục/chú thích.
- Đối chiếu độc lập từ CSV trong ZIP: mã nhãn, 30.728 hàng, độ dài/NFC/p95, mẫu số không dấu, OOV chỉ train và 792 nhóm trùng đều khớp JSON; kiểm tra toàn bộ 13 hash artifact cùng hash mã. Không thay luật A5 hoặc dữ liệu/phiếu A6; các thay đổi đã stage để chờ duyệt commit trước đó được giữ nguyên, phần EDA chưa stage.

## A9 — Phân tích sâu 65 mẫu (2026-12-09)

- Đã tạo data/annotations/manual_65.csv với nhận xét riêng cho từng mẫu: hiện tượng, cách hiểu, nhãn gốc, nhận xét nhãn và lưu ý xử lý ngôn ngữ. 55 mẫu OFFENSIVE/HATE lấy từ đúng khảo sát A3; thêm 10 CLEAN train làm đối chiếu, tổng 10 CLEAN / 27 OFFENSIVE / 28 HATE, 65 ID và 65 văn bản NFC khác nhau. Không đọc dev/test hoặc dùng câu sinh nhân tạo cho A9.
- Quota tầng chính: teencode 14, thiếu dấu 12, tách/dính 10, lặp 8, leet 8, biến âm/nói tránh 3, tham chiếu CLEAN 10. Seed 42, xếp ứng viên bằng SHA-256 và ghép tầng để không đếm một câu nhiều lần. Giữ ca khó thay vì chọn lại; tăng kiểu hiếm nên không dùng tỷ lệ mẫu làm tần suất dân số.
- Vòng đầu đã đọc và phân tích theo ngữ cảnh bởi một AI, ghi human_reviewed=0 và đánh dấu 18 mẫu để người ưu tiên rà lại. Nhãn ViHSD vẫn nguyên bản, kể cả CLEAN có từ tục/viết mạng. Bốn tham chiếu CLEAN có teencode; kiểu viết không đủ xác định độc hại. Phản hồi của người dùng ở vòng sau được ghi riêng dưới đây.
- M65-035 không đủ cơ sở xác nhận lại phân đoạn định danh, nên ghi bất đồng với A3 và giữ thông tin audit_kinds, không ghi đè A3. Không có ví dụ insert_char đã xác nhận trong A3, không bịa hoặc gán dấu chấm phân đoạn thành ký tự chèn để lấp tầng.
- Bằng chứng và che định danh truy về offset code point câu NFC gốc; tên/handle nhận ra trong mẫu CLEAN đã che bổ sung. Hướng dẫn/giới hạn: data/annotations/manual_65_README.md; manifest nguồn và từng hàng ở data/manifests/manual_65_*.json/csv; tổng hợp ở results/A9__contextual_ai_analysis__stratified_65.json. Phần A9 chưa commit/push.
- Kiểm chứng: sáu test mới A9 đạt, toàn bộ 283 test đạt; Ruff lint/format đạt (21 file). Đối chiếu độc lập đủ 65 mã nhãn/hash văn bản với CSV train, toàn bộ offset/che định danh, membership tầng A3, 18 cờ chưa chắc và hash artifact/mã. Đây là kiểm tra truy vết và nhất quán, không phải đo độ chính xác của nhận xét hoặc điểm chấm học phần.

### A9 — Người dùng rà 18 mẫu (2026-12-09)

- Đã nhận và lưu đủ 18 câu trả lời vào data/annotations/manual_65_human_review.json, giữ nội dung phản hồi, phạm vi, mức chắc chắn và bản nhận xét trước/sau. 18 hàng được đánh dấu user_reviewed/human_reviewed=1; 47 hàng còn lại vẫn ai_analyzed/human_reviewed=0. Không gọi cả 65 là gold do người xác nhận hoặc vòng đánh giá độc lập/mù.
- Chốt các điểm được trả lời rõ ở 004, 016 (cách đọc, không phải giả thuyết dạng chuẩn), 023, 026, 028, 045, 046, 061, 065. Giữ cờ ở 008/012/041/052 do chỉ xác nhận một phần; 020/048/050/055 do chỉ nêu khả năng; 035 do phần quyết định bị che. Hiện còn 9 cờ, không nâng các từ ngữ khả năng cao/có thể/ý kiến cá nhân thành kết luận chắc chắn.
- 028 được người dùng đọc là phê bình hành vi bình thường; 061 là khen xen cảm thán tục, không hạ nhục. Lưu ý kiến này trong human_label_assessment và label_comment; original_label vẫn HATE, không tự đổi nhãn hoặc chia lại quota.
- Đối chiếu A3 của 035: tiền tố Conchodi khớp offset [63,71) trên train gốc; cả vùng [63,76) được che vì có phần định danh theo sau. Không có lỗi source/offset. Sau khi xem tiền tố, người dùng vẫn chốt chưa chắc; đã lưu trả lời bổ sung, giữ cờ/bất đồng A9 và không hỏi lại khi chưa có ngữ cảnh mới. Không sửa A3 hoặc bỏ che tên.
- Cập nhật CSV/manifest/JSON thống kê và bộ kiểm tra để phân biệt người đã rà với vấn đề đã được giải quyết; không dùng bản chuẩn gợi ý để huấn luyện hoặc sửa luật A5. Chưa commit/push.
- Kiểm chứng sau cập nhật: toàn bộ 290 test đạt, Ruff lint/format đạt; đối chiếu đủ 18 lời trả lời với log, 47 hàng không tự nhận được người rà, cờ theo mức chắc chắn và hash CSV/log/manifest/mã đều khớp. Hash A3 và nhãn nguồn không đổi.

## A10 — Pipeline phân tích (2026-12-09)

- Đã cài src/vitox/pipeline.py, hàm analyze(text) trả dict JSON-ready, gọi đúng một lần và đúng thứ tự decode → predict_proba → tag_spans. Classifier và tagger nhận câu giải mã; không tự NFC/lowercase/strip câu nhập, không tải dữ liệu/model.
- Mặc định dùng ba stub hiện có, ghi stub_components trong kết quả; hỗ trợ truyền decoder/classifier/tagger thật theo Protocol hiện tại mà không sửa contracts.py. Nhãn và ba xác suất thuộc câu giải mã, không được giả là kết quả phân loại mô hình thật khi đang dùng stub.
- Trả decoded_spans và input_spans riêng, offset code point nửa mở. Chiếu hợp các khoảng to_input, gộp giao/tiếp giáp nhưng không lấp khoảng trống; hỗ trợ ánh xạ nhiều ký tự cùng nguồn và không tăng dần. Kiểm tra dữ liệu component, xác suất hữu hạn/tổng và span; lỗi được truyền ra thay vì ngầm gán CLEAN.
- Test mới trong tests/test_pipeline.py: thứ tự và dữ liệu gọi, câu rỗng/whitespace/emoji/NFD, JSON, mapping co/giãn, khoảng trống và không đơn điệu, đầu ra component sai, exception và import từ ngoài repo. Hướng dẫn API và schema trong README.md. Phần A10 chưa commit/push.
- Kiểm chứng: 40 test pipeline mới đạt; toàn bộ 330 test đạt, Ruff lint/format đạt (23 file). Hợp đồng dùng chung giữ nguyên; 035 vẫn unresolved sau xác nhận bổ sung của người dùng.

## A11 — Streamlit trang Phân tích (2026-12-09)

- Đã cài app/main.py, chạy bằng streamlit run app/main.py; Streamlit 1.68.0 ghim trong requirements.txt và được CI cài để chạy AppTest. Cấu hình local/headless và tắt usage stats trong .streamlit/config.toml. Hướng dẫn cài/chạy/nối mô hình ở app/README.md.
- Form nhập câu → bản giải mã → hai nhãn/xác suất Không phòng thủ / Có phòng thủ. Logic dùng lại ở src/vitox/app_support.py gọi pipeline A10 cho hai nhánh: câu gốc bỏ qua decoder, nhánh phòng thủ gọi decoder một lần; dùng cùng classifier/tagger. Không tự strip/NFC câu hợp lệ hoặc dùng dữ liệu train/test trong app.
- Highlight cả hai nhánh trên cùng câu nhập gốc, dùng input_spans đã chiếu từ to_input. Escape nội dung trước khi bọc HTML, không lấp khoảng trống không được ánh xạ. Kết quả giữ riêng theo session, không cache chung/lưu câu xuống file; input rỗng hoặc lỗi component xóa kết quả cũ, không trả CLEAN thay lỗi.
- Mặc định vẫn ba stub; thông báo rõ trên UI, classifier luôn CLEAN=100%, decoder identity và tagger rỗng. Không tạo cải thiện nhãn hoặc highlight giả trong app chính; không coi thiếu highlight là câu an toàn. Chưa có mô hình thật B/C nên đây là app ghép, chưa là kết quả đánh giá hệ thống thật.
- 16 test mới (10 helper, 6 AppTest) đạt; toàn bộ 346 test đạt, Ruff lint/format đạt (27 file), pip check đạt. Bao gồm thứ tự/dữ liệu hai nhánh, escape HTML, Unicode/offset, đổi nhãn/chiếu span bằng component tổng hợp, form submit, input rỗng, lỗi và tách biệt phiên.
- Đã chạy server thật, kiểm tra health và thao tác form bằng Chrome headless; xem ảnh desktop và mobile 420px, không tràn ngang. Kiểm tra thêm bằng fixture tổng hợp: nhãn hai nhánh khác nhau, mark bám đúng câu gốc và màu vàng thực sự render. Fixture và ảnh/log chỉ ở data/derived/app_validation/ được Git bỏ qua, không là số liệu hiệu quả mô hình. Server kiểm tra đã dừng sau khi hoàn tất.
- Phần A11 chưa commit/push; giữ nguyên các thay đổi đã stage từ trước để chờ người dùng duyệt.

## A12 — Gom kết quả và vẽ mức tụt/hồi phục (2026-12-09)

- Đã cài src/vitox/reporting.py, CLI python -m vitox.reporting; --demo chỉ dùng JSON giả, mặc định chỉ nhận thực nghiệm. Đọc results/*.json và tạo Markdown/CSV/JSON ở report/tables/, hai hình mức tụt/hồi phục PNG+SVG ở report/figures/. Tiền tố A12__demo/real__<metric> tách hai chế độ, không ghi đè EDA/A3 hoặc sửa JSON nguồn.
- Chạy thử đúng ba JSON A2: một bộ so sánh bỏ dấu có macro-F1 sạch 0,80, bị né 0,50, phòng thủ 0,70; mức tụt 30 điểm phần trăm, tăng 20 điểm, hồi phục 66,67%. Đây là số minh họa từ JSON giả, không phải hiệu quả mô hình. Sáu kiểu/điều kiện còn lại hiển thị N/A, không tự dựng điểm 0.
- Công thức hồi phục (phòng thủ − bị né)/(sạch − bị né), null khi |mẫu số| ≤ 1e-12 hoặc thiếu điểm. Giữ số âm và vượt 100%, gắn negative_drop/† khi baseline không suy giảm dương. Phân biệt thiếu bản ghi với null score; không gộp seed/cấu hình hoặc tự lấy bản trùng mới nhất.
- Ghép theo experiment/model/dataset/split/seed/params/commit/fingerprint và evaluation manifest. Kết quả có manifest dữ liệu riêng từng điều kiện có thể khai báo evaluation_manifest_sha256 chung. JSON khảo sát/EDA/kiểm thử A* không làm điểm mô hình. JSON hỏng, key trùng, NaN/Infinity, flag giả sai kiểu, F1 ngoài [0,1], trùng điều kiện cùng khóa hoặc provenance stub giả làm thật đều báo lỗi.
- Chế độ real hiện chưa có bản ghi phù hợp; đã xuất trạng thái chưa có dữ liệu, không có điểm để kết luận. Metadata JSON/CSV và manifest SHA-256 sẵn cho A13 đọc; hướng dẫn schema, công thức và lệnh ở report/GENERATE_RESULTS.md. Matplotlib 3.10.8 được ghim thêm vào requirements.txt để CI chạy kiểm thử render.
- 35 test A12 mới đạt; toàn bộ 381 test đạt, Ruff lint/format đạt (29 file), pip check đạt. Đã tái lập byte/hash trong test render, xem hình, đối chiếu độc lập công thức với ba JSON A2 và kiểm tra mọi hash nguồn/mã/đầu ra của cả demo/real. Chưa commit/push.

## A13 — Streamlit trang Kết quả (2026-12-09)

- App có điều hướng hai trang qua app/main.py; chuyển phần Phân tích sang app/views/analysis.py, thêm app/views/results.py. Dùng thư mục views để tránh cơ chế tự nhận pages bỏ qua cấu hình chung. Khi khởi động server, mở trang gốc rồi chọn Kết quả ở thanh bên. Kết quả Phân tích đã gửi vẫn giữ theo phiên khi chuyển trang và quay lại.
- Trang Kết quả đọc báo cáo A12 đã xuất: chọn Thực nghiệm/Minh họa A2, sáu metric, nhóm theo model/dataset/split/seed/cấu hình/manifest. Bảng gồm sáu kiểu né và trộn, F1 theo %, tụt/tăng theo điểm phần trăm, hồi phục theo %. Giữ N/A, số âm và tỷ lệ vượt 100%; không lấy trung bình seed/cấu hình hoặc tự gán điểm thiếu bằng 0.
- Hiển thị nguyên hai PNG mức tụt/hồi phục A12 cho tất cả nhóm trong chế độ/metric; bộ lọc nhóm chỉ lọc bảng và được chú thích rõ. Tải Markdown/CSV/JSON toàn bộ báo cáo với đơn vị gốc, xem metadata cấu hình và giải thích công thức/trạng thái trong mục mở rộng.
- vitox.results_view chỉ đọc: whitelist chế độ/metric và đường dẫn đầu ra, kiểm tra SHA-256 manifest/bảng/hình/mã A12, đối chiếu inventory/nhóm/số liệu với JSON nguồn hiện tại bằng collector/comparator A12. Không gọi mô hình, sinh hình hoặc ghi tệp từ UI. Thiếu/hỏng/cũ đưa lệnh tạo lại, không giữ bảng/hình cũ sau khi chuyển lựa chọn.
- Mặc định Thực nghiệm hiện chưa có bản ghi phù hợp. Minh họa A2 luôn có cảnh báo JSON giả; bộ bỏ dấu có 30 điểm phần trăm tụt, 20 điểm tăng và 66,67% hồi phục chỉ là số mẫu, không phải kết quả mô hình. Không thay đổi tình trạng C1/A7 hoặc kết luận đánh giá dữ liệu thật.
- 26 test mới (19 đọc/kiểm chứng báo cáo, 7 AppTest) đạt; toàn bộ 407 test đạt, Ruff lint/format đạt (34 file), pip check đạt. Kiểm tra lỗi hash, nguồn thêm/sửa/xóa, nhóm/seed tách biệt, số âm/>100%, N/A, báo cáo thiếu, điều hướng và chuyển chế độ/metric không giữ dữ liệu cũ. Hướng dẫn cập nhật trong app/README.md và README.md. Chưa commit/push.
- Đã kiểm tra server thật bằng Chrome headless qua trang gốc → Kết quả: hai mục điều hướng tiếng Việt, bảng/hai PNG A12, chuyển demo/real và metric thiếu không giữ bảng/hình cũ. CSV tải bằng nút trên UI khớp byte với A12; đã xem ảnh desktop/mobile 420px, không tràn ngang trang. Ảnh/log/download nằm riêng trong data/derived/app_validation/ được Git bỏ qua; server/Chrome kiểm tra đã dừng.
