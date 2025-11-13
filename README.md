# 🧠 ESP32 + YOLO-based 3D Print Failure Detection

This project provides a complete **end-to-end real-time monitoring system** for 3D printers using an **ESP32-CAM** (or ESP32 + USB camera) as the video source and a **YOLO-based inference script** running on a PC or laptop. The system can automatically detect print failures (e.g., *spaghetti* or *warping*) and send real-time alerts via **Telegram**, while also saving annotated video sessions locally.

---

## 🚀 Features

* Real-time video streaming from ESP32-CAM over Wi-Fi
* YOLOv8 inference for detecting print failures (supports multiple classes)
* Live overlay on laptop display with bounding boxes & detection info
* Automatic alerting via **Telegram bot** with snapshot attachment
* Saves every session as timestamped `.mp4` video locally
* Configurable parameters (thresholds, cooldowns, class IDs)
* Compatible with **GPU (CUDA)** or **CPU-only** systems

---

## 🧩 Folder Structure

```
├── ESP32-CAM_video.in          # Arduino sketch for ESP32-CAM video stream
├── Inference.py                # Python inference + alert script
├── videos                      # Automatically recorded session videos
└── README.md                   # This documentation
```

---

## 🧰 Requirements

### Hardware

* ESP32-CAM **or** ESP32 with USB webcam
* 3D printer (for monitoring)
* PC/Laptop with:

  * NVIDIA GPU (recommended) or CPU
  * Python 3.8–3.11

### Software / Libraries

```bash
pip install ultralytics opencv-python torch requests numpy
```

For GPU acceleration:

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

---

## ⚙️ ESP32-CAM Setup

1. **Install ESP32 board support** in Arduino IDE:

   * File → Preferences → Add URL:

     ```
     https://dl.espressif.com/dl/package_esp32_index.json
     ```
   * Tools → Board Manager → Install **ESP32 by Espressif Systems**

2. **Open and flash** `esp32_cam.ino`:

   * Update Wi-Fi credentials:

     ```cpp
     const char* ssid = "YOUR_WIFI_SSID";
     const char* password = "YOUR_WIFI_PASSWORD";
     ```
   * Select **AI Thinker ESP32-CAM** as board
   * Upload the sketch

3. Open Serial Monitor → copy the **stream URL** shown (e.g., `http://192.168.x.x:81/stream`)

---

## 💻 Python Inference Script

1. Update configuration in `esp32_inference.py`:

   ```python
   MODEL_PATH  = r"C:\path\to\best.pt"
   STREAM_URL  = "http://192.168.x.x:81/stream"
   TARGET_CLASS = [0, 1]    # 'Spaghetti' and 'Warping'
   ```

2. (Optional) Configure **Telegram alerts**:

   ```bash
   export TELEGRAM_BOT_TOKEN=your_bot_token
   export TELEGRAM_CHAT_ID=your_chat_id
   ```

3. Run the inference:

   ```bash
   python esp32_inference.py
   ```

4. Press **Q** to stop — a video will be saved in `/videos/`.

---

## 🔔 Telegram Alerts Example

When a failure is detected, a message like this is sent automatically:

> ⚠️ 3D print failure detected at 2025-11-03_22:15:34 (confirmed 8/8 frames)

The Telegram bot also sends a snapshot image from the print feed.

---

## 🧠 Model Training Notes

* Dataset created using **Roboflow**
* Classes used:

  * `0: warping`
  * `1: spaghetti`
* Model trained with YOLOv8 on images of 416×416 resolution.

If you want to fine-tune or retrain:

```bash
from ultralytics import YOLO
model = YOLO('yolov8n.pt')
model.train(data='dataset.yaml', epochs=100, imgsz=416)
```
