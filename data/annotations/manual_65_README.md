# A9 — Phân tích sâu 65 mẫu thật

Đầu ra chính: [manual_65.csv](manual_65.csv), UTF-8, dấu phẩy, newline LF.
Mỗi hàng có hiện tượng, cách hiểu theo ngữ cảnh, nhãn nguồn, nhận xét về nhãn và
nhận xét riêng về xử lý ngôn ngữ. Không có câu do `perturb` sinh.
Trong Excel, dùng Data → From Text/CSV, chọn UTF-8 và dấu phẩy để đọc đúng tiếng Việt.

**Vòng đầu do AI (Codex) phân tích cả 65 mẫu**. Sau đó người dùng đã trả lời 18
câu hỏi cần xác nhận: 18 hàng có `human_reviewed=1`, phương thức
`contextual_ai_analysis_with_user_review`; 47 hàng còn lại vẫn chỉ được AI phân tích.
Đây là rà soát có xem nhãn nguồn và giải thích AI, không phải gán nhãn mù/độc lập
cho toàn bộ 65 mẫu, chưa phải gold standard.

Trong 18 phản hồi hiện có, chốt được 9 điểm; 4 phản hồi là khả năng/phỏng đoán,
4 chỉ xác nhận một phần và 1 còn chưa xác định (035), nên **còn 9 hàng giữ cờ**.
`human_reviewed=1` không đồng nghĩa đã giải quyết hết mơ hồ hoặc đồng ý với nhãn
nguồn. Lời người dùng và bản trước/sau được lưu trong
[manual_65_human_review.json](manual_65_human_review.json).

## Nguồn và cách chọn

- Train ViHSD chính tác giả phát hành, cùng nguồn/hash đã kiểm ở A3; không đọc
  dev/test cho A9. Không cần chờ C1 vì đây là phân tích train nối tiếp A3, không
  chốt lại split của nhóm.
- 55 mẫu OFFENSIVE/HATE thuộc đúng 500 mẫu A3 đã hoàn tất. Thêm 10 CLEAN từ train
  để có đối chiếu đủ ba nhãn; không suy rộng kết luận A3 sang CLEAN.
- Seed 42. Mỗi ứng viên được xếp bằng SHA-256 trên ID và tầng. Ghép hai phía để
  điền quota label × kind mà không dùng một văn bản cho nhiều hàng. Loại trùng
  **đúng văn bản NFC** bằng hash; đây không phải quy trình chống rò rỉ C1.
- CLEAN được chọn độc lập theo thứ tự SHA-256 ID từ train, không lọc theo không
  có tiếng lóng/từ tục. Thứ tự trình bày cuối cũng được xếp bằng hash riêng.
- Không chọn lại vì câu khó, dài hay nhãn có vẻ đáng nghi. Có thể xem lại toàn bộ
  lựa chọn bằng hàm `select_examples` trong `vitox.evasion.manual_analysis`.

| Tầng chọn mẫu chính | CLEAN | OFFENSIVE | HATE | Tổng |
|---|---:|---:|---:|---:|
| Teencode | 0 | 11 | 3 | 14 |
| Thiếu/bỏ dấu | 0 | 5 | 7 | 12 |
| Tách/dính | 0 | 4 | 6 | 10 |
| Kéo dài chữ | 0 | 1 | 7 | 8 |
| Leet/che chữ | 0 | 4 | 4 | 8 |
| Khác: biến âm/nói tránh | 0 | 2 | 1 | 3 |
| Tham chiếu CLEAN | 10 | 0 | 0 | 10 |
| **Tổng** | **10** | **27** | **28** | **65** |

Đây là quota chẩn đoán, cố ý tăng tỷ trọng kiểu hiếm, **không ước lượng tần suất**
ngoài đời hoặc trên cả ViHSD. A3 không ghi nhận `insert_char`: không bịa ví dụ,
không gọi dấu câu phân cách từ là ký tự chèn. `other_variant` là tầng khảo sát,
không bổ sung kiểu thứ bảy vào API A5.

## Đọc các cột

