# KẾ HOẠCH CHI TIẾT — Đồ án "Độc hại trá hình" (CS221)

> Đi kèm: `PHAN_CONG.md` (ai làm phần nào, hợp đồng giao diện) và `De_xuat_do_an_CS221.pdf` (ý tưởng tổng quan).
> File này gồm 2 phần: **Phần I — Quy chuẩn chung** (bắt buộc cho cả 3 người) và **Phần II — Các bước nhỏ** cho từng người.

---

# PHẦN I — QUY CHUẨN CHUNG

Đọc hết phần này ở buổi họp đầu. Muốn đổi điều nào thì cả 3 người phải đồng ý và sửa ngay trong file này.

## 1. Môi trường

| Mục | Quy chuẩn |
|---|---|
| Python | **3.12** cho cả 3 máy |
| Môi trường ảo | `python -m venv .venv` trong thư mục repo; không cài thư viện vào Python hệ thống |
| Thư viện | Ghi **phiên bản cố định** trong `requirements.txt` (`scikit-learn==x.y.z`). Thêm thư viện mới → báo nhóm + cập nhật file trong cùng commit |
| Seed | Mặc định **42**. Mọi hàm có ngẫu nhiên đều nhận tham số `seed` |
| Chạy được trên CPU | Bắt buộc. Phần cần GPU (PhoBERT) là tùy chọn, không nằm trong đường chính |

## 2. Cấu trúc repo

```
vitox/
├── README.md                  # cách cài, cách tải data, cách chạy lại mọi kết quả
├── requirements.txt
├── pyproject.toml             # cấu hình ruff + pytest
├── data/
│   ├── raw/                   # dữ liệu gốc tải về — KHÔNG commit (.gitignore)
│   ├── derived/               # dữ liệu sinh ra (tập bị né) — KHÔNG commit
│   ├── manifests/             # id + split + sha256 — CÓ commit
│   └── annotations/           # nhãn nhóm tự gán (65 mẫu, thống kê kiểu né) — CÓ commit
├── src/vitox/
│   ├── contracts.py           # hợp đồng giao diện — chỉ sửa khi cả 3 đồng ý
│   ├── stubs.py               # bản giả cho làm song song
│   ├── pipeline.py            # (A) analyze(text): decode → predict → tag
│   ├── evasion/               # (A)
│   ├── decode/                # (B)
│   ├── data/                  # (C) load_split
│   ├── classify/              # (C)
│   └── spans/                 # (C)
├── experiments/               # (C) run.py + config; (B) decode_eval.py
├── results/                   # *.json — CÓ commit (nhỏ, là bằng chứng cho báo cáo)
├── notebooks/                 # EDA, ví dụ minh họa — không chứa logic dùng lại
├── app/                       # (A) Streamlit
├── tests/
└── report/
```

**Quy tắc sở hữu:** chỉ sửa trong thư mục của mình. Cần sửa thư mục người khác → mở issue hoặc nhắn chủ thư mục.

## 3. Git

| Mục | Quy chuẩn |
|---|---|
| Nhánh | `main` luôn chạy được. Mỗi việc một nhánh: `a/perturb`, `b/viterbi`, `c/crf`… |
| Commit | Tiếng Việt hoặc Anh đều được, câu ngắn nói **đã làm gì**: `B: thêm Kneser-Ney, test tổng xác suất` |
| Vào `main` | Qua Pull Request; **CI xanh** (ruff + pytest) và **1 người khác duyệt** |
| Không commit | Dữ liệu gốc, dữ liệu sinh ra, model > 10 MB, file `.env`, token API |
| Không làm | Push thẳng vào `main`, force push nhánh người khác |

## 4. Code

| Mục | Quy chuẩn |
|---|---|
| Định dạng | `ruff format` + `ruff check` (CI chạy, lỗi thì không merge) |
| Ngôn ngữ | Tên biến, hàm, file: **tiếng Anh**. Comment, docstring, tài liệu: tiếng Việt được |
| Kiểu dữ liệu | Hàm trong `contracts.py` và hàm public của mỗi module **phải có type hint** |
| Docstring | 1 dòng nói hàm làm gì; ghi thêm công thức nếu là thuật toán môn học |
| Thuật toán "tự cài" | N-gram LM, HMM/Viterbi, bộ sinh biến thể: **không** gọi thư viện làm hộ. Dùng numpy/collections |
| Thuật toán "dùng thư viện" | NB, LR, FFNN, CRF, Word2Vec/FastText: dùng scikit-learn, sklearn-crfsuite, gensim |

