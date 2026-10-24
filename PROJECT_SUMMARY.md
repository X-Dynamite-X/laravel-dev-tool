# Laravel Dev - ملخص تقني شامل

## نظرة عامة

**Laravel Dev** أداة تطوير محلية لمشاريع Laravel على Linux (مع دعم macOS وWindows في الوضع المحمول)، بروح Laravel Herd: تطبيق سطح مكتب سريع مع أيقونة في الـ tray لإدارة المواقع، وخلفه CLI بلغة Bash يتولى كل ما يحتاج صلاحيات النظام.

ما توفره الأداة:
- إنشاء/ربط/استنساخ مشاريع Laravel، كل مشروع على نطاق `<name>.test` عبر Nginx + PHP-FPM
- مشاريع Next.js وNuxt وVite وNode وDjango بجانب Laravel (Nginx reverse proxy إلى منفذ التطبيق)
- HTTPS محلي موثوق عبر `mkcert`
- Queue workers عبر Supervisor (`queue:work` أو Horizon) مع إعدادات لكل مشروع
- الـ Scheduler عبر cron: سطر واحد لكل مشروع يشغّل `schedule:run` كل دقيقة
- Reverb (WebSocket) تشغيل/إيقاف/سجل
- مدير قواعد بيانات بأسلوب Navicat (MySQL/MariaDB، PostgreSQL، SQLite)
- محرر متغيرات `.env` محلي وعلى السيرفرات
- إدارة سيرفرات بعيدة عبر SSH (صحة السيرفر، الخدمات، Deploy، مدير ملفات)
- أدوات Laravel داخل التطبيق: Tinker، عارض سجلات منظّم، صندوق بريد محلي، مراقبة الطوابير والـ failed jobs، نسخ احتياطية
- Command Palette (`Ctrl+K`) وخزنة مشفّرة لكلمات المرور (Vault)

---

## المكونات الرئيسية

### 1. CLI (`bin/laravel-dev`)
نقطة الدخول لكل ما يغيّر النظام. يحمّل الإعدادات، يتحقق من المدخلات، ثم يوجّه الأمر إلى المدير المناسب في `core/`. التطبيق نفسه لا يلمس النظام مباشرة على Linux، بل يستدعي هذا الـ CLI.

### 2. Core Managers (`core/`)

| الملف | الوظيفة |
|-------|---------|
| `Config.sh` | تحميل الإعدادات (system + user) من `config/config.env` و`~/.config/laravel-dev/config.env` |
| `AuthManager.sh` | جلسات sudo (askpass رسومي أو tty)، تخزين Git tokens مؤقتاً |
| `RegistryManager.sh` | سجل المشاريع في `~/.config/laravel-dev/projects.d/<name>.env` |
| `ProjectManager.sh` | إنشاء، ربط، حذف، فك ربط، إصلاح، و`adopt` (نقل/نسخ/اختصار) |
| `NginxManager.sh` | vhosts، `/etc/hosts`، اكتشاف PHP sockets، HTTPS عبر mkcert، `diagnose` |
| `DatabaseManager.sh` | إنشاء قواعد البيانات مع fallback للصلاحيات |
| `PHPManager.sh` | اكتشاف إصدارات PHP وخدمات php-fpm |
| `GitManager.sh` | clone، fetch، pull، push مع مصادقة تفاعلية |
| `AppManager.sh` | تطبيقات غير PHP: اكتشاف النوع، `link-app`، `create-app`، Nginx proxy |
| `SupervisorManager.sh` | Queue workers: تثبيت Supervisor، كتابة البرنامج، برامج متعددة (schedule:work, reverb, custom)، وضع queue/Horizon |
| `CronManager.sh` | الـ Scheduler: إضافة/حذف سطر المشروع في crontab المستخدم، حالة خدمة cron، السجل |
| `ReverbManager.sh` | تشغيل/إيقاف/حالة/سجل Laravel Reverb |
| `ServiceManager.sh` | إدارة وتثبيت الخدمات الإضافية بنقرة واحدة (Mailpit, Redis, Meilisearch, MinIO) |
| `BackupManager.sh` | جدولة النسخ الاحتياطي الدوري عبر cron، تنظيف الأرشيف القديم (retention prune)، والرفع عبر SSH |

