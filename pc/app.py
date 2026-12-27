from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

FOLDER = Path(__file__).resolve().parent
EXCEL_FILE = FOLDER / "data_analysis.xlsx"
START_PHOTO, END_PHOTO = 1250, 1321
SAMPLE_SECONDS = 10
GAP_SECONDS = 2 * SAMPLE_SECONDS

st.set_page_config(page_title="Giám sát chất lượng ảnh giao thông",
                   page_icon="📷", layout="wide")
st.title("Giám sát chất lượng ảnh giao thông ban đêm")
st.caption("ESP32-S3-CAM · BH1750 · Phiên F1250–F1321")

if not EXCEL_FILE.exists():
    st.error("Không tìm thấy data_analysis.xlsx.")
    st.stop()

df = pd.read_excel(EXCEL_FILE)
df.columns = [str(c).strip().lower() for c in df.columns]
metrics = {
    "mean_luminance": "Mức xám trung bình",
    "dark_ratio": "Pixel tối (%)",
    "saturation_ratio": "Bão hòa màu (%)",
    "overexposed_ratio": "Pixel gần trắng (%)",
    "contrast": "Độ tương phản",
    "blur": "Phương sai Laplacian"
}
required = ["frame_id", "timestamp", "lux", "image", *metrics]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error(f"Thiếu cột: {missing}")
    st.stop()

df["image"] = df["image"].astype(str).str.strip().str.lstrip("/")
number = pd.to_numeric(df["image"].str.extract(r"photo(\d+)",
                       expand=False), errors="coerce")
df = df[number.between(START_PHOTO, END_PHOTO)].copy()
df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
ratios = ["dark_ratio", "saturation_ratio", "overexposed_ratio"]
for col in ["lux", *metrics]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
    if col in ratios:
        df[col] *= 100
df = df.sort_values("timestamp").reset_index(drop=True)
if df.empty:
    st.warning("Không có dữ liệu trong phiên.")
    st.stop()

st.sidebar.header("Điều khiển")
st.sidebar.write(f"Số bản ghi: {len(df)}")
index = st.sidebar.selectbox("Chọn frame", df.index.tolist(),
    format_func=lambda i: f"{df.loc[i, 'frame_id']} – {df.loc[i, 'image']}")
row = df.loc[index]

left, right = st.columns([1, 1.2])
with left:
    st.subheader("Ảnh camera")
    image_path = FOLDER / row["image"]
    if image_path.exists():
        st.image(str(image_path), caption=row["image"], width=400)
    else:
        st.warning(f"Không tìm thấy ảnh: {row['image']}")
    st.write(f"**Frame:** {row['frame_id']}")
    st.write(f"**Thời gian:** {row['timestamp']}")
with right:
    st.subheader("Thông số ghi nhận")
    lux = row["lux"]
    st.metric("Độ rọi BH1750", f"{lux:.2f} lux")
    cols = st.columns(2)
    for i, (col, label) in enumerate(metrics.items()):
        val = row[col]
        suffix = "%" if col in ratios else ""
        cols[i % 2].metric(label, f"{val:.2f}{suffix}"
                            if pd.notna(val) else "Không có")

st.divider()
st.subheader("Bảng dữ liệu")
table_labels = {
    "frame_id": "Frame", "timestamp": "Thời gian", "lux": "Lux",
    "image": "Ảnh", "mean_luminance": "Mean",
    "dark_ratio": "Tối (%)", "saturation_ratio": "Bão hòa (%)",
    "overexposed_ratio": "Gần trắng (%)",
    "contrast": "Contrast", "blur": "Blur"
}
display = df[required].rename(columns=table_labels)
st.dataframe(display, width="stretch", height=220, hide_index=True)
st.download_button("Xuất CSV", display.to_csv(index=False).encode("utf-8-sig"),
                   "ket_qua_phan_tich.csv", "text/csv")

st.subheader("Độ rọi theo thời gian")
lux_df = df.dropna(subset=["timestamp", "lux"]).copy()
# Tách đường khi khoảng cách mẫu vượt 2 chu kỳ cấu hình.
lux_df["segment"] = (lux_df["timestamp"].diff().dt.total_seconds()
                     > GAP_SECONDS).cumsum()
fig = px.line(lux_df, x="timestamp", y="lux", line_group="segment",
              markers=True, labels={"timestamp": "Thời gian", "lux": "Độ rọi (lux)"})
fig.update_layout(height=290, margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig, width="stretch")
st.caption("Ngắt đường nối khi khoảng cách giữa hai mẫu vượt 20 giây.")

st.subheader("Chỉ số chất lượng ảnh theo độ rọi")
selected = st.multiselect("Chọn chỉ số", list(metrics),
                          default=["overexposed_ratio"],
                          format_func=lambda c: metrics[c])
for col in selected:
    values = df.dropna(subset=["lux", col])
    fig = px.scatter(values, x="lux", y=col, hover_data=["frame_id"],
                     labels={"lux": "Độ rọi (lux)", col: metrics[col]})
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")
st.caption("Phân tích ngoại tuyến từ JPEG và CSV đã lưu trên PC.")
