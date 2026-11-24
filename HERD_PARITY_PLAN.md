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

### 1.7 [x] أدوات MCP جديدة
- `site_info`, `site_env_get/set`, `db_connection`, `list_mail`, `wait_for_mail`, `mail_links`,
  `insights_list`, `insights_analyze`, `get_status`, `list_php_versions`، والمورد `site_information`، والبرومبت `debug_site`.
- ✅ تمت: 11 أداة جديدة (المجموع 19) + المورد `laravel-dev://site/<name>` + البرومبت `debug_site`.
- ✅ أدوات root: `service_control` و`site_secure` و`site_php_set` و`xdebug_on_demand` (المجموع 25). لا تُظهر نافذة كلمة مرور: تعمل إن وُجدت جلسة صلاحيات، وإلا ترجع رسالة واضحة. القيم مقيّدة بقوائم مغلقة.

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

- [~] 4.1 MongoDB و RustFS. مراجعة 2026-11-24: مستودع MongoDB الرسمي يُضاف تلقائياً (apt/dnf)؛ لم يُجرَّب تثبيت فعلي.
- [x] 4.2 نسخ متعددة لنفس الخدمة: `instance create <type> <name> <port> <version>` يستخدم النسخة المثبتة، وإلا حاوية Docker/Podman (بمستخدمك وعلى 127.0.0.1 فقط). جُرّب: Redis 6.2 و7، PostgreSQL 16 (حاوية) و17 (محلي)، MySQL 8.4.
  - أُصلح `instance clone`: كان يستقبل اسم النسخة مكان المنفذ فيفشل دائماً، وكان ينسخ البيانات قبل توقف الخادم (بدون systemd).
- [x] 4.3 `instance clone` (نسخ مثيل مع بياناته).
- [x] 4.4 إضافات PostgreSQL: pgvector و PostGIS، و`service-install pgvector <database>` ينفّذ `CREATE EXTENSION`.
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
- [x] 7.4 مشاركة بكلمة مرور (`share --auth user:pass` عبر `ui/tunnel_auth_proxy.py`) واختيار `--subdomain`.
- [x] 7.5 مسار OAuth: صفحة توضح رابط callback عبر النفق العام.
- [x] 7.6 `directory-listing on|off`.

## المرحلة 8: ملف إعداد المشروع — أولوية متوسطة

- [x] 8.1 `laravel-dev.yml`: `aliases`، `secured`، نسخة/منفذ كل خدمة (`port: '${DB_PORT}'`)، `integrations.forge`.
- [x] 8.2 `init`: ينسخ `.env.example`، يعرض الفروق بين الملف والموقع، و`init --apply` يطبّقها (PHP، Node، الخدمات). `team apply` يفشل بوضوح إن لم تبدأ خدمة.

## المرحلة 9: واجهة التطبيقات — أولوية متوسطة

- [x] 9.1 مفضلة + مجموعات قابلة للطي (محفوظة في prefs).
- [x] 9.2 عرض شبكي/قائمة + ترتيب (الاسم، PHP، Node، المسار، التاريخ).
- [x] 9.3 صورة معاينة لكل موقع في العرض الشبكي (لقطة WebKit عند الطلب، في `~/.cache/laravel-dev/previews`). نافذة GTK فقط.
- [x] 9.4 تخصيص الأزرار السريعة وترتيبها.
- [x] 9.5 اختصارات نظام: `laravel-dev shortcuts install|remove|status` وبطاقة في الإعدادات (GNOME عبر gsettings، Xfce عبر xfconf). جُرّب Xfce؛ GNOME لم يُجرَّب على سطح مكتب فعلي.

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

- [~] 12.1 تكامل `cloud` CLI: موجود (`cloud link`/deploy)؛ لم يُجرَّب بحساب فعلي.

## المرحلة 13: Studio في المتصفح — أولوية منخفضة (مشروع كبير)

- [~] 13.1 تشغيل خادم التطوير تلقائياً عند فتح الموقع **من التطبيق** (خيار لكل موقع)، مع انتظار جاهزيته وإيقافه بعد خمول. لا يعمل عند فتح الرابط مباشرة من المتصفح.
- [x] 13.2 Studio Agent: محادثات محفوظة، إذن قبل التعديل، وتراجع عن التعديلات.
- [~] 13.3 إشعار عند انتهاء الوكيل موجود؛ الإملاء الصوتي (whisper.cpp) موجود ولم يُجرَّب.
- [x] 13.4 زر Tinkerwell في تبويب Tinker.

---

## خارج النطاق (خاص بـ Windows)
HerdHelper وملف hosts (لدينا dnsmasq)، استثناء Windows Defender، aliases لـ Git Bash، مشاكل SSL مع برامج مكافحة الفيروسات.
