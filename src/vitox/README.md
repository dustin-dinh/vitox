# src/vitox/

| File / thư mục | Nội dung | Phụ trách |
|---|---|---|
| `contracts.py` | Hợp đồng giao diện — chỉ sửa khi cả 3 đồng ý | A (soạn), cả nhóm duyệt |
| `stubs.py` | Ba hàm giả decode/classify/tag và re-export perturb thật A5 | A |
| `pipeline.py` | `analyze(text)`: decode → predict → tag, JSON và span về câu nhập | A |
| `evasion/` | Bộ sinh biến thể né kiểm duyệt | A |
| `decode/` | N-gram LM, mô hình kênh, HMM/Viterbi | B |
| `data/` | `load_split` | C |
| `classify/` | Lọc từ khóa, NB, LR, FFNN, W2V/FastText | C |
| `spans/` | BIO, CRF highlight | C |

Quy tắc: chỉ sửa trong thư mục của mình.
