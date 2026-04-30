# Laravel Dev - ملخص تقني شامل

## نظرة عامة

**Laravel Dev** أداة تطوير محلية متكاملة لمشاريع Laravel على نظام Linux. تُمكّن المطورين من إنشاء وإدارة مشاريع Laravel بأمر واحد، مع توفير بيئة كاملة تشمل Nginx، MySQL/MariaDB، وPHP-FPM.

---

## المكونات الرئيسية

### 1. CLI Interface (`bin/laravel-dev`)
نقطة الدخول الرئيسية - سكريبت Bash يقوم بـ:
- توجيه الأوامر إلى المديرين المناسبين
- التحقق من صحة المدخلات
- تحميل الإعدادات والتكوين

### 2. Core Managers (`core/`)
8 وحدات Bash متخصصة:

| الملف | الوظيفة |
|-------|---------|
| `Config.sh` | تحميل الإعدادات (system + user) من `~/.config/laravel-dev/config.env` |
| `AuthManager.sh` | مصادقة sudo، إدارة الجلسات، تخزين Git tokens |
| `RegistryManager.sh` | سجل المشاريع في `~/.config/laravel-dev/projects.d/*.env` |
| `ProjectManager.sh` | إنشاء، حذف، ربط، وإصلاح المشاريع |
| `NginxManager.sh` | إنشاء/حذف vhosts، إدارة /etc/hosts، اكتشاف PHP sockets |
| `DatabaseManager.sh` | إنشاء قواعد البيانات مع fallback للصلاحيات |
| `PHPManager.sh` | اكتشاف إصدارات PHP المتاحة وخدمات php-fpm |
| `GitManager.sh` | clone، pull، push، مع دعم المصادقة التفاعلية |

### 3. Dashboard (`public/`)
- `index.php` - لوحة تحكم ويب مكتوبة بـ PHP (187KB - Single Page Application)
- `logo.svg` - شعار الأداة

### 4. Desktop App (`ui/linux-app.py`)
تطبيق GTK/WebKit مكتوب بـ Python:
- نافذة 1220x820 مع toolbar
- أزرار Refresh + شريط عنوان
- يعمل عبر WebKit2 (4.1 أو 4.0)

### 5. Installer (`install.sh` / `uninstall.sh`)
- يكتشف مدير الحزم (apt/pacman/dnf/yum/zypper)
- يثبت التبعيات تلقائياً
- ينسخ الملفات إلى `/opt/laravel-dev`
- ينشئ desktop entry في النظام

### 6. Release Builder (`release/build-release.sh`)
- ينشئ tarball مع checksum
- يبني installer مع embedded payload (base64)
- يزامن إلى `github-release/`

---

## هيكل الملفات

```
laravel-dev-tool/
├── bin/laravel-dev           # CLI entrypoint
├── core/                     # 8 bash managers
├── public/                   # PHP dashboard
│   └── index.php            # SPA (187KB)
├── ui/                       # Desktop app
│   ├── linux-app.py         # GTK/WebKit wrapper
│   ├── sudo-askpass.sh      # GUI password prompt
│   └── git-askpass.sh       # GUI git auth prompt
├── config/                   # Templates
│   ├── config.env           # Default settings
│   └── nginx-template.conf  # Nginx vhost template
├── assets/                   # Branding
│   ├── laravel-dev.png
│   ├── laravel-dev.svg
│   └── laravel-dev.desktop
├── install.sh               # Main installer
├── uninstall.sh             # Uninstaller
├── VERSION                  # Current: 1.0.1
├── release/
│   └── build-release.sh     # Build distributable
├── dist/                    # Build output (generated)
└── github-release/          # Public repo staging
```

---

## الأوامر المتوفرة

### إدارة المشاريع
```bash
laravel-dev create <project> <php-version>    # إنشاء مشروع جديد
laravel-dev link <project> <path> [version]   # ربط مشروع موجود
laravel-dev delete <project>                  # حذف مشروع
laravel-dev repair <project>                  # إصلاح الصلاحيات
laravel-dev list                             # قائمة المشاريع
```

### إدارة Git
```bash
laravel-dev git-clone <project> <repo> [version] [token]
laravel-dev git-fetch <project-or-path>
laravel-dev git-pull <project-or-path>
laravel-dev git-push <project-or-path>
laravel-dev git-status <project-or-path>
laravel-dev git <project> -- <git-args>
```

### الخدمات والتشخيص
```bash
laravel-dev start          # تشغيل nginx, mysql, php-fpm
laravel-dev stop           # إيقاف الخدمات
laravel-dev configure-db <project>  # تحديث إعدادات DB
laravel-dev diagnose <project>      # تشخيص المشروع
laravel-dev php-versions            # قائمة إصدارات PHP
laravel-dev php-fpm-services        # قائمة خدمات php-fpm
```

### التطبيق
```bash
laravel-dev dashboard      # فتح لوحة التحكم (PHP built-in server)
laravel-dev app           # فتح تطبيق سطح المكتب (GTK)
laravel-dev expose <project> <mode>  # local|lan|public_tunnel|public_dns
```

### المصادقة
```bash
laravel-dev auth-refresh        # تجديد جلسة sudo
laravel-dev auth-sudo-status    # حالة جلسة sudo
```

---

## آلية العمل الداخلية