## 5. Xử lý văn bản tiếng Việt — quy ước dùng chung

Phần dễ sai nhất khi ghép. Mọi người tuân theo:

1. **Unicode NFC** ngay khi đọc dữ liệu: `unicodedata.normalize("NFC", text)`. Không ai tự chuẩn hóa thêm ở chỗ khác.
2. **Văn bản gốc là bất khả xâm phạm.** Không lowercase, không xóa ký tự trên bản gốc. Muốn biến đổi thì tạo bản mới và giữ ánh xạ vị trí.
3. **Vị trí ký tự (offset):** đếm theo **code point Python**, khoảng **nửa mở** `[start, end)`, luôn tính trên **văn bản gốc**. Kiểm tra: `text[start:end] == span_text`.
4. **Đơn vị cho LM/HMM:** **âm tiết** = tách theo khoảng trắng sau NFC. Tách từ ghép (`underthesea.word_tokenize`) chỉ dùng làm đặc trưng cho phân loại, nếu dùng thì ghi rõ.
5. **Nhãn:** dùng đúng chuỗi `"CLEAN"`, `"OFFENSIVE"`, `"HATE"`. Không dùng số 0/1/2 ngoài lúc đọc file gốc.

## 6. Dữ liệu và chống rò rỉ

| Quy tắc | Lý do |
|---|---|
| Chỉ đọc split qua `load_split(dataset, split)` của C | Cả nhóm dùng cùng một cách chia |
| **Train** để học; **dev** để chọn tham số; **test** chỉ chạy ở bước đánh giá cuối qua `experiments/run.py` | Không "nhìn" test khi đang chỉnh mô hình |
| Từ vựng, IDF, embedding, từ điển từ khóa: **chỉ học trên train** | Học trên cả test là gian lận vô tình |
| Mô hình kênh của B **chỉ học trên ViLexNorm**, không học từ biến thể do A sinh ra | Tránh bộ giải mã học đúng luật dùng để chấm nó |
| Câu trùng giữa ViHSD và ViHOS phải nằm **cùng phía** (cùng train hoặc cùng test) | Tránh rò rỉ chéo |
| Kiểm tra giấy phép từng bộ trước khi tải; ghi vào `data/README.md` | Báo cáo phải nêu nguồn hợp lệ |
| Không đăng lại nội dung độc hại ra ngoài; che tên người dùng, link cá nhân trong báo cáo | Đạo đức dữ liệu |

`load_split` trả về `pandas.DataFrame`:
- ViHSD: cột `id`, `text`, `label`
- ViHOS: cột `id`, `text`, `spans` (list `[start, end)`)
- ViLexNorm: cột `id`, `src` (câu mạng xã hội), `tgt` (câu chuẩn). Riêng ViLexNorm do B tự đọc trong `decode/`, nhưng vẫn theo cùng dạng.

## 7. Thí nghiệm và kết quả

1. Mỗi thí nghiệm là **một script chạy được từ dòng lệnh**, đọc config, không có bước làm tay.
2. Mỗi lần chạy ghi **một file** `results/<exp>__<model>__<condition>.json`:

```json
{
  "exp": "X1",
  "model": "lr_word_char",
  "condition": "evaded_strip_diacritic",
  "dataset": "vihsd",
  "split": "test",
  "seed": 42,
  "metrics": {"macro_f1": 0.0, "f1_clean": 0.0, "f1_offensive": 0.0, "f1_hate": 0.0},
  "params": {"C": 1.0},
  "git_commit": "abc1234",
  "data_manifest_sha256": "…",
  "created_at": "2026-12-10T10:00:00"
}
```

3. **Mọi con số trong báo cáo và slide phải lấy từ file JSON**, không gõ tay. Script của A sinh bảng trực tiếp từ JSON.
4. Kết quả xấu hoặc âm (phòng thủ không giúp) **vẫn ghi lại**, không xóa file.

**Định nghĩa metric — dùng thống nhất:**

