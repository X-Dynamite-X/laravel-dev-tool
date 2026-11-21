# خطة سد الفجوات مع Laravel Herd

> مبنية على قراءة كاملة لتوثيق Herd لنظام Windows (57 صفحة، 2026-11-12) ومقارنتها بالكود الحالي.
> كل مهمة فيها: ما ينقص، الملفات، خطوات التنفيذ، وطريقة التحقق. علّم المهمة بـ `[x]` عند إنهائها.
> المراحل مرتبة حسب (الفائدة ÷ الجهد). المرحلة 1 لا تحتاج root وتعيد استخدام كود موجود.

## قواعد عامة

- نفس قواعد `PLAN.md`: كل ما يحتاج root يمر عبر `bin/laravel-dev` ويُتحقق من مدخلاته في `build_action()`.
- أوامر الوكلاء الجديدة (`site:*`, `db:*`, `mail:*`, `insights:*`, `status`) تنفذ في Python (`ui/agent_cli.py`)
  لأن البيانات موجودة هناك أصلاً، و`bin/laravel-dev` يحوّلها مباشرة بدون تحميل مديري bash.
- كل أمر يدعم `--json`، ويكتشف الموقع من المجلد الحالي، ويقبل `--site=NAME`.
- لا أمر تفاعلي بدون بديل بالخيارات (الوكلاء لا يجيبون على prompts).
- الفحوصات بعد كل مهمة:
  ```bash
  python3 -m py_compile ui/*.py && for f in ui/web/*.js; do node --check "$f"; done && bash -n bin/laravel-dev core/*.sh
  python3 -m unittest discover -s tests && python3 scripts/i18n_check.py
  ```

---

## المرحلة 1: واجهة الوكلاء (CLI + MCP) — أولوية عالية

### 1.1 [x] بنية `ui/agent_cli.py` وتوجيهها من `bin/laravel-dev`
- **التنفيذ:** محلل خيارات (`--key=value`, `--flag`, وسائط موضعية)، اكتشاف الموقع من `cwd` (أطول مسار مطابق)،
  طباعة جدول أو JSON، رموز خروج واضحة (0 نجاح، 1 فشل/مهلة، 2 استخدام خاطئ).
- **التحقق:** `laravel-dev help` يعرض الأوامر الجديدة؛ `tests/test_agent_cli.py`.

### 1.2 [x] `status`
- فحص صحة: nginx، PHP-FPM لكل نسخة، dnsmasq، Supervisor، Mailpit، خدمات قواعد البيانات، نسخة الأداة.
- `status --json` لوكلاء الذكاء الاصطناعي.

### 1.3 [x] `site:info` و `site:env`
- `site:info`: الرابط، المسار، PHP، Node، نوع المشروع، HTTPS، Octane، الخدمات التي يشير إليها `.env`
  (DB/queue/cache/mail/broadcast)، القدرات (`composer run dev`، Vite، Reverb، Horizon)، الفرع و workspaces.
- `site:env list|get KEY|set KEY VALUE|unset KEY` باستخدام `envfile.apply` (يحفظ التعليقات والترتيب ويقتبس القيم).

### 1.4 [x] أوامر قواعد البيانات
- `db:connection` (driver/host/port/database/user + URL جاهز)، `db:list`، `db:create [NAME]`،
  `db:use NAME [--create]` (يحدّث `DB_DATABASE`)، `db:drop NAME [--force]` (يرفض حذف قاعدة الموقع بدون `--force`).
- يعيد استخدام `DatabaseManager` و`spec_from_env`. SQLite: `db:create` ينشئ الملف.

### 1.5 [x] أوامر البريد (Mailpit)
- `mail:list` (فلاتر `--to --from --subject --since --limit`)، `mail:latest`، `mail:show ID [--format=text|html|raw|json]`،
  `mail:wait` (رسائل تصل بعد بدء الأمر فقط، `--timeout=30`، خروج 1 عند انتهاء المهلة)، `mail:links ID`،
  `mail:attachments ID`، `mail:clear`، `mail:config`.
- يقرأ Mailpit API مباشرة (`/api/v1/search`, `/api/v1/message/{id}`).

### 1.6 [x] أوامر Insights
- `insights:list [--type=query|request] [--limit]`، `insights:analyze [--after=CURSOR]` (N+1، مكرر، بطيء، أخطاء 5xx،
  طلبات بطيئة)، `insights:clear`.
- يقرأ `~/.config/laravel-dev/perf/<site>.sqlite` مباشرة (لا يشغّل خادم UDP في عملية الـ CLI).

