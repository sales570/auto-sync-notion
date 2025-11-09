import time
import subprocess

# سكربت لتشغيل المزامنة كل 30 ثانية
while True:
    print("\n🔁 بدء دورة مزامنة جديدة...")
    subprocess.run(["python", "ical_to_notion_sync_v3.py"])
    print("⏳ انتظار 30 ثانية قبل الدورة التالية...")
    time.sleep(30)
