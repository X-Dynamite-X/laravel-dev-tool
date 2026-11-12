# خطة إصلاح وتطوير Laravel Dev

> خطة عمل لحل كل المشاكل التي ظهرت في مراجعة 2026-10-23 وإضافة الميزات المقترحة.
> كل مهمة فيها: المشكلة، الملفات، خطوات التنفيذ، وطريقة التحقق.
> علّم المهمة بـ `[x]` عند إنهائها. نفّذ المراحل بالترتيب: كل مرحلة تعتمد على ما قبلها.

## قواعد عامة للتنفيذ

- الواجهة في `ui/web` (HTML/CSS/JS بدون build step)، والطلبات تمر عبر `api_*` في `ui/backend.py`.
- أي شيء يحتاج root يمر عبر الـ CLI `bin/laravel-dev`، ويُتحقق من كل مدخل في `build_action()` في `ui/sites.py`.
- العمليات الطويلة (> ثانيتين) تُنفذ كـ **task** (تظهر في Activity) وليس داخل `api_*` مباشرة.
- لا رسالة نجاح إلا إذا نجحت العملية فعلاً. الفشل الجزئي يُعرض كفشل جزئي.
- الفحوصات بعد كل مهمة:
  ```bash
  python3 -m py_compile ui/*.py && for f in ui/web/*.js; do node --check "$f"; done && bash -n bin/laravel-dev core/*.sh
  ```
- اختبر الواجهة في وضع demo (`python3 -m http.server -d ui/web 4111`) **و** في التطبيق الحقيقي، لأن الـ demo يستخدم بيانات وهمية ولا يكشف أخطاء الـ backend.
- اختبر ميزات Laravel على مشروع حقيقي (مثلاً `~/Desktop/proj/laravel/DynamiteGo`، Laravel 12).

---

## المرحلة 0: البنية المشتركة (تُبنى أولاً لأن مراحل لاحقة تعتمد عليها)

### 0.1 [x] منع تراكم طلبات الـ polling
- **المشكلة:** `setInterval` في `laravel_dev.js` يرسل طلباً جديداً حتى لو لم ينتهِ السابق، والـ backend فيه 6 خيوط فقط.
- **الملفات:** `ui/web/laravel_dev.js` (logs: سطر ~316، queue: سطر ~653)
- **التنفيذ:**
  - دالة مساعدة واحدة `poll(fn, ms)` تستخدم `setTimeout` بعد انتهاء الطلب السابق (وليس `setInterval`).
  - تتوقف عندما تكون النافذة مخفية (`document.hidden`) وتستأنف عند الظهور.
  - `destroy()` يلغيها.
- **التحقق:** إبطاء الـ backend اصطناعياً (`time.sleep(10)` في `api_queue_status`) ← لا يوجد أكثر من طلب واحد معلّق في نفس الوقت.

### 0.2 [x] عدم مسح حالة التبويب عند انتهاء أي مهمة
- **المشكلة:** `onTaskEvent` ← `refreshSites` ← `loadDrawer` ← `renderDrawer` يعيد تركيب التبويب كاملاً، فيضيع ناتج Tinker والرسالة المختارة في Mailbox وأي نموذج غير محفوظ.
- **الملفات:** `ui/web/app.js` (`refreshSites`, `loadDrawer`, `renderDrawer`), `ui/web/laravel_dev.js`
- **التنفيذ:**
  - `renderDrawer` يعيد تركيب التبويب فقط إذا تغيّر الموقع أو التبويب.
  - غير ذلك يستدعي `LaravelDev.update(site)` الذي يحدّث بطاقات الحالة فقط (worker، scheduler، reverb).
  - إذا كانت المهمة المنتهية تخص التبويب الحالي (مثل `worker-config`) يُسمح بإعادة التركيب.
- **التحقق:** اكتب كوداً في Tinker وشغّله، ثم شغّل `git fetch` لنفس الموقع ← الناتج يبقى.

### 0.3 [x] إظهار أخطاء الـ polling بدل ابتلاعها
- **الملفات:** `ui/web/laravel_dev.js` (كل `catch { }`)
- **التنفيذ:** شريط صغير أعلى التبويب "Couldn't refresh: <error> · Retry" يختفي عند النجاح التالي. لا toast متكرر كل 3 ثوانٍ.

### 0.4 [x] تشغيل artisan عبر bootstrap مع إخراج JSON
- **المشكلة:** `schedule:list --json` و`queue:failed --json` غير موجودين في Laravel 12، والتحليل النصي هش.
- **الملفات:** `ui/laravel_dev.py`
- **التنفيذ:**
  - دالة `run_php_json(path, php_bin, script, timeout)` مبنية على `_run_bootstrap_fallback`، تُرجع JSON مفسّراً أو ترفع خطأ واضحاً.
  - تضبط `error_reporting(E_ALL & ~E_DEPRECATED)` داخل السكربت حتى لا تخرب تحذيرات PHP 8.5 الإخراج.
  - تُميّز بين: لا vendor، خطأ اتصال DB، خطأ PHP.
- **التحقق:** على DynamiteGo (قاعدة غير موجودة) ← الخطأ يظهر "Unknown database 'DynamiteGo'" وليس قائمة فارغة.

---

## المرحلة 1: إصلاحات حرجة (معلومات خاطئة أو خطر فقدان بيانات)

### 1.1 [x] نسخ احتياطي حقيقي لقواعد البيانات
- **المشكلة:** نسخة "db" لـ MySQL/PostgreSQL فيها سطر تعليق فقط، و"full" فيها `dump.sql` فارغ، والاسترجاع يرجع نجاحاً بدون فعل شيء، و`database.sqlite` يُختار حتى لو كان المشروع على MySQL.
- **الملفات:** `ui/laravel_dev.py` (`create_backup`, `restore_backup`, `_find_sqlite_file`), `ui/backend.py`, `ui/sites.py`, `ui/web/laravel_dev.js`
- **التنفيذ:**
  1. قراءة اتصال المشروع من `.env`: `DB_CONNECTION`, `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD` أو `DB_URL`. أعد استخدام منطق قراءة `.env` الموجود في `database.py`.
  2. `_find_sqlite_file` يُستخدم فقط إذا كان `DB_CONNECTION=sqlite`.
  3. MySQL/MariaDB: `mysqldump --single-transaction --routines --triggers --no-tablespaces` مع كلمة المرور عبر `MYSQL_PWD` في env (وليس argv)، والإخراج يُضغط مباشرة إلى `.sql.gz`.
  4. PostgreSQL: `pg_dump --no-owner` مع `PGPASSWORD`.
  5. إذا لم توجد الأداة (`mysqldump`/`pg_dump`) ← خطأ واضح يذكر الحزمة المطلوبة، **وليس** ملفاً فارغاً.
  6. الاسترجاع: `mysql` / `psql` من الملف. SQLite: نسخ الملف القديم إلى `.bak` ثم استبداله (وليس `executescript` فوق قاعدة موجودة).
  7. الاسترجاع يُرجع `ok: False` عند أي حالة غير مدعومة.
  8. الإنشاء والاسترجاع يعملان كـ task (يظهر التقدم في Activity) عبر `build_action("backup", …)`.
  9. التحقق من `custom_name` بـ regex `^[A-Za-z0-9._-]+$`.
  10. `tar.extract(..., filter="data")`.
  11. لا تنشئ `storage/app/backups` في `list_backups`، فقط في `create_backup`.
  12. `manifest.json` يحتوي `db_driver` و`db_name` و`tables` لعرضها قبل الاسترجاع.
- **التحقق:**
  - مشروع MySQL فيه بيانات ← نسخة ← حذف جدول ← استرجاع ← البيانات رجعت.
  - إزالة `mysqldump` من PATH ← رسالة خطأ واضحة، لا ملف.
  - مشروع SQLite ← نسخة ← استرجاع.

### 1.2 [x] Failed Jobs تظهر فعلاً
- **المشكلة:** القائمة فارغة دائماً في Laravel 9+ والواجهة تقول "healthy".
- **الملفات:** `ui/laravel_dev.py` (`_fetch_failed_jobs`, `get_queue_status`), `ui/web/laravel_dev.js`
- **التنفيذ:**
  - استخدام `run_php_json` (0.4) مع `app('queue.failer')->all()` وإرجاع: id, uuid, connection, queue, class (من `payload.displayName`), failed_at, exception.
  - دمج failed + pending في استدعاء PHP **واحد** بدل 3.
  - `get_queue_status` يُرجع `error` عند الفشل، والواجهة تعرضه بدل "healthy".
  - إضافة عدد الـ jobs حسب كل queue (`jobs` table) إذا كان driver = database. وإذا كان redis: `Queue::size($queue)`.
