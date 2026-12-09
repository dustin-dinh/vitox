# A8 — EDA dữ liệu

## Kết quả hiện có

Mở [01_vihsd_original.ipynb](01_vihsd_original.ipynb). Notebook đã chạy bằng kernel
`.venv`, lưu số tổng hợp và bốn hình; không chứa bình luận gốc hoặc danh sách OOV.

**Phạm vi tạm:** train/test gốc ViHSD trong ZIP tác giả đã dùng ở A3, revision
`826ef5efdda8f397e8b76b1ac26e05edda20ded6`. C1 chưa có, nên chưa lọc trùng/chốt
split của nhóm và chưa có ViHOS. Không gọi đây là EDA cuối của C1 hoặc kết quả mô hình.
Lần đọc test này phục vụ yêu cầu EDA mô tả, không dùng để sửa rate, luật hay tham số.

| Hình | Nội dung | Tệp cho báo cáo |
|---|---|---|
| 1 | Nhãn CLEAN/OFFENSIVE/HATE: số câu và tỷ lệ riêng từng split | [PNG](../../report/figures/A8__vihsd_original__labels.png), [SVG](../../report/figures/A8__vihsd_original__labels.svg) |
| 2 | Độ dài code point và token chữ cái: ECDF, không cắt ngoại lệ | [PNG](../../report/figures/A8__vihsd_original__lengths.png), [SVG](../../report/figures/A8__vihsd_original__lengths.svg) |
| 3 | Không dấu theo mặt chữ ở cấp câu và token | [PNG](../../report/figures/A8__vihsd_original__unmarked.png), [SVG](../../report/figures/A8__vihsd_original__unmarked.svg) |
| 4 | OOV theo lượt và loại token, từ vựng chỉ từ train | [PNG](../../report/figures/A8__vihsd_original__oov.png), [SVG](../../report/figures/A8__vihsd_original__oov.svg) |

Số liệu/bình luận phương pháp trong [bảng Markdown](../../report/tables/A8__vihsd_original.md),
hai CSV cùng tiền tố trong `report/tables/`, và
[JSON đầy đủ](../../results/A8__eda__vihsd_original.json).
Hash nguồn và từng artifact ở `data/manifests/vihsd_eda_source.json` và
`data/manifests/vihsd_eda_artifacts.json`; raw tiếp tục được Git bỏ qua.

## Chạy lại

Từ `C:\Users\JuLong\vitox`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-eda.txt
.\.venv\Scripts\python.exe notebooks/eda/run_eda.py
```

Cần có ZIP gốc tại `data/raw/vihsd/vihsd.zip` (đã tải ở A3). Nếu chưa có, đọc
[hướng dẫn nguồn A3](../../data/README.md); lệnh EDA không tự tải bộ khác hoặc tạo
split mới. Chạy module từ thư mục khác bằng `python -m vitox.eda --root <repo>`.
Notebook: chọn kernel `.venv` rồi Run All; nội dung thực thi gọi cùng module.
`requirements-eda.txt` cố định Matplotlib và ipykernel cho notebook. Matplotlib
cũng được ghim trong requirements.txt để chạy A12/kiểm thử render; ipykernel
chỉ cần khi mở notebook, không phải dependency của CI cốt lõi.

Lệnh chạy lại cập nhật đúng các artifact tiền tố `A8__vihsd_original`, không thay
raw, manifest C1 hoặc các kết quả A3/A5/A6/A7. Hash hình có thể khác giữa môi trường
render; phiên bản Python/Matplotlib và hash mã được lưu để đối chiếu.

## Định nghĩa chỉ số

- **Nhãn:** số và tỷ lệ CLEAN/OFFENSIVE/HATE, mẫu số là tất cả câu của từng split.
- **Độ dài:** code point sau NFC (khác byte/grapheme) và số chuỗi chữ cái liên tiếp.
  Giữ câu rỗng và câu dài; p95 dùng nearest rank `ceil(0.95*n)`.
- **Token/OOV:** NFC + lowercase rồi lấy các chuỗi `str.isalpha()` liên tiếp;
  số, dấu câu và emoji tạo ranh giới. Đây thường là âm tiết bề mặt, không phải từ
  tiếng Việt đã tách từ. Không xóa riêng tên/URL; từ vựng là mọi loại token train,
  không ngưỡng tần suất. OOV token = lượt token không trong vocab / tổng lượt;
  OOV type = loại không trong vocab / tổng loại. Train bằng 0 theo định nghĩa;
  không gọi đó là độ chính xác hoặc khả năng tổng quát hóa. Mẫu số rỗng trả null.
- **Không dấu:** câu có chữ Latin đủ điều kiện nhưng không chứa ký tự có dấu Việt,
  kể cả đ/Đ. Mẫu số biểu đồ cấp câu là toàn bộ câu, đồng thời tách câu không có
  chữ Latin đủ điều kiện; JSON còn báo tỷ lệ trên câu đủ điều kiện. Cấp token chỉ
  xét token gồm ASCII Latin hoặc các chữ dấu Việt. Tiếng nước ngoài và câu đúng
  vốn không cần dấu vẫn có thể được tính; không diễn giải là tỷ lệ cố ý bỏ dấu.
- **Trùng:** khóa NFC + lowercase + gộp khoảng trắng. Chỉ báo số nhóm/hàng bị trùng
  trong/cross split, không tự xóa hoặc chuyển câu. Trùng chéo ViHOS vẫn chờ C1.

Khi C1 hoàn tất, phải chạy EDA từ `load_split`/manifest của nhóm, đổi scope đầu ra
và đối chiếu lại; không sửa nhãn `c1_finalized` của các kết quả gốc cho thành true.
