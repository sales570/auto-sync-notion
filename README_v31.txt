# نسخة v3.1 - AutoSync كل 30 ثانية

## المميزات
- تسحب تلقائيًا من iCal (Airbnb + جاذر إن)
- تحدث قاعدة بيانات Notion كل 30 ثانية
- تسجل في log + تحفظ نسخة احتياطية في CSV

## الاستخدام
1. ضع جميع الملفات في مجلد واحد على Render أو محليًا.
2. تأكد من ضبط:
   - NOTION_TOKEN
   - NOTION_DATABASE_ID
3. شغل:
   python ical_to_notion_sync_v31_loop.py
