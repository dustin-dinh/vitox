"""A13: display A12 tables and pre-generated plots."""

import streamlit as st

from vitox import reporting, results_view

st.title("ViTox · Kết quả")
st.caption("Bảng và biểu đồ A12: mức tụt theo kiểu né, mức hồi phục sau giải mã.")

left, right = st.columns(2)
with left:
    mode = st.selectbox(
        "Nguồn kết quả",
        ["real", "demo"],
        format_func=lambda value: "Thực nghiệm" if value == "real" else "Minh họa A2 (JSON giả)",
        key="results_mode",
    )
with right:
    metric = st.selectbox("Metric", reporting.METRICS, key="results_metric")

if mode == "demo":
    st.warning("MINH HỌA A2 — JSON giả, không dùng làm kết quả thực nghiệm hoặc kết luận hiệu quả.")

try:
    report = results_view.load_report(mode, metric)
except results_view.ReportUnavailable as exc:
    st.warning(str(exc))
    st.info("Tạo lại báo cáo bằng lệnh dưới đây từ thư mục gốc repo, rồi tải lại trang.")
    st.code(results_view.report_command(mode, metric), language="powershell")
    st.stop()

summary = report.summary
groups = summary["cohorts"]
st.caption("Đã đối chiếu SHA-256 của manifest, bảng, hình, mã A12 và JSON nguồn hiện tại.")
if not groups:
    st.info("Chưa có bản ghi phù hợp. Không có kết quả để kết luận ở chế độ và metric này.")
    if mode == "real":
        st.caption(
            "Có thể chọn Minh họa A2 để xem giao diện với JSON giả, hoặc bổ sung kết quả thật."
        )
    st.code(results_view.report_command(mode, metric), language="powershell")
else:
    labels = {
        group["id"]: (
            f"{group['cohort']['exp']} / {group['cohort']['model']} · "
            f"{group['cohort']['dataset']}/{group['cohort']['split']} · "
            f"seed {group['cohort']['seed']} · {group['id']}"
        )
        for group in groups
    }
    selected = st.selectbox(
        "Nhóm trong bảng",
        ["all", *labels],
        format_func=lambda value: "Tất cả nhóm" if value == "all" else labels[value],
        key=f"results_cohort_{mode}_{metric}",
    )
    st.subheader("So sánh theo kiểu né")
    st.dataframe(
        results_view.table_rows(summary, None if selected == "all" else selected),
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "F1 theo %; tụt/tăng theo điểm phần trăm. N/A là thiếu điểm hoặc tỷ lệ không xác định, "
        "không phải 0. Các seed, cấu hình và bộ dữ liệu được giữ thành nhóm riêng."
    )
    with st.expander("Cấu hình và nguồn của nhóm"):
        st.json(
            {
                group["id"]: group["cohort"]
                for group in groups
                if selected == "all" or group["id"] == selected
            }
        )

st.subheader("Biểu đồ tổng hợp A12")
st.caption(
    "Hai hình bao gồm tất cả nhóm của chế độ và metric đã chọn; bộ lọc nhóm chỉ áp dụng cho bảng."
)
for measure, caption in (
    ("drop", "Mức tụt = F1 sạch − F1 bị né (điểm phần trăm)."),
    ("recovery", "Hồi phục = (F1 phòng thủ − F1 bị né) / (F1 sạch − F1 bị né), theo %."),
):
    path = f"report/figures/{report.stem}__{measure}.png"
    st.image(report.assets[path], caption=caption, width="stretch")

with st.expander("Cách đọc kết quả"):
    st.write(
        "Tăng sau giải mã = F1 phòng thủ − F1 bị né. Mẫu số hồi phục gần 0 "
        "(|mức tụt| ≤ 1e-12) hoặc thiếu điểm thì trả N/A. Giữ nguyên số âm và tỷ lệ vượt 100%. "
        "negative_drop/† nghĩa là F1 bị né cao hơn F1 sạch; tỷ lệ này không biểu thị phục hồi "
        "một mức suy giảm dương. missing_record là thiếu bản ghi, null_score là bản ghi chưa có điểm."
    )

st.subheader("Tải báo cáo A12")
st.caption(
    "Các tệp tải xuống chứa toàn bộ nhóm trong chế độ và metric đã chọn, theo đơn vị gốc A12."
)
for column, extension, mime in zip(
    st.columns(3),
    ("md", "csv", "json"),
    ("text/markdown", "text/csv", "application/json"),
    strict=True,
):
    with column:
        st.download_button(
            extension.upper(),
            report.assets[f"report/tables/{report.stem}.{extension}"],
            file_name=f"{report.stem}.{extension}",
            mime=mime,
            key=f"results_download_{extension}",
        )
