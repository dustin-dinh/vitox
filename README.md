# vitox — Độc hại trá hình

Đồ án CS221: phát hiện bình luận độc hại tiếng Việt khi người viết cố tình né kiểm duyệt (teencode, bỏ dấu, chèn ký tự).

- [Đề xuất tổng quan](docs/De_xuat_do_an_CS221.pdf)
- [Kế hoạch chi tiết và quy chuẩn chung](docs/KE_HOACH_HE_THONG.md)
- [Phân công và hợp đồng giao diện](docs/PHAN_CONG.md)

## Hiện trạng

Bước A1 bổ sung môi trường kiểm tra chất lượng và CI. Bước A2 cung cấp hợp đồng
giao diện, bốn stub và ba JSON minh họa để các thành viên ghép hệ thống song song.
A4 đã chốt local và A5 đã có bộ sinh thật sáu kiểu, kèm ánh xạ ký tự gốc.
App đã có hai trang Phân tích/Kết quả và đọc báo cáo A12; giải mã/phân loại/highlight
trong trang Phân tích vẫn dùng stub. Các mô hình thật và bộ chạy thí nghiệm còn ở các bước sau.
A3 đã có khảo sát AI trên 500 câu OFFENSIVE/HATE thật từ train ViHSD; chưa có
kết quả huấn luyện/đánh giá mô hình.

## Cấu trúc

| Đường dẫn | Nội dung | Phụ trách |
|---|---|---|
| `pyproject.toml` | Cấu hình Ruff và pytest | A |
| `requirements.txt` | Thư viện cố định phiên bản | cả nhóm |
| `.github/workflows/ci.yml` | GitHub Actions chạy Ruff và pytest | A |
| `data/raw/`, `data/derived/` | Dữ liệu gốc và sinh ra, không commit | C, A |
| `data/manifests/`, `data/annotations/` | Manifest và nhãn tự gán, có commit | C, A |
| `src/vitox/` | Mã nguồn chính, contracts và stubs dùng chung | cả nhóm |
| `src/vitox/evasion/`, `app/` | Bộ sinh biến thể, demo Streamlit | A |
| `src/vitox/decode/` | N-gram LM, mô hình kênh, Viterbi | B |
| `src/vitox/data/`, `classify/`, `spans/` | Đọc split, phân loại, highlight | C |
| `experiments/` | Script chạy thí nghiệm | C, B |
| `results/` | Kết quả JSON, nguồn số liệu cho báo cáo | cả nhóm |
| `notebooks/` | EDA và ví dụ minh họa | cả nhóm |
| `tests/` | Kiểm thử pytest | cả nhóm |
| `report/` | Báo cáo, notes, bảng và hình | A |
| `docs/` | Tài liệu đề xuất, kế hoạch, phân công | A |

## Cài môi trường

Dùng **Python 3.12** và tạo `.venv` ngay trong repo. Không cài thư viện vào Python hệ thống.

### Windows PowerShell

```powershell
git clone https://github.com/dustin-dinh/vitox.git
cd vitox
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
```

Nếu đã clone repo, bắt đầu từ lệnh tạo môi trường. Các lệnh bên dưới dùng trực tiếp
Python của `.venv`, nên không cần kích hoạt môi trường hoặc đổi ExecutionPolicy.

### Linux / macOS

```bash
git clone https://github.com/dustin-dinh/vitox.git
cd vitox
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -e .
```

`requirements.txt` hiện cố định `pytest==9.0.2`, `ruff==0.14.10` và
`streamlit==1.68.0` cho hai trang app và các kiểm thử AppTest;
`matplotlib==3.10.8` cho EDA/báo cáo và kiểm thử render A12.
Khi bổ sung thư viện dữ liệu, mô hình hoặc app, ghi phiên bản chính xác bằng
`==` trong cùng thay đổi và báo nhóm theo kế hoạch.

## Import bộ nối ghép dùng chung (A2–A5)

Sau khi cài `pip install -e .` trong môi trường của mình, cả A, B và C dùng cùng
đường dẫn import dưới đây từ app, script hoặc notebook, kể cả khi thư mục làm việc
nằm ngoài repo. Chọn đúng interpreter/kernel của `.venv` đã cài package.

