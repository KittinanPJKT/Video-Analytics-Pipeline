# Real-Time Video Analytics Pipeline 🎥🚶

End-to-end pipeline สำหรับตรวจจับและนับคนข้ามทางม้าลายแบบ Real-Time
จาก YouTube Live Stream (CCTV ทางม้าลายในญี่ปุ่น) พร้อมบันทึกข้อมูล
Time-series และแสดงผลผ่าน Dashboard

## Tech Stack
- **Video Stream:** yt-dlp + OpenCV
- **Computer Vision:** YOLOv8/v11 + ByteTrack
- **Database:** DuckDB
- **Control API:** FastAPI
- **Dashboard:** Streamlit + Plotly

## Progress
- [x] Week 1: Stream Acquisition & Setup
- [~] Week 2: Computer Vision & Tracking Logic (detection ใช้งานได้ กำลังจูน confidence/imgsz ให้แม่นขึ้น)
- [ ] Week 3: Data Engineering & Database Design
- [ ] Week 4: Control API & Process Management
- [ ] Week 5: Dashboard & Visualization
- [ ] Week 6: Integration, Testing & Portfolio

## Setup (เครื่องใหม่ / clone ใหม่)

```bash
# 1. Clone repo
git clone https://github.com/<your-username>/video_analytics_pipeline.git
cd video_analytics_pipeline

# 2. สร้าง virtual environment
python3 -m venv venv

# 3. Activate
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

# 4. ติดตั้ง dependencies
pip install -r requirements.txt
```

## Requirements พิเศษสำหรับ GPU (GTX 1650 Ti)
ถ้าย้ายไปเครื่องที่มี NVIDIA GPU และต้องการใช้ CUDA acceleration
(จำเป็นตั้งแต่ Week 2 เป็นต้นไป) ต้องติดตั้ง PyTorch เวอร์ชันที่ตรงกับ
CUDA driver ของเครื่องนั้นแยกต่างหาก — เช็คเวอร์ชันที่ https://pytorch.org
แล้ว `pip install torch` ตาม command ที่เว็บ generate ให้ ก่อนรัน
`pip install -r requirements.txt`

## Week 1: Stream Acquisition & Setup

```bash
python week1_stream_capture.py "https://www.youtube.com/watch?v=YOUR_VIDEO_ID"
```

กด `q` เพื่อออกจากโปรแกรม

## Week 2: Computer Vision & Tracking Logic

```bash
python week2_detection_tracking.py "https://www.youtube.com/watch?v=YOUR_VIDEO_ID"
```

- ตรวจจับคนด้วย YOLO11 + ติดตาม ID ด้วย ByteTrack (ผ่าน `model.track()`)
- นับคนข้าม virtual line (ปรับตำแหน่งเส้นได้ที่ `DEFAULT_LINE_Y_RATIO` ในไฟล์)
- ใช้ `threaded_stream.py` (VideoStreamReader) แก้ปัญหา buffer สะสม/ดีเลย์จาก Week 1
- ปรับ `CONFIDENCE_THRESHOLD`, `IMG_SIZE`, `STREAM_QUALITY` ได้ตามความเหมาะสมของมุมกล้อง
  (ค่า default ปรับมาสำหรับกล้องมุมสูงที่คนตัวเล็กในเฟรม)