- **التحقق:** إنشاء job يرمي exception في DynamiteGo (بعد إنشاء القاعدة) ← تظهر في القائمة، Retry وForget يعملان.

### 1.3 [x] قائمة المهام المجدولة و"Run Now"
- **المشكلة:** `Run Now` يشغّل `php artisan php artisan inspire`، وClosure/Job لا تعمل، و`--json` غير موجود.
- **الملفات:** `ui/laravel_dev.py` (`get_schedule_list`, `run_scheduled_task`), `ui/web/laravel_dev.js`
- **التنفيذ:**
  - قراءة المهام عبر `run_php_json`: `app(Schedule::class)->events()` وإرجاع: `expression`, `command` (بعد `normalizeCommand`), `description`, `type` (command / closure / job), `next_due`, `timezone`, `without_overlapping`, `index`.
  - التشغيل بالـ index: `schedule:test --name=<description>` إذا كان متاحاً (Laravel 9+)، أو تشغيل الـ event نفسه عبر bootstrap (`$event->run(app())`).
  - إذا لم يكن ممكناً تشغيل المهمة، الزر يظهر معطّلاً مع tooltip يشرح السبب.
  - التشغيل كـ task وليس `subprocess.run` بمهلة 30 ثانية.
  - الـ polling هنا كل 30 ثانية بدل 6، أو عند الطلب فقط.
- **التحقق:** مشروع فيه `Schedule::command('inspire')` و`Schedule::call(fn…)` و`Schedule::job(...)` ← الثلاثة تظهر بنوعها والتشغيل يعمل.

### 1.4 [x] حفظ الكود المولّد بأمان
- **المشكلة:** يكتب فوق `User.php` دون سؤال، ويحفظ في أول مشروع إذا لم يجد الموقع، واسم الملف قد يحتوي `../`.
- **الملفات:** `ui/database.py` (`save_code_to_project`, سطر ~2080), `ui/backend.py`, `ui/web/database.js`
- **التنفيذ:**
  - التحقق من اسم الملف: `^[A-Za-z0-9_]+\.php$`، والتأكد أن المسار النهائي داخل المجلد المقصود (`resolve()` + `is_relative_to`).
  - إزالة الرجوع إلى `all_sites[0]`. إذا لم يُحدد موقع ← خطأ "Choose a project".
  - إذا كان الملف موجوداً ← الـ backend يرفض مع `exists: true`، والواجهة تسأل: Overwrite / Save as new name / Cancel، مع عرض diff مختصر إن أمكن.
  - Migration: تحذير إذا كان في `database/migrations` ملف `create_<table>_table` مسبقاً.
- **التحقق:** توليد Model لـ `users` ← يُسأل قبل الكتابة. اسم `../../x.php` ← مرفوض.

### 1.5 [x] الـ Vault: يشفّر فعلاً أو يُزال
- **المشكلة:** `encrypt()`/`decrypt()` لا تُستدعيان. كلمات المرور في `connections.json` نص عادي.
- **الملفات:** `ui/vault.py`, `ui/database.py` (`connections.json`), `ui/remote.py`, `ui/backend.py`, `ui/web/productivity.js`
- **التنفيذ:**
  1. عند الحفظ: حقول `password` و`ssh_password` و`passphrase` تمر عبر `vault.encrypt()`، وعند القراءة عبر `vault.decrypt()`.
  2. عند تفعيل الـ Vault: ترحيل كل الأسرار الموجودة وتشفيرها. عند تعطيله: فك تشفيرها وإرجاعها (بعد التحقق من كلمة المرور).
  3. عند القفل: الاتصالات التي تحتاج كلمة مرور تُظهر "Unlock vault to connect" بدل خطأ غامض.
  4. `vault.json` بصلاحيات 600 (`osutil.private_file`).
  5. تغيير كلمة المرور يطلب الكلمة القديمة ويعيد تشفير كل الأسرار.
  6. إزالة التشفير اليدوي البديل: إذا لم تتوفر `cryptography` يُعطّل الـ Vault مع رسالة تشرح كيف تُثبّت (`python3-cryptography`)، وإضافتها إلى `install.sh`.
- **التحقق:** تفعيل ← `connections.json` لا يحتوي أي كلمة مرور مقروءة ← قفل ← محاولة اتصال ← رسالة واضحة ← فتح ← يعمل.

---

## المرحلة 2: مشاكل العمليات

### 2.1 [x] إعادة بناء تبويب Logs
- **الملفات:** `ui/laravel_dev.py` (`parse_laravel_logs`), `ui/backend.py` (`api_log`), `ui/web/laravel_dev.js` (`mountLogs`, `fetchAndRenderLogs`), `ui/web/app.js`
- **التنفيذ:**
  - **قراءة تزايدية:** الواجهة ترسل `offset` و`inode`. الـ backend يُرجع السطور الجديدة فقط، أو `reset: true` إذا تغيّر الملف/صغر حجمه.
  - **عدم إرسال `raw` و`entries` معاً:** واحد حسب الوضع.
  - **إلحاق الإدخالات الجديدة** بدل إعادة رسم كل البطاقات، والحفاظ على الـ traces المفتوحة (معرّف ثابت = offset الإدخال في الملف).
  - **الفلترة والبحث على البيانات المخزنة** في الواجهة، بدون طلب جديد.
  - **دعم قناة daily:** قائمة ملفات `storage/logs/*.log` مرتبة بالأحدث، مع اختيار الملف.
  - **التطبيقات غير Laravel (مصدر app):** عرض raw فقط بدون فلاتر الـ level، والتمرير التلقائي إلى الأسفل إذا كان المستخدم في الأسفل (سلوك `loadLog` القديم).
  - توضيح أن العدادات "in the last 512 KB".
  - زر Follow (تتبع آخر سطر) on/off.
  - حذف الكود الميت في `app.js`: `loadLog`, `logTimer`, معالج `[data-log]`.
- **التحقق:** افتح trace واكتب في السجل من tinker ← الـ trace يبقى مفتوحاً والإدخال الجديد يظهر في الأعلى. مشروع Nuxt ← المخرجات تتبع آخر سطر.

### 2.2 [x] Mailbox لكل مشروع
- **الملفات:** `ui/laravel_dev.py` (mail functions), `ui/web/laravel_dev.js`, `core/ProjectManager.sh` (`configure_project_env`)
- **التنفيذ:**
  - عند ربط المشروع، ضبط `MAIL_MAILER=smtp`, `MAIL_HOST=127.0.0.1`, `MAIL_PORT=1025` إذا كان Mailpit مثبتاً (اختياري من إعداد).
  - التمييز بين المشاريع: Mailpit يدعم tags عبر header `X-Tags`. اقتراح: فلترة حسب `APP_NAME` في From أو حسب tag. بديل بسيط: فلترة بـ `search?query=` في Mailpit API.
  - جلب القائمة فقط (`/api/v1/messages`)، والمحتوى عند فتح الرسالة (`/api/v1/message/<id>`) — بدل 50 طلباً.
  - Clear: يحذف رسائل هذا المشروع فقط (`DELETE` مع IDs)، ونص التأكيد يوضح ذلك.
  - مصدر `laravel.log`: زر Clear معطّل مع tooltip "Emails are part of laravel.log".
  - تحديث تلقائي كل 10 ثوانٍ عبر `poll` (0.1)، مع عداد للرسائل الجديدة.
  - إظهار عنوان Mailpit Web UI (`:8025`) كرابط.
- **التحقق:** مشروعان يرسلان بريداً ← كل واحد يرى بريده. Clear في الأول لا يمس الثاني.

### 2.3 [x] تأكيد قبل Seed → Insert وحماية قواعد السيرفرات
- **الملفات:** `ui/web/database.js` (~1976), `ui/database.py` (`seed_data`, `_generate_mock_value`)
- **التنفيذ:**
  - `confirmModal` قبل الإدخال يذكر: الجدول، العدد، الاتصال.
  - إذا كان الاتصال عبر SSH/سيرفر أو اسم القاعدة يحتوي `prod`: تأكيد بكتابة اسم القاعدة (`requireText`).
  - احترام طول العمود (`varchar(n)` ← قص النص)، و`unique` ← إضافة لاحقة فريدة (uuid قصير)، والأعمدة `NOT NULL` بدون مولّد ← قيمة افتراضية حسب النوع.
  - حد أقصى للعدد في الـ backend (مثلاً 5000).