### 3. تطبيق سطح المكتب (`ui/`)
بايثون بدون خادم HTTP وبدون منفذ مفتوح: الواجهة ترسل الطلبات عبر جسر رسائل الـ web view.

| الملف | الوظيفة |
|-------|---------|
| `app.py` | نقطة الدخول، يختار النافذة حسب النظام |
| `shell_gtk.py` | Linux: نافذة GTK3 + WebKit2 + أيقونة tray (AyatanaAppIndicator) |
| `shell_webview.py` | macOS/Windows: pywebview (WKWebView / Edge WebView2) |
| `backend.py` | كل الاستدعاءات المتاحة للواجهة (`api_*`)، مشغّل المهام، مراقب الإشعارات الخلفي |
| `sites.py` | الإعدادات، السجل، اكتشاف المواقع، الخدمات، تحويل طلبات الواجهة إلى مهام (`build_action`)، والتحديث التلقائي |
| `laravel_dev.py` | Tinker، السجلات، البريد، الطوابير، الـ schedule، النسخ الاحتياطية، المسارات، صحة المشروع (Doctor)، فحص الحزم، فحص الاختبارات (Pest/PHPUnit) |
| `dumps.py` | خادم TCP محلي (`127.0.0.1:9912`) لاستقبال وعرض مخرجات Symfony VarDumper / `dump()` لحظياً |
| `database.py` | خلفية مدير قواعد البيانات |
| `envfile.py` | قراءة وتعديل `.env` مع الحفاظ على التعليقات والترتيب |
| `apps.py` | تطبيقات Next/Nuxt/Vite/Node/Django وخوادم التطوير الخاصة بها |
| `remote.py` | خلفية السيرفرات عبر SSH (ControlMaster) |
| `vault.py` | خزنة مشفّرة (Fernet + PBKDF2) |
| `perf.py` | مراقب الأداء ومكتشف N+1 والاستعلامات المكررة والبطيئة وتوليد الـ waterfall |
| `osutil.py` / `tasks.py` | فروقات الأنظمة، إشعارات سطح المكتب (libnotify)، ومشغّل المهام في الخلفية (pty) |
| `*-askpass.sh` | نوافذ إدخال كلمة مرور sudo وgit وssh |

### 4. الواجهة (`ui/web/`)
HTML/CSS/JS عادي بدون أي build step، ويعمل في المتصفح ببيانات تجريبية (demo mode).

| الملف | الوظيفة |
|-------|---------|
| `app.js` | المواقع، لوحة الموقع (Overview/Env/Git…)، الخدمات، الإعدادات، الـ demo backend |
| `laravel_dev.js` | Tinker، السجلات، البريد، Queues & Cron، المسارات، Dumps، الاختبارات، Deploy والنسخ الاحتياطية |
| `database.js` | صفحة مدير قواعد البيانات |
| `servers.js` | صفحة السيرفرات البعيدة |
| `env.js` | محرر متغيرات البيئة |
| `productivity.js` | Command Palette وواجهة الخزنة |
| `qrcode.js` | مولّد رموز استجابة سريعة (SVG QR code) نقي محلي بدون أي تبعيات خارجية للمشاركة على الشبكة |
| `i18n.js` | نظام تعدد اللغات ودعم الواجهة العربية مع اتجاه النصوص RTL |

### 5. حزمة مراقب الأداء (`php/profiler/`)
- حزمة Composer محلية خفيفة (`laravel-dev/profiler`)
- ترسل أحداث الطلبات، استعلامات DB، طلبات HTTP الخارجية، والـ Cache عبر UDP غير حاجب إلى `127.0.0.1:9913`
- تعمل تلقائياً فقط في بيئة `APP_ENV=local` عندما يكون `LARAVEL_DEV_PROFILER=true`

### 6. المثبّت (`install.sh` / `uninstall.sh`)
- يكتشف مدير الحزم (apt/pacman/dnf/yum/zypper) ويثبت التبعيات
- ينسخ `bin config core ui assets VERSION` إلى `/opt/laravel-dev`
- ينشئ desktop entry وأيقونة
- `uninstall.sh` يحذف التطبيق، وأسطر cron الخاصة بالأداة، وملفات `/etc/supervisor/conf.d/laravel-dev-*.conf`

