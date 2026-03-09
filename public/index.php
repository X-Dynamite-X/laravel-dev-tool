<?php

declare(strict_types=1);

$baseDir = realpath(__DIR__ . '/..') ?: dirname(__DIR__);
$configFile = $baseDir . '/config/config.env';

function read_settings(string $configFile): array
{
    $defaults = [
        'SITES_DIR' => (getenv('HOME') ?: '/home') . '/Sites',
        'DB_HOST' => '127.0.0.1',
        'DB_USER' => getenv('USER') ?: 'root',
        'DB_PASSWORD' => '',
        'WEB_PORT' => '4040',
    ];

    if (!is_file($configFile)) {
        return $defaults;
    }

    $lines = file($configFile, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    if ($lines === false) {
        return $defaults;
    }

    foreach ($lines as $line) {
        $line = trim($line);
        if ($line === '' || str_starts_with($line, '#')) {
            continue;
        }

        $parts = explode('=', $line, 2);
        if (count($parts) !== 2) {
            continue;
        }

        $key = trim($parts[0]);
        $val = trim($parts[1], " \t\n\r\0\x0B\"");

        if (array_key_exists($key, $defaults)) {
            if ($val === '$HOME/Sites') {
                $val = (getenv('HOME') ?: '/home') . '/Sites';
            }
            $defaults[$key] = $val;
        }
    }

    return $defaults;
}

function write_settings(string $configFile, array $settings): bool
{
    $content = "# Laravel Dev runtime settings\n";
    foreach (['SITES_DIR', 'DB_HOST', 'DB_USER', 'DB_PASSWORD', 'WEB_PORT'] as $key) {
        $value = str_replace('"', '\\"', $settings[$key] ?? '');
        $content .= $key . '="' . $value . '"' . "\n";
    }

    return file_put_contents($configFile, $content) !== false;
}

function run_cmd(string $command): array
{
    $output = [];
    $code = 0;
    exec($command . ' 2>&1', $output, $code);
    return ['code' => $code, 'output' => implode("\n", $output)];
}

function command_lines(string $command): array
{
    $result = run_cmd($command);
    if ($result['code'] !== 0 || trim($result['output']) === '') {
        return [];
    }

    $lines = preg_split('/\R+/', trim($result['output'])) ?: [];
    return array_values(array_filter(array_map('trim', $lines), static fn(string $line): bool => $line !== ''));
}

function has_passwordless_sudo(): bool
{
    $code = 1;
    exec('sudo -n true >/dev/null 2>&1', $out, $code);
    return $code === 0;
}

function has_askpass_helper(): bool
{
    $candidates = [
        getenv('SUDO_ASKPASS') ?: '',
        '/usr/bin/ssh-askpass',
        '/usr/bin/ssh-askpass-fullscreen',
        '/usr/bin/ksshaskpass',
        '/usr/lib/ssh/ssh-askpass',
        '/usr/libexec/openssh/gnome-ssh-askpass',
    ];

    foreach ($candidates as $bin) {
        if ($bin !== '' && is_executable($bin)) {
            return true;
        }
    }

    return false;
}

function service_status(string $service): string
{
    $status = trim(shell_exec('systemctl is-active ' . escapeshellarg($service) . ' 2>/dev/null') ?? '');
    if ($status === '') {
        $status = trim(shell_exec('sudo -n systemctl is-active ' . escapeshellarg($service) . ' 2>/dev/null') ?? '');
    }
    return $status !== '' ? $status : 'unknown';
}

function status_class(string $status): string
{
    return match ($status) {
        'active' => 'ok',
        'inactive', 'failed' => 'bad',
        default => 'warn',
    };
}

$settings = read_settings($configFile);
$sitesDir = $settings['SITES_DIR'];
$cli = escapeshellarg($baseDir . '/bin/laravel-dev');
$baseEnv = 'LARAVEL_DEV_BASE_DIR=' . escapeshellarg($baseDir) . ' ';
$availablePhpVersions = command_lines($baseEnv . $cli . ' php-versions');
if ($availablePhpVersions === []) {
    $availablePhpVersions = ['8.4'];
}
$defaultPhpVersion = $availablePhpVersions[count($availablePhpVersions) - 1];
$phpFpmServices = command_lines($baseEnv . $cli . ' php-fpm-services');

$message = '';
$error = '';
$commandLog = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $action = $_POST['action'] ?? '';
    $needsSudo = in_array($action, ['create', 'delete', 'repair', 'services_start', 'services_stop'], true);

    if ($needsSudo && !has_passwordless_sudo() && !has_askpass_helper()) {
        $error = "This action needs sudo.\nRun in terminal: sudo -v\nOr install askpass package (ssh-askpass / openssh-askpass).";
    }

    if ($error === '' && $action === 'create') {
        $name = trim($_POST['project_name'] ?? '');
        $phpVersion = trim($_POST['php_version'] ?? $defaultPhpVersion);

        if (!preg_match('/^[a-z0-9][a-z0-9-]*$/', $name)) {
            $error = 'Invalid project name. Use lowercase letters, numbers, and dash only.';
        } elseif (!in_array($phpVersion, $availablePhpVersions, true)) {
            $error = 'Invalid PHP version.';
        } else {
            $cmd = $baseEnv . $cli . ' create ' . escapeshellarg($name) . ' ' . escapeshellarg($phpVersion);
            $result = run_cmd($cmd);
            $commandLog = $result['output'];
            if ($result['code'] === 0) {
                $message = "Project '$name' created successfully.";
            } else {
                $error = "Create failed for '$name'.";
            }
        }
    }

    if ($error === '' && $action === 'delete') {
        $name = trim($_POST['project_name'] ?? '');
        if (!preg_match('/^[a-zA-Z0-9_-]+$/', $name)) {
            $error = 'Invalid project name.';
        } else {
            $cmd = $baseEnv . $cli . ' delete ' . escapeshellarg($name);
            $result = run_cmd($cmd);
            $commandLog = $result['output'];
            if ($result['code'] === 0) {
                $message = "Project '$name' deleted.";
            } else {
                $error = "Delete failed for '$name'.";
            }
        }
    }

    if ($error === '' && $action === 'repair') {
        $name = trim($_POST['project_name'] ?? '');
        if (!preg_match('/^[a-zA-Z0-9_-]+$/', $name)) {
            $error = 'Invalid project name.';
        } else {
            $cmd = $baseEnv . $cli . ' repair ' . escapeshellarg($name);
            $result = run_cmd($cmd);
            $commandLog = $result['output'];
            if ($result['code'] === 0) {
                $message = "Project '$name' repaired.";
            } else {
                $error = "Repair failed for '$name'.";
            }
        }
    }

    if ($error === '' && $action === 'services_start') {
        $result = run_cmd($baseEnv . $cli . ' start');
        $commandLog = $result['output'];
        $result['code'] === 0 ? $message = 'Services started.' : $error = 'Failed to start services.';
    }

    if ($error === '' && $action === 'services_stop') {
        $result = run_cmd($baseEnv . $cli . ' stop');
        $commandLog = $result['output'];
        $result['code'] === 0 ? $message = 'Services stopped.' : $error = 'Failed to stop services.';
    }

    if ($action === 'save_settings') {
        $newSettings = [
            'SITES_DIR' => trim($_POST['sites_dir'] ?? $sitesDir),
            'DB_HOST' => trim($_POST['db_host'] ?? '127.0.0.1'),
            'DB_USER' => trim($_POST['db_user'] ?? (getenv('USER') ?: 'root')),
            'DB_PASSWORD' => (string)($_POST['db_password'] ?? ''),
            'WEB_PORT' => trim($_POST['web_port'] ?? '4040'),
        ];

        if (!preg_match('/^[0-9]{2,5}$/', $newSettings['WEB_PORT'])) {
            $error = 'Invalid dashboard port.';
        } elseif ($newSettings['SITES_DIR'] === '') {
            $error = 'Sites dir cannot be empty.';
        } else {
            if (write_settings($configFile, $newSettings)) {
                $settings = $newSettings;
                $sitesDir = $settings['SITES_DIR'];
                $message = 'Settings saved.';
            } else {
                $error = 'Failed to save settings.';
            }
        }
    }
}