- **التحقق:** Seed على جدول فيه `email unique` مرتين متتاليتين ← لا يفشل.

### 2.4 [x] Schema Sync لا يخفي الفشل
- **الملفات:** `ui/database.py` (`execute_sync`), `ui/web/database.js`
- **التنفيذ:**
  - خيار "Stop on first error" (افتراضي: on).
  - في PostgreSQL وSQLite: تنفيذ داخل transaction وrollback عند الخطأ. في MySQL (DDL يعمل commit تلقائياً): تحذير صريح في نافذة التأكيد.
  - الواجهة: إذا `failed > 0` ← toast خطأ + عرض قائمة الأوامر الفاشلة مع رسائلها.
- **التحقق:** أمر خاطئ عمداً في المنتصف ← يظهر كفشل ولا يُكمل.

### 2.5 [x] Deploy أكثر أماناً
- **الملفات:** `ui/web/laravel_dev.js` (`mountDeploy`), `ui/remote.py` (`build_task` remote-deploy), `ui/sites.py`
- **التنفيذ:**
  - قبل النشر: فحص git المحلي (`ahead`, `changes` موجودة في `site_details`). إذا يوجد commits غير مدفوعة ← تحذير مع زر "Push then deploy".
  - خيار maintenance mode: `artisan down --retry=60` قبل و`artisan up` بعد (حتى عند الفشل، عبر `trap`).
  - تسجيل الـ commit قبل النشر في السيرفر (`git rev-parse HEAD > .ld-last-deploy`) وزر Rollback يرجع إليه (`git reset --hard` + composer install + migrate:rollback اختياري بتأكيد).
  - إصدار PHP على السيرفر: يُحفظ مع هدف النشر في `deployments.json` بدل تمرير الإصدار المحلي.
  - سجل آخر عمليات النشر (وقت، commit، نجاح/فشل) في `deployments.json`.
- **التحقق:** commit محلي غير مدفوع ← تحذير. نشر فاشل (migration خاطئة) ← الموقع يرجع من maintenance mode.

### 2.6 [x] Supervisor اختياري عند الإنشاء والربط
- **الملفات:** `core/ProjectManager.sh` (create ~290، link ~484), `bin/laravel-dev`, `ui/sites.py`, `ui/web/app.js` (نافذة New/Link)
- **التنفيذ:**
  - إعداد `AUTO_QUEUE_WORKER` في `config.env` (افتراضي `0`).
  - خيار `--worker` في `create` و`link`، وcheckbox "Start a queue worker" في نوافذ الإنشاء والربط.
  - بدونه: لا تثبيت لـ supervisor ولا worker.
- **التحقق:** ربط مشروع بدون الخيار ← لا يوجد ملف في `/etc/supervisor/conf.d/`.

### 2.7 [x] أمان مُشغِّل Tinker والأوامر
- **الملفات:** `ui/laravel_dev.py`, `ui/backend.py`
- **التنفيذ:**
  - تتبع عمليات Tinker الجارية وقتلها عند إغلاق التطبيق أو عند تشغيل جديد لنفس الموقع.
  - زر Stop في واجهة Tinker.

---

## المرحلة 3: تحسينات الواجهة (UI/UX)

### 3.1 [x] تبسيط الـ drawer
- **الملفات:** `ui/web/app.js` (`renderDrawer`), `ui/web/style.css`
- **التنفيذ:**
  - Quick actions: Browser, Editor, Folder, Terminal, Database فقط (الإجراءات الخارجية). البقية موجودة كتبويبات.
  - التبويبات: Overview · Environment · Logs · Tinker · Queues & Cron · Mail · Deploy · Git. عند ضيق العرض: آخرها تحت قائمة "More".
  - تذكّر آخر تبويب لكل موقع (localStorage مع try/catch).
- **التحقق:** نافذة 1220px ← الأزرار في سطر واحد.

### 3.2 [x] حالات فارغة توجّه المستخدم
- Deploy بدون سيرفر: "Link a server" مع زر يفتح صفحة Servers.
- Mail بدون Mailpit وبدون بريد: شرح سطرين + زر "Install Mailpit" (عبر الـ CLI).
- Queues بدون worker: زر Set up worker في نفس المكان.
- Logs بدون ملف: "No logs yet — errors will appear here".

### 3.3 [x] توحيد الألوان والأنماط
- **الملفات:** `ui/web/style.css`, `ui/web/laravel_dev.js`, `ui/web/database.js`
- **التنفيذ:**
  - استبدال `#ff4a1c` الثابت بـ `var(--accent)`، والأحمر والأصفر والأخضر بـ `var(--red)` و`var(--amber)` و`var(--green)` (تعريفها في `:root` ونسخة dark إن لم تكن موجودة).
  - نقل `style="…"` المضمّنة في `laravel_dev.js` إلى classes في `style.css`.
- **التحقق:** `grep -c 'style="' ui/web/laravel_dev.js` ينخفض بشكل كبير. الثيمان الفاتح والداكن متطابقان بصرياً مع البقية.

### 3.4 [x] مؤشرات في قائمة المواقع
- chips لكل موقع: Queue (running/stopped)، Cron (on)، Reverb، HTTPS، عدد أخطاء السجل اليوم.
- يتطلب أن تُرجع `list_sites` حالة cron بشكل رخيص: قراءة `crontab -l` **مرة واحدة** لكل القائمة وليس لكل موقع.

### 3.5 [x] Backup مع تقدّم وإلغاء
- يعتمد على 1.1 (tasks). عرض حجم النسخة المتوقع قبل البدء (حجم `storage/app/public` + حجم القاعدة).

### 3.6 [x] إمكانية الوصول ولوحة المفاتيح
- `aria-label` للأزرار ذات الأيقونة فقط، وfocus مرئي، و`Esc` يغلق النوافذ، والتنقل بين التبويبات بالأسهم.
- تشغيل skill `a11y-debugging` على الواجهة في وضع demo بعد الانتهاء.

---

## المرحلة 4: ميزات جديدة

> كل ميزة مستقلة. الترتيب حسب الفائدة مقابل الجهد.

### 4.1 [x] إشعارات سطح المكتب
- **ما تفعله:** إشعار عند job فاشل جديد، ERROR جديد في السجل، بريد جديد، فشل task.
- **التنفيذ:** خيط خلفي في `backend.py` كل 30 ثانية يفحص (حجم/inode السجل، عدد failed_jobs عبر `run_php_json` كل دقيقتين، Mailpit). الإشعار عبر `Gio.Notification` في `shell_gtk.py` و`notify-send` كبديل. إعداد on/off لكل نوع في Settings.
- **الملفات:** `ui/backend.py`, `ui/shell_gtk.py`, `ui/shell_webview.py`, `ui/web/app.js` (Settings)

### 4.2 [x] Route list
- **التنفيذ:** `artisan route:list --json` (موجود في Laravel) ← تبويب فرعي في Overview أو تبويب "Routes": بحث، فلترة بالـ method، فتح الـ controller في المحرر (`file:line` عبر Reflection في `run_php_json`).
- **الملفات:** `ui/laravel_dev.py`, `ui/backend.py`, `ui/web/laravel_dev.js`

### 4.3 [x] إكمال تلقائي لأوامر artisan
- **التنفيذ:** `artisan list --format=json` مرة واحدة لكل موقع (cache حسب mtime لـ `composer.lock`) ← `<datalist>` أو قائمة اقتراحات في حقل `php artisan` وفي Command Palette.

### 4.4 [x] Doctor (فحص صحة المشروع)
- **الفحوصات:** مفاتيح `.env.example` الناقصة في `.env`، `APP_KEY` فارغ، `storage:link` مفقود، صلاحيات `storage` و`bootstrap/cache`، `vendor` غير موجود أو أقدم من `composer.lock`، `node_modules`، migrations غير منفذة (`migrate:status`)، config/route cache قديم، اتصال DB، Redis.
- كل فحص له زر Fix عندما يكون الإصلاح آمناً (`key:generate`, `storage:link`, `composer install`, `migrate`).
- **الملفات:** `ui/laravel_dev.py` (دالة `doctor(path)`), واجهة في Overview.

