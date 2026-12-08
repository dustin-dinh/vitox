# Bảng mã khảo sát A3 — ViHSD train

Phiên bản **1.1**, sau kiểm tra sâu ngày **2026-12-08**. Nhật ký thay đổi nằm ở
`evasion_audit_review_log.csv`; các số của bản đầu được đối chiếu trong báo cáo kiểm tra sâu.

## Phạm vi và người gán nhãn

Đơn vị là **dòng bình luận**, không phải một từ hay một người dùng. Chọn ngẫu nhiên
không hoàn lại 500 dòng từ 4.162 dòng OFFENSIVE/HATE trong train chính thức,
`random.Random(42).sample`, giữ thứ tự nguồn trước khi lấy mẫu. Không chia đều hai nhãn:
mẫu thu được 186 OFFENSIVE, 314 HATE. Không loại trùng trước khi chọn; 500 dòng có
498 văn bản NFC khác nhau. Không đọc nội dung dev/test và không sinh biến thể cho A3.

**Codex đã đọc theo ngữ cảnh đủ 500 câu, rồi đọc lại toàn bộ một lượt nữa**.
Đây là hai lượt của **cùng AI**, không phải hai người gán nhãn độc lập.
`annotation_method=contextual_ai_review`, `review_status=ai_double_reviewed`,
`review_round=2`, `codebook_version=1.1`, `human_reviewed=0` ghi rõ ở từng dòng.
Đây chưa phải gán nhãn thủ công bởi người hay gold standard. Trước khi nhóm chốt A4,
nên để thành viên rà lại, ưu tiên 21 dòng có `uncertain=1`; những dòng này vẫn được
giữ trong mẫu và các số đếm, không thay bằng câu dễ hơn.
Chưa có đánh giá độc lập nên không báo precision/recall, độ chính xác hay kappa của
nhãn kiểu né. Số test đạt và tỷ lệ giữ nguyên nhãn sau lượt rà không đo được các đại lượng đó.

Mục đích khảo sát là **biểu hiện cách viết quan sát được**. Việc có biểu hiện không
chứng minh tác giả cố tình né kiểm duyệt: có thể là khẩu ngữ, vùng miền, nhấn mạnh,
lỗi gõ hoặc phong cách cộng đồng. Teencode trong phần không độc hại của câu vẫn được
đánh dấu; do đó không diễn giải tỷ lệ của nó thành tỷ lệ từ độc hại đã bị che giấu.

## Quy tắc gán nhãn nhiều lựa chọn

Mỗi nhóm có cột nhị phân 0/1. Có thể gán nhiều nhóm cho cùng câu khi có bằng chứng
tương ứng, kể cả một chuỗi trải qua nhiều phép biến đổi. Bằng chứng được chọn để
chứng minh sự hiện diện, không liệt kê đầy đủ mọi lần xuất hiện trong câu.

| Cột | Tính khi | Không tự tính khi |
|---|---|---|
| `insert_char` | Ký tự ngoại lai xen vào bên trong một từ có thể nhận ra được, không thay chữ vốn có. | Dấu ở biên giữa các từ/âm tiết nguyên vẹn, dấu phân đoạn, emoticon và lối gõ dấu ASCII kiểu VIQR. Hai ví dụ gán ở bản đầu đã bị loại sau khi rà ngữ cảnh. |
| `strip_diacritic` | Ngữ cảnh tiếng Việt cho thấy thiếu dấu/tổ hợp dấu hoặc `đ → d`, ở một phần hay cả câu. | Từ vốn viết đúng không có dấu, tên riêng hay từ tiếng Anh, hoặc lỗi hỏi/ngã không đủ rõ. |
| `teencode` | Viết tắt ngôn ngữ chat, từ tục viết bằng chữ đầu, cách viết mạng thay chữ/phiên âm quy ước; gồm cả các từ chức năng. | Tên tổ chức/địa danh viết tắt (VN, CSVN, CNCS, DLV…), tên kênh, đơn vị đo/giá tiền, mã sản phẩm hoặc từ tiếng Anh bình thường. `vs` phải đọc theo ngữ cảnh: versus trong trò chơi không tự là với. |
| `split_join` | Chữ trong một từ bị tách ra, hoặc các từ/âm tiết Việt bị dính với cách tách đủ rõ trong ngữ cảnh. | Tên tài khoản, thiếu dấu cách sau dấu câu, dính với viết tắt địa danh như đạoVN, từ ghép tiếng Anh, chuỗi chưa biết tách hoặc tên virus/biệt danh được suy diễn thành nhiều từ. |
| `repeat` | Thêm ký tự kéo dài trong một từ, kể cả chữ viết tắt; dựa trên ngữ cảnh nên không áp dụng ngưỡng độ dài máy móc. | Lặp nguyên từ, dấu câu/emoji lặp, các tiếng cười `kkk/haha` và thán từ quy ước. |
| `leet` | Ký hiệu/số thay chữ cái trong từ hoặc che một phần từ, chẳng hạn dấu sao che chữ. | Giá tiền, số lượng, năm, tỷ lệ, mã sản phẩm/game; số/ký hiệu thay cả âm tiết/từ hoặc biểu tượng như 3///, 3que, trung + được chuyển sang nhóm khác. |
| `other_variant` | Biến âm, nói lái, cách nói tránh, ghi theo âm từ vay mượn, hoặc ký hiệu/emoji thay cả từ/âm tiết có thể nhận ra. | Không dùng tên riêng, biệt danh hay chơi chữ chưa biết chuẩn khôi phục làm bằng chứng. Ứng viên chưa đủ rõ chỉ ghi vào notes và gắn cờ, không mặc định đếm dương. |