$projects = is_dir($sitesDir) ? (glob($sitesDir . '/*', GLOB_ONLYDIR) ?: []) : [];
sort($projects);

$mysqlUnit = service_status('mysql') !== 'unknown' ? 'mysql' : 'mariadb';

$services = [
    'nginx' => service_status('nginx'),
    $mysqlUnit => service_status($mysqlUnit),
];

foreach ($phpFpmServices as $service) {
    $services[$service] = service_status($service);
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Laravel Dev App</title>
    <style>
        :root {
            --bg-1: #0b1220;
            --bg-2: #1a2438;
            --card: rgba(13, 21, 38, 0.82);
            --line: #294063;
            --text: #e6eefc;
            --muted: #9cb0d1;
            --accent: #29c98f;
            --warn: #f4c04b;
            --bad: #ff6464;
        }
        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: "Segoe UI", Tahoma, sans-serif;
            color: var(--text);
            background: linear-gradient(125deg, var(--bg-1), var(--bg-2));
            min-height: 100vh;
            padding: 22px;
        }
        h1 { margin: 0 0 10px; font-size: 30px; }
        p { margin: 0; }
        .hint { color: var(--muted); margin-bottom: 18px; }
        .wrap {
            display: grid;
            gap: 14px;
            grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
        }
        .panel {
            background: var(--card);
            border: 1px solid var(--line);
            border-radius: 14px;
            padding: 14px;
            backdrop-filter: blur(5px);
        }
        .panel h2 { margin: 0 0 12px; font-size: 18px; }
        input, select, button {
            width: 100%;
            border-radius: 10px;
            border: 1px solid var(--line);
            background: #12213d;
            color: var(--text);
            padding: 10px;
            margin-bottom: 10px;
        }
        button {
            cursor: pointer;
            background: linear-gradient(135deg, #18b57c, #0f9d6a);
            border: none;
            font-weight: 600;
        }
        button.secondary {
            background: #273d63;
        }
        button.danger {
            background: #8d2d2d;
        }
        .status {
            display: flex;
            justify-content: space-between;
            padding: 8px 10px;
            border-radius: 9px;
            margin-bottom: 8px;
            background: #102241;
            border: 1px solid var(--line);
        }
        .dot {
            width: 10px;
            height: 10px;
            border-radius: 999px;
            display: inline-block;
            margin-right: 8px;
        }
        .ok { color: var(--accent); }
        .warn { color: var(--warn); }
        .bad { color: var(--bad); }
        .ok .dot { background: var(--accent); }
        .warn .dot { background: var(--warn); }
        .bad .dot { background: var(--bad); }
        .project {
            display: flex;
            align-items: center;
            justify-content: space-between;
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 8px 10px;
            margin-bottom: 8px;
            background: #0f1f39;
            gap: 10px;
        }
        .project a { color: #71e2ff; text-decoration: none; }
        .msg {
            border: 1px solid #19785a;
            background: #0d2f26;
            padding: 10px;
            border-radius: 10px;
            margin-bottom: 10px;
        }
        .err {
            border: 1px solid #a63939;
            background: #3a1b1b;
            padding: 10px;
            border-radius: 10px;
            margin-bottom: 10px;
        }
        pre {
            white-space: pre-wrap;
            word-break: break-word;
            background: #091225;
            border: 1px solid #223b61;
            border-radius: 10px;
            padding: 10px;
            margin-top: 8px;
            color: #cee2ff;
            max-height: 260px;
            overflow: auto;
        }
        .inline {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 8px;
        }
    </style>
</head>
<body>
    <h1>Laravel Dev</h1>
    <p class="hint">Local app panel for Linux. Run with <code>laravel-dev app</code></p>

    <?php if ($message !== ''): ?>
        <div class="msg"><?= htmlspecialchars($message, ENT_QUOTES, 'UTF-8') ?></div>
    <?php endif; ?>

    <?php if ($error !== ''): ?>
        <div class="err"><?= htmlspecialchars($error, ENT_QUOTES, 'UTF-8') ?></div>
    <?php endif; ?>

    <div class="wrap">
        <section class="panel">
            <h2>Create Project</h2>
            <form method="post">
                <input type="hidden" name="action" value="create">
                <input type="text" name="project_name" placeholder="Project name (e.g. blog-app)" required>
                <select name="php_version">
                    <?php foreach ($availablePhpVersions as $version): ?>
                        <option value="<?= htmlspecialchars($version, ENT_QUOTES, 'UTF-8') ?>" <?= $version === $defaultPhpVersion ? 'selected' : '' ?>>
                            PHP <?= htmlspecialchars($version, ENT_QUOTES, 'UTF-8') ?>
                        </option>
                    <?php endforeach; ?>
                </select>
                <button type="submit">Create</button>
            </form>
        </section>

        <section class="panel">
            <h2>Service Status</h2>
            <?php foreach ($services as $name => $status): ?>
                <?php $class = status_class($status); ?>
                <div class="status <?= htmlspecialchars($class, ENT_QUOTES, 'UTF-8') ?>">
                    <span><span class="dot"></span><?= htmlspecialchars($name, ENT_QUOTES, 'UTF-8') ?></span>
                    <strong><?= htmlspecialchars($status, ENT_QUOTES, 'UTF-8') ?></strong>
                </div>
            <?php endforeach; ?>
            <form method="post" class="inline" style="margin-top: 10px;">
                <input type="hidden" name="action" value="services_start">
                <button type="submit">Start Core</button>
            </form>
            <form method="post" class="inline">
                <input type="hidden" name="action" value="services_stop">
                <button class="secondary" type="submit">Stop Core</button>
            </form>
        </section>

        <section class="panel">
            <h2>Projects</h2>
            <?php if (count($projects) === 0): ?>
                <p class="hint">No projects in <?= htmlspecialchars($sitesDir, ENT_QUOTES, 'UTF-8') ?></p>
            <?php else: ?>
                <?php foreach ($projects as $project): ?>
                    <?php $name = basename($project); ?>
                    <div class="project">
                        <a href="http://<?= rawurlencode($name) ?>.test" target="_blank" rel="noreferrer"><?= htmlspecialchars($name, ENT_QUOTES, 'UTF-8') ?></a>
                        <div style="display:flex; gap:8px;">
                            <form method="post" style="margin:0;">
                                <input type="hidden" name="action" value="repair">
                                <input type="hidden" name="project_name" value="<?= htmlspecialchars($name, ENT_QUOTES, 'UTF-8') ?>">
                                <button class="secondary" type="submit" style="margin:0;">Repair</button>
                            </form>
                            <form method="post" onsubmit="return confirm('Delete project <?= htmlspecialchars($name, ENT_QUOTES, 'UTF-8') ?>?');" style="margin:0;">
                                <input type="hidden" name="action" value="delete">
                                <input type="hidden" name="project_name" value="<?= htmlspecialchars($name, ENT_QUOTES, 'UTF-8') ?>">
                                <button class="danger" type="submit" style="margin:0;">Delete</button>
                            </form>
                        </div>
                    </div>
                <?php endforeach; ?>
            <?php endif; ?>
        </section>

        <section class="panel">
            <h2>Settings</h2>
            <form method="post">
                <input type="hidden" name="action" value="save_settings">
                <label>Sites Directory</label>
                <input type="text" name="sites_dir" value="<?= htmlspecialchars($settings['SITES_DIR'], ENT_QUOTES, 'UTF-8') ?>" required>
                <label>DB Host</label>
                <input type="text" name="db_host" value="<?= htmlspecialchars($settings['DB_HOST'], ENT_QUOTES, 'UTF-8') ?>" required>
                <label>DB User</label>
                <input type="text" name="db_user" value="<?= htmlspecialchars($settings['DB_USER'], ENT_QUOTES, 'UTF-8') ?>" required>
                <label>DB Password</label>
                <input type="password" name="db_password" value="<?= htmlspecialchars($settings['DB_PASSWORD'], ENT_QUOTES, 'UTF-8') ?>">
                <label>Dashboard Port</label>
                <input type="text" name="web_port" value="<?= htmlspecialchars($settings['WEB_PORT'], ENT_QUOTES, 'UTF-8') ?>" required>
                <button type="submit">Save Settings</button>
            </form>
            <p class="hint">Note: privileged actions use sudo. If GUI prompt is missing, install askpass or run `sudo -v` in terminal first.</p>
        </section>
    </div>

    <?php if ($commandLog !== ''): ?>
        <section class="panel" style="margin-top: 14px;">
            <h2>Last Command Log</h2>
            <pre><?= htmlspecialchars($commandLog, ENT_QUOTES, 'UTF-8') ?></pre>
        </section>
    <?php endif; ?>
</body>
</html>