| Metric | Công thức / cách tính |
|---|---|
| Macro-F1 | `sklearn.metrics.f1_score(average="macro")` trên 3 nhãn |
| Mức tụt | `F1_sạch − F1_bị_né` |
| Mức hồi phục | `(F1_phòng_thủ − F1_bị_né) / (F1_sạch − F1_bị_né)`. Mẫu số ≈ 0 thì ghi `null` |
| Độ chính xác giải mã | % âm tiết giải mã đúng so với câu chuẩn (ViLexNorm) |
| ERR | `(acc_hệ_thống − acc_giữ_nguyên) / (1 − acc_giữ_nguyên)` |
| Perplexity | `exp(−1/N · Σ log P(w_i | ngữ cảnh))`, tính cả token `</s>`; chỉ so khi cùng từ vựng và tập test |
| char-F1 (span) | Theo scorer của ViHOS nếu có; nếu không: F1 trên tập vị trí ký tự **từng câu** rồi lấy trung bình, câu mà cả gold lẫn dự đoán đều rỗng tính F1 = 1 |
| span-F1 | Span đúng khi trùng **chính xác** cả start và end |

## 8. Kiểm thử

| Loại | Bắt buộc có |
|---|---|
| Test hợp đồng (`tests/test_contracts.py`) | Gọi 4 hàm với câu mẫu (có dấu, emoji, chuỗi rỗng); kiểm tra kiểu trả về, offset nằm trong độ dài câu |
| Test thuật toán | LM: tổng xác suất theo mỗi ngữ cảnh = 1 (sai số 1e-9). Viterbi: kết quả **bằng vét cạn** trên câu ≤ 5 âm tiết. Bộ sinh biến thể: cùng seed → cùng kết quả |
| Test offset | Span ViHOS → BIO → span: ra đúng span ban đầu. Biến thể → `to_orig` → đúng ký tự gốc |
| Lệnh chạy | `pytest -q` phải xanh trước khi mở PR |

## 9. Định nghĩa "xong" cho một bước

Một bước chỉ được đánh dấu xong khi đủ cả 4 điều:
1. Code đã merge vào `main`, CI xanh.
2. Có test cho phần logic mới (trừ notebook EDA).
3. Nếu bước có kết quả số: file JSON đã nằm trong `results/`.
4. Đã viết 3–5 dòng vào `report/notes/<người>.md`: làm gì, quyết định gì, vì sao. A dùng file này để viết báo cáo.

## 10. Làm việc nhóm

| Mục | Quy chuẩn |
|---|---|
| Họp | 30 phút mỗi tuần: mỗi người nói xong gì, đang kẹt gì, tuần tới làm gì |
| Theo dõi việc | GitHub Issues, mỗi bước ở Phần II là một issue, gắn nhãn `A`/`B`/`C` |
| Kẹt quá 1 ngày | Báo nhóm ngay, không ôm |
| Đổi hợp đồng | Mở issue nhãn `contract`, cả 3 đồng ý, sửa `contracts.py` + test trong cùng PR |

---

# PHẦN II — CÁC BƯỚC NHỎ

Ký hiệu: **⛓ cần** = phụ thuộc bước của người khác (kèm cách làm tạm nếu chưa có). Mỗi bước ghi **Ra** = sản phẩm để kiểm tra là xong.

## Giai đoạn 0 — Cả nhóm (1 buổi)

| # | Việc | Ra |
|---|---|---|
| 0.1 | Đọc Phần I, chốt hoặc sửa quy chuẩn | File này được cả 3 đồng ý |
| 0.2 | Chốt `contracts.py` (A soạn trước buổi họp) | Bản chữ ký hàm cuối cùng |
| 0.3 | Chia issue theo Phần II, gắn nhãn | Bảng issue trên GitHub |
| 0.4 | Mỗi người tự cài môi trường và chạy `pytest` | 3 máy đều xanh |

---

## A — 20% hệ thống + báo cáo, slide

