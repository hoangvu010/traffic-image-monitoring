# Traffic Image Monitoring

Đồ án Thiết kế phần mềm nhúng 

Thiết bị giám sát chất lượng hình ảnh giao thông ban đêm tích hợp ESP32-S3-CAM, OV2640, BH1750, DS3231 và microSD.

## Kiến trúc
ESP32 thu ảnh JPEG, lux và timestamp, lưu JPEG/CSV trên microSD. CameraWebServer cung cấp hình ảnh qua Wi-Fi nội bộ; Blynk V7 hiển thị log qua Internet. PC phân tích dữ liệu đã lưu bằng OpenCV và Streamlit (không phải live stream).

## Firmware
Mở `firmware/ESP32S3_CameraWebServer_Blynk/ESP32S3_CameraWebServer_Blynk.ino` bằng Arduino IDE. Chọn ESP32S3 Dev Module, cấu hình flash/PSRAM phù hợp bo N16R8. Cài gói ESP32 và thư viện BH1750, RTClib, Blynk. Điền thông tin Wi-Fi, Blynk Template ID và Auth Token trong bản cục bộ; không commit thông tin thật. Blynk dùng datastream String V7 cho log. BH1750 và DS3231 dùng SDA GPIO1, SCL GPIO2, nguồn 3,3 V và GND.

## Phân tích trên PC
Trong terminal tại thư mục gốc:

```bash
cd pc
python -m pip install -r requirements.txt
python analysis.py
python -m streamlit run app.py
```

Bộ dữ liệu thực nghiệm đi kèm gồm ảnh JPEG, datasheet.xlsx và kết quả phân tích đã lưu. Chỉ số: mean luminance, dark ratio, saturation ratio (độ bão hòa màu HSV), contrast và phương sai Laplacian.

## Kết quả
thiết bị chạy liên tục 3 giờ bằng pin dự phòng; chưa có log đầy đủ để định lượng tỷ lệ lỗi trong toàn bộ thời gian này.

## Nguồn mã
Firmware phát triển từ ví dụ CameraWebServer của Arduino-ESP32: https://github.com/espressif/arduino-esp32/tree/master/libraries/ESP32/examples/Camera/CameraWebServer . Giữ nguyên các thông báo bản quyền trong mã nguồn gốc.