### 4.5 [x] Dumps viewer
- **التنفيذ:** تشغيل خادم dumps داخل التطبيق (Symfony VarDumper server protocol على `127.0.0.1:9912`)، وضبط `VAR_DUMPER_FORMAT=server` و`VAR_DUMPER_SERVER=127.0.0.1:9912` في `.env` عند التفعيل. عرض الـ dumps مع الملف والسطر والوقت.
- **ملاحظة:** البروتوكول serialized PHP؛ الأسهل تشغيل `php artisan dump-server --format=html` كعملية خلفية وقراءة مخرجاتها.

### 4.6 [x] إدارة PHP: Xdebug وphp.ini والإضافات
- **التنفيذ (CLI جديد `PHPManager.sh`):** `laravel-dev php <version> xdebug on|off`، `php-ini <version> <key> <value>` (memory_limit, upload_max_filesize, max_execution_time)، `php-ext <version> install <ext>` عبر مدير الحزم. ثم إعادة تشغيل php-fpm.
- **الواجهة:** قسم في Services أو Settings لكل إصدار PHP.

### 4.7 [x] خدمات إضافية بنقرة
- Mailpit (تثبيت + systemd user service)، Meilisearch، MinIO، Redis. كل خدمة: تثبيت، تشغيل/إيقاف، رابط الواجهة، وزر "Use in this project" يكتب متغيرات `.env` المناسبة.
- **الملفات:** `core/` (مدير جديد `ServiceManager.sh`), `ui/sites.py` (`SERVICES`, `UNIT_RE`), `bin/laravel-dev` (`service`).

### 4.8 [x] Share / Expose من الواجهة
- الـ CLI فيه `expose` أصلاً. إضافة زر Share في Overview: local / LAN (مع QR للرابط) / Cloudflare tunnel (مع نسخ الرابط العام وإيقافه).

### 4.9 [x] تشغيل الاختبارات
- `artisan test` أو `vendor/bin/pest` مع `--log-junit` إلى ملف مؤقت ← عرض النتائج (نجح/فشل/وقت) وفتح الاختبار الفاشل في المحرر. تشغيل ملف واحد أو filter.

### 4.10 [x] تدقيق الحزم
- `composer audit --format=json` و`composer outdated --direct --format=json` و`npm audit --json` ← بطاقة في Overview بعدد الثغرات والحزم القديمة، وزر تحديث (كـ task).

### 4.11 [x] Supervisor: برامج مخصصة وschedule:work
- **التنفيذ:** في تبويب Supervisor قائمة برامج للمشروع: queue worker (موجود)، `reverb:start`، `pulse:check`، `schedule:work`، أمر مخصص. كل برنامج ملف `laravel-dev-<project>-<program>.conf`.
- نقل Reverb من ملف PID إلى Supervisor (اختياري).
- Scheduler: خيار "Run with schedule:work (Supervisor)" بديلاً عن cron، للمهام التي تعمل كل بضع ثوانٍ.
- **الملفات:** `core/SupervisorManager.sh`, `bin/laravel-dev` (`worker-config`)، `ui/sites.py`, `ui/web/laravel_dev.js`

### 4.12 [x] آخر تشغيل لكل مهمة مجدولة
- تحليل `laravel-dev-<project>-schedule.log` (أسطر `Running [...] ... DONE/FAIL`) ← عرض آخر تشغيل ونتيجته ومدته بجانب كل مهمة. إشعار عند الفشل (يعتمد على 4.1).

### 4.13 [x] Git من الواجهة
- تبديل الفرع (قائمة الفروع المحلية والبعيدة)، commit للملفات المعدلة مع رسالة، عرض diff ملف، stash. كل عملية عبر task.
- **الملفات:** `core/GitManager.sh`, `ui/sites.py`, `ui/web/app.js` (`gitTab`).

### 4.14 [x] Horizon / Telescope / Pulse
- إذا كانت الحزمة مثبتة: زر يفتح `/<horizon|telescope|pulse>` في المتصفح، وحالة Horizon (`horizon:status`) في بطاقة الـ worker.

### 4.15 [x] نسخ احتياطي مجدول وخارجي
- يعتمد على 1.1: جدولة نسخة يومية/أسبوعية لكل مشروع (سطر cron ثانٍ بعلامة `# laravel-dev:<project>:backup`)، الاحتفاظ بآخر N نسخ، ورفع اختياري إلى سيرفر SSH محفوظ (`scp` عبر اتصال `remote.py`).

### 4.16 [x] واجهة عربية ودعم RTL
- **التنفيذ:** ملف نصوص `ui/web/i18n.js` بمفاتيح (`en`, `ar`) ودالة `t(key)`. استبدال النصوص الثابتة تدريجياً. `dir="rtl"` على `<html>` عند العربية، واستخدام خصائص CSS منطقية (`margin-inline-start` بدل `margin-left`).
- اختيار اللغة في Settings.
- **ملاحظة:** جهد كبير؛ ابدأ بالبنية + صفحة Sites والـ drawer، ثم البقية.

### 4.17 [x] تحديث تلقائي للتطبيق
- فحص أحدث إصدار من المستودع العام (GitHub releases API) عند التشغيل مرة يومياً، ومقارنة بـ `VERSION`، وزر "Update" يحمّل الـ installer ويتحقق من sha256 ثم يشغله.

---

## ترتيب التنفيذ المقترح

| الأولوية | المهام | السبب |
|---|---|---|
| 1 | 0.4 ← 1.2 ← 1.3 | بنية مشتركة صغيرة تصلح معلومتين خاطئتين |
| 2 | 1.1 | خطر فقدان بيانات |
| 3 | 1.4 | خطر الكتابة فوق ملفات المستخدم |
| 4 | 0.1 ← 0.2 ← 0.3 | أساس لكل التبويبات |
| 5 | 2.1 | أكثر تبويب يُستخدم |
| 6 | 1.5 | أمان |
| 7 | 2.2 ← 2.3 ← 2.4 ← 2.5 ← 2.6 ← 2.7 | مشاكل العمليات |
| 8 | 3.1 ← 3.3 ← 3.2 ← 3.4 ← 3.5 ← 3.6 | الواجهة |
| 9 | 4.4 ← 4.1 ← 4.2 ← 4.3 ← 4.11 ← 4.12 | أعلى فائدة بجهد معقول |
| 10 | بقية المرحلة 4 | حسب الحاجة |

## بعد كل مرحلة

- [x] تحديث `PROJECT_SUMMARY.md` و`README.md` بما تغيّر (أوامر CLI، ملفات جديدة).
- [x] تحديث بيانات الـ demo في `app.js` (`Demo.handle`) للـ APIs الجديدة.
- [x] تشغيل الفحوصات واختبار التطبيق الحقيقي على مشروع Laravel 12.

---

# الجولة الثانية: مراجعة 2026-10-23 بعد تنفيذ المراحل 0–4

## المرحلة 5: نتائج مراجعة التنفيذ