| # | Việc | Ra | ⛓ cần |
|---|---|---|---|
| A1 | Dựng repo theo mục 2: `pyproject.toml` (ruff, pytest), `.gitignore`, `requirements.txt` có phiên bản, README khung, GitHub Actions chạy ruff + pytest | Repo trên GitHub, CI chạy | — |
| A2 | Viết `contracts.py` + `tests/test_contracts.py` + `stubs.py` (bản giả 4 hàm) + 2–3 file JSON giả trong `results/` | Cả nhóm import được bản giả | 0.2 |
| A3 | **Thống kê kiểu né trên dữ liệu thật:** lấy ngẫu nhiên 500 câu OFFENSIVE/HATE từ train ViHSD, đánh dấu từng câu có kiểu né nào | `data/annotations/evasion_audit.csv`, bảng tần suất từng kiểu | Dữ liệu gốc (tự tải nếu C1 chưa xong) |
| A4 | Chốt **danh sách 6 kiểu né** + tỷ lệ áp dụng hợp lý cho từng kiểu, dựa trên A3 | Mục "Kiểu né" trong `report/notes/A.md` | A3 |
| A5 | Cài `perturb(text, kind, rate, seed)`: 6 kiểu, có `to_orig`. Test: cùng seed cùng kết quả; `to_orig` trỏ đúng ký tự gốc; câu rỗng không lỗi | `src/vitox/evasion/`, test xanh | A4 |
| A6 | Kiểm tra tay 50 câu sau biến đổi: người đọc vẫn hiểu như câu gốc không? Loại hoặc chỉnh luật sinh ra câu vô nghĩa | Tỷ lệ "vẫn hiểu được" ghi vào notes | A5 |
| A7 | Sinh **tập test bị né**: mỗi kiểu một tập + một tập trộn, từ test ViHSD và test ViHOS (span được dời theo `to_orig`) | `data/derived/` + manifest sha256 | A5, ⛓ C1 |
| A8 | EDA: phân bố nhãn, độ dài, tỷ lệ không dấu, tỷ lệ OOV giữa train và test | `notebooks/eda/` + 3–4 biểu đồ cho báo cáo | ⛓ C1 |
| A9 | **Phân tích tay 65 mẫu** (tiêu chí ngữ liệu 2đ): chọn phân tầng theo nhãn và kiểu né, mỗi mẫu ghi hiện tượng, nhãn gốc, nhận xét | `data/annotations/manual_65.csv` | A3 |
| A10 | `pipeline.py`: `analyze(text)` gọi `decode` → `predict_proba` → `tag_spans`, trả JSON. Chạy được với bản giả | Hàm + test | A2 |
| A11 | App Streamlit trang 1 **Phân tích**: nhập câu → bản giải mã, nhãn khi có và không có phòng thủ, highlight span trên câu gốc | `app/` chạy bằng `streamlit run` | A10 |
| A12 | Script gom kết quả: đọc `results/*.json` → bảng Markdown và biểu đồ (mức tụt theo kiểu né, mức hồi phục theo phòng thủ) | `report/tables/`, `report/figures/` | A2 (chạy với JSON giả trước) |
| A13 | App trang 2 **Kết quả**: hiển thị bảng và biểu đồ của A12 | Trang 2 | A12 |
| — | **Ghép 1** | | |
| A14 | **RQ3**: kiểu né nào khó nhất; chọn 15–30 câu sai, phân tích nguyên nhân (đối chiếu bản giải mã của B và dự đoán của C) | Mục RQ3 trong notes | ⛓ C7 có kết quả thật |
| A15 | Viết báo cáo: ghép notes A/B/C theo dàn ý 5 tiêu chí; mọi bảng lấy từ A12 | `report/` bản nháp đủ | — |
| — | **Ghép 2** | | |
| A16 | Slide trình bày (khung từ `De_xuat_do_an_CS221.pdf`), chia phần nói cho 3 người, tập 2 lượt | Slide + tập dượt | A15 |
| A17 | Kiểm tra cuối: clone repo sạch, làm theo README, chạy lại ra **đúng** số trong báo cáo | Checklist ký tên | Tất cả |

---

## B — 40%: Giải mã (LM + kênh nhiễu + HMM/Viterbi)

