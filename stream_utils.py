"""
stream_utils.py
================
Week 1 - โมดูลสำหรับ "แกะ" Direct Stream URL จาก YouTube Live
โดยใช้ yt-dlp (ไม่ต้องดาวน์โหลดวิดีโอ แค่ขอ metadata ของสตรีม)
"""

import yt_dlp


def get_direct_stream_url(youtube_url: str, quality: str = "best[height<=480]") -> str:
    """
    แกะหา direct stream URL (ปกติจะเป็นไฟล์ .m3u8 สำหรับ live stream)
    จาก YouTube URL ที่ผู้ใช้ให้มา

    Parameters
    ----------
    youtube_url : str
        URL ของ YouTube Live เช่น https://www.youtube.com/watch?v=XXXXXXXXXXX
    quality : str
        format selector ของ yt-dlp
        - แนะนำให้ใช้ "best[height<=480]" สำหรับ GTX 1650 Ti
          เพราะความละเอียดต่ำ = เฟรมประมวลผลเร็วกว่า และ inference เร็วกว่ามาก
          (YOLO ไม่จำเป็นต้องใช้ภาพ 1080p ก็ตรวจจับคนได้ดี)

    Returns
    -------
    str : direct stream URL ที่ OpenCV เอาไปเปิดได้ทันที
    """
    ydl_opts = {
        "format": quality,
        "quiet": True,       # ไม่ต้อง print log รกๆ ของ yt-dlp
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=False)

        # ถ้าเป็น live stream ปกติ ydl จะให้ key 'url' มาตรงๆ
        if "url" in info:
            return info["url"]

        # บางกรณี (มี format หลายตัว) ต้องไปหาใน 'formats'
        if "formats" in info and len(info["formats"]) > 0:
            return info["formats"][-1]["url"]

        raise RuntimeError("ไม่พบ stream URL — ตรวจสอบว่า URL เป็น live stream จริงหรือไม่")


if __name__ == "__main__":
    # ทดสอบโมดูลนี้แบบเดี่ยวๆ:
    # python stream_utils.py
    test_url = input("วาง YouTube Live URL เพื่อทดสอบ: ").strip()
    stream_url = get_direct_stream_url(test_url)
    print("\n✅ แกะสำเร็จ! Direct stream URL คือ:\n")
    print(stream_url[:120] + "...  (ตัดให้สั้นลง)")