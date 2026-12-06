# decode/ — B

Giải mã câu bị né bằng kênh nhiễu:

- `lm.py` — N-gram LM tự cài (MLE, add-k, interpolation, Kneser–Ney), perplexity
- `candidates.py` — sinh ứng viên chữ gốc
- `channel.py` — P(chữ gõ | chữ gốc), học trên ViLexNorm
- `viterbi.py` — HMM + Viterbi (numpy, log-space)

Hàm hợp đồng: `decode(text) -> Decoded`. Chỉ học trên ViLexNorm, **không** học từ biến thể của `evasion/`.

Bước liên quan: B1–B15.
