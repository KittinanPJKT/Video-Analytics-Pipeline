"""
week2_detection_tracking.py
=============================
Week 2 Lab: ตรวจจับคน (YOLO) + ติดตาม ID (ByteTrack) + นับคนข้ามเส้น

วิธีรัน:
    python week2_detection_tracking.py "https://www.youtube.com/watch?v=XXXXXXXXXXX"

คีย์ลัดตอนรัน:
    q       -> ออกจากโปรแกรม
    คลิกซ้าย 2 จุดบนภาพ -> ตีเส้นนับใหม่แบบ interactive (ดู instructions ในคอนโซล)
"""

import sys
import time

import cv2
from ultralytics import YOLO

from threaded_stream import VideoStreamReader


# ============ ค่าตั้งต้น ============
# โมเดล YOLO11-nano: เล็กสุด เร็วสุด เหมาะเริ่มต้นทดสอบ pipeline ก่อน
# (จะโหลดอัตโนมัติจากอินเทอร์เน็ตครั้งแรกที่รัน แล้ว cache ไว้ในเครื่อง)
MODEL_NAME = "yolo11n.pt"

# class 0 ใน COCO dataset คือ "person" — filter ให้ตรวจจับแค่คน ไม่เอารถ/จักรยาน
PERSON_CLASS_ID = 0

# ความมั่นใจขั้นต่ำที่จะนับว่าเป็น detection จริง (ปรับได้ถ้า detect พลาดเยอะ/น้อยไป)
# ลดจาก 0.4 -> 0.25 เพราะคนในมุมกล้องนี้เล็กมาก โมเดลมั่นใจน้อยกว่าปกติ
CONFIDENCE_THRESHOLD = 0.25

# ขนาดภาพที่ป้อนเข้าโมเดล (yolo จะ resize ภาพก่อน inference)
# ค่า default คือ 640 แต่คนในมุมกล้องนี้ตัวเล็กมาก เพิ่มเป็น 1280 ช่วยให้เห็นรายละเอียดคนตัวเล็กได้ดีขึ้นมาก
# (RTX มีกำลังเหลือเยอะจาก FPS ที่วัดได้ ใช้ตรงนี้คุ้มกว่า)
IMG_SIZE = 1280

# ความละเอียดของสตรีมที่ดึงมา - เพิ่มจาก 480p เป็น 720p เพื่อให้มี pixel รายละเอียดคนพอให้ YOLO เห็น
STREAM_QUALITY = "best[height<=720]"

# ตำแหน่งเส้นนับ (สัดส่วนของความสูงภาพ 0.0-1.0) — ปรับตามมุมกล้องจริงของคุณ
DEFAULT_LINE_Y_RATIO = 0.6


class CrossingCounter:
    """
    เก็บ track ID + ตำแหน่ง y ล่าสุดของแต่ละคน
    เช็คว่า "ข้ามเส้น" เมื่อไหร่ โดยดูว่าจุดศูนย์กลางย้ายจากฝั่งหนึ่งไปอีกฝั่งของเส้น
    """

    def __init__(self, line_y: int):
        self.line_y = line_y
        self.last_y_by_id = {}   # track_id -> y ล่าสุด
        self.count_down = 0      # เดินผ่านเส้นจากบนลงล่าง
        self.count_up = 0        # เดินผ่านเส้นจากล่างขึ้นบน

    def update(self, track_id: int, center_y: float):
        if track_id in self.last_y_by_id:
            prev_y = self.last_y_by_id[track_id]

            # เช็คว่า "ข้าม" เส้นในเฟรมนี้ไหม (prev อยู่ฝั่งหนึ่ง current อยู่อีกฝั่ง)
            if prev_y < self.line_y <= center_y:
                self.count_down += 1
            elif prev_y > self.line_y >= center_y:
                self.count_up += 1

        self.last_y_by_id[track_id] = center_y

    @property
    def total(self):
        return self.count_down + self.count_up


def draw_overlay(frame, line_y: int, counter: CrossingCounter, fps: float):
    h, w = frame.shape[:2]

    # เส้นนับ
    cv2.line(frame, (0, line_y), (w, line_y), (0, 0, 255), 2)

    # แผงข้อมูลสถิติ มุมซ้ายบน
    stats = [
        f"FPS: {fps:.1f}",
        f"Down: {counter.count_down}",
        f"Up: {counter.count_up}",
        f"Total: {counter.total}",
    ]
    for i, text in enumerate(stats):
        cv2.putText(frame, text, (10, 30 + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)


def main(youtube_url: str):
    print(f"📦 กำลังโหลดโมเดล {MODEL_NAME} (ครั้งแรกจะดาวน์โหลดอัตโนมัติ) ...")
    model = YOLO(MODEL_NAME)

    reader = VideoStreamReader(youtube_url, quality=STREAM_QUALITY).start()

    # รอเฟรมแรกให้พร้อมก่อน (background thread ต้องใช้เวลาเปิดสตรีมสักครู่)
    print("⏳ รอเฟรมแรกจากสตรีม ...")
    while True:
        ret, frame = reader.read()
        if ret:
            break
        time.sleep(0.1)

    h, w = frame.shape[:2]
    line_y = int(h * DEFAULT_LINE_Y_RATIO)
    counter = CrossingCounter(line_y)

    frame_count = 0
    fps_timer = time.time()
    display_fps = 0.0

    print("\n▶️  เริ่ม detection + tracking แล้ว — กด 'q' เพื่อออก\n")

    while True:
        ret, frame = reader.read()
        if not ret:
            continue

        # persist=True บอกให้ ByteTrack จำ track ID ข้ามเฟรม (ต่อเนื่องไม่รีเซ็ต)
        results = model.track(
            frame,
            persist=True,
            classes=[PERSON_CLASS_ID],
            conf=CONFIDENCE_THRESHOLD,
            imgsz=IMG_SIZE,
            verbose=False,
        )

        result = results[0]

        # ต้องเช็คว่ามี track ID จริงไหม (เฟรมแรกๆ อาจยังไม่มี id ผูกมา)
        if result.boxes is not None and result.boxes.id is not None:
            boxes = result.boxes.xyxy.cpu().numpy()
            track_ids = result.boxes.id.cpu().numpy().astype(int)

            for box, track_id in zip(boxes, track_ids):
                x1, y1, x2, y2 = box
                center_y = (y1 + y2) / 2

                counter.update(track_id, center_y)

                # วาดกรอบ + ID
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)),
                              (255, 128, 0), 2)
                cv2.putText(frame, f"ID {track_id}", (int(x1), int(y1) - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 128, 0), 2)

        # คำนวณ FPS
        frame_count += 1
        elapsed = time.time() - fps_timer
        if elapsed >= 1.0:
            display_fps = frame_count / elapsed
            frame_count = 0
            fps_timer = time.time()

        draw_overlay(frame, line_y, counter, display_fps)

        cv2.imshow("Week 2 - Detection + Tracking (press 'q' to quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            print(f"\n👋 ปิดโปรแกรม | สรุป: Down={counter.count_down} "
                  f"Up={counter.count_up} Total={counter.total}")
            break

    reader.stop()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("วิธีใช้: python week2_detection_tracking.py <youtube_live_url>")
        sys.exit(1)

    main(sys.argv[1])