```python
from vitox.contracts import Decoded, Perturbed, Span
from vitox.stubs import decode, perturb, predict_proba, tag_spans

variant = perturb("Đồ án tiếng Việt 😀", kind="strip_diacritic", rate=1.0, seed=42)
assert variant.text == "Do an tieng Viet 😀"
assert len(variant.to_orig) == len(variant.text)

decoded = decode(variant.text)
probabilities = predict_proba([decoded.text])
spans = tag_spans(variant.text)
```

| Hàm | Hành vi hiện tại |
|---|---|
| `perturb(text, kind, rate, seed)` | Đã nối tới bộ sinh thật A5, đủ sáu kiểu, `rate` theo âm tiết, có `to_orig` và RNG cục bộ. |
| `decode(text)` | Giữ nguyên câu, trả `to_input[i] = (i, i + 1)`. |
| `predict_proba(texts)` | Mỗi câu nhận `CLEAN=1.0`, `OFFENSIVE=0.0`, `HATE=0.0`; batch rỗng trả `[]`. |
| `tag_spans(text)` | Trả `[]`, chưa phát hiện span. |

Các kiểu `Span`, `Perturbed`, `Decoded` và bốn Protocol (`Perturber`, `Decoder`,
`Classifier`, `SpanTagger`) nằm trong `vitox.contracts`. Giữ chữ ký hàm khi thay
stub bằng module thật. Offset đếm theo code point Python, khoảng `[start, end)`;
không tự NFC/lowercase lại toàn câu. Ba hàm decode/phân loại/tag vẫn là stub;
kết quả từ chúng chỉ dùng kiểm tra tích hợp.

## Bộ sinh biến thể thật (A5)

```python
from vitox.evasion import DEFAULT_RATES, perturb

text = "không được vui đẹp 😀"
result = perturb(text, kind="teencode", rate=DEFAULT_RATES["teencode"], seed=42)
print(result.text)
print(result.to_orig)
```

Sáu tên hợp lệ: `insert_char`, `strip_diacritic`, `teencode`, `split_join`, `repeat`,
`leet`. Hàm `vitox.stubs.perturb` cũng trỏ tới đúng hàm thật này để các phần đã ghép
không phải đổi import. Bộ sinh không cần tải raw hay model khi chạy.

`rate` chọn âm tiết đủ điều kiện, nên câu được phép không đổi ở rate dương. `to_orig`
ghi provenance code point: ký tự thay trỏ vào ký tự nguồn, ký tự chèn neo bên trái,
ký tự lặp giữ nguồn của bản sao; không kiểm tra bằng cách bắt mọi ký tự mới phải
bằng ký tự gốc. Xem [quy ước chi tiết và giới hạn](src/vitox/evasion/README.md).

Các dạng teencode có ID bằng chứng train A3, chỉ là từ điển khởi đầu. Khả năng giữ
nghĩa/đọc hiểu còn phải được người kiểm tra ở A6; A5 chưa thay bước đó.

A6 đã có vòng rà soát AI trên 50 câu dev: 45/50 được chấm đọc được và giữ nghĩa,
năm câu còn chờ chốt; đây không phải tỷ lệ đã được người chấm xác nhận.
Xem [notes A](report/notes/A.md) và
[hướng dẫn kiểm tra tay](docs/A6_KIEM_TRA_TAY.md).

## Bộ sinh tập test bị né (A7)

Đã có `python -m vitox.evasion.build_test_sets`: sáu tập riêng và một tập trộn
cho mỗi bộ, dời span ViHOS theo `to_orig`, manifest SHA-256 và lệnh `--verify`.
**Chưa sinh test thật vì chưa có C1**; phần này mới được kiểm thử bằng dữ liệu giả.
Xem [đầu vào và lệnh tái lập A7](docs/A7_SINH_TAP_TEST.md).

## EDA mô tả (A8, tạm trước C1)

