هذه النسخة v3:
- تسحب الحجوزات من روابط iCal مباشرة.
- تتحقق من الحجز في Notion حسب عمود 'رقم الحجز'.
- تضيف الحجوزات الجديدة وتحدّث القديمة.
- تتوافق مع أعمدة قاعدة البيانات العربية:
  اسم الضيف (Title), المنصة (Text), التاريخ (Date), رقم الحجز (Text), المبلغ (Number), الحالة (Select).

طريقة الاستخدام:
1) ضع السكربت في نفس المجلد مع ical_urls.txt و bookings.csv.
2) تأكد من ضبط NOTION_TOKEN و NOTION_DATABASE_ID في النظام.
3) ثبّت المكتبات:
   python -m pip install --user requests ics python-dateutil
4) شغّل:
   python ical_to_notion_sync_v3.py
