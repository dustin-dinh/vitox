# A12 — Gom kết quả JSON thành bảng và biểu đồ

Logic: `src/vitox/reporting.py`. Chỉ đọc `results/*.json`, không chạy/tải mô hình,
không đọc train/dev/test và không tính metric mới từ dữ liệu gốc.

## Chạy

Từ thư mục repo với package đã cài editable:

```powershell
cd C:\Users\JuLong\vitox
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m vitox.reporting --demo
.\.venv\Scripts\python.exe -m vitox.reporting
```

- `--demo`: **chỉ JSON `is_mock=true`**, đóng dấu minh họa trên bảng/hình.
- Mặc định: **chỉ kết quả không giả**, không tự rơi về demo nếu chưa có.
- `--metric`: `macro_f1` (mặc định), `char_f1`, `span_f1`, `f1_clean`,
  `f1_offensive`, `f1_hate`. Mỗi lần chạy một metric, không gộp chúng.
- `--root <repo>` nếu chạy từ thư mục khác.

Hiện chỉ có ba JSON A2 hợp lệ cho một bộ so sánh bỏ dấu. Những kiểu khác phải
hiển thị N/A, không tự dựng số 0 hoặc thêm JSON giả. Chưa có điểm mô hình thật;
chế độ real tạo bảng/hình thông báo chưa có dữ liệu, không có điểm số để kết luận.

## Đầu ra

Với mode `demo` hoặc `real` và metric mặc định:

```text
report/tables/A12__<mode>__macro_f1.md
report/tables/A12__<mode>__macro_f1.csv
report/tables/A12__<mode>__macro_f1.json
report/tables/A12__<mode>__macro_f1.manifest.json
report/tables/A12__<mode>__macro_f1.manifest.sha256
report/figures/A12__<mode>__macro_f1__drop.png / .svg
report/figures/A12__<mode>__macro_f1__recovery.png / .svg
```

CSV/JSON giữ F1 và tỷ lệ dưới dạng số thực, `null`/ô trống khi không tính được.
Markdown/hình nhân F1 và chênh lệch với 100 để đọc theo phần trăm/điểm phần trăm.
Các hình PNG/SVG dùng được cho báo cáo. JSON chuẩn hóa có cohort, điều kiện thiếu,
file nguồn và danh sách hình để trang Kết quả A13 sử dụng sau này.

Manifest ghi SHA-256 mọi JSON đầu vào, lý do nhận/bỏ qua, hash mã và từng artifact.
Chạy lại chỉ thay các file tiền tố của đúng mode/metric này; không sửa `results/`
hoặc các bảng/hình A3, A8. Không ghi timestamp vào artifact để tái lập byte trong
cùng môi trường render; font/phiên bản thư viện khác có thể cho hash hình khác.

## Schema và điều kiện ghép

Nhận các experiment có `exp=X1`, `X2`, … và metric yêu cầu trong `metrics`.
Các JSON A3/A5/A6/A7/A8/A9 là khảo sát/kiểm thử/EDA, không được dùng như điểm mô hình.
File khác metric được liệt kê bỏ qua. JSON hỏng, key trùng, NaN/Infinity hoặc F1
không thuộc `[0,1]` bị từ chối; không tự đổi thang 0–100 thành 0–1.

Điều kiện:

- `clean`;
- `evaded_<kind>`;
- `evaded_<kind>_decoded`;
- kind nhận sáu tên API A5 hoặc `mix`, tương thích A2/A7.

Ghép cùng `exp`, `model`, `dataset`, `split`, `seed`, toàn bộ `params`,
`git_commit`, evaluation manifest và các fingerprint/dirty flag nếu có.
Không lấy baseline của split/seed/cấu hình khác, không lấy bản mới nhất để thay
bản trùng, không tự trung bình seed hoặc checkpoint. Nếu cùng khóa và cùng điều
kiện xuất hiện hai lần, script báo lỗi với tên file để người chạy xử lý có chủ đích.

Real mode yêu cầu commit dạng hash, `data_manifest_sha256` 64 ký tự hex, không
chấp nhận `stub_classifier` hay provenance `mock`. `is_mock` thiếu được hiểu là
false theo schema ban đầu; nếu có thì phải là boolean.

Mặc định `data_manifest_sha256` cũng là dấu vết tập đánh giá để ghép. Nếu từng điều
kiện trỏ manifest dữ liệu riêng (C1 sạch / A7 bị né), cung cấp thêm
`evaluation_manifest_sha256` **chung**, đại diện tập ID/nhãn đánh giá gốc. Mỗi file
vẫn phải giữ hash manifest dữ liệu riêng. Nếu params/fingerprint khác, script
không tự đoán khóa nào chỉ là tham số điều kiện; cần runner xuất cấu hình so sánh
nhất quán và đủ provenance trước khi ghép.

Các ràng buộc metadata giúp tránh ghép sai; không thay việc C1 kiểm tra split hoặc
xác minh cùng checkpoint/tập ID trong runner thực nghiệm.

## Công thức và trường hợp biên

```text
drop     = F1_clean - F1_evaded
gain     = F1_defended - F1_evaded
recovery = gain / drop
```

- Khi `abs(drop) <= 1e-12`, recovery là null/N/A.
- Thiếu file/điểm cần thiết không được coi là 0. `null_score` phân biệt với
  `missing_record`; các cột file nguồn và status vẫn được giữ.
- Giữ nguyên drop/gain âm và recovery âm hoặc lớn hơn 100%; không cắt vào `[0,1]`.
- Nếu drop âm, attack score cao hơn clean score: tỷ lệ theo công thức không phải
  bằng chứng phục hồi một suy giảm dương; bảng đánh dấu `negative_drop`, hình có †.
- Đây là các so sánh từng cấu hình/seed, chưa là trung bình nhiều lần chạy hoặc
  khoảng tin cậy. Không rút kết luận hiệu quả mô hình từ các số demo A2.

Kiểm thử ở `tests/test_reporting.py`, gồm công thức, provenance, thiếu dữ liệu,
loại JSON giả khỏi real, lỗi schema, bản ghi trùng và hash/tái lập các đầu ra.