### 6. بناء الإصدار (`release/build-release.sh`)
- ينشئ tarball مع checksum
- يبني installer يحتوي الحزمة (base64)
- يزامن إلى `github-release/`

---

## هيكل الملفات

```
laravel-dev-tool/
├── bin/laravel-dev            # CLI
├── core/                      # 12 مدير Bash
├── ui/
│   ├── app.py                 # نقطة الدخول
│   ├── shell_gtk.py           # نافذة Linux + tray
│   ├── shell_webview.py       # نافذة macOS/Windows
│   ├── backend.py             # api_* + المهام
│   ├── sites.py               # المواقع والسجل والأوامر
│   ├── laravel_dev.py         # أدوات Laravel
│   ├── database.py  remote.py  apps.py  envfile.py  vault.py  osutil.py  tasks.py
│   ├── *-askpass.sh
│   └── web/                   # الواجهة (HTML/CSS/JS)
├── config/
│   ├── config.env             # الإعدادات الافتراضية
│   ├── nginx-template.conf    # vhost لمشاريع PHP
│   └── nginx-proxy-template.conf  # proxy للتطبيقات
├── assets/                    # الشعار و desktop entry
├── install.sh  uninstall.sh
├── start-macos.command  start-windows.bat
├── requirements.txt           # حزم بايثون لـ macOS/Windows
├── VERSION                    # 1.0.1
├── release/build-release.sh
├── dist/                      # مخرجات البناء
└── github-release/            # ملفات المستودع العام
```

---

## الأوامر المتوفرة

### إدارة المشاريع
```bash
laravel-dev create <project> <php-version> [domain]
laravel-dev link <project> <path> [php-version] [domain]
laravel-dev unlink <project>                    # إيقاف الخدمة مع إبقاء الملفات
laravel-dev delete <project>                    # حذف نهائي (ملفات + قاعدة + إعدادات)
laravel-dev repair <project>                    # إصلاح الصلاحيات و .env
laravel-dev secure [project]                    # HTTPS محلي عبر mkcert
laravel-dev adopt <move|copy|symlink> <path> <project>
laravel-dev list
```

### تطبيقات غير PHP
```bash
laravel-dev link-app <project> <path> [next|nuxt|vite|node|django] [port] [domain]
laravel-dev create-app <next|nuxt|django> <project> [port] [domain]
laravel-dev detect <path>
```

### Queue Workers (Supervisor)
```bash
laravel-dev worker-setup <project> [php-version]          # إنشاء البرنامج وتشغيله
laravel-dev worker <start|stop|restart|status|log> <project>
laravel-dev worker-config <project> [mode=auto|queue|horizon] [queues=high,default] \
                          [processes=N] [tries=N] [timeout=SEC] [sleep=SEC]
```

### الـ Scheduler (Cron)
```bash
laravel-dev cron enable <project> [php-version]   # إضافة سطر schedule:run كل دقيقة
laravel-dev cron disable <project>
laravel-dev cron status <project>
laravel-dev cron log <project>
```

### Reverb
```bash
laravel-dev reverb <start|stop|restart|status|log> <project>
```

### Git
```bash
laravel-dev git-clone <project> <repo> [php-version] [token] [domain] [port]
laravel-dev git-fetch|git-pull|git-push|git-status <project-or-path>
laravel-dev git <project-or-path> -- <git-args...>
```

### الخدمات والتشخيص
```bash
laravel-dev start | stop                          # كل الخدمات الأساسية
laravel-dev service <start|stop|restart> <unit>   # nginx, mysql, mariadb, redis-server,
                                                  # supervisor, cron, mailpit, phpX.Y-fpm
laravel-dev configure-db <project> [path]
laravel-dev diagnose <project>
laravel-dev php-versions
laravel-dev php-fpm-services
laravel-dev expose <project> <local|lan|public_tunnel|public_dns>
```

### التطبيق والمصادقة
```bash
laravel-dev app                 # فتح تطبيق سطح المكتب (dashboard اسم بديل)
laravel-dev auth-refresh        # تجديد جلسة sudo
laravel-dev auth-sudo-status
```

---

## آلية العمل الداخلية

