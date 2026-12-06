# src/vitox/

| File / thư mục | Nội dung | Phụ trách |
|---|---|---|
| `contracts.py` | Hợp đồng giao diện — chỉ sửa khi cả 3 đồng ý | A (soạn), cả nhóm duyệt |
| `stubs.py` | Bản giả của 4 hàm để làm song song | A |
| `pipeline.py` | `analyze(text)`: decode → predict → tag | A |
| `evasion/` | Bộ sinh biến thể né kiểm duyệt | A |
| `decode/` | N-gram LM, mô hình kênh, HMM/Viterbi | B |
| `data/` | `load_split` | C |
| `classify/` | Lọc từ khóa, NB, LR, FFNN, W2V/FastText | C |
| `spans/` | BIO, CRF highlight | C |

Quy tắc: chỉ sửa trong thư mục của mình.