### 1.7 [~] أدوات MCP جديدة
- `site_info`, `site_env_get/set`, `db_connection`, `list_mail`, `wait_for_mail`, `mail_links`,
  `insights_list`, `insights_analyze`, `get_status`, `list_php_versions`، والمورد `site_information`، والبرومبت `debug_site`.
- ✅ تمت: 11 أداة جديدة (المجموع 19) + المورد `laravel-dev://site/<name>` + البرومبت `debug_site`.
- ⏳ متبقٍ: الأدوات التي تحتاج root (secure، isolate، تثبيت PHP، تشغيل خدمة). تحتاج طريقة لطلب كلمة المرور من خارج التطبيق (polkit أو تمريرها عبر التطبيق المفتوح)، لأن عملية MCP لا تملك طرفية.

### 1.8 [x] قسم "Local development" في `AGENTS.md`/`CLAUDE.md`
- زر "وكلاء AI" في الأزرار السريعة للموقع + الأمر `site:agents`. يكتب القسم بين علامتين في `AGENTS.md` (يُحدَّث ولا يتكرر)، ويضيف `@AGENTS.md` إلى `CLAUDE.md`.

---

## المرحلة 2: خدمات لكل موقع حسب الفئة — أولوية عالية

### 2.1 [x] `site:services [category] [option]`
- مراجعة: كان التبديل إلى MySQL/PostgreSQL يكتب `root` وكلمة مرور فارغة فوق بيانات الدخول (أُصلح).
- الفئات: database (sqlite/mysql/mariadb/pgsql)، queue (sync/database/redis)، cache (array/database/file/redis)،
  broadcasting (log/null/reverb)، mail (log/mailpit).
- يغيّر مفاتيح الفئة فقط. قبل أول تغيير لكل فئة تُحفظ القيم الأصلية في `.env.laravel-dev-services.bak`،
  و`unmanaged` يستعيدها. SQLite: `DB_DATABASE=database/database.sqlite` وإنشاء الملف.
- **الملفات:** `ui/site_services.py` (جديد)، `ui/agent_cli.py`، `ui/backend.py`.

### 2.2 [x] واجهة: قوائم منسدلة في تفاصيل الموقع
- قائمة لكل فئة، تعرض الخيارات المدمجة + الخدمات المثبتة + القابلة للتثبيت (تثبيت ثم تطبيق).
- عند MySQL/PostgreSQL: اختيار قاعدة موجودة أو إنشاء جديدة.
- تستبدل `apply_service_to_site` الحالية (التي تغيّر cache+queue+session دفعة واحدة).

---

## المرحلة 3: Workspaces كاملة — أولوية عالية

### 3.1 [x] أوضاع قاعدة البيانات `--database=shared|clone|empty` و`--no-migrate`
- مراجعة 2026-11-12: كان `migrate --force` يعمل في وضع shared على قاعدة الموقع الأصلي، وفشل `mysqldump` يُعرض كنسخ ناجح، وقائمة `hooks` تُسقط التطبيق. أُصلحت كلها.
- clone: `mysqldump --routines --triggers --events | mysql`، PostgreSQL `CREATE DATABASE … TEMPLATE`، SQLite نسخ الملف.
- اسم القاعدة `<parent>_<branch>`؛ عند الفشل الرجوع لـ shared مع رسالة.
### 3.2 [x] تعديل `.env`: `APP_URL`, `SESSION_DOMAIN`, `SANCTUM_STATEFUL_DOMAINS`, `DB_DATABASE`
### 3.3 [x] `workspace merge [--push] [--delete]` و `workspace delete --keep-database --keep-files`
### 3.4 [x] تسجيل git worktree موجود + نسخ `vendor`/`node_modules` عند تطابق ملفات lock
### 3.5 [x] قسم `workspaces:` في `laravel-dev.yml`: `database`, `migrate`, `copy`, `env` (مع `{{branch}}` …)، `hooks.after_create/before_delete`، `app_dir`، و`laravel-dev.local.yml`

---

## المرحلة 4: الخدمات — أولوية متوسطة

- [~] 4.1 MongoDB و RustFS في `ServiceManager.sh` + `apply_service_to_site`.
  - مراجعة 2026-11-12: كان التثبيت يطبع نجاحاً حتى لو فشل (`|| true`)؛ صار يفشل بوضوح. MongoDB ليس في مستودعات Debian/Kali (يحتاج مستودع MongoDB)، وأوامر تشغيل RustFS (`--port --data-dir`) تحتاج تحقق من توثيقه.
