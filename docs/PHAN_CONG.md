# Phân công 3 người — Đồ án "Độc hại trá hình"

**Nguyên tắc:** mỗi người một hướng, có **dữ liệu riêng** và **thư mục code riêng**. Các phần nối với nhau qua **hợp đồng giao diện** chốt từ ngày đầu. Ai cần phần của người khác thì dùng **bản giả (stub)** có cùng giao diện, không ngồi chờ. Bản thật xong thì thay vào, không phải sửa code.

---

## 1. Ai làm gì

| | **A — 20% hệ thống + báo cáo/slide** | **B — 40%: Giải mã** | **C — 40%: Phân loại & highlight** |
|---|---|---|---|
| Câu hỏi phụ trách | RQ3 (kiểu né nào khó nhất) | Phần đi sâu **Mô hình ngôn ngữ** + **HMM/Viterbi** | RQ1, RQ2 (tụt bao nhiêu, phòng thủ gỡ lại bao nhiêu) |
| Dữ liệu riêng | Mẫu thật để thống kê kiểu né (đọc từ ViHSD gốc) | **ViLexNorm** | **ViHSD, ViHOS** |
| Thư mục | `src/vitox/evasion/`, `src/vitox/pipeline.py`, `app/`, `notebooks/eda/` | `src/vitox/decode/` | `src/vitox/data/`, `src/vitox/classify/`, `src/vitox/spans/`, `experiments/` |
| Chủ đề môn học | Giới thiệu | Mô hình ngôn ngữ (sâu), Gán nhãn chuỗi (sâu) | Phân loại (vừa), Vector (vừa), Gán nhãn chuỗi (CRF) |

### A — 20% hệ thống (+ báo cáo, slide)

1. Dựng repo: cấu trúc thư mục, `contracts.py`, `pytest`, `requirements.txt`, README.
2. **Bộ sinh biến thể** `perturb()`: 6 kiểu né, có tham số tỷ lệ và seed, kèm bảng ánh xạ vị trí ký tự để span vẫn khớp sau khi biến đổi.
3. **Thống kê kiểu né trên dữ liệu thật** và **phân tích tay 65 mẫu**. Đây là căn cứ để chọn 6 kiểu né, và cũng là tiêu chí "ngữ liệu" (2đ).
4. **App Streamlit**: 1 trang phân tích câu, 1 trang đọc `results/*.json`.
5. **Gom kết quả** thành bảng và biểu đồ cho báo cáo; phân tích lỗi theo kiểu né (RQ3).
6. **Báo cáo + slide**: ghép các phần phương pháp do B và C viết nháp.

### B — 40%: Giải mã (kênh nhiễu)

1. **N-gram LM tự cài**: unigram/bigram/trigram, MLE, add-k, interpolation, Kneser–Ney, perplexity. Test: tổng xác suất bằng 1.
2. **Sinh ứng viên**: với mỗi chữ gõ, liệt kê các chữ gốc có thể (bỏ dấu → thêm dấu, teencode, gộp ký tự tách rời).
3. **Mô hình kênh** P(chữ gõ | chữ gốc), học trên cặp câu ViLexNorm.
4. **HMM + Viterbi tự cài (numpy)**. Test: kết quả bằng vét cạn trên câu ≤ 5 chữ.
5. **Đánh giá giải mã** trên test ViLexNorm: độ chính xác từng chữ, ERR; so bậc n và cách làm mịn.
6. Trellis có số liệu thật cho một câu → đưa vào báo cáo.
7. Viết nháp mục phương pháp LM + HMM cho báo cáo.

### C — 40%: Phân loại & highlight

1. **Tải ViHSD + ViHOS, lọc trùng chéo, chốt split** → `data/manifests/` (làm **đầu tiên**, xem mục 3).
2. **Baseline**: lọc từ khóa, Bernoulli NB, Multinomial NB, LR, FFNN trên tập sạch.
3. **Biểu diễn**: TF-IDF từ vs n-gram ký tự; Word2Vec vs FastText.
4. **CRF highlight** trên ViHOS (BIO), đo char-F1 và span-F1.
5. **Bộ chạy thí nghiệm** `experiments/run.py`: chạy mọi tổ hợp {mô hình} × {sạch, bị né, bị né + giải mã, bị né + char/FastText}, ghi `results/*.json`.
6. Viết nháp mục phương pháp phân loại + CRF cho báo cáo.

---

## 2. Hợp đồng giao diện — chốt ở buổi họp đầu, sau đó không ai tự ý đổi

File `src/vitox/contracts.py`, A viết, B và C duyệt:

```python
from dataclasses import dataclass

@dataclass
class Span:
    start: int  # vị trí ký tự trên văn bản GỐC, nửa mở [start, end)
    end: int

@dataclass
class Perturbed:                   # A cung cấp
    text: str
    kind: str                      # "insert_char" | "strip_diacritic" | "teencode" | "split_join" | "repeat" | "leet"
    to_orig: list[int]             # to_orig[i] = vị trí trong câu gốc của ký tự i

@dataclass
class Decoded:                     # B cung cấp
    text: str                      # câu đã giải mã
    to_input: list[tuple[int, int]]  # mỗi ký tự giải mã ↔ đoạn [s, e) trong câu đầu vào

# Chữ ký hàm — mỗi người cài trong thư mục của mình
def perturb(text: str, kind: str, rate: float, seed: int) -> Perturbed: ...           # A
def decode(text: str) -> Decoded: ...                                                  # B
def predict_proba(texts: list[str]) -> list[dict[str, float]]: ...                    # C, nhãn CLEAN/OFFENSIVE/HATE
def tag_spans(text: str) -> list[Span]: ...                                            # C
```

Thêm 2 quy ước chung:
- **Kết quả thí nghiệm**: mỗi file `results/<exp>.json` có `{exp, model, condition, split, seed, metrics:{...}, git_commit}`. Ai cũng ghi đúng dạng này, A đọc để làm bảng và app.
- **Split cố định**: mọi người đọc split qua `load_split(dataset, split)` do C viết. Không ai tự chia lại.

**Bản giả cho phép làm song song:**

| Ai cần | Cần gì | Dùng tạm |
|---|---|---|
| C | `decode()` của B | `decode = lambda t: Decoded(t, [(i, i+1) for i in range(len(t))])` (không giải mã) |
| C | `perturb()` của A | Bản 1 dòng chỉ bỏ dấu (`unicodedata`) |
| A (app) | `predict_proba`, `tag_spans`, `decode` | Trả kết quả cố định |
| A (bảng) | `results/*.json` | 2–3 file JSON giả đúng dạng |

---

## 3. Điểm phụ thuộc duy nhất và cách gỡ

```
Buổi 0 (cả 3, ~2 giờ):  chốt contracts.py + cấu trúc repo + quy ước JSON
        │
        ├── A ──────────────────────────────────────────────────►
        ├── B ──────────────────────────────────────────────────►   (chỉ dùng ViLexNorm → không phụ thuộc ai)
        └── C: load_split (1–2 ngày) ──► phần còn lại ──────────►
                     │
                     └─► A cần split để thống kê; trong lúc chờ, A đọc file ViHSD gốc
```

| Chỗ nối | Khi nào cần thật | Nếu trễ thì sao |
|---|---|---|
| `load_split` (C) → A, B | Tuần đầu | A đọc dữ liệu gốc; B không cần |
| `perturb` (A) → C | Khi C chạy bảng "bị né" | C chạy tập sạch trước, đủ việc làm |
| `decode` (B) → C | Khi C chạy hàng "bị né + giải mã" | Chỉ thiếu 1 hàng trong bảng; chạy lại khi B xong |
| Viterbi (B) → C | Nếu C làm HMM highlight để so với CRF | C làm từ điển + CRF trước; HMM highlight để cuối |

**Một bẫy cần tránh:** B **không** dùng biến thể do bộ sinh của A tạo ra để train mô hình kênh. Nếu dùng, bộ giải mã sẽ học đúng các luật dùng để chấm nó, và kết quả RQ2 sẽ bị đẩy lên ảo. B train chỉ trên ViLexNorm. Phần này nên ghi vào báo cáo như một quyết định phương pháp.

---

## 4. Hai mốc ghép

| Mốc | Điều kiện đạt |
|---|---|
| **Ghép 1** (khoảng giữa kỳ làm) | `pytest` xanh; app chạy end-to-end với bản thật của C và bản giả của B; có bảng tập sạch |
| **Ghép 2** (trước khi viết báo cáo) | Mọi bản giả đã thay bằng bản thật; `experiments/run.py` sinh đủ JSON; số trong báo cáo lấy thẳng từ JSON |

Ngoài 2 mốc này, mỗi người làm trên nhánh git của mình, merge vào `main` khi test của mình xanh. Có thêm **test hợp đồng** (`tests/test_contracts.py`): gọi từng hàm với câu mẫu, kiểm tra kiểu trả về và offset. Ai làm vỡ hợp đồng thì CI báo ngay.

---

## 5. Lưu ý về điểm

- Slide quy định: thành viên **không thuyết trình thì mất điểm trình bày**. Cả 3 đều phải thuyết trình: A mở đầu (vấn đề, dữ liệu, RQ3), B phần giải mã, C phần phân loại và kết quả.
- B và C mỗi người tự viết nháp mục phương pháp của mình, tránh dồn hết lên A.
- Nếu giảng viên yêu cầu có phân tích cú pháp: notebook CKY/Chu–Liu–Edmonds giao cho **C** (phần của C dùng nhiều thư viện hơn nên nhẹ hơn B).
