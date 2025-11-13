# pip install ultralytics opencv-python requests torch --upgrade
import os, time, cv2, torch, requests
import numpy as np
from datetime import datetime
from pathlib import Path
from ultralytics import YOLO

# --------------- Config ---------------
MODEL_PATH      = r"C:\VS Code\RV Univerity\CS3100 IOT\Project\best.pt"
STREAM_URL      = "http://10.32.27.193:81/stream"  # ESP32 stream URL
IMG_SIZE        = 640
CONF_THRESH     = 0.35
TARGET_CLASS    = [0, 1]             # multiple failure classes
CONSEC_FRAMES   = 8
COOLDOWN_SEC    = 180
DRAW_BOXES      = True

SNAP_DIR = Path("snapshots"); SNAP_DIR.mkdir(exist_ok=True)
VIDEO_DIR = Path("videos"); VIDEO_DIR.mkdir(exist_ok=True)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8195204038:AAFGy5bu0FyX-5TBns_Qeg0-P_kwefeazLM")
CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "1442216765")

# --------------- Helpers ---------------
def send_telegram(text, photo_path=None):
    if not BOT_TOKEN or not CHAT_ID:
        print("[WARN] Telegram not configured (set TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID).")
        return
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                      data={"chat_id": CHAT_ID, "text": text}, timeout=10)
        if photo_path:
            with open(photo_path, "rb") as f:
                requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
                              data={"chat_id": CHAT_ID}, files={"photo": f}, timeout=20)
    except Exception as e:
        print("[WARN] Telegram send failed:", e)

def draw_results(frame, boxes, names, target_ids):
    for b in boxes:
        xyxy = b.xyxy[0].cpu().numpy().astype(int)
        cls  = int(b.cls[0].item()) if b.cls is not None else -1
        conf = float(b.conf[0].item()) if b.conf is not None else 0.0
        x1, y1, x2, y2 = xyxy.tolist()
        color = (0,0,255) if cls in target_ids else (0,255,0)
        cv2.rectangle(frame, (x1,y1), (x2,y2), color, 2)
        label = f"{names.get(cls, cls)} {conf:.2f}"
        cv2.putText(frame, label, (x1, max(20, y1-6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

# --------------- Main ---------------
def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[INFO] Using device: {device}")

    model = YOLO(MODEL_PATH).to(device)
    print("[INFO] Model classes:", model.names)
    print(f"[INFO] Target class IDs: {TARGET_CLASS}")

    # Open ESP32 stream
    print(f"[INFO] Opening stream: {STREAM_URL}")
    cap = cv2.VideoCapture(STREAM_URL)
    if not cap.isOpened():
        raise RuntimeError("Cannot open ESP32 stream.")

    # Prepare video writer
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = VIDEO_DIR / f"monitor_{ts}.mp4"
    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    fps    = int(cap.get(cv2.CAP_PROP_FPS) or 20)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, fps, (width, height))
    print(f"[INFO] Recording video to: {out_path}")

    consec, last_alert = 0, 0
    win_name = "3D Print Monitor (ESP32+YOLO)"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)

    while True:
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.05)
            continue

        # Inference
        results = model(frame, imgsz=IMG_SIZE, conf=CONF_THRESH, device=device, verbose=False)
        res = results[0]

        has_fail = False
        if res.boxes is not None and len(res.boxes) > 0:
            cls = res.boxes.cls.detach().cpu().numpy().astype(int)
            conf= res.boxes.conf.detach().cpu().numpy()
            for c, cf in zip(cls, conf):
                if c in TARGET_CLASS and cf >= CONF_THRESH:
                    has_fail = True
                    break

        vis = frame.copy()
        if DRAW_BOXES and res.boxes is not None and len(res.boxes) > 0:
            draw_results(vis, res.boxes, res.names if hasattr(res, "names") else model.names, TARGET_CLASS)

        # Consecutive detections
        consec = consec + 1 if has_fail else 0
        if consec >= CONSEC_FRAMES and (time.time() - last_alert) > COOLDOWN_SEC:
            ts_alert = datetime.now().strftime("%Y%m%d_%H%M%S")
            snap = SNAP_DIR / f"failure_{ts_alert}.jpg"
            cv2.putText(vis, "FAILURE DETECTED", (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
            cv2.imwrite(str(snap), vis)
            msg = f"⚠️ 3D print failure detected at {ts_alert} (confirmed {consec}/{CONSEC_FRAMES} frames)"
            print("[ALERT]", msg)
            send_telegram(msg, str(snap))
            last_alert = time.time()

        # Overlay + Display
        cv2.putText(vis, f"hits: {consec}/{CONSEC_FRAMES}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        # Save video frame
        writer.write(vis)

        cv2.imshow(win_name, vis)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    writer.release()
    cv2.destroyAllWindows()
    print(f"[INFO] Saved session video to {out_path}")

if __name__ == "__main__":
    main()