- [ ] 4.2 نسخ متعددة لنفس الخدمة (MySQL 8.0/8.4، PostgreSQL 14–18) عبر مستودعات التوزيعة أو حاويات/ثنائيات مستقلة، و`services versions`.
  - مراجعة: الموجود هو `services versions` يعرض المثبت فقط؛ لا يوجد تثبيت نسخ متعددة.
- [x] 4.3 `instance clone` (نسخ مثيل مع بياناته).
- [~] 4.4 إضافات PostgreSQL: pgvector و PostGIS (حزم `postgresql-XX-pgvector`, `postgis`).
  - مراجعة: يثبّت الحزمة ويتحقق من وجود ملفات الإضافة الآن؛ لا ينفّذ `CREATE EXTENSION` لقاعدة الموقع.
- [x] 4.5 زر "فتح في TablePlus/DBeaver" مع بيانات الدخول.

## المرحلة 5: Xdebug عند الطلب — أولوية متوسطة

- [x] 5.1 PHP-FPM ثانٍ مستقل لكل نسخة فيه Xdebug: خدمة systemd `laravel-dev-phpX.Y-fpm-debug` تشغّل `php-fpmX.Y --fpm-config /etc/laravel-dev/php/X.Y/php-fpm-debug.conf` مع `PHP_INI_SCAN_DIR=:/etc/laravel-dev/php/X.Y/conf.d` (نفس php.ini + Xdebug)، والمقبس `/run/laravel-dev-phpX.Y-debug/fpm.sock`. يُزال Xdebug من FPM العادي (`phpdismod -s fpm`، Debian/Ubuntu) ويُعاد عند الإيقاف. تُحذف ملفات المجمّع القديمة من `pool.d`.
- [x] 5.2 nginx: `map` على `XDEBUG_SESSION`/`XDEBUG_TRIGGER` (كوكي أو معامل) و`XDEBUG_SESSION_START` → `$laravel_dev_fpm_X_Y`. مواقع الإصدارات القديمة التي تستخدم `fastcgi_pass unix:…` تُحوَّل للمتغير عند التفعيل (مع استرجاعها إن فشل `nginx -t`).
  - متبقٍ: Fedora/Arch يشاركان `xdebug.ini` بين CLI وFPM، فلا يُزال Xdebug من FPM العادي تلقائياً (يظهر تنبيه فقط).
- [x] 5.3 `laravel-dev coverage <project> <cmd…>` بـ `XDEBUG_MODE=coverage`.

## المرحلة 6: أطر عمل غير Laravel (Drivers) — أولوية متوسطة

- [x] 6.1 كشف النوع: WordPress (`wp-config.php`)، Bedrock (`web/wp`)، Craft (`web/index.php`+`craft`)، Statamic، Symfony،
  Drupal، Joomla، Magento، CakePHP، موقع ثابت (`index.html`).
- [x] 6.2 قالب nginx لكل نوع (root + front controller + قواعد خاصة مثل `wp-admin`).
- [x] 6.3 Drivers مخصصة: ملف `~/.config/laravel-dev/drivers/<name>.conf` يحدد root والـ front controller ومسارات السجلات.
- [x] 6.4 `laravel-dev which` يعرض الـ driver المستخدم.

## المرحلة 7: الركن والربط والبروكسي والشهادات — أولوية متوسطة

- [x] 7.1 ركن عدة مجلدات: `park add|remove|paths`.
  - مراجعة: أُصلح `park_dispatcher.php` (كان يعرض مصدر ملفات PHP مثل `wp-config.php` كنص، ولا يقرأ المجلدات تحت PHP-FPM لأنه يعتمد على HOME واسم مستخدم ثابت). المجلدات تُمرَّر الآن عبر `fastcgi_param`.
- [x] 7.2 `proxy NAME URL` / `unproxy` / `proxies` لأي منفذ أو حاوية Docker (باستخدام `nginx-proxy-template.conf`).
- [x] 7.3 `secured`: قائمة الشهادات وتاريخ انتهائها، وتنبيه/تجديد قبل انتهاء شهادة mkcert CA.
- [ ] 7.4 مشاركة بكلمة مرور (basic auth في nginx للنفق) واختيار subdomain.
  - مراجعة: غير منفّذ؛ كان `share` يعلن `--auth/--subdomain` ويتجاهلهما (أُزيلا من نص الاستخدام).
- [x] 7.5 مسار OAuth: صفحة توضح رابط callback عبر النفق العام.
- [x] 7.6 `directory-listing on|off`.

## المرحلة 8: ملف إعداد المشروع — أولوية متوسطة

