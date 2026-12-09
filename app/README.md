# app/ — A11: Phân tích, A13: Kết quả

Entry point: [main.py](main.py). Trang hiện có nhận câu, hiển thị bản giải mã,
hai nhãn/xác suất có và không có phòng thủ, highlight của cả hai nhánh trên
**cùng câu gốc**. Thanh điều hướng có trang **Kết quả** để xem bảng và hai biểu đồ
đã xuất bởi A12. Khi mới khởi động server, mở trang gốc rồi chọn **Kết quả** ở
thanh bên để Streamlit đăng ký đầy đủ hai trang.

## Chạy

Từ repo, với Python 3.12 và môi trường đã tạo theo README gốc:

```powershell
cd C:\Users\JuLong\vitox
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m streamlit run app/main.py
```

Mở `http://localhost:8501`. Nếu đã kích hoạt `.venv`, lệnh tương đương là
`streamlit run app/main.py`. Streamlit được ghim `1.68.0` trong requirements.txt;
CI cũng cài dependency này để chạy AppTest. Config ở `.streamlit/config.toml`
giữ dịch vụ tại loopback, chạy headless và tắt thống kê sử dụng.

## Trang Phân tích

- Chỉ chạy khi nhấn **Phân tích**; không chạy mỗi lần gõ. Câu rỗng/toàn khoảng
  trắng được nhắc nhập lại, kết quả cũ được xóa. Câu hợp lệ giữ nguyên khoảng
  trắng, dấu và emoji, không tự NFC hoặc lowercase.
- **Không phòng thủ:** bỏ qua decoder, phân loại/tag trực tiếp câu gốc.
- **Có phòng thủ:** dùng pipeline A10, decode → classify → tag trên câu giải mã.
  Hai nhánh dùng cùng classifier/tagger; nhánh phòng thủ gọi decoder một lần.
- Highlight vàng của nhánh phòng thủ được chiếu qua `to_input` về câu gốc.
  Không dùng offset câu giải mã cắt câu gốc; không lấp khoảng trống giữa những
  vùng nguồn không được ánh xạ. Nội dung nhập được escape trước khi bọc HTML;
  không thực thi HTML/JavaScript hoặc Markdown do người dùng nhập.
- **Mặc định vẫn là stub:** decoder identity, classifier CLEAN=1, tagger rỗng.
  UI hiển thị rõ tình trạng này; không tạo highlight giả hoặc báo phòng thủ có
  hiệu quả. Không có highlight không đồng nghĩa câu an toàn.
- Mỗi phiên trình duyệt giữ riêng kết quả gần nhất trong session state, không
  cache chung/lưu câu nhập xuống raw, annotations hoặc results. Lỗi component
  xóa kết quả cũ và hiện lỗi; không âm thầm thay bằng kết luận CLEAN.

## Trang Kết quả

- Chọn **Kết quả** ở thanh bên. Mặc định là **Thực nghiệm**; hiện chưa có bản ghi
  thực nghiệm nên trang thông báo thiếu dữ liệu. Chọn **Minh họa A2 (JSON giả)**
  để xem ba JSON mẫu A2 với cảnh báo minh họa luôn hiển thị.
- Chọn metric trong sáu metric A12 và nhóm trong bảng. Bảng giữ riêng từng
  model/dataset/split/seed/cấu hình/manifest, gồm bảy kiểu (sáu kiểu né và trộn).
  F1 theo %, mức tụt/tăng theo điểm phần trăm; hồi phục theo %. N/A không phải 0;
  giữ số âm và tỷ lệ vượt 100%. Cấu hình chi tiết ở mục mở rộng.
- Hai hình PNG lấy nguyên từ A12, gồm **tất cả nhóm** của chế độ/metric đã chọn;
  bộ lọc nhóm chỉ lọc bảng. Nút tải Markdown/CSV/JSON cũng tải toàn bộ báo cáo;
  CSV/JSON giữ đơn vị gốc của A12 (F1 và tỷ lệ dạng phân số).
- App chỉ đọc: kiểm tra SHA-256 manifest, bảy tệp đầu ra, mã A12 và đối chiếu
  JSON nguồn hiện tại. Báo cáo thiếu, hỏng hoặc cũ sẽ không hiển thị bảng/hình cũ;
  trang đưa lệnh tạo lại. Không chạy mô hình hay tự ghi lại báo cáo trên UI.

Tạo/cập nhật từ thư mục gốc rồi tải lại trang:

```powershell
.\.venv\Scripts\python.exe -m vitox.reporting --demo --metric macro_f1
.\.venv\Scripts\python.exe -m vitox.reporting --metric macro_f1
```

Thay `macro_f1` bằng metric muốn xem (`char_f1`, `span_f1`, `f1_clean`,
`f1_offensive`, `f1_hate`). Chỉ tạo báo cáo minh họa từ JSON giả; thực nghiệm phải
có JSON mô hình thật theo [schema A12](../report/GENERATE_RESULTS.md).
Hiện repo có sẵn báo cáo `macro_f1` cho cả hai chế độ.

Điểm vào chung là `main.py`; hai trang ở `views/analysis.py`, `views/results.py`.
Đăng ký qua `st.navigation`, tránh cơ chế tự tìm thư mục `pages/` và dùng chung
cấu hình, thanh điều hướng cho cả hai trang.
Việc đọc/kiểm chứng đầu ra nằm trong `vitox.results_view`, không phụ thuộc thư mục
hiện hành khi khởi động Streamlit.

## Nối mô hình thật và kiểm thử

Logic dùng lại nằm trong `vitox.app_support.compare_defense`, nhận các keyword
`decoder`, `classifier`, `tagger` cùng Protocol của A10. Mặc định đọc ba hàm từ
`vitox.stubs` lúc gọi. B/C có thể thay bộ nối này bằng hàm thật theo hợp đồng;
không tự tải/train model hoặc chia split trong trang Streamlit.

`tests/test_app_support.py` kiểm tra hai nhánh, offset và escape HTML.
`tests/test_streamlit_app.py` dùng Streamlit AppTest kiểm tra form, so sánh nhãn,
bản giải mã/highlight, thông báo stub, nhập rỗng, lỗi và tách biệt phiên. Các ca
đổi nhãn có/không phòng thủ trong test dùng component tổng hợp, không phải số
liệu đo hiệu quả mô hình trên dữ liệu thật.

`tests/test_results_view.py` kiểm tra hash, tính cập nhật, đơn vị và N/A;
`tests/test_streamlit_results.py` kiểm tra điều hướng, các bộ chọn, bảng/hình,
tệp thiếu/lỗi và việc chuyển chế độ không giữ kết quả cũ.