[Notebook EDA](notebooks/eda/01_vihsd_original.ipynb) đã chạy trên train/test gốc
ViHSD, kèm bốn hình PNG/SVG cho nhãn, độ dài, không dấu theo mặt chữ và OOV.
[Hướng dẫn chạy lại và định nghĩa chỉ số](notebooks/eda/README.md) dùng môi trường
bổ sung `requirements-eda.txt`; [bảng số liệu](report/tables/A8__vihsd_original.md)
có chú thích phạm vi và chẩn đoán trùng. Chưa có ViHOS hoặc split C1 cuối; OOV chỉ
dùng từ vựng train, không dùng thống kê test này để chỉnh luật hay mô hình.

Ba file `results/X1__stub_classifier__*.json` đều có `is_mock: true`. Chúng phục vụ
thử bảng/biểu đồ; số liệu không phải kết quả của `predict_proba` hay một lần chạy
mô hình. Khi tổng hợp kết quả thật, bỏ qua bản ghi có `is_mock` là `true`.

## Pipeline phân tích (A10)

```python
import json
from vitox.pipeline import analyze

result = analyze("Đẹp")
print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
```

`analyze(text)` gọi đúng một lượt `decode(text)` →
`predict_proba([decoded.text])` → `tag_spans(decoded.text)` và trả **dict tuần tự
hóa JSON được**. Mặc định dùng ba hàm trong `vitox.stubs`: giải mã identity,
CLEAN=1.0 và không span. `stub_components` ghi rõ các hàm stub còn sử dụng;
những giá trị này phục vụ ghép hệ thống, không phải kết quả mô hình đã huấn luyện.
Danh sách stub rỗng chỉ cho biết không có hàm trực tiếp từ `vitox.stubs`, không
chứng minh các callable tùy chọn đã được huấn luyện hay đánh giá.

Các trường đầu ra:

| Trường | Ý nghĩa |
|---|---|
| `input_text`, `decoded_text` | Câu nhập nguyên dạng và câu giải mã. Pipeline không tự NFC, lowercase hoặc strip. |
| `to_input` | Mỗi ký tự giải mã ánh xạ tới một khoảng `[start,end)` của câu nhập; JSON dùng list hai số. |
| `label`, `probabilities` | Nhãn xác suất cao nhất trên **câu giải mã** và đủ ba xác suất. Hòa điểm chọn theo thứ tự CLEAN, OFFENSIVE, HATE. |
| `decoded_spans` | Các khoảng tagger trả về, tính trên câu giải mã, kèm đoạn text tương ứng. |
| `input_spans` | Hợp các khoảng nguồn của ký tự được tag, tính trên câu nhập, kèm text. Chỉ gộp các khoảng giao/tiếp giáp, không lấp khoảng trống không được ánh xạ. |
| `offset_unit`, `span_convention` | Python Unicode code point và khoảng nửa mở. |
| `stub_components` | Tên hàm hiện thuộc `vitox.stubs`, để nhận biết phần còn giả. |

Khi B/C có hàm thật, truyền qua keyword `decoder=...`, `classifier=...`,
`tagger=...` theo các Protocol hiện có, hoặc thay bộ nối trong `stubs.py`.
Không đổi hợp đồng `Decoded`, `Span` hay bốn hàm dùng chung. Pipeline kiểm tra
mapping, batch/xác suất và span; không tự chuẩn hóa xác suất, không đổi lỗi thành
CLEAN và không nuốt exception mô hình. Hàm analyze phân loại câu giải mã;
trang Phân tích bổ sung nhánh phân loại trực tiếp câu gốc để so sánh có/không phòng thủ.

