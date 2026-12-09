# evasion/ — A

`perturb(text, kind, rate, seed) -> Perturbed`: sinh biến thể né kiểm duyệt (6 kiểu), kèm `to_orig` ánh xạ vị trí ký tự về câu gốc.

Bước liên quan: A3–A7 trong `docs/KE_HOACH_HE_THONG.md`.

## API A5

```python
from vitox.evasion import DEFAULT_RATES, MIX_WEIGHTS, perturb

result = perturb("không được vui đẹp 😀", "teencode", 1.0, 42)
assert len(result.text) == len(result.to_orig)
```

`vitox.stubs.perturb` re-export cùng hàm thật; ba stub còn lại vẫn dùng cho ghép.
Không cần dữ liệu gốc hay thư viện NLP khi import/chạy. `contracts.py` giữ nguyên.

| Kiểu | Đơn vị hợp lệ và cách sửa |
|---|---|
| `strip_diacritic` | Âm tiết có dấu bị bỏ toàn bộ dấu trên các chữ của âm tiết được chọn; đ/Đ → d/D. |
| `teencode` | Âm tiết có mục từ chuẩn trong `lexicon.py`; chọn một dạng đã rà từ train A3, kèm ID evidence. Giữ case theo chữ nguồn được căn chỉnh. |
| `insert_char` | Âm tiết có ít nhất ba chữ; chèn một dấu `.` hoặc `_` ở một khe bên trong. |
| `repeat` | Âm tiết có ít nhất hai chữ; sao chép chữ cuối thêm một hoặc hai lần, kèm dấu tổ hợp của chữ đó nếu có. |
| `leet` | Âm tiết có ít nhất hai chữ và có nguyên âm; che một nguyên âm bằng `*`, hoặc `i` và các dạng có dấu của nó có thể thành `!`. Không thêm luật số/@ chưa có căn cứ A3. |
| `split_join` | Tách khoảng trắng giữa các chữ của âm tiết dài ít nhất ba chữ, hoặc xóa khoảng trắng giữa hai âm tiết hợp lệ cùng dòng. Không dính cặp chồng nhau. |

Khi cả hai hướng hợp lệ, dính:tách có trọng số 6:1. Nếu chỉ một hướng hợp lệ,
dùng hướng đó. Đây là xác suất có điều kiện tại vị trí; không hứa tỷ lệ đầu ra
luôn đúng 6:1. Không dính qua CR/LF hoặc qua dấu câu.

## Rate, seed và cấu hình local A4

`rate` trong `[0,1]` là xác suất chọn **mỗi âm tiết/điểm bắt đầu hợp lệ**. Đơn vị
không hợp lệ không tiêu thụ lượt rút chọn. Khi dính, âm tiết phải bị tiêu thụ và
không được chọn thêm lần nữa. Không ép sửa ít nhất một chỗ: câu rỗng, rate 0, thiếu
đơn vị phù hợp hoặc không được rút chọn trả nguyên văn bản cùng map identity.

`DEFAULT_RATES` cố định 0,30 cho teencode/bỏ dấu, 0,10 cho bốn kiểu còn lại.
`MIX_COUNTS` là 245/70/14/8/8/0 tương ứng teencode/bỏ dấu/tách-dính/lặp/leet/chèn;
`MIX_WEIGHTS` chuẩn hóa trên tổng 345 lượt hiện diện A3 chưa gắn cờ. Chèn chỉ là
phép thử riêng, trọng số trộn bằng 0. Các hằng là mapping chỉ đọc.

Seed dùng `random.Random(seed)` cục bộ. Cùng đầu vào/tham số/phiên bản luật cho
cùng kết quả, không phụ thuộc RNG toàn cục hoặc `PYTHONHASHSEED`. Hàm kiểm tra
kind, rate hữu hạn trong đoạn và seed nguyên cả khi đầu vào rỗng.

Khi làm lô A7, dẫn xuất seed con ổn định từ seed gốc 42 và ID câu/kiểu bằng SHA-256,
không dùng `hash()` của Python. Reset cùng seed 42 trên mọi câu sẽ dùng cùng chuỗi
quyết định theo vị trí; số câu đổi trong một lần kiểm tra như vậy không ước lượng
phân phối ngoài đời. Bộ sinh một câu vẫn giữ đúng giao diện/seed được truyền vào.

