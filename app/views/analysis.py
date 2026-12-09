"""A11: compare the two analysis routes on the original input."""

import streamlit as st

from vitox import app_support
from vitox.contracts import LABELS

st.title("ViTox · Phân tích")
st.caption("Nhập bình luận để xem bản giải mã và so sánh kết quả trước, sau phòng thủ.")

if "analysis_text" not in st.session_state and "comparison" in st.session_state:
    st.session_state["analysis_text"] = st.session_state["comparison"]["with_defense"]["input_text"]

with st.form("analysis_form"):
    text = st.text_area(
        "Bình luận cần phân tích",
        placeholder="Nhập một câu tiếng Việt, kể cả cách viết tắt hoặc không dấu…",
        height=140,
        key="analysis_text",
    )
    submitted = st.form_submit_button("Phân tích", type="primary", key="analyze_submit")

if submitted:
    st.session_state.pop("comparison", None)
    if not text.strip():
        st.warning("Nhập một câu trước khi phân tích.")
    else:
        try:
            with st.spinner("Đang phân tích…"):
                st.session_state["comparison"] = app_support.compare_defense(text)
        except Exception:
            st.error(
                "Chưa thể phân tích câu này. Không có kết quả mới; hãy thử lại hoặc kiểm tra bộ mô hình."
            )

comparison = st.session_state.get("comparison")
if comparison is None:
    if not submitted:
        st.info("Chọn Phân tích để xem hai kết quả trên cùng một câu.")
else:
    raw, defended = comparison["without_defense"], comparison["with_defense"]
    known_stubs = set(raw["stub_components"]) | set(defended["stub_components"])
    if known_stubs:
        names = {"decode": "giải mã", "predict_proba": "phân loại", "tag_spans": "đánh dấu đoạn"}
        shown = ", ".join(names[name] for name in names if name in known_stubs)
        st.warning(f"Đang dùng bản giả cho {shown}. Kết quả chỉ để kiểm tra luồng ghép hệ thống.")
        if "predict_proba" in known_stubs:
            st.caption(
                "Bộ phân loại giả luôn trả CLEAN = 100%; đây không phải đánh giá độ độc hại thực tế."
            )

    st.subheader("Bản giải mã")
    with st.container(border=True):
        st.text(defended["decoded_text"])
    if defended["decoded_text"] == defended["input_text"]:
        st.caption("Bản giải mã trùng câu gốc.")

    columns = st.columns(2)
    for column, title, description, result in zip(
        columns,
        ("Không phòng thủ", "Có phòng thủ"),
        ("Phân loại trực tiếp câu gốc.", "Giải mã trước khi phân loại."),
        (raw, defended),
        strict=True,
    ):
        with column:
            with st.container(border=True):
                st.subheader(title)
                st.caption(description)
                st.metric("Nhãn", result["label"])
                st.dataframe(
                    {
                        "Nhãn": list(LABELS),
                        "Xác suất (%)": [100 * result["probabilities"][label] for label in LABELS],
                    },
                    hide_index=True,
                    width="stretch",
                    column_config={"Xác suất (%)": st.column_config.NumberColumn(format="%.1f")},
                )
                st.markdown("**Đoạn được đánh dấu trên câu gốc**")
                st.html(app_support.highlight_html(result["input_text"], result["input_spans"]))
                if not result["input_spans"]:
                    st.caption("Không có đoạn được đánh dấu trong lần phân tích này.")

    st.caption(
        "Màu vàng biểu thị đoạn được bộ gán nhãn đánh dấu; không suy ra an toàn chỉ từ việc không có highlight."
    )
