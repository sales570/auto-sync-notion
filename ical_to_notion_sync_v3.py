\
    """
    ical_to_notion_sync_v3.py
    - يسحب الحجوزات مباشرة من روابط iCal (Airbnb / جاذر إن).
    - يتحقق من وجود الحجز مسبقًا في Notion حسب "رقم الحجز".
    - إذا كان الحجز جديدًا: ينشئ صفحة جديدة في قاعدة البيانات.
    - إذا كان موجودًا: يحدّث البيانات الأساسية فقط (بدون لمس "الحالة").
    - يسجل نسخة احتياطية في bookings.csv وسجل تشغيلي في auto_sync_logs.txt.

    المتطلبات:
    - Python 3.8 أو أحدث
    - مكتبات: requests, ics, python-dateutil
      تثبيت:
        python -m pip install --user requests ics python-dateutil

    المتغيرات المطلوبة في النظام (Environment Variables):
    - NOTION_TOKEN        → التوكن الداخلي للتكامل (Integration Token)
    - NOTION_DATABASE_ID  → الـ ID لقاعدة بيانات Notion

    التشغيل (من نفس المجلد الذي يحتوي السكربت والملفات):
        python ical_to_notion_sync_v3.py
    """

    import os
    import csv
    import time
    import requests
    from ics import Calendar
    from dateutil.parser import parse as dtparse

    # مسارات الملفات في نفس المجلد
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    ICAL_FILE = os.path.join(BASE_DIR, "ical_urls.txt")
    CSV_FILE = os.path.join(BASE_DIR, "bookings.csv")
    LOG_FILE = os.path.join(BASE_DIR, "auto_sync_logs.txt")

    # إعدادات Notion من متغيرات البيئة
    NOTION_TOKEN = os.getenv("NOTION_TOKEN")
    DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

    NOTION_API_VERSION = "2022-06-28"
    NOTION_BASE = "https://api.notion.com/v1"

    HEADERS = {
        "Authorization": f"Bearer {NOTION_TOKEN}" if NOTION_TOKEN else "",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_API_VERSION,
    }


    def log(message: str) -> None:
        """تسجيل رسالة في ملف السجل وعلى الشاشة."""
        text = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}"
        print(text)
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except Exception:
            # لا نوقف السكربت إذا فشل التسجيل في الملف
            pass


    def read_ical_urls(path: str):
        """قراءة روابط iCal من ملف نصي، سطر لكل رابط."""
        if not os.path.exists(path):
            raise FileNotFoundError(f"الملف غير موجود: {path}")
        with open(path, "r", encoding="utf-8") as f:
            lines = [
                ln.strip()
                for ln in f.readlines()
                if ln.strip() and not ln.strip().startswith("#")
            ]
        return lines


    def parse_ical(text: str):
        """تحويل نص iCal إلى قائمة أحداث قياسية."""
        cal = Calendar(text)
        events = []
        for ev in cal.events:
            start = ev.begin.datetime if ev.begin else None
            end = ev.end.datetime if ev.end else None

            start_date = start.date().isoformat() if start else ""
            end_date = end.date().isoformat() if end else ""

            uid = (ev.uid or "").strip() if hasattr(ev, "uid") else ""
            name = (ev.name or "").strip() if hasattr(ev, "name") else ""
            desc = (ev.description or "").strip() if hasattr(ev, "description") else ""

            # إذا لم يوجد UID نحاول توليد معرّف من الاسم + التاريخ
            if not uid:
                uid = f"{name}-{start_date}"

            events.append(
                {
                    "uid": uid,
                    "name": name or desc or "بدون اسم",
                    "desc": desc,
                    "start": start_date,
                    "end": end_date,
                }
            )
        return events


    def ensure_csv_header():
        """إنشاء ملف CSV إذا لم يكن موجودًا مع العناوين العربية الصحيحة."""
        if not os.path.exists(CSV_FILE):
            with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["التاريخ", "المنصة", "اسم الضيف", "رقم الحجز", "المبلغ", "الحالة"])


    def append_to_csv(event: dict, platform: str):
        """إضافة السجل إلى ملف bookings.csv كنسخة احتياطية."""
        ensure_csv_header()
        with open(CSV_FILE, "a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    event.get("start", ""),
                    platform,
                    event.get("name", ""),
                    event.get("uid", ""),
                    0,
                    "انتظار",
                ]
            )


    def notion_query_by_reservation(res_id: str):
        """التحقق هل الحجز موجود مسبقًا في قاعدة البيانات عبر رقم الحجز."""
        if not NOTION_TOKEN or not DATABASE_ID:
            return None

        url = f"{NOTION_BASE}/databases/{DATABASE_ID}/query"
        payload = {
            "filter": {
                "property": "رقم الحجز",
                "rich_text": {"equals": str(res_id)},
            },
            "page_size": 1,
        }
        r = requests.post(url, headers=HEADERS, json=payload, timeout=30)
        if r.status_code != 200:
            log(f"⚠️ فشل استعلام Notion عن رقم الحجز {res_id}: {r.status_code} {r.text}")
            return None

        data = r.json()
        results = data.get("results", [])
        if results:
            return results[0]["id"]
        return None


    def build_properties(event: dict, platform: str, for_update: bool = False):
        """بناء خصائص الصفحة بما يتوافق مع الحقول العربية في قاعدة البيانات."""
        props = {}

        guest_name = event.get("name", "بدون اسم")
        res_id = event.get("uid", "")
        start_date = event.get("start", "")
        end_date = event.get("end", "")

        # اسم الضيف (Title)
        props["اسم الضيف"] = {
            "title": [
                {
                    "text": {
                        "content": guest_name,
                    }
                }
            ]
        }

        # المنصة (rich_text)
        props["المنصة"] = {
            "rich_text": [
                {
                    "text": {
                        "content": platform,
                    }
                }
            ]
        }

        # التاريخ (Date)
        if start_date:
            date_prop = {"start": start_date}
            if end_date:
                date_prop["end"] = end_date
            props["التاريخ"] = {"date": date_prop}

        # رقم الحجز (rich_text)
        props["رقم الحجز"] = {
            "rich_text": [
                {
                    "text": {
                        "content": res_id,
                    }
                }
            ]
        }

        # المبلغ (Number) → يترك 0 افتراضيًا، ويمكنك تعديله يدويًا في Notion
        props["المبلغ"] = {"number": 0}

        # الحالة (Select) → لا نغيرها في حالة التحديث حتى لا نمس الحالات اليدوية
        if not for_update:
            props["الحالة"] = {"select": {"name": "انتظار"}}

        return props


    def create_notion_page(event: dict, platform: str):
        """إنشاء صفحة جديدة في Notion لحجز جديد."""
        if not NOTION_TOKEN or not DATABASE_ID:
            log("⚠️ NOTION_TOKEN أو NOTION_DATABASE_ID غير مضبوطين، سيتم تخطي إنشاء الصفحات.")
            return False

        url = f"{NOTION_BASE}/pages"
        properties = build_properties(event, platform, for_update=False)
        payload = {
            "parent": {"database_id": DATABASE_ID},
            "properties": properties,
        }
        r = requests.post(url, headers=HEADERS, json=payload, timeout=30)
        if r.status_code in (200, 201):
            log(f"✅ تمت إضافة الحجز الجديد ({event.get('name')}) إلى Notion")
            return True
        else:
            log(f"❌ فشل إنشاء صفحة Notion للحجز {event.get('uid')}: {r.status_code} {r.text}")
            return False


    def update_notion_page(page_id: str, event: dict, platform: str):
        """تحديث صفحة موجودة في Notion لحجز قديم (تعديل التواريخ أو الاسم مثلاً)."""
        if not NOTION_TOKEN or not DATABASE_ID:
            return False

        url = f"{NOTION_BASE}/pages/{page_id}"
        properties = build_properties(event, platform, for_update=True)
        payload = {"properties": properties}
        r = requests.patch(url, headers=HEADERS, json=payload, timeout=30)
        if r.status_code in (200, 201):
            log(f"🔁 تم تحديث الحجز ({event.get('name')}) في Notion")
            return True
        else:
            log(f"❌ فشل تحديث صفحة Notion للحجز {event.get('uid')}: {r.status_code} {r.text}")
            return False


    def process_all():
        """الوظيفة الرئيسية: قراءة iCal → مقارنة مع Notion → إنشاء/تحديث → تسجيل في CSV."""
        if not os.path.exists(ICAL_FILE):
            log(f"⚠️ ملف روابط iCal غير موجود: {ICAL_FILE}")
            return

        urls = read_ical_urls(ICAL_FILE)
        if not urls:
            log("⚠️ لا توجد أي روابط iCal في الملف، تأكد من إضافة رابط واحد على الأقل.")
            return

        total_new = 0
        total_updated = 0

        for url in urls:
            platform = "Airbnb" if "airbnb" in url.lower() else "جاذر إن"
            try:
                log(f"🔄 تحميل الحجوزات من {platform}: {url}")
                resp = requests.get(url, timeout=40)
                resp.raise_for_status()
                events = parse_ical(resp.text)
                log(f"📥 تم استخراج {len(events)} حجز من التقويم.")

                for ev in events:
                    res_id = ev.get("uid") or ""
                    if not res_id:
                        # إذا لم نتمكن من تحديد معرّف فريد، نتجاوز الحجز
                        log("⚠️ تخطي حجز بدون رقم حجز (UID).")
                        continue

                    page_id = notion_query_by_reservation(res_id)
                    if page_id:
                        # تحديث حجز موجود
                        if update_notion_page(page_id, ev, platform):
                            total_updated += 1
                    else:
                        # إنشاء حجز جديد
                        if create_notion_page(ev, platform):
                            total_new += 1

                    # تسجيل في CSV كنسخة احتياطية
                    append_to_csv(ev, platform)
                    time.sleep(0.2)

            except Exception as e:
                log(f"❌ خطأ أثناء معالجة الرابط {url}: {e}")

        log(f"✅ انتهاء المزامنة. حجوزات جديدة: {total_new} | محدثة: {total_updated}")


    if __name__ == "__main__":
        process_all()