- [x] 8.1 `laravel-dev.yml`: `aliases`، `secured`، نسخة/منفذ كل خدمة (`port: '${DB_PORT}'`)، `integrations.forge`.
- [~] 8.2 `init` تفاعلي يقترح الخدمات من `.env` + `init --fresh`، ونسخ `.env.example` إن لم يوجد `.env`.
  - مراجعة: كان `init` يمرّر `--fresh` دائماً فيكتب فوق الملف (أُصلح). لا يطبّق إعدادات ملف موجود (PHP/الخدمات) ولا ينسخ `.env.example`.

## المرحلة 9: واجهة التطبيقات — أولوية متوسطة

- [x] 9.1 مفضلة + مجموعات قابلة للطي (محفوظة في prefs).
- [x] 9.2 عرض شبكي/قائمة + ترتيب (الاسم، PHP، Node، المسار، التاريخ).
- [ ] 9.3 صورة معاينة لكل موقع (لقطة WebKit عند الطلب، مخزنة مؤقتاً).
- [x] 9.4 تخصيص الأزرار السريعة وترتيبها.
- [ ] 9.5 اختصارات نظام عامة (Tinker للمشروع النشط، طرفية، بريد، سجلات، تطبيق جديد) عبر Keybinder أو ملف `.desktop` actions.
  - مراجعة: إجراءات `.desktop` كانت تستدعي أوامر غير موجودة (`laravel-dev tinker/terminal/logs/new`)؛ بقي إجراء البريد فقط. يحتاج التطبيق دعم فتح صفحة محددة من سطر الأوامر.

## المرحلة 10: إنشاء التطبيقات و PHP/Node — أولوية متوسطة

- [x] 10.1 خيارات المثبت: Laravel Boost، `--git`، قاعدة البيانات، starter kit مجتمعي (`--using=vendor/pkg`)، التحقق من توفر النطاق.
- [x] 10.2 `php update <ver>` + إشعار عند توفر إصدار فرعي جديد.
- [x] 10.3 إنشاء `.nvmrc` عند اختيار نسخة Node للموقع.

## المرحلة 11: عارض السجلات — أولوية متوسطة

- [x] 11.1 "إخفاء الإدخالات المشابهة" (رقائق قابلة للإزالة، لكل مشروع).
- [x] 11.2 بحث بقيمة `request_id`/`trace_id`/`job_id` عبر كل الملفات.
- [x] 11.3 "All files": خط زمني موحد للتدوير اليومي.
- [x] 11.4 نسخ الإدخال كـ Markdown + اختصارات j/k/e و `/`.

## المرحلة 12: Laravel Cloud — أولوية منخفضة

- [~] 12.1 تكامل مع `cloud` CLI: ربط الحساب، نشر بمراحل Prepare/Build/Release، عرض الرابط.
  - مراجعة: كان يعرض نشراً ناجحاً مزيفاً بدون CLI ورسائل migrations مختلقة (أُصلح: يفشل بوضوح). `link` يكتب ملفاً محلياً ويخمّن الرابط ولا يتصل بـ Cloud.

## المرحلة 13: Studio في المتصفح — أولوية منخفضة (مشروع كبير)

- [ ] 13.1 تشغيل خادم التطوير تلقائياً عند فتح الموقع (`composer run dev`/Vite) مع تأخير أول طلب حتى يجهز Vite، وإيقافه بعد خمول.
  - مراجعة: `vite_ensure` موجود في backend لكن لا يستدعيه شيء (لا nginx ولا PHP ولا الواجهة).
- [~] 13.2 تبويب Agent chat في شريط Studio يستدعي وكيلاً محلياً (opencode / Claude Code) مع diff للمراجعة.
  - مراجعة: كان يصنع diff وهمياً لملف `StudioController.php` ويستدعي opencode بأمر خاطئ (أُصلحا). `claude -p` بدون صلاحيات لا يعدّل الملفات، والطلب ينتظر حتى 5 دقائق داخل استدعاء API.
- [~] 13.3 إشعار عند انتهاء الوكيل، وإملاء صوتي محلي (whisper.cpp) — اختياري.
- [ ] 13.4 تكامل Tinkerwell إن وُجد.
  - مراجعة (13.3 و13.4): `studio_voice_transcribe` و`tinkerwell_open` موجودان في backend ولا تستدعيهما الواجهة.

---

## خارج النطاق (خاص بـ Windows)
HerdHelper وملف hosts (لدينا dnsmasq)، استثناء Windows Defender، aliases لـ Git Bash، مشاكل SSL مع برامج مكافحة الفيروسات.