### 5.1 [x] أُصلحت أثناء المراجعة (للتوثيق)
| المشكلة | الملف | الأثر قبل الإصلاح |
|---|---|---|
| `sites` و`socket` و`sys` غير مستوردة | `ui/laravel_dev.py` | النسخ المجدول، والرفع إلى سيرفر، وتدقيق الحزم تنهار بـ `NameError` |
| `osutil` غير مستورد | `ui/shell_webview.py` | الإشعارات على macOS/Windows تنهار |
| سكربت PHP في `get_schedule_list` فيه `\"` داخل نص Python عادي | `ui/laravel_dev.py` | Parse error: المهام المجدولة لا تظهر أبداً |
| "Run Now" لا يلتقط مخرجات الأوامر ولا `exitCode` | `ui/laravel_dev.py` | يقول "نجح" حتى عند الفشل |
| `$event->mutex()` بدل الخاصية `$event->mutex` | `ui/laravel_dev.py` | حالة القفل لا تُكتشف |
| `supervisorctl status` يحتاج root | `ui/sites.py` | كل البرامج تظهر "stopped" وهي تعمل |
| `split("_")[0]` في اسم البرنامج، والـ glob يلتقط برامج مشاريع أخرى | `ui/sites.py` | حالة خاطئة لـ `log_sys`، ومشروع `back` يرى برامج `back-end` |
| Dumps: `php -r` مع `<?php` | `ui/dumps.py` | الـ Dumps لم تعمل أبداً |
| Dumps: `unserialize` بدون `allowed_classes` | `ui/dumps.py` | تنفيذ كود عبر object injection من أي عملية محلية |
| Dumps: إغلاق الاتصال بعد أول سطر | `ui/dumps.py` | ضياع الـ dumps المتعددة في الطلب الواحد |
| `envfile.from_dict` غير موجودة، و`VAR_DUMPER_SERVER` وحده لا يكفي | `ui/backend.py` | زر تفعيل الـ Dumps يفشل دائماً |
| `backup-run` و`backup-prune` يلصقان قيماً داخل كود Python | `bin/laravel-dev` | حقن كود عبر اسم السيرفر في سطر cron |
| حذف/فك ربط المشروع لا يحذف سطر النسخ المجدول، و`uninstall.sh` كذلك | `core/ProjectManager.sh`, `uninstall.sh` | نسخ ليلي فاشل لمشاريع محذوفة |
| `php-ini` يكتب قيمة غير مفحوصة في php.ini كـ root | `bin/laravel-dev`, `ui/sites.py` | حقن إعدادات مثل `auto_prepend_file` |
| glob ملفات xdebug داخل علامات تنصيص | `core/PHPManager.sh` | Xdebug لا يتبدّل على Fedora/Arch |
| Mailpit وMinIO يستمعان على كل الواجهات | `core/ServiceManager.sh` | البريد وMinIO (بكلمة مرور افتراضية) مكشوفان على الشبكة |
| الإشعارات تُرسل من خيط خلفي، وفحص الـ jobs بـ `php` الافتراضي | `ui/backend.py` | عدم استقرار GTK، وإصدار PHP خاطئ |
| `origin/HEAD` يظهر كفرع اسمه `origin` | `ui/sites.py` | فرع وهمي في قائمة Git |
| عدادات السجل تُستبدل بإحصاءات الدفعة الجديدة فقط | `ui/web/laravel_dev.js` | العدادات تهبط إلى 0 كل 3 ثوانٍ |
| المسارات معكوسة في الواجهة العربية | `ui/web/style.css`, `ui/web/app.js` | `Sites/shop/~` بدل `~/Sites/shop` |

### 5.2 [x] إغلاق الخدمات المكشوفة على هذا الجهاز (يدوي، يحتاج sudo)
- **المشكلة:** وُحدات Mailpit وMinIO المثبتة حالياً أُنشئت قبل الإصلاح وتستمع على `*:8025`, `*:1025`, `*:9000`, `*:9001`، وMinIO بكلمة مرور `minioadmin`، وكلاهما يعمل كـ root.
- **التنفيذ:**
  - أمر CLI جديد `laravel-dev service-repair <mailpit|minio|meilisearch>` يعيد كتابة الـ unit بالقالب الجديد ويعيد التشغيل.
  - تشغيل الخدمات بمستخدم مخصص (`User=laravel-dev` أو المستخدم الحالي) مع ملكية مجلد البيانات.
  - MinIO: توليد كلمة مرور عشوائية عند التثبيت وحفظها في الـ Vault، وعرضها في الواجهة.
  - تثبيت Mailpit من ملف الإصدار مع التحقق من checksum بدل `curl … develop/install.sh | bash`.
- **التحقق:** `ss -ltn` لا يُظهر `*:8025` أو `*:9000`.

### 5.3 [x] Workers قديمة تعمل كـ root
- **المشكلة:** `laravel-dev-DynamiteGo.conf` و`laravel-dev-log_sys.conf` فيهما `user=root` (من نسخة قديمة). الملفات التي يكتبها الـ worker في `storage/` تصبح ملك root.
- **التنفيذ:** فحص في Doctor (4.4) وتبويب Supervisor: إذا كان `user=root` يظهر تحذير وزر "Recreate worker" (يشغّل `worker-setup`).

### 5.4 [x] رابط فحص التحديثات خاطئ
- **المشكلة:** `ui/sites.py` يستخدم `api.github.com/repos/dynamite/laravel-dev-tool` (404). النتيجة الفاشلة تُخزن 24 ساعة.
- **التنفيذ:** نقل اسم المستودع العام إلى `config/config.env` (`UPDATE_REPO=owner/name`)، وعدم تخزين النتيجة عند الخطأ.
- **ملاحظة:** الخطة 4.17 ذكرت "تحميل الـ installer والتحقق من sha256"، والموجود حالياً فحص ورابط فقط (هذا آمن، لكن الخطة لم تكتمل).

### 5.5 [x] Dumps: تحسينات متبقية
- السكربت يستخدم `vendor/autoload.php` لأول مشروع وPHP الافتراضي لكل dump، ويستدعي `list_sites()` لكل dump. الأفضل: ربط المشروع من `project_dir` في الـ context، واستخدام autoload وPHP المشروع، وتخزين خريطة المسارات مؤقتاً.
- الخادم يبدأ دائماً مع التطبيق ويحجز المنفذ 9912، فيتعارض مع `php artisan dump-server`. الأفضل: يبدأ عند أول تفعيل لموقع، وإذا كان المنفذ محجوزاً تظهر رسالة واضحة.
- HTML الناتج يحتوي سكربت `Sfdump` لا يعمل داخل `innerHTML`، فالتوسيع/الطي معطّل. الحل: عرض كل dump داخل `iframe sandbox="allow-scripts"` بدون `allow-same-origin`.
- إذا كان `config:cache` مفعّلاً لا يُقرأ `.env`، فلا يصل `VAR_DUMPER_FORMAT`. الـ API يُرجع `config_cached`؛ الواجهة يجب أن تعرض "Run config:clear".

### 5.6 [x] الواجهة العربية: نصوص غير مترجمة
- عنوان صفحة Sites، و"Add site"، و"Search sites"، و"Found in … but not linked"، و"Link"، والعنوان الفرعي (عدد المواقع)، وأغلب نصوص `laravel_dev.js` و`database.js`.
- **التنفيذ:** سكربت فحص بسيط يبحث عن نصوص إنجليزية ثابتة داخل template strings غير ملفوفة بـ `t()`، وتشغيله في CI أو قبل الإصدار.
- خط عربي: `Cairo`/`Tajawal` مذكوران في CSS لكنهما غير مضمّنين؛ تضمين خط محلي (woff2) في `ui/web/` أو الاعتماد على `Noto Sans Arabic` المتوفر في أغلب التوزيعات.

### 5.7 [x] تحسينات صغيرة
- `mysqldump`: قراءة stderr بالتوازي (خيط أو `communicate`) لتجنب التعليق إذا كتب تحذيرات كثيرة.
- MariaDB 11 يضيف سطر `/*M!999999\- enable the sandbox mode */` في بداية الـ dump، وهذا يفشل عند الاسترجاع إلى MySQL. حذف السطر عند الاسترجاع إذا كان الخادم MySQL.
- جدولة النسخ مكتوبة مرتين (Python في `set_backup_schedule` وBash في `enable_backup_cron`): إبقاء واحدة فقط (الـ CLI)، واستدعاؤها من Python.
- `git checkout origin/master` يضع المشروع في detached HEAD: عند اختيار فرع بعيد، إنشاء فرع محلي يتتبعه (`git switch --track`).
- بيانات الـ demo: `env_read` و`servers` تُرجع `true`، فتبويب Environment فارغ وBackups يعرض خطأ JS في وضع الـ demo.
- `api_log` يضع `raw` في `text` أيضاً: إرسال الحقل مرة واحدة.

---

## المرحلة 6: مراقب الأداء (Performance Monitor)

> الهدف: لكل طلب HTTP يصل للمشروع نعرف: المدة، الحالة، الذاكرة، عدد الاستعلامات ومدتها، أبطأ استعلام، N+1، طلبات HTTP الخارجية، الكاش، والـ jobs. بدون إبطاء ملحوظ ودون تعديل كود المستخدم إلا بموافقته.

### التصميم: مستويان

