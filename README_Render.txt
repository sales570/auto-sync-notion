# نشر السكربت على Render

## الخطوات:
1. أنشئ حساب مجاني على [https://render.com](https://render.com)
2. اربط حسابك بـ GitHub أو ارفع الملفات يدويًا.
3. أضف الملفات التالية إلى المشروع:
   - ical_to_notion_sync_v3.py
   - render.yaml
   - requirements.txt
   - ical_urls.txt
4. في إعدادات Render > Environment variables أضف:
   - NOTION_TOKEN = secret_توكنك
   - NOTION_DATABASE_ID = رقم قاعدة البيانات
5. عند النشر Render سيشغّل السكربت تلقائيًا طوال الوقت، حتى لو جهازك مغلق.