## Quy ước `to_orig`

Mỗi ký tự đầu ra có đúng một chỉ số code point của **đầu vào chưa sửa**:

- Chữ giữ nguyên: giữ đúng chỉ số; dấu/khoảng trắng ngoài vị trí được sửa không đổi.
- Chữ bỏ dấu hoặc thay bằng ký hiệu: neo vào chữ đã bị thay. Combining mark bị xóa
  không sinh ký tự tương ứng; không đánh lại chỉ số các chữ nguồn còn lại.
- Chữ lặp: trỏ về ký tự đã sao chép. Nếu sao chép cả cụm NFD, mỗi code point của
  bản sao trỏ về đúng code point trong cụm nguồn. Vì thế không được giả định map
  luôn tăng đơn điệu trên mọi đầu vào NFD.
- Dấu/khoảng trắng mới: neo vào code point cuối của cụm chữ ngay bên trái nơi chèn.
- Teencode: Levenshtein tự cài trên các chữ đã bỏ dấu ở bản sao để căn chỉnh. Nếu
  hòa chi phí, bỏ hậu tố trước để neo về chữ nguồn sớm nhất; chữ không có cặp khớp
  được neo theo phép thay/chèn của căn chỉnh. Ví dụ không → ko có map `[0,2]`,
  được → đc có map `[0,3]`, gì → j neo về `[0]`.

Một chữ viết tắt có thể đại diện nhiều chữ nguồn, còn hợp đồng chỉ có một `int`
cho mỗi ký tự đầu ra: map là provenance neo xác định, không là ánh xạ đảo đầy đủ
để khôi phục mọi ký tự đã xóa. Không yêu cầu `result.text[i] == text[to_orig[i]]`
cho phép thay/chèn. Không đổi kiểu `Perturbed` để giấu hạn chế này.

Không NFC/lowercase lại toàn câu. Các bản sao phân rã chỉ dùng kiểm tra/tra từ;
văn bản giữ nguyên nếu không có phép sửa, và cụm chữ/dấu tổ hợp không bị chèn tách
giữa chừng. Emoji, modifier và ZWJ giữ nguyên code point và map gốc.

## Vùng được bảo vệ và giới hạn

Các mẫu URL, email, @mention, hashtag, chunk có chữ số/mã hoặc `_` được giữ lại.
Bộ lọc hình dạng âm tiết tránh các từ tiếng Anh rõ dạng, giữ viết tắt định danh
đã biết. Cụm Title Case, họ viết hoa nhận ra được và tên dạng họ + ALL CAPS được
bảo vệ thận trọng. So sánh họ có xét dấu, nên Làm không bị nhầm với họ Lâm.

Đây là heuristic, không phải NER hay bộ phân biệt ngôn ngữ hoàn chỉnh: có thể bỏ
sót tên viết thường/tên lạ, và bảo vệ quá mức tiêu đề Title Case; từ ASCII trùng
hình dạng âm tiết Việt còn có thể mơ hồ. Không tuyên bố bảo vệ được mọi tên riêng.
Giới hạn phải được rà trên mẫu A6 và ghi tỷ lệ không sửa/đổi thực tế khi tạo A7.
A6 đã có vòng rà soát AI 50 câu dev, còn năm câu chờ chốt; không gọi mọi biến thể
là đã được người xác nhận giữ nguyên nghĩa. Chi tiết trong report/notes/A.md.

`audit.py` là công cụ A3 riêng, không được bộ sinh gọi để đọc train/dev/test.

## A7 — Sinh tập test và dời span

`build_test_sets.py` sinh sáu tập riêng và một tập trộn cho mỗi bộ từ test C1
đã chốt; `span_mapping.py` chiếu gold ViHOS theo membership từng `to_orig`, kể cả
ánh xạ không tăng dần. Có kiểm tra hash và tái tạo toàn bộ đầu ra bằng `--verify`.
Xem [đầu vào, lệnh và giới hạn A7](../../../docs/A7_SINH_TAP_TEST.md).
Hiện C1 chưa có trong repo, nên mới kiểm thử bằng dữ liệu giả, chưa sinh test thật.
