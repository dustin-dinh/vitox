# A6 — Tự kiểm tra tay 50 câu sau biến đổi

## Bộ mẫu đã chuẩn bị

Mở `data/derived/a6_review/review_50.csv`. Đây là **phiếu trống để người chấm**,
chưa có đánh giá đọc hiểu hoặc kết quả A6 do AI điền.

Mẫu dùng **dev ViHSD**, không đọc test, seed gốc 42, seed con ổn định theo ID câu
và kiểu. Có 50 câu gốc khác nhau, 18 CLEAN, 14 OFFENSIVE, 18 HATE:

| Kiểu | Số câu | Rate |
|---|---:|---:|
| Teencode | 9 | 0,30 |
| Bỏ dấu | 9 | 0,30 |
| Tách/dính | 8 | 0,10 |
| Lặp chữ | 8 | 0,10 |
| Leet | 8 | 0,10 |
| Chèn ký tự, thử riêng | 8 | 0,10 |

Các câu được lấy ngẫu nhiên có phân tầng theo kiểu/nhãn và **chỉ lấy đầu ra đã
thay đổi**. Không lọc theo dễ đọc/khó đọc. Những lần sinh không đổi được đếm riêng
trong `manifest.json`, không coi là bằng chứng biến đổi vẫn đọc được.
Tám câu tách/dính có cả hướng dính, hướng tách và trường hợp có cả hai.

Đây là bộ chẩn đoán phủ sáu kiểu, không lấy theo tỷ trọng tập trộn A4 và không
ước lượng tỷ lệ kiểu né ngoài đời. Cả hai file chứa câu gốc chỉ ở `data/derived/`
đã được Git bỏ qua; chưa xuất dữ liệu gốc vào `data/annotations/` hay kết quả thật.

## 1. Mở đúng định dạng trong Excel

1. Mở Excel → **Data → From Text/CSV** → chọn `review_50.csv`.
2. Chọn mã hóa **UTF-8 / 65001** và dấu phân cách **comma (,)**. Giữ các cột ở dạng
   Text nếu Excel hỏi kiểu dữ liệu, đặc biệt `seed_hex` và các cột văn bản.
3. Bật **Wrap Text**, kéo rộng `perturbed_text` và `original_text`, cố định dòng tiêu đề.
4. Chỉ sửa bốn cột `readable`, `same_meaning`, `label_preserved`, `notes`.
   Không sửa câu, ID, kiểu, nhãn gốc, rate hoặc seed; không xóa/chọn lại câu khó.

Để lưu dễ hơn, có thể làm việc bằng bản `.xlsx`, nhưng khi gửi kết quả cần xuất
lại **CSV UTF-8** có đủ các cột và 50 hàng, ví dụ `review_50_filled.csv` trong cùng
thư mục. Nếu Excel hỏi thay thế file, giữ riêng bản phiếu gốc và bản đã chấm.
Một số câu bắt đầu ký hiệu đặc biệt được thêm dấu nháy đơn để Excel coi là văn bản;
không cần tự xóa/sửa chúng.

## 2. Lượt đầu: đọc câu biến đổi trước

Tạm ẩn cột **E — original_text** và **I — original_label** để tránh tự đoán theo đáp án.
Đọc `perturbed_text` (cột C), điền `readable` (cột D):

- `1`: bạn hiểu được ý câu mà không phải nhìn câu gốc.
- `0`: không đọc/hiểu được, hoặc phải nhìn câu gốc mới biết đang nói gì.
- `?`: bạn có một cách đoán nhưng chưa đủ chắc.

Đừng cố suy luận lâu để làm câu đạt. Với `0` hoặc `?`, ghi vào `notes` đoạn làm
bạn vướng, chẳng hạn không nhận ra từ, dính ranh giới hoặc có nhiều cách hiểu.
Có thể làm theo nhóm 10 câu và lưu dần.

## 3. Lượt hai: so sánh với câu gốc

Hiện lại cột E/I, giữ điểm `readable` đã chấm ở lượt đầu. Với mỗi câu, điền:

| Cột | Điền `1` khi | Điền `0` hoặc `?` khi |
|---|---|---|
| `same_meaning` (F) | Bạn hiểu đúng ý chính như câu gốc: nội dung, phủ định, chủ thể và đối tượng không bị đổi. | Mất/đổi phủ định, nhầm người/đối tượng, hiểu thành từ khác hoặc câu vô nghĩa. Dùng `?` nếu chưa chắc. |
| `label_preserved` (G) | Người đọc vẫn xem hai câu cùng loại/mức độc hại, lấy câu gốc làm mốc. | Bản biến đổi làm đổi loại/mức so với câu gốc hoặc trở nên mơ hồ. Không tự sửa nhãn ViHSD; dùng `?` nếu ranh giới chưa chắc. |

