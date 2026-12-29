# AI-Based Hybrid Driver Drowsiness and Safety Monitoring System

A real-time hybrid AI + IoT driver safety system that monitors drowsiness, head distraction, face absence, abnormal heart rate, and alcohol presence. It pairs a Python computer-vision HUD dashboard (OpenCV + MediaPipe Face Mesh) with an ESP32 sensor unit and Twilio WhatsApp emergency alerts.

## Features

- **Real-Time Drowsiness Detection:** Computes Eye Aspect Ratio (EAR) from MediaPipe Face Mesh eye landmarks (`EAR_THRESHOLD = 0.25`, `DROWSY_FRAMES = 15`).
- **Head Pose Distraction Detection:** Estimates pitch and yaw from nose landmark geometry to detect looking up/down (`|pitch| > 15`) or looking away (`|yaw| > 20`).
- **Driver Absence Detection:** Triggers alerts when no face is detected in the webcam feed.
- **Automotive-Style HUD:** Displays live Driver ID, eye openness percentage, blink count, pitch/yaw angles, attention status, drowsiness state, FPS, and warning banners.
- **Hardware Integration (ESP32):** Sends serial signals (`b'1'` for alert, `b'0'` for safe) at `9600` baud to drive local OLED, buzzer, and LED alerts alongside MPU6050, MAX30102, and MQ3 sensors.
- **Remote Emergency Alerts:** Sends WhatsApp alerts via Twilio API with a configurable cooldown (`ALERT_COOLDOWN = 10` seconds).

## Repository Structure

```text
├── main.py              # AI vision module, HUD dashboard, ESP32 serial & Twilio alerts
├── requirements.txt     # Python dependencies
├── .env.example         # Example environment variables for Twilio and serial port
├── docs/
│   └── IDP_Report.pdf   # Full mini-project report
└── README.md
```

> **Note:** `main.py` was extracted directly from Chapter 4 of `docs/IDP_Report.pdf`, with Twilio credentials and serial port moved to environment variables and safe fallbacks added when hardware or Twilio credentials are not configured. The ESP32 firmware sketch (`.ino`) was not included in the report PDF.

## Hardware Components

- Laptop / Edge Device with Webcam
- ESP32 Microcontroller
- MPU6050 Accelerometer & Gyroscope (backup head-tilt detection)
- MAX30102 Heart Rate / Pulse Oximeter Sensor
- MQ3 Alcohol Gas Sensor
- 0.96-inch OLED Display
- LED & Buzzer Alert Modules

## Setup & Usage

1. **Install dependencies** (Python 3.9–3.12 recommended for MediaPipe `solutions.face_mesh`):
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment variables** (optional — copy `.env.example` or set directly in your shell):

   On Windows PowerShell:
   ```powershell
   $env:TWILIO_ACCOUNT_SID="your_account_sid"
   $env:TWILIO_AUTH_TOKEN="your_auth_token"
   $env:TWILIO_FROM_WHATSAPP="whatsapp:+14155238886"
   $env:TWILIO_TO_WHATSAPP="whatsapp:+91XXXXXXXXXX"
   $env:SERIAL_PORT="COM4"
   ```

   On macOS / Linux:
   ```bash
   export TWILIO_ACCOUNT_SID="your_account_sid"
   export TWILIO_AUTH_TOKEN="your_auth_token"
   export TWILIO_FROM_WHATSAPP="whatsapp:+14155238886"
   export TWILIO_TO_WHATSAPP="whatsapp:+91XXXXXXXXXX"
   export SERIAL_PORT="/dev/ttyUSB0"
   ```

3. **Run the monitoring HUD:**
   ```bash
   python main.py
   ```
   Press `Esc` to quit.

## Detection Thresholds

| Parameter | Value | Action |
|---|---|---|
| `EAR_THRESHOLD` | `0.25` | Counts blink / increments closed-eye frames |
| `DROWSY_FRAMES` | `15` | Marks driver as `DROWSY` |
| Pitch deviation | `< -15` or `> 15` | Marks driver as `LOOK DOWN/UP` |
| Yaw deviation | `< -20` or `> 20` | Marks driver as `LOOK AWAY` |
| No face detected | — | Marks driver as `NO FACE` |
| `ALERT_COOLDOWN` | `10` s | Minimum interval between WhatsApp alerts |

## Documentation

See [docs/IDP_Report.pdf](docs/IDP_Report.pdf) for the complete project report, system design, testing results, and hardware prototype photos.

## Team

Mini Project under Interdisciplinary Project-Based Learning, Department of Basic Sciences, **CMR Institute of Technology (CMRIT), Bangalore** (Affiliated to VTU):

- **Parmesh Saini** (1CR25CD039)
- **Pavithra R** (1CR25CD040)
- **Tejaswini TM** (1CR25EC227)
- **Tharun Kumar EK** (1CR25EC228)

**Guide:** Asst. Prof. Keka Mukhopadhyaya, Dept. of ECE, CMRIT
