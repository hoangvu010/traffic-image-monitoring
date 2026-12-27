# Dữ liệu thực nghiệm F1250–F1321

Bộ dữ liệu gồm 72 ảnh JPEG 320 × 240 và 72 bản ghi tương ứng ngày 26/12/2026.
Chạy từ thư mục này:

```powershell
python -m pip install -r requirements.txt
python analysis.py
python -m streamlit run app.py
```

- `data.csv`: nhật ký của phiên F1250–F1321, giữ timestamp gốc.
- `data_analysis.xlsx`, `data_analysis.csv`: kết quả phân tích sáu chỉ số.
- `analysis.py`, `app.py`: mã nguồn trùng với phụ lục báo cáo.
- `photo1250.jpg` đến `photo1321.jpg`: ảnh gốc.

Trong Excel và CSV phân tích, ba cột tỷ lệ pixel lưu dạng số từ 0 đến 1; Streamlit quy đổi sang %. `overexposed_ratio` là tỷ lệ pixel có mức xám ≥ 250, chỉ báo vùng gần trắng/nghi cháy sáng, không đồng nhất với độ bão hòa màu HSV.
Biểu đồ độ rọi theo thời gian ngắt đường nối khi chênh lệch giữa hai mẫu vượt 20 giây; sáu chỉ số chất lượng ảnh được biểu diễn theo lux.

Mã nguồn dự án: https://github.com/hoangvu010/traffic-image-monitoring
