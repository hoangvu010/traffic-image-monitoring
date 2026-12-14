
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# Thu muc chua app.py, Excel va anh JPG
FOLDER = Path(__file__).resolve().parent
EXCEL_FILE = FOLDER / "data_analysis.xlsx"

st.set_page_config(
    page_title="Giam sat chat luong anh giao thong",
    page_icon="📷",
    layout="wide"
)

st.title("Giam sat chat luong anh giao thong ban dem")
st.caption("Du lieu camera ESP32-S3-CAM va cam bien BH1750")

# Doc du lieu da phan tich
if not EXCEL_FILE.exists():
    st.error(f"Khong tim thay file: {EXCEL_FILE.name}")
    st.info("Hay dat data_analysis.xlsx cung thu muc voi app.py.")
    st.stop()

df = pd.read_excel(EXCEL_FILE)
df.columns = [str(c).strip().lower() for c in df.columns]

# Chuan hoa ten cot anh
if "image_file" in df.columns and "image" not in df.columns:
    df = df.rename(columns={"image_file": "image"})

required = ["frame_id", "timestamp", "lux", "image"]
missing = [c for c in required if c not in df.columns]

if missing:
    st.error(f"Thieu cot trong Excel: {missing}")
    st.stop()

df["image"] = df["image"].astype(str).str.strip().str.replace(
    r"^/", "", regex=True
)
df["lux"] = pd.to_numeric(df["lux"], errors="coerce")
df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

# Cac chi so anh
metrics = [
    "mean_luminance",
    "dark_ratio",
    "saturation_ratio",
    "contrast",
    "blur"
]

for col in metrics:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

# Chon phien thu nghiem
st.sidebar.header("Dieu khien")
st.sidebar.write("Chon frame de xem lai anh va du lieu.")

sessions = ["Tat ca du lieu"]
if "session" in df.columns:
    sessions += sorted(df["session"].dropna().astype(str).unique().tolist())

session = st.sidebar.selectbox("Phien thu nghiem", sessions)

if session != "Tat ca du lieu" and "session" in df.columns:
    view_df = df[df["session"].astype(str) == session].copy()
else:
    view_df = df.copy()

if view_df.empty:
    st.warning("Phien nay chua co du lieu.")
    st.stop()

# Chon frame
options = view_df.index.tolist()
selected_index = st.sidebar.selectbox(
    "Frame",
    options,
    format_func=lambda i: (
        f"{view_df.loc[i, 'frame_id']} - "
        f"{view_df.loc[i, 'image']}"
    )
)
row = view_df.loc[selected_index]

left, right = st.columns([1.2, 1])

with left:
    st.subheader("Anh camera")
    image_path = FOLDER / row["image"]

    if image_path.exists():
        st.image(str(image_path), caption=row["image"], width="stretch")
    else:
        st.warning(f"Khong tim thay anh: {row['image']}")

    st.write(f"**Frame:** {row['frame_id']}")
    st.write(f"**Timestamp:** {row['timestamp']}")

with right:
    st.subheader("Thong so ghi nhan")

    lux = row["lux"]
    st.metric(
        "Do roi cam bien BH1750",
        f"{lux:.2f} lux" if pd.notna(lux) else "Chua co du lieu"
    )

    labels = {
        "mean_luminance": "Mean luminance",
        "dark_ratio": "Dark ratio",
        "saturation_ratio": "Saturation ratio",
        "contrast": "Contrast",
        "blur": "Blur"
    }

    for col, label in labels.items():
        if col in view_df.columns:
            value = row[col]
            text = f"{value:.4f}" if pd.notna(value) else "Chua co"
            st.metric(label, text)

st.divider()
st.subheader("Bang du lieu")

display_cols = [
    c for c in [
        "frame_id", "timestamp", "lux", "image",
        "mean_luminance", "dark_ratio",
        "saturation_ratio", "contrast", "blur"
    ] if c in view_df.columns
]
st.dataframe(
    view_df[display_cols],
    width="stretch",
    hide_index=True
)

st.divider()
st.subheader("Bieu do lux theo thoi gian")

lux_df = view_df.dropna(subset=["timestamp", "lux"]).sort_values("timestamp")
if not lux_df.empty:
    fig_lux = px.line(
        lux_df,
        x="timestamp",
        y="lux",
        markers=True,
        title="Do roi theo thoi gian"
    )
    st.plotly_chart(fig_lux, width="stretch")
else:
    st.info("Chua co du lieu lux va timestamp hop le.")

st.subheader("Bieu do cac chi so chat luong anh")

available_metrics = [c for c in metrics if c in view_df.columns]
selected_metrics = st.multiselect(
    "Chon chi so muon hien thi",
    available_metrics,
    default=[
        c for c in ["mean_luminance", "dark_ratio", "contrast"]
        if c in available_metrics
    ]
)

for metric in selected_metrics:
    chart_df = view_df.dropna(subset=["timestamp", metric]).sort_values(
        "timestamp"
    )
    if not chart_df.empty:
        fig = px.line(
            chart_df,
            x="timestamp",
            y=metric,
            markers=True,
            title=labels[metric]
        )
        st.plotly_chart(fig, width="stretch")

st.caption(
    "Anh va chi so duoc doc tu cac file da luu tren PC. "
    "Demo nay chua phai live stream truc tiep tu ESP32."
)
