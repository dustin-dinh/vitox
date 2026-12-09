# A8 — EDA ViHSD gốc (tạm trước C1)

Đây là mô tả train/test gốc tác giả, **chưa lọc trùng C1**, chưa có ViHOS.
Không dùng thống kê test này để chọn rate, luật, từ điển hoặc mô hình.

## Phân bố nhãn

| Nhãn | Train: số câu (tỷ lệ) | Test: số câu (tỷ lệ) |
|---|---:|---:|
| CLEAN | 19,886 (82.69%) | 5,548 (83.05%) |
| OFFENSIVE | 1,606 (6.68%) | 444 (6.65%) |
| HATE | 2,556 (10.63%) | 688 (10.30%) |

## Độ dài, không dấu và OOV

| Chỉ số | Train | Test |
|---|---:|---:|
| Số câu | 24,048 | 6,680 |
| Code point: trung bình / trung vị / p95 | 49.12 / 33.00 / 135.00 | 47.82 / 33.00 / 141.00 |
| Token chữ cái: trung bình / trung vị / p95 | 11.26 / 8.00 / 31.00 | 11.08 / 8.00 / 32.00 |
| Câu có chữ Latin nhưng không có ký tự dấu Việt / toàn bộ câu | 6.43% | 7.22% |
| Token không dấu / token Latin đủ điều kiện | 27.94% | 26.61% |
| OOV: lượt token / tổng lượt token | 0/270,674 (0.00%) | 1,138/74,043 (1.54%) |
| OOV: loại token / tổng loại token | 0/9,957 (0.00%) | 1,030/5,522 (18.65%) |

## Quy ước và giới hạn

- Token là chuỗi chữ cái Unicode liên tiếp, NFC + lowercase, giữ dấu; không phải từ tiếng Việt đã tách từ. Số, dấu câu và emoji tạo ranh giới; không lọc riêng URL hoặc tên người.
- Từ vựng gồm toàn bộ 9,957 loại token train, không ngưỡng tần suất và không thêm token test. OOV train bằng 0 theo định nghĩa, không là phép đo tổng quát hóa.
- Không dấu là mặt chữ: có chữ Latin nhưng không chứa ký tự dấu Việt (kể cả đ/Đ). Câu đúng vốn không cần dấu và từ ngoại ngữ cũng được tính; không suy ra tỷ lệ cố ý bỏ dấu. Câu không có chữ Latin đủ điều kiện được tách riêng.
- Độ dài tính trên câu NFC, theo code point và token chữ cái; không loại câu rỗng/ngoại lệ. p95 theo nearest rank. Biểu đồ ECDF giữ toàn bộ độ dài, trục x symlog.
- Chẩn đoán trùng train/test sau NFC + lowercase + gộp khoảng trắng: 792 nhóm, liên quan 857 hàng train và 809 hàng test. Đây là chẩn đoán, chưa xóa hoặc chuyển split; chưa kiểm tra ViHOS.
- Raw giữ riêng; bảng và hình chỉ chứa số tổng hợp. Khi C1 chốt, phải chạy lại trên split của nhóm và giữ kết quả gốc làm đối chiếu.

## Bốn biểu đồ

![EDA labels](../figures/A8__vihsd_original__labels.svg)

![EDA lengths](../figures/A8__vihsd_original__lengths.svg)

![EDA unmarked](../figures/A8__vihsd_original__unmarked.svg)

![EDA oov](../figures/A8__vihsd_original__oov.svg)
