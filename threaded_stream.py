"""
threaded_stream.py
====================
Week 2 - แก้ปัญหา "buffer สะสม / ภาพกระตุกดีเลย์" ที่เจอใน Week 1

หลักการ: "Always-Latest-Frame Pattern"
----------------------------------------
ปัญหาเดิม: cv2.VideoCapture.read() queue เฟรมไว้เรียงลำดับ
ถ้า main loop ประมวลผล (เช่นรัน YOLO) ช้ากว่าที่สตรีมส่งเฟรมมา
เฟรมจะกองสะสมใน buffer → พอเราอ่านออกมา มันคือ "อดีต" ไปแล้ว
และยิ่งรันนาน delay ยิ่งสะสมเพิ่มขึ้นเรื่อยๆ

วิธีแก้: แยก thread สำหรับอ่าน frame ออกจาก thread หลักที่ประมวลผล
thread อ่านจะ "ทิ้งเฟรมเก่า" ทันทีที่มีเฟรมใหม่เข้ามา
ผลคือ main loop จะได้ frame ล่าสุดเสมอ (อาจมีเฟรมหายบ้าง แต่ไม่มี delay สะสม)
ซึ่งเหมาะกับงาน real-time monitoring มากกว่าการรับทุกเฟรมแบบไม่ขาดตอน
"""

import threading
import time
import cv2

from stream_utils import get_direct_stream_url


class VideoStreamReader:
    """
    อ่าน frame จากสตรีมใน background thread ตลอดเวลา
    เก็บไว้แค่ "เฟรมล่าสุด" เท่านั้น (ไม่สะสมคิว)
    """

    def __init__(self, youtube_url: str, quality: str = "best[height<=480]"):
        self.youtube_url = youtube_url
        self.quality = quality
        self.cap = None

        self.latest_frame = None
        self.lock = threading.Lock()
        self.running = False
        self.thread = None

        self.fail_count = 0
        self.max_fail_before_reconnect = 30

    def _open_capture(self):
        direct_url = get_direct_stream_url(self.youtube_url, self.quality)
        cap = cv2.VideoCapture(direct_url)
        if not cap.isOpened():
            raise RuntimeError("เปิดสตรีมไม่สำเร็จ")
        return cap

    def start(self):
        print("🔍 กำลังเปิดสตรีม (threaded reader) ...")
        self.cap = self._open_capture()
        self.running = True
        self.thread = threading.Thread(target=self._update_loop, daemon=True)
        self.thread.start()
        return self

    def _update_loop(self):
        """รันวนลูปนี้ตลอดใน background thread — ไม่กระทบ main loop เลย"""
        while self.running:
            ret, frame = self.cap.read()

            if not ret:
                self.fail_count += 1
                if self.fail_count >= self.max_fail_before_reconnect:
                    print("🔄 สตรีมหลุด — reconnecting ...")
                    try:
                        self.cap.release()
                        self.cap = self._open_capture()
                        self.fail_count = 0
                    except Exception as e:
                        print(f"❌ Reconnect ไม่สำเร็จ: {e}")
                        time.sleep(5)
                continue

            self.fail_count = 0
            # เก็บแค่เฟรมล่าสุด ทับของเก่าทันที (นี่คือหัวใจของ pattern นี้)
            with self.lock:
                self.latest_frame = frame

    def read(self):
        """เรียกจาก main thread — ได้เฟรมล่าสุดที่มีเสมอ ไม่ block รอ"""
        with self.lock:
            if self.latest_frame is None:
                return False, None
            return True, self.latest_frame.copy()

    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=2)
        if self.cap is not None:
            self.cap.release()