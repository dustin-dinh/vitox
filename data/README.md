# data/

| Thư mục | Nội dung | Commit? |
|---|---|---|
| `raw/` | Dữ liệu gốc tải về (ViHSD, ViHOS, ViLexNorm) | Không |
| `derived/` | Dữ liệu sinh ra (tập test bị né) | Không |
| `manifests/` | id + split + sha256 | Có |
| `annotations/` | Nhãn nhóm tự gán | Có |

## ViHSD — nguồn và phạm vi dùng cho A3

Nguồn tác giả: [sonlam1102/vihsd](https://github.com/sonlam1102/vihsd).
Tác giả dẫn tới [uitnlp/vihsd trên Hugging Face](https://huggingface.co/datasets/uitnlp/vihsd).
Dataset card HF ghi `license: mit`; README tác giả ghi **chỉ dùng cho mục đích nghiên cứu**.
Dự án dùng cho nghiên cứu học phần, giữ nguồn và trích dẫn bài báo Luu, Nguyen & Nguyen
(2021), *A Large-Scale Dataset for Hate Speech Detection on Vietnamese Social Media Texts*.
Không suy rộng metadata MIT thành xác nhận quyền phát hành lại mọi nội dung bình luận.

Ngày kiểm tra 2026-12-08, HF yêu cầu chấp thuận truy cập (`gated=auto`, tải không đăng
nhập trả 401). A3 dùng **ZIP công khai do chính tác giả lưu trong repo GitHub** tại
commit `826ef5efdda8f397e8b76b1ac26e05edda20ded6`, không dùng bản chế lại/gộp split.
Git blob SHA-1 của `train.csv` khớp file train ở revision HF
`88e81b36ca376867640dad9df295e0f7d499ab80`. URL và hash đầy đủ được ghi trong
[`manifests/vihsd_audit_source.json`](manifests/vihsd_audit_source.json).

ZIP chứa cả ba split, nhưng công cụ chỉ đọc thành viên **`vihsd/train.csv`** vào
`data/raw/vihsd/train.csv`; không mở hoặc giải nén nội dung dev/test.
Raw và ZIP nằm trong `.gitignore`. A3 không tự chia lại split và không học mô hình.

| Mã gốc | Nhãn dùng chung | Số câu train |
|---|---|---:|
| `0` | `CLEAN` | 19.886 |
| `1` | `OFFENSIVE` | 1.606 |
| `2` | `HATE` | 2.556 |
| Tổng | | 24.048 |

Mã nhãn được đối chiếu với [mục 3.5 trong bài báo tác giả](https://arxiv.org/html/2103.11528#S3.SS5):
`CLEAN (0), OFFENSIVE (1), HATE (2)`; ánh xạ chỉ thực hiện ở bước đọc CSV.

## Tải, lấy mẫu và tái lập bảng A3

Từ thư mục repo, sau khi đã cài editable theo README:

```powershell
.\.venv\Scripts\python.exe -m vitox.evasion.audit prepare --download
.\.venv\Scripts\python.exe -m vitox.evasion.audit summarize
```

Lệnh đầu kiểm tra SHA-256, đọc train và lấy mẫu không hoàn lại 500 dòng OFFENSIVE/HATE
bằng seed 42. Nó ghi manifest vào `data/manifests/`, câu gốc để rà soát vào
`data/derived/evasion_audit/sample.jsonl` (không commit), và **không ghi đè nhãn**.

Nhãn AI rà soát từng câu đã lưu ở `data/annotations/evasion_audit.csv`, kèm evidence,
ghi chú và định danh đã che. Lệnh thứ hai kiểm tra chúng với raw gốc rồi sinh:

- `data/annotations/evasion_audit_frequencies.csv`;
- `report/tables/evasion_audit.md`;
- `results/A3__contextual_ai_review__observed_train.json`.

Sau kiểm tra sâu, còn có `data/annotations/evasion_audit_review_log.csv` ghi đủ 500
quyết định lượt hai, `evasion_audit_review_queue.csv` là hàng đợi ưu tiên sinh lại
bởi `summarize`, và `results/A3__quality_review__observed_train.json` ghi đối chiếu
bản đầu/bản 1.1 cùng kết quả kiểm tra. Chi tiết ở
[báo cáo kiểm tra sâu](../report/notes/A3_QUALITY_REVIEW.md).

Các con số có thể tái lập từ nhãn đã lưu; thao tác đọc và gán nhãn theo ngữ cảnh
không được giả là một bộ quy tắc tự động. Xem [bảng mã](annotations/evasion_audit_codebook.md)
để biết tiêu chí phiên bản 1.1 và 21 câu cần người rà lại sau lượt rà thứ hai của cùng AI.
Các offset/hash tham chiếu câu NFC trước khi che tên. CSV tần suất tách số đếm có/không
gắn cờ chưa chắc; đó là phân tích độ nhạy, không phải đo độ chính xác gán nhãn.

Đây là **bootstrap train cho A3**, chưa hoàn tất toàn bộ C1/C2: ViHOS, giấy phép của
các bộ còn lại, đối chiếu trùng chéo, manifest split cuối và `load_split` vẫn thuộc
công việc tiếp theo của C. Không dùng manifest mẫu A3 làm split huấn luyện chính thức.

## EDA mô tả A8 — train/test ViHSD gốc

Theo yêu cầu EDA ngày 2026-12-09, công cụ đọc thêm thành viên `vihsd/test.csv`
trực tiếp từ cùng ZIP đã kiểm hash, chỉ tính số tổng hợp và vẽ hình; không thay
split hay dùng test chọn luật/mô hình. A6 trước đó đã dùng dev để rà đọc hiểu.
Phạm vi chỉ train ở trên là phạm vi riêng của A3, không phải lịch sử đọc toàn dự án.

Nguồn và hash train/test dùng cho EDA ở `manifests/vihsd_eda_source.json`.
Chưa có C1/ViHOS nên đây là bản EDA tạm trên split tác giả, chưa phải split cuối
của nhóm. Hướng dẫn, định nghĩa chỉ số và bốn hình:
[notebooks/eda/README.md](../notebooks/eda/README.md).