### 1. من الواجهة إلى النظام
```
ui/web (زر)  →  جسر الرسائل  →  backend.py: api_run
   →  sites.build_action(): التحقق من كل مدخل بـ regex
   →  مهمة: bin/laravel-dev <command> على pty
   →  المخرجات تُبث إلى لوحة Activity
   →  عند الانتهاء: تحديث المواقع والخدمات
```
القراءات السريعة (حالة الـ worker، سجل الـ scheduler، `.env`…) تتم مباشرة من بايثون دون CLI.

### 2. الوضعان
- **Managed** (Linux مع الـ CLI): Nginx يخدم كل مشروع على `.test`، وكل ما يحتاج root يمر عبر الـ CLI.
- **Portable** (macOS، Windows، أو `LARAVEL_DEV_MODE=portable`): لا تغيير على النظام؛ كل مشروع يشغّل خادمه على منفذ محلي (`php artisan serve`، `npm run dev`، `manage.py runserver`). أزرار Supervisor وcron غير متاحة هنا.

### 3. إنشاء مشروع (`create`)
```
1. validate_project_name / validate_php_version
2. require_system_access → sudo عند الحاجة
3. composer create-project
4. configure_project_env → تحديث .env
5. create_database
6. create_nginx → vhost + /etc/hosts + reload
7. fix_project_permissions
8. create_supervisor_config → queue worker
9. write_project_record → السجل
```

### 4. Queue Workers (Supervisor)
- البرنامج: `/etc/supervisor/conf.d/laravel-dev-<project>.conf` باسم `laravel-dev-<project>`
- الوضع:
  - `queue` → `artisan queue:work --queue=… --sleep=… --tries=… --timeout=…` بعدد `numprocs` عمليات
  - `horizon` → `artisan horizon` بعملية واحدة (`stopwaitsecs=3600`)
  - بدون قيمة (auto) → Horizon إذا كان `laravel/horizon` في `composer.json`، وإلا queue
- الإعدادات تُحفظ في سجل المشروع (`QUEUE_WORKER_MODE`, `QUEUE_WORKER_QUEUES`, `QUEUE_WORKER_NUMPROCS`, `QUEUE_WORKER_TRIES`, `QUEUE_WORKER_TIMEOUT`, `QUEUE_WORKER_SLEEP`)، والقيم الافتراضية من `config.env`
- `worker-config` يعيد كتابة البرنامج ثم `supervisorctl reread && update` فيُعاد تشغيله
- السجل: `~/.local/log/laravel-dev/laravel-dev-<project>.log` (حد 10MB مع نسختين)
- الواجهة تعرف أن الـ worker يعمل بالبحث في `ps` عن `artisan queue:work` أو `artisan horizon`

### 5. الـ Scheduler (Cron)
- سطر واحد لكل مشروع في crontab المستخدم نفسه (بدون sudo):
  ```
  * * * * * cd '<path>' && '/usr/bin/phpX.Y' artisan schedule:run >> '<log>' 2>&1 # laravel-dev:<project>
  ```
- العلامة `# laravel-dev:<project>` في آخر السطر تسمح بإضافته وحذفه دون المساس بأسطر cron الأخرى
- يُقرأ الـ crontab كاملاً قبل كتابته (ليس في نفس الـ pipeline)
- مسار PHP مطلق لأن PATH داخل cron محدود؛ المسارات التي فيها `'` أو `%` مرفوضة
- يثبّت `cron` (apt) أو `cronie` (pacman/dnf/yum/zypper) ويفعّل الخدمة عند الحاجة
- يُحذف السطر تلقائياً عند `delete` و`unlink`
- السجل: `~/.local/log/laravel-dev/laravel-dev-<project>-schedule.log`
- الواجهة: بطاقة في Overview، وتبويب Queues & Cron → Cron & Schedule (تفعيل/إيقاف، المخرجات، قائمة المهام وتشغيلها يدوياً)

### 6. Nginx
- القوالب: `config/nginx-template.conf` و`config/nginx-proxy-template.conf`
- يكتشف تخطيط النظام (sites-available/sites-enabled أو conf.d أو http.d)
- يحدد socket PHP-FPM تلقائياً ويضيف `/etc/hosts`
- `secure` يُصدر شهادة محلية عبر mkcert ويثبّت الـ CA في متصفحات المستخدم

