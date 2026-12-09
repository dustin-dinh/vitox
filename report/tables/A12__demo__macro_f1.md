# A12 — MINH HỌA A2, KHÔNG DÙNG LÀM KẾT QUẢ THỰC NGHIỆM

Metric: `macro_f1`. Các F1 hiển thị theo %, chênh lệch theo điểm phần trăm; tỷ lệ hồi phục theo %.
Không trộn JSON giả với JSON thật; không tự lấy lần chạy mới nhất hoặc trung bình các seed/cấu hình.

## X1 / stub_classifier — vihsd, dev, seed 42

Nhóm `62e99ef45fbe`; commit `mock`; cùng params và evaluation manifest.
Params: `{}`.

| Kiểu né | Sạch (%) | Bị né (%) | Phòng thủ (%) | Tụt (điểm %) | Tăng sau giải mã (điểm %) | Hồi phục (%) | Trạng thái |
|---|---:|---:|---:|---:|---:|---:|---|
| Chèn ký tự | 80.00 | N/A | N/A | N/A | N/A | N/A | evaded:missing_record;defended:missing_record |
| Bỏ dấu | 80.00 | 50.00 | 70.00 | 30.00 | 20.00 | 66.67 | complete |
| Teencode | 80.00 | N/A | N/A | N/A | N/A | N/A | evaded:missing_record;defended:missing_record |
| Tách/dính | 80.00 | N/A | N/A | N/A | N/A | N/A | evaded:missing_record;defended:missing_record |
| Lặp chữ | 80.00 | N/A | N/A | N/A | N/A | N/A | evaded:missing_record;defended:missing_record |
| Leet/che chữ | 80.00 | N/A | N/A | N/A | N/A | N/A | evaded:missing_record;defended:missing_record |
| Trộn | 80.00 | N/A | N/A | N/A | N/A | N/A | evaded:missing_record;defended:missing_record |

## Cách đọc và nguồn

- Mức tụt = F1 sạch − F1 bị né; tăng sau giải mã = F1 phòng thủ − F1 bị né.
- Hồi phục = tăng / mức tụt. Mẫu số gần 0 trả null/N/A; không chia cho 0. Không cắt số âm hoặc tỷ lệ vượt 100%.
- Nếu mức tụt âm, F1 bị né cao hơn sạch; tỷ lệ theo công thức không được diễn giải như đã phục hồi một mức suy giảm dương.
- N/A không phải 0: thiếu điều kiện/null score đều được giữ cùng trạng thái và tên file nguồn trong CSV/JSON.
- Tầng/trọng số né chưa có JSON không được bịa kết quả. Khác model/dataset/split/seed/params/commit/fingerprint/manifest tạo nhóm riêng.

| File JSON đã đọc | Trạng thái | SHA-256 |
|---|---|---|
| A3__contextual_ai_review__observed_train.json | skipped_non_experiment | `8c8d18befbdf97e4f21462220d119edea8be8c8db8e6a0225129883f0f04e85b` |
| A3__quality_review__observed_train.json | skipped_non_experiment | `851cff54091a36ddc4806804e95e9abf8473f7087689eee0d007c6bdd5a62612` |
| A5__perturb__validation.json | skipped_non_experiment | `37eec22cb7e0a142993b01eb912c1f55e9a0b6d7c604326db6370ea21d73b82b` |
| A6__contextual_ai_review__dev_50.json | skipped_non_experiment | `9cb6c59d098d4557e18de630160766ed981ead07afbe1920d300bb7670870617` |
| A7__test_set_builder__synthetic_validation.json | skipped_non_experiment | `9f88297c26acc3aaf9c0e03b630e8844d901dca59eb95f426ea3bdafb06be3ab` |
| A8__eda__vihsd_original.json | skipped_non_experiment | `2e5bdf551c9a5fddf47c6723e2ab7f65e9c92413788131a3fed599dbacf93389` |
| A9__contextual_ai_analysis__stratified_65.json | skipped_non_experiment | `449af96e3f49a41561826629d9c9d9e8d41c5dfadbade0e592fcacea645fe4d9` |
| X1__stub_classifier__clean.json | accepted | `6c429b81106a0b5462f7ba6756386e1448fa0fe694efc010a7f7384c5161aed5` |
| X1__stub_classifier__evaded_strip_diacritic.json | accepted | `c3a18d1f9a582907ee93d6dd284f82f0fbe0c0298e2383a7a845f79da33fb450` |
| X1__stub_classifier__evaded_strip_diacritic_decoded.json | accepted | `19f3756dd9a1195c679d1fd9bfa55135a8c36cc2219819e0821bb5fa33f02ee6` |

![drop](../figures/A12__demo__macro_f1__drop.svg)

![recovery](../figures/A12__demo__macro_f1__recovery.svg)
