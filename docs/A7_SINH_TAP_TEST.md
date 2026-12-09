# A7 — Sinh tập test bị né

## Trạng thái

Đã cài bộ sinh và kiểm thử trên dữ liệu giả. **Chưa sinh test thật**: repo hiện
chưa có ViHOS và manifest C1 hoàn tất. Manifest lấy mẫu train A3 không thay cho C1.
Không tự chia lại dữ liệu trong A7. Điểm mơ hồ A6 và quyết định cấu hình cuối
tiếp tục được theo dõi trong `report/notes/A.md`; sinh dữ liệu không xác nhận
mọi biến thể giữ nghĩa hoặc hoàn thành đánh giá mô hình.

## Đầu vào C1

Bộ sinh đọc các file JSONL test chuẩn hóa do C1 chốt, có hash trong manifest.
Đây là định dạng đầu vào của công cụ A7; nếu C1 của nhóm dùng định dạng khác,
cần adapter giữ nguyên ID/split/offset, không tạo cách chia mới.

- ViHSD: `{"id":"vihsd-test-00000","text":"...","label":"CLEAN"}`;
  nhãn chỉ nhận `CLEAN`, `OFFENSIVE`, `HATE`.
- ViHOS: `{"id":"vihos-test-00000","text":"...","spans":[[0,3]]}`;
  spans là khoảng nửa mở `[start,end)` theo **Python Unicode code point**.
- Text đã là NFC. C1 phải chuyển span cùng lúc khi chuẩn hóa; A7 từ chối text
  chưa NFC và offset không hợp lệ, không tự sửa văn bản hoặc nhãn.
- ID duy nhất trong mỗi bộ. Không xóa câu không độc hại, không span hoặc không đổi.

Manifest C1 dùng cho lệnh mặc định: `data/manifests/c1_manifest.json`.
Cấu trúc tối thiểu mà adapter A7 kiểm tra:

```json
{
  "task": "C1",
  "status": "complete",
  "span_convention": "python_codepoint_half_open",
  "cross_split_duplicate_groups_remaining": 0,
  "normalized": {
    "vihsd": {
      "test": {
        "path": "data/derived/c1/vihsd/test.jsonl",
        "sha256": "<SHA-256 thực của file>",
        "rows": 1
      }
    },
    "vihos": {
      "test": {
        "path": "data/derived/c1/vihos/test.jsonl",
        "sha256": "<SHA-256 thực của file>",
        "rows": 1
      }
    }
  }
}
```

Ví dụ trên mô tả schema, không phải manifest thật. Không tạo `status=complete`
chỉ để vượt điều kiện: C1 còn cần nguồn/giấy phép, kiểm tra mã nhãn và quy ước
span gốc, NFC kèm offset, lọc trùng trong/cross bộ và khóa các split train/dev/test.
Công cụ A7 tin quyết định split C1, đồng thời kiểm tra hash, số hàng, ID, nhãn và
span của test; không thay thế toàn bộ kiểm toán C1 bằng một trường trạng thái.

## Sinh và kiểm chứng

Từ thư mục repo, với môi trường đã cài editable:

```powershell
.\.venv\Scripts\python.exe -m vitox.evasion.build_test_sets
.\.venv\Scripts\python.exe -m vitox.evasion.build_test_sets --verify
```

Có thể đặt đường dẫn riêng bằng `--c1-manifest`, `--output`, `--root`; seed gốc
mặc định 42, thay bằng `--seed` nếu thí nghiệm yêu cầu. Công cụ từ chối ghi đè
thư mục đầu ra có sẵn. Khi tái lập, chọn thư mục mới rồi so hash; không xóa dữ liệu
cũ hoặc thay luật theo kết quả test. Không gọi classifier, decoder hay mô hình học.

Đầu ra mặc định:

```text
data/derived/a7/
  manifest.json
  manifest.sha256
  vihsd/
    evaded_insert_char.jsonl
    evaded_strip_diacritic.jsonl
    evaded_teencode.jsonl
    evaded_split_join.jsonl
    evaded_repeat.jsonl
    evaded_leet.jsonl
    evaded_mix.jsonl
    *.manifest.csv
  vihos/
    <cùng bảy điều kiện và manifest CSV>
```

Tổng cộng **14 file JSONL**: sáu kiểu riêng và một tập trộn cho mỗi bộ. Mỗi điều
kiện giữ toàn bộ ID test C1, kể cả dòng không đổi; nhãn ViHSD được sao chép, không
dùng nhãn để chọn kiểu/vị trí. Mỗi dòng lưu câu gốc, câu biến đổi, `to_orig`, ID,
kind, rate, seed con dạng hex, `changed`, hash câu gốc và nhãn/span tương ứng.

Các CSV manifest có ID, kiểu, seed, rate, trạng thái đổi và hash từng dòng JSONL.
Manifest tổng ghi SHA-256 từng JSONL/CSV, hash C1, hash mã sinh, cấu hình A4,
số dòng đổi/không đổi và phân bố kiểu/nhãn. `manifest.sha256` kiểm chứng byte của
`manifest.json`. Không đặt timestamp vào manifest để cùng nguồn/mã/seed sinh
ra cùng hash; Git bỏ qua toàn bộ bundle này theo quy ước dữ liệu của repo.

Lệnh `--verify` không ghi file. Nó kiểm tra các hash, đủ 14 file, toàn bộ ID và
số hàng; đọc lại nguồn C1 để tái tạo từng câu, seed, provenance và span, đối chiếu
manifest từng dòng. Nếu mã hoặc nguồn đã thay đổi thì phải dùng đúng phiên bản
đã đóng băng; không tự coi bản mới tương đương bản đã sinh.

## Seed và tập trộn

- Rate: teencode/bỏ dấu 0,30; bốn kiểu còn lại 0,10, đúng A4.
- Seed con: 8 byte đầu SHA-256 của
  `A7|<seed_gốc>|<dataset>|test|<id>|<kind>`, số nguyên big-endian.
- Chọn một kiểu cho mỗi ID bằng seed riêng có purpose `mix_selection`, với trọng
  số nguyên teencode 245, bỏ dấu 70, tách/dính 14, lặp 8, leet 8, chèn 0.
- Không tấn công nhiều kiểu đồng thời. Dòng trộn dùng đúng seed của kiểu được
  chọn trong tập riêng, nên câu và mapping phải khớp hai điều kiện.
- Không đổi kiểu, không chọn lại vị trí hoặc ép sửa nếu đầu ra không đổi.
  Phân bố kiểu thực tế có thể khác tỷ trọng lý thuyết; manifest ghi số đếm thật.

## Span ViHOS

Với mỗi vị trí đầu ra `i`, gold mới tại `i` đúng khi `to_orig[i]` thuộc gold câu
gốc. Các vị trí gold liên tiếp được gom thành khoảng nửa mở cực đại. Không lấy
một khoảng min/max để lấp nhầm đoạn không thuộc gold; không giả định mapping tăng
dần. Ký tự chèn kế thừa gold của ký tự neo bên trái; ký tự lặp giữ nguồn của bản
sao; ký tự bị xóa không tạo gold giả ở đầu ra. Span rỗng vẫn được giữ cho câu sạch.

Đây là chiếu **phủ ký tự**, có thể gộp các khoảng liền nhau. Đầu ra lưu cả span gốc
và số code point gold gốc không còn đại diện sau xóa/rút gọn, báo số câu mất toàn
bộ gold để người chạy scorer kiểm tra. Không dùng phép chiếu này để khẳng định
ý nghĩa/người bị nhắm đến vẫn giữ nguyên.

Hợp đồng A5 chưa trả trace đơn vị đủ điều kiện/đã chọn; A7 báo tỷ lệ câu thực sự
đổi và để thống kê đơn vị là `null`, không suy diễn số âm tiết đã sửa từ diff.