### 7. قواعد البيانات
```
can_connect_mysql()
├── DB_HOST/DB_USER/DB_PASSWORD (من config)
├── 127.0.0.1 + $USER (بدون كلمة مرور)
├── 127.0.0.1 + root (بدون كلمة مرور)
└── sudo mysql → إنشاء المستخدم والقاعدة
```
مدير قواعد البيانات في التطبيق يقرأ الاتصالات من الإعدادات، ومن `.env` كل موقع، ومن `connections.json`، ويفتح قواعد السيرفرات عبر نفق SSH.

### 8. السجل (Registry)
- ملف لكل مشروع: `~/.config/laravel-dev/projects.d/<name>.env` بصيغة `KEY="value"`
- يخزن: `PROJECT_TYPE`, `RUNTIME`, `PROJECT_PATH`, `DOMAIN`, `PORT`, `RUN_COMMAND`, `STATUS`, وإعدادات الـ worker
- Bash: `write_project_record`, `update_project_record`, `get_project_field`؛ بايثون: `write_record`, `update_record`

### 9. مصادقة sudo
```
require_system_access()
├── sudo_session_is_active() → جلسة سابقة صالحة
├── sudo -n true → بدون تفاعل
├── find_sudo_askpass_helper() → zenity / kdialog / ssh-askpass
└── tty prompt
```

### 10. اكتشاف PHP
```
list_available_php_versions()
├── php -r 'echo PHP_MAJOR_VERSION…' → الافتراضي
├── compgen -c | grep '^php[0-9]\.[0-9]$' → الإصدارات المثبتة
└── find /run/php* -name 'php*-fpm.sock' → الـ sockets
```

---

## التبعيات

### أساسية (يثبتها `install.sh`)
- `bash`, `sudo`, `curl`, `git`, `unzip`, `acl`, `openssh-client`
- `nginx`, `mariadb-server`
- `php`, `php-cli`, `php-fpm`, `php-mysql`, `php-xml`, `php-mbstring`, `php-curl`, `php-zip`
- `composer`
- `zenity`, `ssh-askpass`

### تطبيق سطح المكتب (Linux)
- `python3`, `python3-gi`, `gir1.2-gtk-3.0`, `gir1.2-webkit2-4.1` (أو 4.0)
- `gir1.2-ayatanaappindicator3-0.1` للـ tray
- `python3-pymysql`, `python3-psycopg2`

### تُثبَّت عند أول استخدام
- `supervisor` عند أول `worker-setup`
- `cron` / `cronie` عند أول `cron enable`

### اختيارية
- `mkcert`, `libnss3-tools` لـ HTTPS
- `nodejs`, `npm`, `python3-venv` للتطبيقات غير PHP
- `cloudflared` للـ public tunnels
- `redis-server`, `mailpit`
- `cryptography` للخزنة

### macOS / Windows
`requirements.txt`: `pywebview`, `pymysql`, `psycopg[binary]`

---

## الإعدادات

### مستوى النظام
```bash
/opt/laravel-dev/config/config.env
```

### مستوى المستخدم (override)
```bash
~/.config/laravel-dev/config.env
```

### المتغيرات
```bash
SITES_DIR="$HOME/Sites"
LARAVEL_SITES_DIR="$HOME/Sites"   # مجلد www
DB_HOST="127.0.0.1"
DB_PORT="3306"
DB_USER="root"
DB_PASSWORD=""
DB_TYPE="mysql"

# القيم الافتراضية للـ queue worker (يمكن تغييرها لكل مشروع)
QUEUE_WORKER_QUEUES="default"
QUEUE_WORKER_NUMPROCS=1
QUEUE_WORKER_SLEEP=3
QUEUE_WORKER_TRIES=3
QUEUE_WORKER_TIMEOUT=90
```

### ملفات أخرى في `~/.config/laravel-dev/`
| الملف | المحتوى |
|-------|---------|
| `projects.d/*.env` | سجل المشاريع |
| `app.json` | تفضيلات التطبيق (الثيم، المحرر، PHP الافتراضي…) |
| `servers.json` | السيرفرات المحفوظة (بدون أسرار) |
| `connections.json` | اتصالات قواعد البيانات (صلاحية 600) |
| `env-types.json` | أي المتغيرات سرية في محرر `.env` |
| `runtime/` | ملفات PID وسجلات خوادم التطوير وReverb |

