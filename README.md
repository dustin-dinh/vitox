# vitox — Độc hại trá hình

Đồ án CS221: phát hiện bình luận độc hại tiếng Việt khi người viết cố tình né kiểm duyệt (teencode, bỏ dấu, chèn ký tự).

- [Đề xuất tổng quan](docs/De_xuat_do_an_CS221.pdf)
- [Kế hoạch chi tiết và quy chuẩn chung](docs/KE_HOACH_HE_THONG.md)
- [Phân công và hợp đồng giao diện](docs/PHAN_CONG.md)

## Hiện trạng

Bước A1 bổ sung môi trường kiểm tra chất lượng và CI. Bước A2 cung cấp hợp đồng
giao diện, bốn stub và ba JSON minh họa để các thành viên ghép hệ thống song song.
Thuật toán thật, app và bộ chạy thí nghiệm sẽ được triển khai ở các bước tiếp theo.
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

`requirements.txt` hiện cố định `pytest==9.0.2` và `ruff==0.14.10`.
Khi bổ sung thư viện dữ liệu, mô hình hoặc app, ghi phiên bản chính xác bằng
`==` trong cùng thay đổi và báo nhóm theo kế hoạch.

## Import bản giả dùng chung (A2)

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

| Hàm | Hành vi bản giả |
|---|---|
| `perturb(text, kind, rate, seed)` | Bỏ dấu với `strip_diacritic`; năm kiểu khác tạm giữ nguyên. Có `to_orig`, dùng RNG cục bộ theo seed. |
| `decode(text)` | Giữ nguyên câu, trả `to_input[i] = (i, i + 1)`. |
| `predict_proba(texts)` | Mỗi câu nhận `CLEAN=1.0`, `OFFENSIVE=0.0`, `HATE=0.0`; batch rỗng trả `[]`. |
| `tag_spans(text)` | Trả `[]`, chưa phát hiện span. |

Các kiểu `Span`, `Perturbed`, `Decoded` và bốn Protocol (`Perturber`, `Decoder`,
`Classifier`, `SpanTagger`) nằm trong `vitox.contracts`. Giữ chữ ký hàm khi thay
stub bằng module thật. Offset đếm theo code point Python, khoảng `[start, end)`;
không tự NFC/lowercase văn bản trong stub. Đây là dữ liệu giả để kiểm tra tích hợp.

Ba file `results/X1__stub_classifier__*.json` đều có `is_mock: true`. Chúng phục vụ
thử bảng/biểu đồ; số liệu không phải kết quả của `predict_proba` hay một lần chạy
mô hình. Khi tổng hợp kết quả thật, bỏ qua bản ghi có `is_mock` là `true`.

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