## App Streamlit Phân tích và Kết quả (A11, A13)

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/main.py
```

Nhập câu rồi chọn **Phân tích** để xem bản giải mã, hai nhãn/xác suất và highlight
trên câu gốc khi có/không phòng thủ. Mặc định vẫn dùng decoder/classifier/tagger
giả; giao diện thông báo rõ, không coi CLEAN=100% là đánh giá mô hình thật.
Chọn **Kết quả** ở thanh bên để xem bảng và hai biểu đồ A12 theo metric/chế độ;
chọn **Minh họa A2 (JSON giả)** để xem số mẫu. Chế độ thực nghiệm hiện chưa có
điểm mô hình thật. Trang đối chiếu SHA-256 trước khi hiển thị, có tải Markdown/CSV/JSON.
Xem [cách cài, chạy và nối mô hình](app/README.md).

## Gom kết quả cho báo cáo (A12)

```powershell
.\.venv\Scripts\python.exe -m vitox.reporting --demo
.\.venv\Scripts\python.exe -m vitox.reporting
```

Xuất bảng Markdown/CSV/JSON và hai biểu đồ mức tụt/hồi phục (PNG/SVG), có hash
truy nguồn. Demo chỉ dùng JSON giả A2, đóng dấu minh họa; chế độ mặc định loại
dữ liệu giả và hiện chưa có kết quả mô hình thật. Kiểu thiếu JSON hiển thị N/A,
không tự gán 0. Xem [hướng dẫn và công thức](report/GENERATE_RESULTS.md).

## Kiểm tra trước khi mở Pull Request

Chạy từ thư mục gốc repo, dùng cùng lệnh như CI:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pytest -q
```

Trên Linux/macOS, thay `.\.venv\Scripts\python.exe` bằng `.venv/bin/python`.
Muốn định dạng lại mã nguồn, chạy `python -m ruff format .` bằng Python của môi trường.
pytest được cấu hình thêm `src/` vào đường dẫn import. Kiểm thử còn gọi Python ở
chế độ độc lập từ ngoài repo để xác nhận bản cài editable thực sự import được.

GitHub Actions chạy ba kiểm tra trên với Python 3.12 khi push, mở/cập nhật Pull Request,
hoặc chạy thủ công trong tab **Actions → CI**. CI cài cả package rồi chạy kiểm thử
import, hợp đồng, offset Unicode và JSON mẫu. Kiểm thử thuật toán thật sẽ được thêm
ở các bước triển khai tương ứng.

## Dữ liệu và chạy lại thí nghiệm

- A3 đã có [CSV khảo sát](data/annotations/evasion_audit.csv),
  [bảng tần suất](report/tables/evasion_audit.md) và
  [bảng mã gán nhãn](data/annotations/evasion_audit_codebook.md).
- Tải train nguồn tác giả và tái lập mẫu/bảng theo [data/README.md](data/README.md):
  `python -m vitox.evasion.audit prepare --download`, rồi
  `python -m vitox.evasion.audit summarize` trong môi trường dự án.
- Bộ khảo sát đã được cùng AI đọc lại hai lượt, có 21 câu ưu tiên người rà lại; các tỷ lệ chỉ
  mô tả cách viết quan sát được, không xác nhận ý định né kiểm duyệt.
- Có [nhật ký rà 500 câu](data/annotations/evasion_audit_review_log.csv),
  [hàng đợi 21 câu](data/annotations/evasion_audit_review_queue.csv) và
  [kết quả kiểm tra sâu](report/notes/A3_QUALITY_REVIEW.md).
- C1–C2 còn ViHOS/các nguồn khác, lọc trùng chéo, manifest split cuối và `load_split(dataset, split)`.
- A7 sẽ bổ sung dữ liệu bị né; C11 sẽ cung cấp `experiments/run.py` và lệnh tái lập.
- Dữ liệu gốc đặt trong `data/raw/`, dữ liệu sinh ra trong `data/derived/`; hai thư mục
  được bỏ qua bởi Git, ngoại trừ README.
- Manifest, annotations và kết quả JSON nhỏ được commit. Số liệu báo cáo phải lấy từ
  `results/*.json`, không dùng số minh họa làm kết quả thật.

## Quy trình đóng góp

Mỗi việc dùng một nhánh, ví dụ `a/repo-setup`, `b/viterbi`, `c/crf`.
Vào `main` qua Pull Request có CI xanh và một thành viên khác duyệt.
Không push thẳng vào `main`; không commit token, `.env`, dữ liệu gốc hoặc model lớn.
Quy chuẩn chi tiết và phạm vi sở hữu thư mục nằm trong tài liệu kế hoạch.
