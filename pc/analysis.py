
import os
import cv2
import numpy as np
import pandas as pd

# Thu muc chua data.csv va cac anh JPG
FOLDER = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(FOLDER, "data.csv")
OUTPUT_FILE = os.path.join(FOLDER, "data_analysis.xlsx")

# Doc bang du lieu goc
df = pd.read_csv(CSV_FILE)

# Chuan hoa ten cot
df.columns = [str(c).strip().lower() for c in df.columns]

# Chuan hoa ten anh de ghep du lieu
df["image"] = (
    df["image"].astype(str).str.strip().str.replace(r"^/", "", regex=True)
)

results = []

# Doc va phan tich tung anh
for filename in os.listdir(FOLDER):
    if not filename.lower().endswith((".jpg", ".jpeg", ".png")):
        continue

    path = os.path.join(FOLDER, filename)
    image = cv2.imread(path)
    if image is None:
        print("Khong doc duoc anh:", filename)
        continue

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    mean_luminance = float(np.mean(gray))
    dark_ratio = float(np.mean(gray < 50))
    saturation_ratio = float(np.mean(hsv[:, :, 1] >= 250))
    overexposed_ratio = float(np.mean(gray >= 250))
    contrast = float(np.std(gray))
    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    results.append({
        "image": filename,
        "mean_luminance": round(mean_luminance, 2),
        "dark_ratio": round(dark_ratio, 4),
        "saturation_ratio": round(saturation_ratio, 4),
        "overexposed_ratio": round(overexposed_ratio, 4),
        "contrast": round(contrast, 2),
        "blur": round(blur, 2)
    })

image_df = pd.DataFrame(results)

# Ghep chi so anh voi du lieu goc theo ten file
if not image_df.empty:
    output = df.merge(image_df, on="image", how="left")
else:
    output = df.copy()
    for col in [
        "mean_luminance", "dark_ratio", "saturation_ratio",
        "overexposed_ratio", "contrast", "blur"
    ]:
        output[col] = np.nan

# Xuat Excel
output.to_excel(OUTPUT_FILE, index=False)

print("So dong du lieu goc:", len(df))
print("So anh da phan tich:", len(image_df))
print("Da luu ket qua:", OUTPUT_FILE)
print("Hoan tat!")
