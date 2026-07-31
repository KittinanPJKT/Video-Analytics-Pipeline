"""
week1_stream_capture.py
========================
Week 1 Lab: อ่าน frame จาก YouTube Live Stream ด้วย OpenCV

สิ่งที่โค้ดนี้สอน:
1. แปลง YouTube URL -> direct stream URL ด้วย stream_utils
2. เปิดสตรีมด้วย cv2.VideoCapture แล้ววนอ่าน frame
3. คำนวณ FPS จริงที่อ่านได้ (สำคัญมาก ต้องรู้ baseline ก่อนเอา YOLO มาใส่ใน Week 2)
4. Logic reconnect อัตโนมัติ ถ้าสตรีมหลุดหรือ URL หมดอายุ

วิธีรัน:
    python week1_stream_capture.py "https://www.youtube.com/watch?v=XXXXXXXXXXX"

กด 'q' ระหว่างดูภาพเพื่อออกจากโปรแกรม
"""

import sys
import time
import cv2

from stream_utils import get_direct_stream_url


# ตั้งค่าคุณภาพวิดีโอ - 480p กำลังดีสำหรับ GTX 1650 Ti (4GB VRAM)
# ในสัปดาห์ถัดไปตอนใส่ YOLO จะได้ไม่ต้อง resize เพิ่ม overhead
STREAM_QUALITY = "best[height<=480]"

# ถ้าอ่าน frame ไม่ได้ติดกันกี่ครั้ง ถึงจะถือว่า "สตรีมหลุด" แล้วลอง reconnect
MAX_CONSECUTIVE_FAILURES = 30


def open_stream(youtube_url: str) -> cv2.VideoCapture:
    """แกะ direct URL แล้วเปิด VideoCapture"""
    print("🔍 กำลังแกะหา direct stream URL ด้วย yt-dlp ...")
    direct_url = get_direct_stream_url(youtube_url, STREAM_QUALITY)
    print("✅ ได้ direct URL แล้ว กำลังเปิดสตรีม ...")

    cap = cv2.VideoCapture(direct_url)

    if not cap.isOpened():
        raise RuntimeError("เปิดสตรีมไม่สำเร็จ ตรวจสอบ URL หรือการเชื่อมต่ออินเทอร์เน็ต")

    return cap


def main(youtube_url: str):
    cap = open_stream(youtube_url)

    # ตัวแปรสำหรับคำนวณ FPS แบบ rolling
    frame_count = 0
    fail_count = 0
    fps_timer_start = time.time()
    display_fps = 0.0

    print("\n▶️  เริ่มอ่าน stream แล้ว — กด 'q' ในหน้าต่างวิดีโอเพื่อออก\n")

    while True:
        ret, frame = cap.read()

        if not ret:
            fail_count += 1
            print(f"⚠️  อ่าน frame ไม่สำเร็จ ({fail_count}/{MAX_CONSECUTIVE_FAILURES})")

            if fail_count >= MAX_CONSECUTIVE_FAILURES:
                print("🔄 สตรีมหลุดหรือ URL หมดอายุ — กำลัง reconnect ใหม่ ...")
                cap.release()
                try:
                    cap = open_stream(youtube_url)
                    fail_count = 0
                except Exception as e:
                    print(f"❌ Reconnect ไม่สำเร็จ: {e}")
                    time.sleep(5)  # รอสักครู่ก่อนลองใหม่ ป้องกัน spam request
            continue

        # อ่านสำเร็จ -> reset ตัวนับ fail
        fail_count = 0
        frame_count += 1

        # คำนวณ FPS ทุกๆ 1 วินาที
        elapsed = time.time() - fps_timer_start
        if elapsed >= 1.0:
            display_fps = frame_count / elapsed
            frame_count = 0
            fps_timer_start = time.time()

        # วาดข้อมูล FPS ลงบนภาพเพื่อ debug
        cv2.putText(
            frame,
            f"FPS: {display_fps:.1f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (0, 255, 0),
            2,
        )

        cv2.imshow("Week 1 - Crosswalk Stream (press 'q' to quit)", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("\n👋 ผู้ใช้กด q — ปิดโปรแกรม")
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("วิธีใช้: python week1_stream_capture.py <youtube_live_url>")
        sys.exit(1)

    main(sys.argv[1])