### 1. إنشاء مشروع جديد (`create`)
```
1. validate_project_name() → التحقق من صحة الاسم
2. validate_php_version() → التحقق من توفر PHP
3. require_system_access() → طلب sudo إذا لزم
4. create_project() → composer create-project
5. configure_project_env() → تحديث .env
6. create_database() → CREATE DATABASE
7. create_nginx() → إنشاء vhost + symlink
8. repair_project() → إصلاح الصلاحيات
9. create_nginx() → إعادة تحميل nginx
```

### 2. إدارة Nginx
- القالب: `config/nginx-template.conf`
- يكتشف تخطيط النظام (sites-available/sites-enabled vs conf.d)
- يحدد socket PHP-FPM تلقائياً
- يضيف entry إلى `/etc/hosts`
- يستخدم `setfacl` للصلاحيات إن توفر

### 3. إدارة قواعد البيانات
```
can_connect_mysql() → محاولة الاتصال
├── DB_HOST/DB_USER/DB_PASSWORD (من config)
├── 127.0.0.1 + $USER (بدون pass)
├── 127.0.0.1 + root (بدون pass)
└── sudo mysql → إنشاء user وقاعدة
```

### 4. نظام Registry
- كل مشروع له ملف `.env` في `~/.config/laravel-dev/projects.d/`
- يخزن: PROJECT_TYPE, RUNTIME, PHP_VERSION, DOMAIN, PORT, etc.
- دوال: `write_project_record()`, `get_project_field()`, `list_registered_project_names()`

### 5. مصادقة sudo
```
require_system_access()
├── sudo_session_is_active() → التحقق من TTL
├── sudo -n true → non-interactive test
├── find_sudo_askpass_helper() → zenity/kdialog/ssh-askpass
└── tty prompt → تفاعلي
```

### 6. اكتشاف PHP
```
list_available_php_versions()
├── php -r 'echo PHP_MAJOR_VERSION...' → default
├── compgen -c | grep '^php[0-9]\.[0-9]$' → binaries
└── find /run/php* -name 'php*-fpm.sock' → sockets
```

---

## التبعيات

### مطلوبة
- `bash`, `sudo`
- `nginx`
- `mysql` أو `mariadb`
- `php` + `php-fpm` + `php-mysql`
- `composer`
- `node`, `npm`

### لتطبيق سطح المكتب
- `python3`
- `python3-gi`
- `gir1.2-gtk-3.0`
- `gir1.2-webkit2-4.1` (أو 4.0)

### اختيارية
- `cloudflared` - للـ public tunnels
- `phpMyAdmin` - لإدارة قواعد البيانات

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
SITES_DIR="$HOME/Sites"           # مجلد المشاريع
DB_HOST="127.0.0.1"
DB_PORT="3306"
DB_USER="root"
DB_PASSWORD=""
DB_TYPE="mysql"                   # mysql|mariadb|postgresql|sqlite
WEB_PORT="4040"                   # منفذ لوحة التحكم
WEB_BIND_HOST="0.0.0.0"           # 0.0.0.0 للوصول من الشبكة
WEB_PUBLIC_HOST="127.0.0.1"
WEB_PUBLIC_SCHEME="http"
```

---

## سير عمل الإصدار

```bash
# 1. تحديث الإصدار
nano VERSION

# 2. بناء الإصدار
./release/build-release.sh

# 3. الملفات المُنشأة
├── dist/laravel-dev-1.0.1.tar.gz
├── dist/laravel-dev-1.0.1.tar.gz.sha256
├── dist/laravel-dev-1.0.1-installer.sh
├── laravel-dev-installer.sh          # نسخة سهلة
└── github-release/                    # للـ public repo
    ├── laravel-dev-installer.sh
    ├── laravel-dev-1.0.1-installer.sh
    ├── laravel-dev-tool.tar.gz
    └── laravel-dev-1.0.1.tar.gz.sha256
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

### إدارة صلاحيات الملفات
- يفضل `setfacl` عند توفره (للـ www-data/nginx)
- fallback إلى `chmod a+rwx` للتطوير المحلي

### expose modes
```bash
laravel-dev expose myproject local        # 127.0.0.1 فقط
laravel-dev expose myproject lan          # 0.0.0.0 + LAN IP
laravel-dev expose myproject public_tunnel # cloudflared tunnel
laravel-dev expose myproject public_dns    # custom domain
```

### إدارة Git tokens
- تُخزن مؤقتاً في `~/.config/laravel-dev/runtime/git-token`
- TTL افتراضي: 15 دقيقة
- دعم GUI prompts عبر zenity/kdialog

---

## نقاط الدخول الرئيسية

| الملف | الغرض |
|-------|-------|
| `bin/laravel-dev` | CLI - جميع الأوامر |
| `public/index.php` | Dashboard - واجهة الويب |
| `ui/linux-app.py` | Desktop - يشغل server + webview |
| `install.sh` | Installation - مثبت شامل |

---

## السجل والتصحيح

- لا يوجد logging مركزي - يعتمد على `echo` والـ exit codes
- `diagnose <project>` يعرض حالة المشروع بالكامل
- استخدم `bash -x bin/laravel-dev <cmd>` للتصحيح

---

**الإصدار الحالي:** 1.0.1  
**الترخيص:** خاص (Private Source)  
**التوافق:** Linux (Ubuntu, Debian, Arch, Fedora, openSUSE)