| Cột | Ý nghĩa |
|---|---|
| `manual_id`, `id`, `source_row` | Mã phân tích, ID tạm của câu train và chỉ số bản ghi CSV từ 0, không tính header. |
| `original_label_id`, `original_label` | Mã/nhãn gốc: 0 CLEAN, 1 OFFENSIVE, 2 HATE. Giữ nguyên dù AI nghi ngờ cách gán. |
| `sampling_frame`, `primary_stratum` | Nguồn lấy mẫu và tầng **chọn**; không hàm ý chỉ có một hiện tượng. |
| `audit_sample_rank`, `audit_kinds`, `audit_uncertain` | Dấu vết A3 cho 55 mẫu, trống với CLEAN ngoài A3. Không ghi đè lịch sử A3. |
| `text_sha256`, `text_redacted` | Hash câu NFC nguyên bản và câu hiển thị đã che định danh nhận diện được. |
| `observed_kinds`, `evidence` | Kiểu hiện tượng A9 nhận xét và bằng chứng JSON, có thể nhiều kiểu/câu; không phải khẳng định ý định né. |
| `redactions` | Khoảng che tên/handle/URL…; giữ che của A3 và che thêm tên nhận diện được ở các mẫu CLEAN. |
| `phenomenon` | Hình thức quan sát, có nêu chuỗi làm bằng chứng và các dạng không được tính. |
| `interpretation` | Cách hiểu có ngữ cảnh; giữ từ ngữ chưa chắc thay vì tự viết một câu chuẩn giả. |
| `label_comment` | Vì sao cần xem nhãn nguồn trong ngữ cảnh; không phải nhãn thay thế hoặc kết quả classifier. |
| `remarks` | Nhận xét riêng về từ vựng, ranh giới, phủ định, mỉa mai, kiểu giao nhau và giới hạn giải mã. |
| `needs_human_review`, `uncertainty_reason` | Cờ ưu tiên và lý do cụ thể: mơ hồ cách đọc, thiếu ngữ cảnh, bất đồng kiểu hoặc ranh giới nhãn. |
| `annotator`, `annotation_method`, `review_status`, `human_reviewed` | Phân biệt phân tích của AI với xác nhận thực sự bởi người. |
| `reviewer`, `review_date`, `human_review_scope` | Người rà, ngày và phạm vi câu hỏi được trả lời; không ngụ ý xác nhận tất cả các trường. |
| `human_feedback`, `review_confidence` | Lời trả lời và mức confirmed/probable/partial/unresolved; phỏng đoán hoặc xác nhận một phần vẫn giữ cờ. |
| `human_label_assessment` | Ý kiến về nhãn/ngữ cảnh, tách khỏi original_label; để trống nếu người dùng chỉ giải thích cách đọc. |

Offset bằng chứng/che dùng **code point trên câu NFC gốc**, không dùng chỉ số của
`text_redacted` vì che tên làm đổi độ dài. `evidence` chỉ minh họa sự có mặt, không
liệt kê hết mọi biến thể trong câu. Không phục hồi tên/handle từ các khoảng che.

## Bất đồng cần giữ lại

`M65-035` được lấy theo tầng tách/dính của A3, nhưng bằng chứng nằm trong một
định danh/tên đề nghị đã che. A9 không đủ căn cứ chọn cách phân đoạn chắc chắn,
nên `observed_kinds` để trống, có cờ và nhận xét; `audit_kinds` vẫn giữ hai nhãn
A3 để người rà thấy sự khác biệt. Không xóa hàng này hoặc âm thầm sửa A3/A4.
Theo yêu cầu kiểm tra lại, đã đối chiếu raw train: hai bằng chứng A3 đều là
`Conchodi` tại `[63,71)`, khớp đúng nguồn; vùng che lớn hơn `[63,76)` đã che cả
bằng chứng và phần định danh. Không có lỗi offset. Sau khi xem riêng tiền tố,
người dùng vẫn chốt **chưa chắc**; giữ cờ và bất đồng, không ép phân đoạn/nghĩa
hoặc hỏi lại cùng câu khi chưa có thêm ngữ cảnh. Phần tên tiếp tục được che.

Người dùng đánh giá **028** là phê bình hành vi bình thường và **061** là lời khen
xen cảm thán tục, không hạ nhục. Ghi rõ hai ý kiến đặt vấn đề với cách hiểu HATE,
nhưng giữ nguyên `original_label=HATE`, không tự chuyển nhãn thành CLEAN/OFFENSIVE.
Các ca 008/012/041/052 chỉ được xác nhận một phần; 020/048/050/055 là cách đọc
có khả năng, chưa ghi thành bản chuẩn chắc chắn hoặc học vào từ điển.

Một số tham chiếu CLEAN có viết tắt hoặc từ tục (đặc biệt `M65-023`); một số câu
mang nhãn độc hại có viết tắt ở phần từ chức năng trung tính. Vì vậy sự có mặt kiểu
viết, từ tục, ý định né và nhãn độc hại là các khía cạnh khác nhau cần phân tích.

## Kiểm chứng và dùng cho báo cáo

Từ thư mục repo, có raw train đúng hash:

```powershell
.\.venv\Scripts\python.exe -m vitox.evasion.manual_analysis
```

Lệnh chỉ kiểm tra, không sinh nhận xét hoặc ghi đè CSV: tái lập lựa chọn, đối
chiếu từng nhãn/hash/offset với train và A3, kiểm tra che tên, đủ nội dung và đếm
các tầng. Test CI kiểm tra thuật toán chọn và các artifact đã lưu, không tải raw.
Các kiểm tra máy này xác nhận tính nhất quán, không đo độ đúng của diễn giải.

Nguồn/quota/hash: `data/manifests/manual_65_source.json`; manifest từng hàng:
`data/manifests/manual_65_sample.csv`; thống kê:
`results/A9__contextual_ai_analysis__stratified_65.json`.
Khi nhận xét được người rà hoặc thay đổi nhãn, cần ghi người/ngày/lý do, cập nhật
phương thức và provenance tương ứng; không tự chuyển `human_reviewed` thành 1
cho mẫu không được trả lời. Ngày/phạm vi phản hồi đang lưu là 2026-12-09,
`reviewer=project_user`; không suy ra độ chính xác gán nhãn hoặc kappa từ vòng này.