| # | Việc | Ra | ⛓ cần |
|---|---|---|---|
| B1 | Tải ViLexNorm, đọc định dạng, NFC, tách âm tiết; dùng split chính thức. Thống kê: số cặp, % âm tiết bị đổi, các kiểu đổi phổ biến | `decode/data.py` + bảng thống kê trong notes | — |
| B2 | Kiểm tra **căn chỉnh** giữa câu gốc và câu chuẩn: số âm tiết có bằng nhau không? Nếu lệch (tách/gộp chữ), chọn cách xử lý và ghi lại | Quyết định căn chỉnh trong notes | B1 |
| B3 | Đếm n-gram (1, 2, 3) trên phía **câu chuẩn** của train ViLexNorm; thêm `<s>`, `</s>`; âm tiết xuất hiện ≤ 1 lần → `<unk>` | `decode/lm.py`: lớp `NgramLM` | B1 |
| B4 | Xác suất **MLE**; test tổng xác suất theo mỗi ngữ cảnh = 1; ghi lại tỷ lệ n-gram trên test có xác suất 0 | Test xanh + số liệu cho báo cáo | B3 |
| B5 | **Add-k** (chọn k trên dev), **interpolation** (chọn λ trên dev bằng grid), **Kneser–Ney** nội suy | Ba lớp làm mịn, test tổng = 1 | B4 |
| B6 | **Perplexity** trên test cho mọi tổ hợp {1,2,3-gram} × {MLE, add-k, interp, KN} | `results/X3__lm_*__ppl.json` | B5 |
| B7 | **Sinh ứng viên** cho mỗi âm tiết quan sát: giữ nguyên; thêm dấu (bảng "bỏ dấu → các chữ có dấu" lập từ từ vựng train); teencode (từ cặp train ViLexNorm); gộp chữ lặp; bỏ ký tự chèn; gộp chuỗi chữ cái rời (`n g u` → `ngu`). Giới hạn tối đa K ứng viên | `decode/candidates.py` + test từng luật | B1, B2 |
| B8 | **Mô hình kênh** P(quan sát \| gốc): ước lượng từ các cặp âm tiết khác nhau trong train ViLexNorm, gom theo loại biến đổi, có làm mịn; dự phòng bằng khoảng cách chỉnh sửa | `decode/channel.py` | B7 |
| B9 | **Viterbi** (numpy, log-space): trạng thái = ứng viên mỗi vị trí, chuyển = LM, phát xạ = kênh. Test: bằng vét cạn trên câu ≤ 5 âm tiết | `decode/viterbi.py`, test xanh | B5, B8 |
| B10 | Hàm `decode(text) -> Decoded` theo hợp đồng, có `to_input` đúng (kể cả khi gộp `n g u`). Thay bản giả trong `stubs.py` | Test hợp đồng xanh với bản thật | B9, A2 |
| — | **Ghép 1** (B có thể vào ghép 1 ở mức B6; `decode` thật vào ghép 2 cũng được) | | |
| B11 | **Đánh giá giải mã** trên test ViLexNorm: độ chính xác âm tiết, ERR so với giữ nguyên; so {bigram, trigram} × {add-k, interp, KN} | `results/X3__decode_*.json` | B10 |
| B12 | Chẩn đoán thêm trên tập bị né của A (chỉ **đo**, không học): kiểu né nào giải mã tốt/kém | `results/X3__decode_*__evaded_*.json` | ⛓ A7 |
| B13 | **Trellis minh họa** cho 1 câu thật: bảng ứng viên, xác suất chuyển, phát xạ, δ và đường đi tốt nhất | Hình + bảng cho báo cáo | B9 |
| B14 | Đo tốc độ giải mã (ms/câu, CPU) | Số liệu trong notes | B10 |
| B15 | Viết nháp mục phương pháp: N-gram, làm mịn, perplexity, kênh nhiễu, HMM/Viterbi, có ví dụ từ dữ liệu thật | `report/notes/B.md` | B11, B13 |
| — | **Ghép 2** | | |

---

## C — 40%: Dữ liệu, phân loại, highlight, bộ chạy thí nghiệm