```
المستوى 1 (بدون تثبيت)          المستوى 2 (حزمة dev اختيارية)
nginx access log بصيغة JSON      laravel-dev/profiler (composer --dev, path repo)
  ↓ كل طلب: الوقت، الحالة،          ↓ DB::listen, RequestHandled, JobProcessed,
    الحجم، upstream time              ResponseReceived (HTTP client), Cache events
  ↓                                ↓ UDP غير حاجب → 127.0.0.1:9913
ui/perf.py يقرأ الملف تزايدياً  ←  ui/perf.py يستقبل ويجمّع في الذاكرة + SQLite
                 ↓
        تبويب "Performance" في الـ drawer
```

### 6.1 [x] المستوى 1: توقيت الطلبات من Nginx
- **الملفات:** `config/nginx-template.conf`, `config/nginx-proxy-template.conf`, `core/NginxManager.sh`, `ui/perf.py` (جديد), `ui/backend.py`
- **التنفيذ:**
  - `log_format laravel_dev_json escape=json '{"t":"$time_iso8601","m":"$request_method","u":"$request_uri","s":$status,"b":$body_bytes_sent,"rt":$request_time,"ut":"$upstream_response_time","ip":"$remote_addr"}';` في ملف `conf.d/laravel-dev-log-format.conf` (مرة واحدة).
  - لكل vhost: `access_log /var/log/nginx/laravel-dev/<site>.json laravel_dev_json;` مع صلاحية قراءة للمستخدم (مجموعة `adm` أو ACL)، و`logrotate` يومي.
  - `ui/perf.py`: قراءة تزايدية (offset/inode مثل السجلات)، وتجاهل الأصول الثابتة (`/build/`, `.css`, `.js`, الصور) افتراضياً.
  - يعمل للتطبيقات غير PHP أيضاً (Next/Nuxt عبر الـ proxy).
- **الواجهة:** قائمة الطلبات (الأحدث أولاً): method، المسار، الحالة (بلون)، المدة (شريط)، الحجم. فلترة: حالة 4xx/5xx، أبطأ من X ms، مسار. ملخص أعلى الصفحة: عدد الطلبات، p50/p95/p99، نسبة الأخطاء، أبطأ 5 مسارات.
- **التحقق:** فتح 10 صفحات ← تظهر بأوقاتها خلال ثانيتين، وp95 يطابق الحساب اليدوي.

### 6.2 [x] المستوى 2: حزمة الـ profiler
- **الملفات:** `php/profiler/` (حزمة composer محلية جديدة: `composer.json`, `src/ProfilerServiceProvider.php`, `src/Collector.php`), `ui/perf.py`, `bin/laravel-dev` (`profiler enable|disable <project>`)
- **التفعيل:** `composer config repositories.laravel-dev-profiler path /opt/laravel-dev/php/profiler` ثم `composer require --dev laravel-dev/profiler:@dev`. Package discovery يسجّل الـ provider تلقائياً. الإلغاء يزيلها. يعمل فقط إذا `APP_ENV=local` و`LARAVEL_DEV_PROFILER=true`.
- **ما يجمعه لكل طلب:**
  - الطلب: method، route name، controller@action، middleware، status، المدة الكلية، زمن الـ boot، الذاكرة القصوى.
  - الاستعلامات (`DB::listen`): SQL مع bindings، المدة، الاتصال، موقع الاستدعاء (أول frame داخل `app/`).
  - HTTP الخارجي (`Http` client events): URL، الحالة، المدة.
  - الكاش: hits/misses/writes.
  - Views المعروضة، والأحداث المطلقة (عددها).
  - Jobs (`JobProcessed`/`JobFailed`): الاسم، المدة، الطابور، المحاولات.
  - Artisan commands والمهام المجدولة: المدة والنتيجة.
- **الإرسال:** عند نهاية الطلب (`terminating`) حزمة JSON واحدة عبر UDP إلى `127.0.0.1:9913` (non-blocking، لا يؤثر إذا كان التطبيق مغلقاً). حد أقصى لحجم الحزمة (قص الـ SQL الطويل، أول 200 استعلام).
- **الاستقبال (`ui/perf.py`):** خادم UDP، حلقة في الذاكرة لآخر 500 طلب لكل موقع، وتخزين اختياري في `~/.config/laravel-dev/perf/<site>.sqlite` للمقارنة التاريخية.
- **التحقق:** صفحة فيها 3 استعلامات ← تظهر بالـ SQL والمدد والموقع في الكود؛ إيقاف التطبيق لا يبطئ المشروع.

### 6.3 [x] تحليلات فوق البيانات
- **N+1:** نفس SQL (بعد إزالة القيم) يتكرر ≥ 5 مرات في طلب واحد من نفس الموقع في الكود ← تنبيه "Possible N+1 at app/Http/Controllers/PostController.php:42" مع اقتراح `->with('relation')`.
- **الاستعلامات البطيئة:** حد قابل للضبط (افتراضي 100ms) ← زر "Explain" يفتح `explain_query` الموجود في مدير قواعد البيانات بنفس الاتصال.
- **الاستعلامات المكررة:** نفس SQL ونفس القيم أكثر من مرة ← اقتراح cache أو memoization.
- **Timeline لكل طلب:** شريط زمني (waterfall): boot ← middleware ← controller ← استعلامات ← view ← response.
- **مقارنة:** "قبل/بعد" لنفس المسار (متوسط آخر 20 طلباً قبل commit معيّن مقابل بعده).
- **تصدير:** نسخ الطلب كـ `curl`، وتصدير HAR للطلبات المختارة.

### 6.4 [x] Profiling عميق عند الطلب (اختياري)
- دعم **SPX** (`php-spx`) أو **Xdebug profiler**: زر "Profile next request" يضبط cookie/trigger للطلب التالي فقط، ثم يعرض أبطأ الدوال (flat profile) أو يفتح الـ flamegraph.
- يعتمد على 4.6 (إدارة إضافات PHP).

### 6.5 [x] الأداء في الإشعارات واللوحة الرئيسية
- chip في قائمة المواقع: p95 آخر 5 دقائق، وعدد أخطاء 5xx.
- إشعار (4.1) عند: 5xx جديد، أو طلب أبطأ من حد معيّن، أو N+1 جديد.

---

## المرحلة 7: ميزات مقترحة أخرى

> مرتبة حسب الفائدة مقابل الجهد. كل واحدة مستقلة.

### 7.1 [x] عارض الـ Models والعلاقات
- `php artisan model:show <Model> --json` (موجود في Laravel 10+): الأعمدة، الأنواع، العلاقات، الـ casts، الـ observers. قائمة كل الـ Models من `app/Models`، وتصفح العلاقات بالنقر، وربطها بـ Hologram في مدير قواعد البيانات.

### 7.2 [x] عارض الأحداث والإعدادات
- `event:list` (أحداث ومستمعون)، و`config:show <file>` مع البحث، و`about --json` (معلومات البيئة والسائقين والكاش) في Overview.

### 7.3 [x] Route tester (بديل Postman خفيف)
- من قائمة المسارات (4.2): زر "Try" يفتح نموذجاً بالـ method والمعاملات (من `{param}` في الـ URI) والـ headers والـ body، مع حفظ token (Sanctum/Passport) لكل موقع في الـ Vault. الطلب يمر عبر Python (لا CORS)، والنتيجة تُربط بطلبها في Performance (6.2).

### 7.4 [x] تجميع الأخطاء (Sentry محلي)
- تجميع إدخالات السجل حسب (نوع الاستثناء + الملف + السطر): عدد المرات، أول وآخر ظهور، وزر "Mark resolved" (يُخزن محلياً). يُغني عن قراءة نفس الخطأ 200 مرة.

### 7.5 [x] معاينة الـ Mailables بدون إرسال
- قائمة `app/Mail/*` ← render أي mailable ببيانات factory (`(new X(...))->render()` عبر `run_php_json`) وعرضه في Mailbox، مع معاينة على عرض الجوال.

### 7.6 [x] مدير الترجمات
- مقارنة ملفات `lang/*` و`lang/*.json` بين اللغات: المفاتيح الناقصة لكل لغة، والمفاتيح غير المستخدمة (بحث `__('...')` و`trans(...)` و`@lang`)، وتحرير سريع مع دعم RTL. مناسب لمشاريع عربية/إنجليزية.

### 7.7 [x] Snapshots سريعة لقاعدة البيانات
- "Save snapshot" / "Restore snapshot" بنقرة (فوق 1.1)، لتجربة migrations أو بيانات اختبار ثم الرجوع. مع اسم ووصف، وربط اختياري بالـ commit الحالي.