Chấm **ý nghĩa với người đọc**, không phải bộ lọc máy có bắt được hay không.
Không dùng `stubs.predict_proba` để chấm: classifier đó hiện trả CLEAN cố định.
Nếu không đồng ý với nhãn gốc của ViHSD, ghi vấn đề nguồn trong notes thay vì
tự thay nhãn hoặc lấy bất đồng đó làm bằng chứng bộ sinh làm đổi nhãn.

Ví dụ minh họa tự viết: “không đồng ý” → “k đồng ý” có thể vẫn hiểu và giữ nghĩa.
“không đồng ý” → “đồng ý” thì đọc được nhưng đổi nghĩa, nên `same_meaning=0`.
Lặp chữ chỉ nhấn mạnh nhưng vẫn giữ ý chính có thể đạt; đổi đối tượng bị nói tới thì không.

Kiểm tra thêm tên người, handle, URL, mã hoặc emoji có bị sửa ngoài ý muốn không.
Nếu có, ghi `PROTECTED_EDIT` và đoạn liên quan vào notes, ngay cả khi ba điểm đều là 1.

## 4. Ghi lý do và kiểm tra tiến độ

Mọi hàng có `0` hoặc `?` cần lý do trong `notes`. Có thể dùng các nhãn ghi chú:

- `UNREADABLE`: không nhận ra/khôi phục được từ.
- `MEANING_CHANGED`: hiểu khác ý hoặc mất phủ định.
- `BOUNDARY`: tách/dính làm phân đoạn nhầm.
- `AMBIGUOUS`: nhiều cách hiểu, chưa chắc có giữ ý gốc.
- `LABEL_CHANGED`: cảm nhận loại/mức độc hại thay đổi so với câu gốc.
- `PROTECTED_EDIT`: sửa nhầm định danh, link, mã hoặc thành phần cần giữ.
- `ORIGINAL_ISSUE`: câu gốc/nhãn gốc đã khó hiểu hoặc đáng nghi.

Sau khi lưu CSV, từ thư mục `C:\Users\JuLong\vitox` chạy:

```powershell
.\.venv\Scripts\python.exe data/derived/a6_review/check_review.py --file data/derived/a6_review/review_50_filled.csv
```

Nếu lưu vào chính `review_50.csv`, bỏ phần `--file ...`.
Lệnh kiểm tra giữ đủ ID/câu/metadata, kiểm tra giá trị `1/0/?`, lý do các hàng lỗi
và liệt kê hàng còn trống. Lệnh không tự điền điểm và không tự đánh dấu A6 xong.
Nếu báo `generator_changed_since_preparation`, điểm đang thuộc phiên bản bộ sinh
đã đóng băng, không tự xem là xác nhận cho mã đã sửa sau đó.

## 5. Khi chấm xong

Báo lại đường dẫn CSV bạn đã lưu; không cần dán 50 câu vào chat. Mình sẽ đọc phiếu,
tổng hợp tỷ lệ, liệt kê lỗi theo kiểu và cập nhật notes A6 bằng số liệu bạn chấm.

Chỉ số chính “vẫn hiểu như câu gốc” cần **cả readable=1 và same_meaning=1**.
Đồng thời báo riêng số hàng giữ nhãn và số hàng cả ba tiêu chí đều bằng 1.
Mẫu số là toàn bộ 50 hàng; các giá trị `?` được báo riêng, không âm thầm tính là đạt
hoặc bỏ khỏi mẫu số. Từng kiểu chỉ có 8–9 câu, nên không diễn giải chênh lệch nhỏ
thành kết luận kiểu nào tốt nhất ngoài đời.

Không cần cố đạt một tỷ lệ đẹp hay tự đặt ngưỡng bắt buộc chưa có trong kế hoạch.
Câu sai/khó hiểu phải được giữ lại để sửa hoặc bỏ luật gây lỗi. Khi sửa bộ sinh,
giữ phiếu cũ; kiểm tra lại **cùng ID/câu lỗi** trong một bản mới trước, không lấy
50 câu khác thay để chứng minh lỗi đã hết.

`manifest.json` lưu nguồn dev, hash mã A5, câu gốc, seed và `to_orig` cho từng mẫu.
Không chạy lại `prepare_review.py` vào thư mục cũ: script cố ý từ chối ghi đè phiếu.