| # | Việc | Ra | ⛓ cần |
|---|---|---|---|
| C1 | **Làm đầu tiên.** Tải ViHSD (HF) + ViHOS; kiểm tra giấy phép, mã nhãn, định dạng span; NFC; tìm câu trùng (cùng nội dung sau NFC + lowercase + gộp khoảng trắng) giữa 2 bộ và trong từng bộ; xử lý để câu trùng nằm cùng phía; ghi manifest | `data/manifests/*.csv` + sha256, `data/README.md` | — |
| C2 | `load_split(dataset, split)` theo mục 6; test: không có id trùng giữa train/dev/test | `src/vitox/data/`, test xanh | C1 |
| C3 | **Lọc từ khóa** (baseline đời thực): danh sách từ học từ **train** (từ có PMI cao với nhãn độc hại, lọc tay), câu chứa từ trong danh sách → OFFENSIVE | `classify/keyword.py` + kết quả dev | C2 |
| C4 | **Bernoulli NB**, **Multinomial NB**, **LR TF-IDF từ**; chọn tham số trên dev | `results/X1__*__clean.json` (dev) | C2 |
| C5 | **LR n-gram ký tự**, **LR từ + ký tự**, **FFNN** (`MLPClassifier`); chọn tham số trên dev | Thêm JSON | C4 |
| C6 | **Word2Vec vs FastText** (gensim, học trên train ViHSD), vector câu = trung bình, phân loại bằng LR; báo tỷ lệ OOV | `results/X2__*.json` | C2 |
| C7 | `predict_proba(texts)` theo hợp đồng cho mô hình tốt nhất trên dev; thay bản giả | Test hợp đồng xanh | C5, A2 |
| C8 | ViHOS → **BIO** theo âm tiết, có offset; test chuyển span → BIO → span ra đúng ban đầu | `spans/bio.py`, test xanh | C2 |
| C9 | Highlight **từ điển** (baseline) và **CRF** (sklearn-crfsuite): đặc trưng âm tiết, n-gram ký tự, hình dạng chữ, cửa sổ ±2 | char-F1, span-F1 trên dev | C8 |
| C10 | `tag_spans(text)` theo hợp đồng; thay bản giả | Test hợp đồng xanh | C9, A2 |
| — | **Ghép 1** | | |
| C11 | `experiments/run.py`: chạy mọi tổ hợp {lọc từ khóa, NB×2, LR×3, FFNN, W2V, FastText} × {sạch, bị né từng kiểu, bị né trộn, bị né + `decode`}. CRF tương tự cho span. Ghi JSON theo mục 7 | Toàn bộ `results/X1`, `X2`, `X4` | ⛓ A7 (tạm: bản giả bỏ dấu); ⛓ B10 (tạm: bản giả không giải mã) |
| C12 | Chạy **test** một lần duy nhất sau khi đã khóa tham số trên dev | JSON split=test | C11, B10, A7 |
| C13 | (Cuối) HMM highlight dùng lại Viterbi của B để so với CRF | `results/X4__hmm_*.json` | ⛓ B9 |
| C14 | Chọn 10–15 câu đúng/sai tiêu biểu của phân loại và CRF, nhận xét | Mục trong `report/notes/C.md` | C12 |
| C15 | Viết nháp mục phương pháp: NB, LR, FFNN, TF-IDF, W2V/FastText, CRF, có ví dụ tính trên dữ liệu thật | `report/notes/C.md` | C12 |
| — | **Ghép 2** | | |
| C16 | (Chỉ khi giảng viên yêu cầu) Notebook CKY hoặc Chu–Liu–Edmonds, có test so với vét cạn | `notebooks/parsing/` | — |

---

## Hai mốc ghép

| Mốc | Điều kiện đạt | Ai kiểm |
|---|---|---|
| **Ghép 1** | CI xanh; A11 app chạy end-to-end với `predict_proba`, `tag_spans` thật của C và `decode` giả; có JSON tập sạch trên dev; B có bảng perplexity | Cả 3, trong buổi họp tuần |
| **Ghép 2** | Không còn bản giả nào trong đường chạy chính; `run.py` sinh đủ JSON trên test; A12 sinh bảng từ JSON thật; báo cáo nháp có đủ notes A/B/C | Cả 3 |

## Nếu thiếu thời gian — cắt theo thứ tự

1. C16 (cú pháp, nếu không bị yêu cầu)
2. C13 (HMM highlight)
3. B12 (chẩn đoán giải mã theo kiểu né)
4. C6 (Word2Vec/FastText) — giữ n-gram ký tự làm phòng thủ "không giải mã"
5. A13 (trang Kết quả trong app) — bảng vẫn có trong báo cáo

**Không cắt:** A5, A7, A9, B5, B9, B11, C4, C5, C9, C11, C12. Đây là xương sống của 3 câu hỏi nghiên cứu và của khung chấm điểm.