`other_variant` là nhóm thăm dò của **khảo sát**, không thêm kiểu mới vào
`contracts.EVASION_KINDS` và không chốt thiết kế A4/A5 trước khi nhóm xem dữ liệu.
Trường hợp chỉ có lỗi chính tả không rõ không được mặc định gán một kiểu né.
Không dùng chính nhãn OFFENSIVE/HATE của câu để suy ra một chữ/cụm rời rạc chắc chắn
là từ tục viết tắt. Một dạng khẩu ngữ như hông có thể được ghi nhận so với dạng chuẩn
không theo tiêu chí hình thức; nguồn gốc phương ngữ và ý định của tác giả vẫn chưa xác định.
Biến thể bề mặt có cả nguyên nhân chủ ý và vô ý, phù hợp sự phân biệt trong
[ViLexNorm](https://aclanthology.org/2024.eacl-long.85/); khảo sát A3 không phân định được hai nguyên nhân này.

## Các cột để truy vết và rà lại

| Cột | Ý nghĩa |
|---|---|
| `sample_rank` | Vị trí 1–500 trong thứ tự lấy mẫu cố định. |
| `id` | ID tạm `vihsd-train-<source_row:05d>` cho bản nguồn đã cố định; không phải ID chính thức của C2. |
| `source_row` | Chỉ số bản ghi CSV train từ 0, không tính header; không phải số dòng vật lý nếu văn bản có newline. |
| `dataset`, `split`, `label`, `seed` | `vihsd`, `train`, nhãn nguyên bản đã ánh xạ thành chuỗi, seed 42. |
| `text_sha256` | SHA-256 UTF-8 của câu NFC gốc, trước khi che định danh. |
| `text_redacted` | Câu hiển thị đã che tên/handle được nhận diện, URL, email, mention và số điện thoại rõ dạng. |
| `evasion_kinds` | Danh sách các nhóm có cột bằng 1, ngăn bằng `;`; rỗng khi chưa phát hiện. |
| `has_observed_variant` | Có ít nhất một trong bảy nhóm, không phải nhãn về ý định của người viết. |
| `uncertain` | Gắn cờ ưu tiên để người rà lại; không phải mức độ độc hại và không tự loại khỏi bảng. |
| `evidence` | JSON gồm `kind`, `start`, `end`, `observed_redacted`; mỗi nhãn dương cần ít nhất một bằng chứng. |
| `redactions` | JSON khoảng `[start,end)` và loại định danh đã che, không lưu lại tên gốc. |
| `notes` | Quyết định theo ngữ cảnh, giới hạn hoặc lý do chưa gán kiểu. |
| `annotator`, `annotation_method`, `review_status`, `human_reviewed` | Nguồn gán nhãn; không ghi AI thành người rà soát. |
| `review_round`, `codebook_version` | Số lượt rà đã ghi nhận và phiên bản tiêu chí; bản hiện tại là 2 và 1.1. |

Mọi offset dùng **code point Python trên câu NFC gốc**, không phải trên
`text_redacted` (chiều dài thay đổi sau che). Để kiểm tra, tải train đúng hash,
đọc qua công cụ A3 và tra `source_row`. `summarize` kiểm tra lại toàn bộ membership,
hash, nhãn, khoảng evidence/redaction và nội dung sau che trước khi tạo bảng.
Phần che tên là hỗ trợ giảm lộ định danh, không bảo đảm tự nhận ra mọi tên riêng.

## Cách đọc bảng tần suất

`evasion_audit_frequencies.csv` và `report/tables/evasion_audit.md` đếm **số câu có
ít nhất một biểu hiện mỗi kiểu**, không đếm số token. Mẫu số là 500 cho mọi tỷ lệ.
Hai cột OFFENSIVE/HATE là số câu, không phải tỷ lệ trong từng nhãn. Do nhiều lựa chọn,
tổng số đếm các kiểu có thể lớn hơn số câu có biểu hiện. `any_variant + no_variant = 500`.
`needs_human_review` đếm riêng cờ `uncertain`, có thể giao các nhóm khác.
`unflagged_count`, `uncertain_count` chia số đếm từng nhóm theo cờ chưa chắc;
tổng hai cột bằng `count`. `unflagged_percent` vẫn có mẫu số 500, không đổi thành
479 sau khi bỏ các câu gắn cờ. Các cột này chỉ cho thấy độ nhạy khi bỏ câu đang nghi vấn,
không là khoảng tin cậy hay số câu đã được xác nhận đúng.

Các tần suất mô tả mẫu OFFENSIVE/HATE của train này, không ước lượng tỷ lệ né trong
toàn bộ ViHSD, không đánh giá trên test và không chứng minh các kiểu giữ nguyên nghĩa.
Số liệu và hash trong JSON A3 là thật từ CSV khảo sát; ba JSON A2 có `is_mock=true`
vẫn chỉ là minh họa và không được ghép vào kết quả A3.

Nếu nhóm sửa nhãn, cập nhật các cột kiểu, `evasion_kinds`, `has_observed_variant`,
bằng chứng và notes nhất quán; chỉ chuyển `human_reviewed=1` sau khi một người thực sự
rà câu đó, đồng thời đặt `review_status=human_reviewed` và ghi nhận ai đã rà trong notes.
Cập nhật nhật ký quyết định tương ứng khi sửa tập nhãn hoặc cờ chưa chắc.
Sau đó chạy lại `python -m vitox.evasion.audit summarize` để đồng bộ các bảng và hàng đợi.
