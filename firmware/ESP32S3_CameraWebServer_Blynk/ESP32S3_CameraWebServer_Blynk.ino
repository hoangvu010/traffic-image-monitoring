#define BLYNK_TEMPLATE_ID "YOUR_TEMPLATE_ID"
#define BLYNK_TEMPLATE_NAME "Traffic Image Monitoring"
#define BLYNK_AUTH_TOKEN "PASTE_NEW_TOKEN_HERE"

#include <Arduino.h>
#include "esp_camera.h"
#include <WiFi.h>
#include <BlynkSimpleEsp32.h>
#include <Wire.h>
#include <BH1750.h>
#include <RTClib.h>
#include "FS.h"
#include "SD_MMC.h"
#include "board_config.h"

BH1750 lightMeter;
RTC_DS3231 rtc;

const char *ssid = "YOUR_WIFI_NAME"; 
const char *password = "YOUR_WIFI_PASSWORD";

void startCameraServer();
void setupLedFlash();

// Mirror application logs to Serial and a bounded Blynk message.
String pendingLog;
String startupLog;
bool serverStarted = false;
bool cameraReady = false;
unsigned long lastSample = 0;
unsigned long lastConnectAttempt = 0;
bool firstSample = true;

class LogMirror : public Print {
public:
  using Print::write;
  size_t write(uint8_t c) override {
    Serial.write(c);
    if (pendingLog.length() < 700) pendingLog += (char)c;
    return 1;
  }
} Log;

void publishLog() {
  if (Blynk.connected() && pendingLog.length()) {
    Blynk.virtualWrite(V7, pendingLog);
  }
  pendingLog = "";
}

BLYNK_CONNECTED() {
  if (startupLog.length()) Blynk.virtualWrite(V7, startupLog);
}

// Số ảnh tiếp theo
int photoNumber = 1;


// =====================================================
// Tìm số ảnh tiếp theo trên SD
// =====================================================
void findNextPhotoNumber() {

  while (true) {

    char filename[30];
    sprintf(filename, "/photo%04d.jpg", photoNumber);

    if (!SD_MMC.exists(filename)) {
      break;
    }

    photoNumber++;
  }

  Log.print("Next photo number: ");
  Log.println(photoNumber);
}


// =====================================================
// SETUP
// =====================================================
void setup() {

  Serial.begin(115200);
  Serial.setDebugOutput(true);
  Log.println();

  // ================= I2C =================
  Wire.begin(1, 2);

  // ================= BH1750 =================
  if (lightMeter.begin()) {
    Log.println("BH1750 OK");
  } else {
    Log.println("BH1750 ERROR");
  }

  // ================= DS3231 =================
  if (!rtc.begin()) {
  Log.println("DS3231 ERROR");
} else {
  Log.println("DS3231 OK");
  if (rtc.lostPower()) {
    Log.println("RTC lost power, setting time...");
    rtc.adjust(DateTime(F(__DATE__), F(__TIME__)));
  }
}


  // ================= SD CARD =================
  if (!SD_MMC.setPins(39, 38, 40)) {

    Log.println("SD_MMC setPins ERROR");

  }
  else if (!SD_MMC.begin("/sdcard", true)) {

    Log.println("SD Card Mount Failed");

  }
  else {

    Log.println("SD Card OK!");

    // Không xóa CSV cũ khi khởi động lại.
    const bool csvExists = SD_MMC.exists("/data.csv");
    File file = SD_MMC.open("/data.csv", csvExists ? FILE_APPEND : FILE_WRITE);
    if (file) {
      bool ok = true;
      if (file.size() == 0) {
        ok = file.println("frame_id,timestamp,lux,image") > 0;
      }
      file.close();
      Log.println(ok ? "CSV file ready" : "CSV header write failed");
    } else {
      Log.println("Cannot open data.csv");
    }

    // Tìm số ảnh tiếp theo
    findNextPhotoNumber();
  }


  // ================= CAMERA =================

  camera_config_t config;

  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;

  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;

  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;

  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;

  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;

  config.xclk_freq_hz = 20000000;

  config.frame_size = FRAMESIZE_UXGA;
  config.pixel_format = PIXFORMAT_JPEG;

  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  config.fb_location = CAMERA_FB_IN_PSRAM;

  config.jpeg_quality = 12;
  config.fb_count = 1;


  if (config.pixel_format == PIXFORMAT_JPEG) {

    if (psramFound()) {

      config.jpeg_quality = 10;
      config.fb_count = 2;
      config.grab_mode = CAMERA_GRAB_LATEST;

    }
    else {

      config.frame_size = FRAMESIZE_SVGA;
      config.fb_location = CAMERA_FB_IN_DRAM;

    }

  }
  else {

    config.frame_size = FRAMESIZE_240X240;

#if CONFIG_IDF_TARGET_ESP32S3
    config.fb_count = 2;
#endif

  }


#if defined(CAMERA_MODEL_ESP_EYE)

  pinMode(13, INPUT_PULLUP);
  pinMode(14, INPUT_PULLUP);

#endif


  // ================= CAMERA INIT =================

  esp_err_t err = esp_camera_init(&config);

  if (err != ESP_OK) {

    Log.printf("Camera init failed with error 0x%x", err);
  } else {
    cameraReady = true;

  sensor_t *s = esp_camera_sensor_get();


  if (s->id.PID == OV3660_PID) {

    s->set_vflip(s, 1);
    s->set_brightness(s, 1);
    s->set_saturation(s, -2);

  }


  if (config.pixel_format == PIXFORMAT_JPEG) {

    s->set_framesize(s, FRAMESIZE_QVGA);

  }


#if defined(CAMERA_MODEL_M5STACK_WIDE) || defined(CAMERA_MODEL_M5STACK_ESP32CAM)

  s->set_vflip(s, 1);
  s->set_hmirror(s, 1);

#endif


#if defined(CAMERA_MODEL_ESP32S3_EYE)

  s->set_vflip(s, 1);

#endif


#if defined(LED_GPIO_NUM)

  setupLedFlash();

#endif


  } // camera initialized

  // ================= WIFI =================

  WiFi.begin(ssid, password);

  WiFi.setSleep(false);

  Log.print("WiFi connecting");

  const unsigned long wifiStart = millis();
  const unsigned long wifiTimeout = 15000UL;
  while (WiFi.status() != WL_CONNECTED && millis() - wifiStart < wifiTimeout) {
    delay(500);
    Log.print(".");
  }
  Log.println();
  if (WiFi.status() == WL_CONNECTED) {
    Log.println("WiFi connected");
    if (cameraReady) { startCameraServer(); serverStarted = true; }
    Log.print(cameraReady ? "Camera Ready! Use 'http://" : "Camera unavailable; IP: ");
    Log.print(WiFi.localIP());
    Log.println("' to connect");
  } else {
    Log.println("WiFi timeout - offline capture continues");
  }

  Blynk.config(BLYNK_AUTH_TOKEN);
  startupLog = pendingLog;
  pendingLog = "";
}