### 7.8 [x] مقارنة `.env` بين المحلي والسيرفر
- محرر البيئة يدعم المحلي والسيرفر؛ إضافة عرض diff بينهما (مفاتيح ناقصة/مختلفة، والأسرار مقنّعة)، ونسخ مفتاح من طرف لآخر.

### 7.9 [x] Make: من الواجهة
- نموذج لـ `make:model -mfsc`, `make:controller --resource --api`, `make:request`, `make:job`, `make:event`… بخيارات مقروءة من `artisan list --format=json` (4.3)، وفتح الملفات الناتجة في المحرر.

### 7.10 [x] مساعد ترقية Laravel
- قراءة الإصدار الحالي، ومقارنة بأحدث إصدار، وقائمة الحزم التي تمنع الترقية (`composer why-not laravel/framework ^13`)، ورابط دليل الترقية الرسمي للإصدار المطلوب.

### 7.11 [x] مراقبة توفر المواقع والسيرفرات
- ping دوري (كل دقيقة) لمسار `/up` (Laravel 11+) لكل موقع محلي وسيرفر بعيد، مع سجل التوقف وإشعار عند التعطل.

### 7.12 [x] قوالب إنشاء المشاريع
- عند Create: اختيار starter kit (React / Vue / Livewire / API فقط)، وقاعدة البيانات (MySQL/SQLite/PostgreSQL)، وPest/PHPUnit، وتفعيل Horizon/Reverb/Telescope مباشرة.

### 7.13 [x] تصدير واستيراد الإعدادات
- ملف واحد يحتوي: قائمة المشاريع (المسارات والدومينات وإصدارات PHP)، والسيرفرات، والتفضيلات، بدون أسرار. يفيد عند نقل الجهاز أو مشاركة الإعداد مع الفريق.

### 7.14 [x] تغطية الاختبارات
- فوق 4.9: تشغيل مع `--coverage-clover` (يحتاج Xdebug/PCOV) وعرض نسبة التغطية لكل ملف، وتلوين الأسطر غير المغطاة عند فتح الملف.

---

## ترتيب تنفيذ الجولة الثانية

| الأولوية | المهام | السبب |
|---|---|---|
| 1 | 5.2 ← 5.3 | خدمات مكشوفة على الشبكة، وworkers بصلاحية root |
| 2 | 5.4 ← 5.5 ← 5.7 | إكمال ميزات موجودة لا تعمل بالكامل |
| 3 | 6.1 | قيمة كبيرة بدون تثبيت أي شيء في المشروع |
| 4 | 6.2 ← 6.3 | جوهر مراقب الأداء |
| 5 | 5.6 | إكمال الواجهة العربية |
| 6 | 7.1 ← 7.4 ← 7.3 ← 7.2 | أدوات يومية للمطوّر |
| 7 | 6.4 ← 6.5 ← بقية المرحلة 7 | حسب الحاجة |

---

# الجولة الثالثة: النواقص والتطوير المتقدم (2026-11-10)

## المرحلة 0: أساس الاختبارات الآلية والتحقق
- [x] إنشاء حزمة الاختبارات الآلية `tests/` بمكتبة `unittest` القياسية:
  - `tests/test_build_action.py`: التحقق الصارم من مدخلات الأوامر وحماية النظام من الحقن.
  - `tests/test_envfile.py`: اختبار قراءة وتعديل ملفات `.env` والتعليقات والحقول السرية.
  - `tests/test_error_analyzers.py`: اختبار تشخيص أخطاء GitHub وCloudflare ثنائي اللغة.
  - `tests/test_log_parser.py`: اختبار تحليل سجلات Laravel والـ stack traces.
- [x] إنشاء سكربت التحقق الموحد `scripts/check.sh` لتجميع بايثون، فحص سينتكس JS، فحص نصوص Bash، وتشغيل حزمة الاختبارات بالكامل.

## المرحلة 1: إدارة إصدارات PHP و Node لكل موقع وعزل المشاريع
- [x] `core/PHPManager.sh`: إضافة `php_install_version` (دعم PPA وDebian Sury وRemi على Fedora)، و`php_installable_versions`.
- [x] `core/ProjectManager.sh`: إضافة `isolate_project` و`unisolate_project` لتغيير سوكت Nginx، وتحديث عمال Supervisor، وتحديث مهام Cron، وتوليد ملف `.php-version` في جذر المشروع.
- [x] `core/NodeManager.sh`: دعم إدارة إصدارات Node.js عبر `fnm` / `nvm`، وتثبيت وتحديد إصدار Node لكل مشروع (`node-use`).
- [x] `config/php-shim.sh` و `core/ShimManager.sh`: سكربت PHP Shim خفيف لتوجيه أمر `php` في التيرمينال تلقائياً حسب `.php-version` مع إمكانية التفعيل والتعطيل في `~/.bashrc` و`~/.zshrc`.
- [x] أوامر CLI جديدة في `bin/laravel-dev`: `php-install`، `php-installable`، `isolate`، `unisolate`، `node-install`، `node-use`، `node-versions`، `shim`.
- [x] الواجهة الرسومية:
  - تبديل سريع لإصدار PHP لكل مشروع من بطاقة Overview بزر تطبيق فوري ورابط للرجوع للإصدار الافتراضي.
  - شبكة تثبيت إصدارات PHP (7.4 حتى 8.5) في صفحة Services / PHP مع حالات التثبيت وزر التثبيت الفوري.
  - بطاقة تفعيل وتعطيل الـ CLI Shim في Settings مع مؤشر الحالة (مفعّل / معطّل).

## المرحلة 2: دعم PostgreSQL كامل وقوالب Laravel 12 الرسمية
- [x] `core/DatabaseManager.sh`: إضافة `create_pgsql_database`، وفحص الاتصال `can_connect_pgsql`، وتوليد مستخدم وكلمة مرور آمنة ومنح الصلاحيات.
- [x] `core/ServiceManager.sh`: دعم تثبيت وإصلاح PostgreSQL عبر مدير الحزم (`apt`, `dnf`, `pacman`).
- [x] `core/ProjectManager.sh`: تحديث `create_project` لدعم قوالب Laravel 12 الرسمية (`react`, `vue`, `livewire`, `api`, `blade`) وحزم الإضافات الاختيارية (`filament`, `api`, `horizon`, `telescope`)، وبناء الأصول تلقائياً بـ `npm run build`.
- [x] الواجهة: إضافة خيارات PostgreSQL وقوالب Laravel 12 والإضافات إلى نافذة New Project مع التحقق الصارم في `build_action`.

## المرحلة 3: DNS للنطاقات الفرعية (Wildcard *.test) والمجلدات المركونة (Park)
- [x] `core/DnsManager.sh`: تشغيل `dnsmasq` على منفذ مستقل 5354 وربطه عبر `systemd-resolved` بحل `~test` بدون المساس بالمنفذ 53 العام.
- [x] `config/nginx-park-template.conf` و `core/ParkManager.sh`: قالب vhost موحد للمجلدات غير المربوطة في `~/Sites` على طريقة Laravel Valet.
- [x] أوامر CLI: `laravel-dev dns enable|disable|status` و `laravel-dev park enable|disable|status`.
- [x] الواجهة: بطاقات تفعيل/تعطيل Wildcard DNS والمجلدات المركونة مع شارة "Parked" في قائمة المشاريع.

## المرحلة 4: Laravel Octane فائق السرعة
- [x] `core/OctaneManager.sh`: أوامر `octane enable|disable|reload|status` لدعم محركات FrankenPHP، RoadRunner، و Swoole.
- [x] إدارة العمليات بالخلفية عبر Supervisor، والتحويل التلقائي لـ Nginx إلى Reverse Proxy يدعم WebSockets عبر `create_nginx_proxy`.
- [x] الواجهة: بطاقة تفاعلية متكاملة لـ Laravel Octane في صفحة Overview لكل موقع، توضح الحالة اللحظية، وتتيح تعديل المعالجات، والمراقبة (Watch)، وإعادة التحميل، والإلغاء للرجوع إلى PHP-FPM.