### السجلات في `~/.local/log/laravel-dev/`
| الملف | المحتوى |
|-------|---------|
| `laravel-dev-<project>.log` | مخرجات الـ queue worker / Horizon |
| `laravel-dev-<project>-schedule.log` | مخرجات `schedule:run` |

---

## التطوير المحلي

```bash
# تشغيل من مجلد المشروع بدون تثبيت
LARAVEL_DEV_BASE_DIR="$PWD" LARAVEL_DEV_DEBUG=1 bin/laravel-dev app

# العمل على التصميم في المتصفح (بيانات تجريبية)
python3 -m http.server -d ui/web 4111

# الفحوصات
python3 -m py_compile ui/*.py && for f in ui/web/*.js; do node --check "$f"; done && bash -n bin/laravel-dev core/*.sh
```

---

## سير عمل الإصدار

```bash
# 1. تحديث الإصدار
nano VERSION

# 2. البناء
./release/build-release.sh

# 3. الملفات الناتجة
├── dist/laravel-dev-<version>.tar.gz
├── dist/laravel-dev-<version>.tar.gz.sha256
├── dist/laravel-dev-<version>-installer.sh
├── laravel-dev-installer.sh
└── github-release/                    # للمستودع العام
    ├── laravel-dev-installer.sh
    ├── laravel-dev-<version>-installer.sh
    ├── laravel-dev-tool.tar.gz
    └── laravel-dev-<version>.tar.gz.sha256
```

---

## ملاحظات تقنية مهمة

### اكتشاف socket PHP-FPM
```bash
# الأولوية:
1. /run/php/php${version}-fpm.sock
2. /run/php-fpm/php${version}-fpm.sock
3. /run/php-fpm/www.sock
4. /run/php-fpm/php-fpm.sock
```

### صلاحيات الملفات
- يفضل `setfacl` عند توفره (للـ www-data/nginx)
- fallback إلى `chmod a+rwx` للتطوير المحلي

### أوضاع expose
```bash
laravel-dev expose myproject local          # 127.0.0.1 فقط
laravel-dev expose myproject lan            # 0.0.0.0 + LAN IP
laravel-dev expose myproject public_tunnel  # cloudflared tunnel
laravel-dev expose myproject public_dns     # نطاق مخصص
```

### Git tokens
- تُخزن مؤقتاً في `~/.config/laravel-dev/runtime/git-token`
- مدة افتراضية: 15 دقيقة

### السيرفرات البعيدة
- عميل `ssh` الخاص بالنظام: `~/.ssh/config` والمفاتيح و`known_hosts` تعمل كما هي
- اتصال مشترك واحد لكل سيرفر (ControlMaster، 15 دقيقة)
- كلمة مرور sudo البعيدة تبقى في الذاكرة وتُرسل عبر stdin فقط

---

## نقاط الدخول الرئيسية

| الملف | الغرض |
|-------|-------|
| `bin/laravel-dev` | CLI - جميع الأوامر |
| `ui/app.py` | تطبيق سطح المكتب |
| `ui/web/index.html` | الواجهة (تعمل أيضاً في المتصفح بوضع demo) |
| `install.sh` | المثبّت |
| `start-macos.command` / `start-windows.bat` | التشغيل على macOS وWindows |

---

## السجلات والتصحيح

- لا يوجد logging مركزي للـ CLI؛ يعتمد على `echo` وأكواد الخروج، والمخرجات تظهر في لوحة Activity
- `diagnose <project>` يعرض حالة المشروع كاملة
- `LARAVEL_DEV_DEBUG=1` يفعّل WebKit inspector ويطبع console الواجهة
- `bash -x bin/laravel-dev <cmd>` لتتبع الـ CLI

---

**الإصدار الحالي:** 1.0.1  
**الترخيص:** خاص (Private Source)  
**التوافق:** Linux (Ubuntu, Debian, Kali, Arch, Fedora, openSUSE)، مع وضع محمول لـ macOS وWindows