// =====================================================
// LOOP
// =====================================================

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    if (cameraReady && !serverStarted) {
      startCameraServer();
      serverStarted = true;
    }
    if (!Blynk.connected() && (lastConnectAttempt == 0 || millis() - lastConnectAttempt >= 30000UL)) {
      lastConnectAttempt = millis();
      Blynk.connect(500);
    }
    if (Blynk.connected()) Blynk.run();
  }
  if (!firstSample && millis() - lastSample < 10000UL) {
    delay(5);
    return;
  }
  firstSample = false;
  lastSample = millis();
  pendingLog = "";


  // ================= ĐỌC ÁNH SÁNG =================

  float lux = lightMeter.readLightLevel();

  Log.print("Light: ");
  Log.print(lux);
  Log.println(" lux");


  // ================= ĐỌC THỜI GIAN =================

  DateTime now = rtc.now();

  Log.print("Time: ");

  if (now.day() < 10) Log.print("0");
  Log.print(now.day());
  Log.print("/");

  if (now.month() < 10) Log.print("0");
  Log.print(now.month());
  Log.print("/");

  Log.print(now.year());
  Log.print(" ");

  if (now.hour() < 10) Log.print("0");
  Log.print(now.hour());
  Log.print(":");

  if (now.minute() < 10) Log.print("0");
  Log.print(now.minute());
  Log.print(":");

  if (now.second() < 10) Log.print("0");
  Log.println(now.second());


  // =================================================
  // CHỤP ẢNH
  // =================================================

  camera_fb_t *fb = cameraReady ? esp_camera_fb_get() : nullptr;

  if (fb) {

    char filename[30];

    sprintf(filename, "/photo%04d.jpg", photoNumber);

    File imageFile = SD_MMC.open(filename, FILE_WRITE);

    if (imageFile) {

      imageFile.write(fb->buf, fb->len);

      imageFile.close();

      Log.print("Photo saved: ");
      Log.println(filename);


      // =================================================
      // GHI THÔNG TIN VÀO CSV
      // =================================================

      File file = SD_MMC.open("/data.csv", FILE_APPEND);

      if (file) {

        file.printf(
          "F%04d,%04d-%02d-%02d %02d:%02d:%02d,%.2f,%s\n",
          photoNumber,
          now.year(),
          now.month(),
          now.day(),
          now.hour(),
          now.minute(),
          now.second(),
          lux,
          filename + 1
        );

        file.close();

        Log.println("SD: Data saved");

      }
      else {

        Log.println("SD: Cannot open data.csv");

      }


      // Sang số ảnh tiếp theo
      photoNumber++;

    }
    else {

      Log.println("Cannot open image file");

    }

    // Trả buffer camera
    esp_camera_fb_return(fb);

  }
  else {

    Log.println("Camera capture failed");

  }


  // Chụp 1 ảnh mỗi 10 giây
  publishLog();
}