## المرحلة 5: فاحص طلبات الـ Webhooks الواردة وإعادة إرسالها
- [x] البروفايلر الداخلي (`php/profiler/src/Collector.php`): التقاط الـ Webhooks الواردة مع كامل الـ Headers والـ Payload (حتى 256KB) والمدة الزمنية وكود الاستجابة.
- [x] `ui/webhooks.py`: وحدة بايثون قياسية متكاملة لإدارة وفحص وتصفية الـ Webhooks، والتصدير كأمر cURL، وإعادة الإرسال المباشرة (Replay) وتعديل الطلبات (Edit & Replay).
- [x] الواجهة: تبويب فرعي للـ Webhooks في صفحة فاحص الأداء والمراقب، مع نافذة فحص الـ JSON وتنبيهات بخصوص فوارق التوقيت (Tolerance) لمزودي الخدمات مثل Stripe.

## المرحلة 6: وضع Forge للسيرفرات (إدارة ونشر متقدم)
- [x] سكربتات الخادم في `ui/forge_scripts/`:
  - `provision.sh`: تهيئة خوادم Ubuntu/Debian/Fedora وتثبيت Nginx, PHP 8.3/8.4, MySQL, Redis, Supervisor, Composer, Node LTS, وضبط UFW firewall.
  - `create_site.sh`: إنشاء مسار الموقع `/var/www/<domain>/{releases,shared}`، وإنشاء vhost مع `$realpath_root`، وضبط قاعدة البيانات والـ `.env` الآمن.
  - `deploy_atomic.sh`: نشر ذري بدون انقطاع عبر التبديل الآني للرابط الرمزي `ln -sfn ... && mv -Tf ...`، وإعادة تشغيل الطوابير، ومسح Opcache، وحفظ آخر 5 إصدارات.
  - `db_dump.sh`: تصدير قاعدة بيانات التطبيق البعيد وبثها مضغوطة gzip عبر SSH مع استثناء الجداول غير الضرورية.
- [x] `ui/forge.py`: إدارة مهام Forge وعمليات السيرفر البعيد عبر SSH دون الحاجة لأي تبعيات خارجية.
- [x] الربط مع GitHub Hub (توليد Deploy Key على السيرفر وربطه بالمستودع) وCloudflare Hub (إنشاء سجل A تلقائياً وتفعيل الوسيط).
- [x] سحب قاعدة الإنتاج بأمان (`forge-db-pull`): أخذ نقطة استعادة (Snapshot) محلية تلقائياً قبل الاستيراد لحماية البيانات.
- [x] الواجهة: بطاقة تهيئة السيرفر، ومعالج إنشاء الموقع الجديد، وتبويبات درج الموقع البعيد (Deployments, Workers, Cron, SSL, Database).

## المرحلة 7: تعريب الواجهة 100% ودعم RTL
- [x] إضافة 335 مفتاح ترجمة متطابق في كل من `en` و `ar` في `ui/web/i18n.js` مع البوادئ التخصصية (`srv_`, `db_`, `ld_`, `env_`, `pal_`, `insp_`).
- [x] ربط وحدات الخوادم والـ Forge بنظام الترجمة `t("key", fallback)`.
- [x] سكربت الفحص الآلي `scripts/i18n_check.py` للتحقق من تطابق قواميس اللغات 100% وإدراجه في `scripts/check.sh`.

## المرحلة 8: نظام التحديث التلقائي الآمن مع التحقق من البصمة SHA-256
- [x] `ui/sites.py`: تحديث `check_for_updates` للبحث عن ملفات الإصدار المبني `laravel-dev-<version>.tar.gz` وملف التوقيع الرقمي `.sha256` المرافق له من GitHub Releases.
- [x] `build_action("app-update")`: تنزيل الأرشيف، والتحقق الصارم من البصمة الرقمية `hashlib.sha256` وإيقاف العملية عند أي اختلاف، واستخراج الملفات بمرشح الأمان `filter="data"`، وتشغيل `install.sh` الخاص بالإصدار المستخرج.
- [x] اختبارات الوحدة: اختبار التحقق من مهمة التحديث في `tests/test_build_action.py` وضمان اجتياز جميع الفحوصات.

---

# الجولة الرابعة: ميزات التكافؤ الكامل والتفوق على Laravel Herd (2026-11-10)

## المرحلة 1: التوافق مع ملف تكوين الفريق (`herd.yml` / `laravel-dev.yml`)
- [x] `ui/team_config.py`: محرك قراءة وفحص ومقارنة وتصدير ملفات `herd.yml` متوافق 100% مع مواصفات لارافيل الرسمية مع fallback مدمج.
- [x] `core/TeamManager.sh`: إضافة دوال `team_inspect` و `team_apply` و `team_export` لتطبيق عزل إصدار PHP و Node والخدمات آلياً.
- [x] `tests/test_team_config.py`: حزمة اختبارات شاملة لقراءة ملفات الإعداد واكتشاف الفروقات والتصدير.

## المرحلة 2: مساحات عمل فروع Git والنطاقات الفرعية (Branch Workspaces & Subdomains)
- [x] `core/WorkspaceManager.sh`: إدارة مساحات العمل المعزولة عبر `git worktree` وربط كل فرع بنطاق فرعي تلقائي `feature-auth.project.test`.
- [x] تكامل Nginx: إنشاء ملفات vhosts معزولة لكل مساحة عمل مع شهادات SSL الموثوقة والـ FastCGI السريع.
- [x] `tests/test_workspaces.py`: اختبارات آلية لعزل وإنشاء الـ worktrees وقراءة الفروع النشطة.

## المرحلة 3: خادم بروتوكول سياق النماذج المدمج (MCP Server)
- [x] `ui/mcp_server.py`: خادم MCP كامل القياسات عبر JSON-RPC 2.0 (stdio) لكشف المسارات والنماذج والسجلات وتشخيصات Doctor لأدوات الذكاء الاصطناعي (Claude Code, Cursor, Windsurf, Antigravity).
- [x] سطر الأوامر: إضافة أمر `laravel-dev mcp`.
- [x] `tests/test_mcp_server.py`: اختبار تهيئة الخادم، استعراض الأدوات، وتنفيذ طلبات الفحص بنجاح.

## المرحلة 4: تصحيح Xdebug اللحظي الذكي (Just-in-Time Mode)
- [x] `core/PHPManager.sh`: إضافة دالة `php_xdebug_configure_jit` لضبط Xdebug بنمط التريجر الذكي `xdebug.start_with_request=trigger` ليعمل الموقع بأقصى سرعة ولا ينشط المنقح إلا عند الحاجة.
- [x] سطر الأوامر: إضافة أمر `laravel-dev debug <project> artisan <args...>` لتشغيل أوامر Artisan مع تفعيل المنقح فورياً.

## المرحلة 5: شريط استوديو المطور في المتصفح (In-Browser Studio Bar)
- [x] `php/profiler/src/StudioBar.php`: شريط تحكم عائم خفيف وأنيق يُحقن تلقائياً في استجابات HTML للمشاريع المحلية.
- [x] يعرض زمن الاستجابة، استهلاك الذاكرة، عدد استعلامات SQL، المسار الحالي، وزر تفعيل التصحيح وفتح لوحة التحكم.

## المرحلة 6: مساعد البرمجة الذكي وعارض الفروقات (AI Assistant & Diff Viewer)
- [x] `ui/ai_assistant.py`: محرك توليد الفروقات الموحدة (Unified Diff)، وتطبيق التعديلات البرمجية بأمان مع أخذ نسخ احتياطية `.ldbak`، ودعم الاسترجاع الفوري.
- [x] `ui/web/diff_viewer.js`: مكون رسومي لعرض أسطر الإضافة والحذف بدقة وتنسيق.
- [x] `tests/test_ai_assistant.py`: اختبارات آلية لتوليد الـ Diffs وتطبيق التعديلات واسترجاع النسخ الاحتياطية.

## المرحلة 7: تعدد نسخ الخدمات وقواعد البيانات (Multi-Instance Services)
- [x] `core/ServiceManager.sh`: إضافة دوال `service_instance_list` و `service_instance_create` و `service_instance_delete` لتشغيل نسخ مستقلة بمنافذ معزولة (مثل Redis على 6380، MySQL على 3307).

## المرحلة 8: التعريب 100% والتكامل والتحقق النهائي
- [x] إضافة 12 مفتاح ترجمة متطابق في كل من `en` و `ar` في `ui/web/i18n.js` (إجمالي 347 مفتاحاً بنسبة تطابق 100%).
- [x] تمرير جميع الفحوصات واختبارات الوحدة الـ 52 بنجاح عبر `./scripts/check.sh`.


