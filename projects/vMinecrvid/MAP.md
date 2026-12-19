# MAP — خريطة الكود لـ vMinecrvid (مستودع الكود، التزام cde3354)

## التشغيل
- تشغيل: `Render.ipynb` على Colab T4 (Runtime → T4 GPU → Run all). محليًا للمعاينة فقط: `python factory/render.py --demo N` (N من 0 إلى 9) بعد تجميع `raster.cu` على CPU.
- اختبار: `python factory/check.py` (NumPy وSoundFile).
- نقاط الدخول: `factory/render.py`، `Render.ipynb`، `src/app/page.tsx`.

## الملفات
- AGENTS.md | تعليمات نموذج الإنتاج: يملأ story.json فقط | story.json و public/catalog.json
- story.json | القصة: title وscenes (world, action, camera, voice, hero, line) | catalog.json
- settings.json | orientation (landscape/portrait) وheight وfps | render.py
- public/catalog.json | قاموس الاختيارات الحرفية (10 عوالم، 10 حركات، 5 كاميرات، 20 صوتًا) | factory/catalog.py
- factory/catalog.py | يعرّف القاموس ويولّد story والأمثلة وcatalog.json | ⚠️ إعادة تشغيله تعيد كتابة story.json والأمثلة
- factory/scene.py | (435 سطرًا) هندسة العالم والبطل والحركة والكاميرا وفحوص الأرض | catalog.py
- factory/raster.cu | (249) إسقاط 6 أوجه لكل صندوق، عمق ولون 64 بت، atomicMin | مسار CPU للتجارب
- factory/render.py | (273) المنسق: الصوت، المهل، المقاطع، الكاش، الدمج، الاستئناف | scene.py وraster.cu
- factory/worlds.py | يولّد تحليقات العوالم public/worlds | render.py
- factory/references.py | يولّد 20 مرجعًا صوتيًا من Kokoro | kokoro-onnx (بيئة مستقلة)
- factory/check.py | (32) فحوص صيانة قليلة | scene.py
- factory/requirements.lock / requirements.txt | قفل بيئة الإنتاج (126 حزمة) | Colab
- Render.ipynb / Render.ipynb.json | دفتر Colab بثلاث خلايا، **يجب أن تبقى النسختان متطابقتين حرفيًا** | factory
- examples/01.json … 10.json | عشرة قوالب أمثلة | catalog.py
- public/clips/0..9.mp4 | معاينات 3 ثوانٍ، 960×540، 24fps، CPU + Kokoro | render.py --demo
- public/voices/*.wav | 20 مرجعًا صوتيًا اصطناعيًا (Kokoro، Apache-2.0) | references.py
- VOICES.md | مصدر وترخيص الأصوات | —
- JOURNAL.md | سجل التنفيذ والاستئناف والأخطاء | —
- src/app/page.tsx | واجهة الاستوديو (906 سطرًا) | api routes
- src/app/api/{draft,health,notebook}/route.ts | مسودة، صحة، تصدير دفتر مخصص | src/db
- src/db/{index,schema}.ts، drizzle.config.ts | PostgreSQL عبر DATABASE_URL | —

## غير موجود (يجب بناؤه)
- `.github/workflows/` (لا Actions)، `agents/`، `factory/COMPAT.md`، `factory/SCALE.md`.

## مناطق خطرة / ديون تقنية
- لا تصادم دقيق بين السلاح والجسم ولا حل لانزلاق القدم ولا تصادم الرفيق.
- الاستئناف في نفس جلسة Colab فقط (انقطاع الجلسة يفقد الكاش).
- الواجهة: مسودة واحدة لكل ملف تعريف ارتباط، لا حسابات، ولا مزامنة مع GitHub.
- ثلاث بنى تمثل القاموس: `catalog.py` و`catalog.json` و`AGENTS.md`: عدّلها معًا.
