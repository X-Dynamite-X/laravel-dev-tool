<?php

declare(strict_types=1);

$baseDir = realpath(__DIR__ . '/..') ?: dirname(__DIR__);
$home = getenv('HOME') ?: ($_SERVER['HOME'] ?? '');

// System defaults live inside the install dir (may be read-only for the user).
$systemConfigFile = $baseDir . '/config/config.env';

// User settings override system defaults and are always writable without sudo.
$userConfigDir  = $home . '/.config/laravel-dev';
$userConfigFile = $userConfigDir . '/config.env';

// ---------------------------------------------------------------------------
// Settings helpers
// ---------------------------------------------------------------------------

/**
 * Parse a single bash-style KEY="value" config file into the supplied array,
 * skipping keys not already present in $settings (acts as an allowlist).
 */
function parse_config_file(string $configFile, array $settings): array
{
    if (!is_file($configFile)) {
        return $settings;
    }

    $lines = file($configFile, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    if ($lines === false) {
        return $settings;
    }

    $home = getenv('HOME') ?: '';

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

        if (!array_key_exists($key, $settings)) {
            continue;
        }

        // Expand shell variable literals written by the bash Config.sh layer.
        $val = str_replace('$HOME', $home, $val);
        $val = str_replace('$USER', get_current_user(), $val);

        $settings[$key] = $val;
    }

    return $settings;
}

/**
 * Merge system config then user config; user config wins.
 */
function read_settings(string $systemConfigFile, string $userConfigFile): array
{
    $home = getenv('HOME') ?: '/home';
    $defaults = [
        'SITES_DIR'   => $home . '/Sites',
        'DB_HOST'     => '127.0.0.1',
        'DB_PORT'     => '3306',
        'DB_USER'     => getenv('USER') ?: 'root',
        'DB_PASSWORD' => '',
        'DB_TYPE'     => 'mysql',
        'WEB_PORT'    => '4040',
    ];

    $settings = parse_config_file($systemConfigFile, $defaults);
    $settings = parse_config_file($userConfigFile, $settings);

    return $settings;
}

/**
 * Persist settings to the user-writable config file.
 * Creates the directory when it does not exist yet.
 */
function write_settings(string $userConfigFile, array $settings): bool
{
    $dir = dirname($userConfigFile);
    if (!is_dir($dir) && !mkdir($dir, 0755, true)) {
        return false;
    }

    $content = "# Laravel Dev user settings — auto-generated, do not edit manually\n";
    foreach (['SITES_DIR', 'DB_HOST', 'DB_PORT', 'DB_USER', 'DB_PASSWORD', 'DB_TYPE', 'WEB_PORT'] as $key) {
        $value = str_replace('"', '\\"', $settings[$key] ?? '');
        $content .= $key . '="' . $value . '"' . "\n";
    }

    return file_put_contents($userConfigFile, $content) !== false;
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

function get_askpass_helper(): string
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
            return $bin;
        }
    }

    return '';
}

function has_askpass_helper(): bool
{
    return get_askpass_helper() !== '';
}

function sudo_help_message(): string
{
    return "This action needs sudo.\nRun in terminal: sudo -v\nOr configure passwordless sudo / install askpass package (ssh-askpass / openssh-askpass).";
}

function run_sudo_cmd(string $command): array
{
    if (has_passwordless_sudo()) {
        return run_cmd('sudo -n ' . $command);
    }

    $askpass = get_askpass_helper();
    if ($askpass !== '') {
        return run_cmd('SUDO_ASKPASS=' . escapeshellarg($askpass) . ' sudo -A ' . $command);
    }

    return ['code' => 1, 'output' => sudo_help_message()];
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

/**
 * Read the DB_* keys from a Laravel project's .env file.
 * Returns an array with the keys pre-seeded to empty strings.
 */
function read_project_env(string $envFile): array
{
    $keys   = ['DB_CONNECTION', 'DB_HOST', 'DB_PORT', 'DB_DATABASE', 'DB_USERNAME', 'DB_PASSWORD'];
    $values = array_fill_keys($keys, '');

    if (!is_file($envFile)) {
        return $values;
    }

    $lines = file($envFile, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    if ($lines === false) {
        return $values;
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
        if (array_key_exists($key, $values)) {
            $values[$key] = $val;
        }
    }

    return $values;
}

/**
 * Update specific KEY=VALUE pairs inside a Laravel .env file in-place.
 * Existing keys are overwritten; missing keys are appended.
 */
function update_project_env_keys(string $envFile, array $updates): bool
{
    if (!is_file($envFile)) {
        return false;
    }

    $content = file_get_contents($envFile);
    if ($content === false) {
        return false;
    }

    foreach ($updates as $key => $value) {
        $pattern = '/^' . preg_quote($key, '/') . '=.*/m';
        if (preg_match($pattern, $content)) {
            $content = preg_replace($pattern, $key . '=' . $value, $content) ?? $content;
        } else {
            $content = rtrim($content) . "\n" . $key . '=' . $value . "\n";
        }
    }

    return file_put_contents($envFile, $content) !== false;
}

/**
 * Detect which optional Laravel-ecosystem services are installed on the host.
 * Returns an array of associative arrays with keys: name, binary, unit, status.
 */
function detect_optional_services(): array
{
    $candidates = [
        ['name' => 'Mailpit',     'binary' => 'mailpit',     'unit' => 'mailpit'],
        ['name' => 'Meilisearch', 'binary' => 'meilisearch', 'unit' => 'meilisearch'],
        ['name' => 'MinIO',       'binary' => 'minio',       'unit' => 'minio'],
    ];

    $found = [];
    foreach ($candidates as $svc) {
        $out  = [];
        $code = 1;
        exec('which ' . escapeshellarg($svc['binary']) . ' 2>/dev/null', $out, $code);
        if ($code === 0) {
            $svc['status'] = service_status($svc['unit']);
            $found[] = $svc;
        }
    }
    return $found;
}

/**
 * Ensure a systemd unit file exists for a known optional service.
 * If no unit file is registered, write one to /etc/systemd/system/ via sudo
 * and run daemon-reload. Returns an error string on failure, empty on success.
 */
function ensure_service_unit(string $unit): string
{
    $templates = [
        'mailpit' => [
            'description' => 'Mailpit - local mail catcher',
            'binary'      => 'mailpit',
        ],
        'meilisearch' => [
            'description' => 'Meilisearch - full-text search engine',
            'binary'      => 'meilisearch',
        ],
        'minio' => [
            'description' => 'MinIO - S3-compatible object storage',
            'binary'      => 'minio',
        ],
    ];

    if (!isset($templates[$unit])) {
        return ''; // No template for this unit; let systemctl handle it normally
    }

    // Check if the unit is already registered with systemd
    $listed = [];
    exec('systemctl list-unit-files --type=service --no-legend 2>/dev/null', $listed);
    foreach ($listed as $line) {
        if (str_starts_with(trim($line), $unit . '.service')) {
            return ''; // Already registered — nothing to do
        }
    }

    // Resolve the binary path on the host
    $binaryOut  = [];
    $binaryCode = 1;
    exec('which ' . escapeshellarg($templates[$unit]['binary']) . ' 2>/dev/null', $binaryOut, $binaryCode);
    if ($binaryCode !== 0 || empty($binaryOut[0])) {
        return "Binary '{$templates[$unit]['binary']}' not found in PATH.";
    }
    $binaryPath = trim($binaryOut[0]);

    // Build the unit file content
    $desc        = $templates[$unit]['description'];
    $unitContent = "[Unit]\nDescription={$desc}\nAfter=network.target\n\n"
                 . "[Service]\nExecStart={$binaryPath}\nRestart=on-failure\nRestartSec=5\n\n"
                 . "[Install]\nWantedBy=multi-user.target\n";

    // Write to a temp file, then sudo-copy it to /etc/systemd/system/
    $tmpFile = tempnam(sys_get_temp_dir(), 'laravel_unit_');
    if ($tmpFile === false || file_put_contents($tmpFile, $unitContent) === false) {
        return 'Failed to create temporary unit file.';
    }

    $unitFile   = '/etc/systemd/system/' . $unit . '.service';
    $copyResult = run_sudo_cmd('cp ' . escapeshellarg($tmpFile) . ' ' . escapeshellarg($unitFile));
    unlink($tmpFile);

    if ($copyResult['code'] !== 0) {
        return "Failed to install unit file at {$unitFile}: " . $copyResult['output'];
    }

    // Reload systemd so it picks up the new file
    $reloadResult = run_sudo_cmd('systemctl daemon-reload');
    if ($reloadResult['code'] !== 0) {
        return 'Unit file written but daemon-reload failed: ' . $reloadResult['output'];
    }

    return '';
}

/**
 * Return all non-comment crontab lines that mention the given project path.
 */
function read_project_crons(string $projectPath): array
{
    $lines = [];
    exec('crontab -l 2>/dev/null', $lines);
    return array_values(array_filter($lines, static function (string $line) use ($projectPath): bool {
        $trimmed = trim($line);
        return $trimmed !== '' && !str_starts_with($trimmed, '#') && str_contains($trimmed, $projectPath);
    }));
}

$settings = read_settings($systemConfigFile, $userConfigFile);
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
    $needsSudo = in_array($action, ['create', 'delete', 'repair', 'services_start', 'services_stop', 'optional_service_start', 'optional_service_stop'], true);

    if ($needsSudo && !has_passwordless_sudo() && !has_askpass_helper()) {
        $error = sudo_help_message();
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

    if ($error === '' && $action === 'link') {
        $name = trim($_POST['project_name'] ?? '');
        $path = trim($_POST['project_path'] ?? '');
        $phpVersion = trim($_POST['php_version'] ?? $defaultPhpVersion);

        if ($name === '' || $path === '') {
            $error = 'Project name and path are required.';
        } elseif (!preg_match('/^[a-z0-9][a-z0-9-]*$/', $name)) {
            $error = 'Invalid project name. Use lowercase, numbers, dash only.';
        } else {
            $cmd = $baseEnv . $cli . ' link ' . escapeshellarg($name) . ' ' . escapeshellarg($path) . ' ' . escapeshellarg($phpVersion);
            $result = run_cmd($cmd);
            $commandLog = $result['output'];
            if ($result['code'] === 0) {
                $message = "Project '$name' linked successfully from $path.";
            } else {
                $error = "Linking failed for '$name'.";
            }
        }
    }

    if ($action === 'save_settings') {
        $allowedDbTypes = ['mysql', 'mariadb', 'pgsql', 'sqlite'];
        $newSettings = [
            'SITES_DIR'   => trim($_POST['sites_dir']   ?? $sitesDir),
            'DB_HOST'     => trim($_POST['db_host']     ?? '127.0.0.1'),
            'DB_PORT'     => trim($_POST['db_port']     ?? '3306'),
            'DB_USER'     => trim($_POST['db_user']     ?? (getenv('USER') ?: 'root')),
            'DB_PASSWORD' => (string)($_POST['db_password'] ?? ''),
            'DB_TYPE'     => trim($_POST['db_type']     ?? 'mysql'),
            'WEB_PORT'    => trim($_POST['web_port']    ?? '4040'),
        ];

        if (!preg_match('/^[0-9]{2,5}$/', $newSettings['WEB_PORT'])) {
            $error = 'Invalid dashboard port.';
        } elseif ($newSettings['SITES_DIR'] === '') {
            $error = 'Sites directory cannot be empty.';
        } elseif (!preg_match('/^[0-9]{1,5}$/', $newSettings['DB_PORT'])) {
            $error = 'Invalid database port.';
        } elseif (!in_array($newSettings['DB_TYPE'], $allowedDbTypes, true)) {
            $error = 'Invalid database type.';
        } else {
            if (write_settings($userConfigFile, $newSettings)) {
                $settings = $newSettings;
                $sitesDir = $settings['SITES_DIR'];
                $message  = 'Settings saved to ~/.config/laravel-dev/config.env';
            } else {
                $error = 'Failed to write settings. Check permissions on ~/.config/laravel-dev/';
            }
        }
    }

    // Per-project database configuration: update the project's .env directly.
    if ($error === '' && $action === 'configure_db') {
        $name = trim($_POST['project_name'] ?? '');
        if (!preg_match('/^[a-zA-Z0-9_-]+$/', $name)) {
            $error = 'Invalid project name.';
        } else {
            // Resolve project directory: prefer Sites dir, fall back to nginx-detected path.
            $projectDir = is_dir($sitesDir . '/' . $name) ? $sitesDir . '/' . $name : '';
            $envFile    = $projectDir !== '' ? $projectDir . '/.env' : '';

            if ($envFile === '' || !is_file($envFile)) {
                $error = "Cannot find .env for project '$name'. Make sure the project directory exists.";
            } else {
                $dbConnection = trim($_POST['db_connection'] ?? 'mysql');
                $dbHost       = trim($_POST['db_host']       ?? '127.0.0.1');
                $dbPort       = trim($_POST['db_port']       ?? '3306');
                $dbDatabase   = trim($_POST['db_database']   ?? $name);
                $dbUsername   = trim($_POST['db_username']   ?? '');
                $dbPassword   = (string)($_POST['db_password'] ?? '');

                $updates = [
                    'DB_CONNECTION' => $dbConnection,
                    'DB_HOST'       => $dbHost,
                    'DB_PORT'       => $dbPort,
                    'DB_DATABASE'   => $dbDatabase,
                    'DB_USERNAME'   => $dbUsername,
                    'DB_PASSWORD'   => $dbPassword,
                ];

                if (update_project_env_keys($envFile, $updates)) {
                    $message = "Database settings updated for '$name'.";
                } else {
                    $error = "Failed to update .env for '$name'. Check file permissions.";
                }
            }
        }
    }

    // Apply global DB settings to a specific project's .env via the CLI.
    if ($error === '' && $action === 'apply_global_db') {
        $name = trim($_POST['project_name'] ?? '');
        if (!preg_match('/^[a-zA-Z0-9_-]+$/', $name)) {
            $error = 'Invalid project name.';
        } else {
            $cmd    = $baseEnv . $cli . ' configure-db ' . escapeshellarg($name);
            $result = run_cmd($cmd);
            $commandLog = $result['output'];
            if ($result['code'] === 0) {
                $message = "Global DB settings applied to '$name'.";
            } else {
                $error = "Failed to apply DB settings to '$name'.";
            }
        }
    }

    // Optional service start / stop
    if ($error === '' && $action === 'optional_service_start') {
        $unit = trim($_POST['service_unit'] ?? '');
        if (!preg_match('/^[a-z0-9_\-\.]+$/', $unit)) {
            $error = 'Invalid service name.';
        } else {
            // Auto-create the systemd unit file if it is missing
            $unitErr = ensure_service_unit($unit);
            if ($unitErr !== '') {
                $error = $unitErr;
            } else {
                $result     = run_sudo_cmd('systemctl start ' . escapeshellarg($unit));
                $commandLog = $result['output'];
                $result['code'] === 0
                    ? $message = "Service '$unit' started."
                    : $error   = "Failed to start '$unit': " . $result['output'];
            }
        }
    }

    if ($error === '' && $action === 'optional_service_stop') {
        $unit = trim($_POST['service_unit'] ?? '');
        if (!preg_match('/^[a-z0-9_\-\.]+$/', $unit)) {
            $error = 'Invalid service name.';
        } else {
            $result = run_sudo_cmd('systemctl stop ' . escapeshellarg($unit));
            $commandLog = $result['output'];
            $result['code'] === 0 ? $message = "Service '$unit' stopped." : $error = "Failed to stop '$unit'.";
        }
    }

    // Per-project cron management
    if ($error === '' && $action === 'add_cron') {
        $projectPath = trim($_POST['project_path'] ?? '');
        $schedule    = trim($_POST['cron_schedule'] ?? '* * * * *');
        $command     = trim($_POST['cron_command']  ?? '');

        if ($projectPath === '' || $command === '') {
            $error = 'Project path and command are required.';
        } elseif (!preg_match('/^[\*0-9,\-\/\s]+$/', $schedule) || substr_count($schedule, ' ') < 4) {
            $error = 'Invalid cron schedule. Use five space-separated fields (e.g. * * * * *).';
        } else {
            $cronLine = $schedule . ' cd ' . $projectPath . ' && ' . $command;
            $cmd = '(crontab -l 2>/dev/null; echo ' . escapeshellarg($cronLine) . ') | crontab -';
            exec($cmd, $out, $code);
            if ($code === 0) {
                $message = 'Cron job added.';
            } else {
                $error = 'Failed to add cron job. Check that crontab is available.';
            }
        }
    }

    if ($error === '' && $action === 'remove_cron') {
        $cronLine = trim($_POST['cron_line'] ?? '');
        if ($cronLine === '') {
            $error = 'No cron line specified.';
        } else {
            $current = [];
            exec('crontab -l 2>/dev/null', $current);
            $filtered = array_filter($current, static fn(string $l): bool => trim($l) !== $cronLine);
            $newContent = implode("\n", $filtered);
            if ($newContent !== '') {
                $newContent .= "\n";
            }
            $tmpFile = tempnam(sys_get_temp_dir(), 'laravel_cron_');
            if ($tmpFile === false) {
                $error = 'Could not create temp file for crontab.';
            } else {
                file_put_contents($tmpFile, $newContent);
                exec('crontab ' . escapeshellarg($tmpFile), $out2, $code2);
                unlink($tmpFile);
                $code2 === 0 ? $message = 'Cron job removed.' : $error = 'Failed to remove cron job.';
            }
        }
    }
}

$projects = [];
$sites = is_dir($sitesDir) ? (glob($sitesDir . '/*', GLOB_ONLYDIR) ?: []) : [];
foreach ($sites as $site) {
    $projects[basename($site)] = $site;
}

// Also scan nginx for linked projects
$nginxPaths = ['/etc/nginx/sites-enabled', '/etc/nginx/http.d', '/etc/nginx/conf.d'];
foreach ($nginxPaths as $nginxPath) {
    if (is_dir($nginxPath)) {
        $configs = glob($nginxPath . '/*');
        if ($configs) {
            foreach ($configs as $config) {
                $name = basename($config);
                if (str_ends_with($name, '.conf')) $name = substr($name, 0, -5);
                if (!isset($projects[$name]) && !in_array($name, ['default', 'laravel-dev-tool'], true)) {
                    // Try to guess path from config
                    $content = @file_get_contents($config);
                    if ($content && preg_match('/root\s+([^;]+)\/public;/', $content, $m)) {
                        $projects[$name] = $m[1];
                    }
                }
            }
        }
    }
}
ksort($projects);

$mysqlUnit = service_status('mysql') !== 'unknown' ? 'mysql' : 'mariadb';

$services = [
    'nginx' => service_status('nginx'),
    $mysqlUnit => service_status($mysqlUnit),
];

foreach ($phpFpmServices as $service) {
    $services[$service] = service_status($service);
}

$optionalServices = detect_optional_services();
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Laravel Dev App</title>
    <style>
        /* ─── Design tokens ─────────────────────────────── */
        :root {
            --bg-1: #080f1e;
            --bg-2: #111c32;
            --card: rgba(14,24,44,0.92);
            --line: #243758;
            --line-sub: #1c2e4a;
            --text: #e8f0fc;
            --muted: #a8c0de;
            --accent: #2dd4a0;
            --accent-dim: #1a8f6e;
            --warn: #f5c842;
            --bad: #f06060;
            --link: #7ed6f5;
            --input-bg: #0d1c36;
            --status-bg: #0c1c36;
            --project-bg: #0b1c36;
            --r-sm: 8px; --r-md: 12px; --r-lg: 16px;
            --shadow: 0 4px 24px rgba(0,0,0,0.45);
        }
        /* ─── Reset / base ──────────────────────────────── */
        *,*::before,*::after { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
            font-size: 15px;
            line-height: 1.55;
            color: var(--text);
            background: linear-gradient(145deg, var(--bg-1) 0%, var(--bg-2) 100%);
            min-height: 100vh;
            padding: 28px 20px 40px;
        }
        h1  { font-size: 26px; font-weight: 700; letter-spacing: -0.4px; margin-bottom: 4px; }
        p   { line-height: 1.55; }
        .hint { color: var(--muted); font-size: 13px; margin-top: 4px; margin-bottom: 0; line-height: 1.5; }
        code {
            font-family: "SFMono-Regular", Consolas, monospace;
            font-size: 12.5px;
            background: rgba(255,255,255,0.07);
            padding: 1px 5px;
            border-radius: 4px;
            color: var(--link);
        }
        /* ─── Grid ──────────────────────────────────────── */
        .wrap {
            display: grid;
            gap: 20px;
            grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
            align-items: start;
        }
        /* ─── Panels ────────────────────────────────────── */
        .panel {
            background: var(--card);
            border: 1px solid var(--line);
            border-radius: var(--r-lg);
            padding: 22px 20px 20px;
            backdrop-filter: blur(8px);
            box-shadow: var(--shadow);
        }
        .panel h2 {
            font-size: 12px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--muted);
            margin-bottom: 16px;
            padding-bottom: 10px;
            border-bottom: 1px solid var(--line-sub);
        }
        /* ─── Form chrome ───────────────────────────────── */
        label {
            display: block;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: var(--muted);
            margin-bottom: 5px;
        }
        input, select {
            width: 100%;
            border-radius: var(--r-sm);
            border: 1px solid var(--line);
            background: var(--input-bg);
            color: var(--text);
            font-size: 14px;
            font-family: inherit;
            padding: 9px 12px;
            margin-bottom: 14px;
            transition: border-color 0.15s, box-shadow 0.15s;
            appearance: none;
            -webkit-appearance: none;
        }
        input:focus, select:focus {
            outline: none;
            border-color: var(--accent);
            box-shadow: 0 0 0 3px rgba(45,212,160,0.15);
        }
        select {
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath fill='%23a8c0de' d='M6 8 0 0h12z'/%3E%3C/svg%3E");
            background-repeat: no-repeat;
            background-position: right 12px center;
            padding-right: 34px;
        }
        button {
            width: 100%;
            border-radius: var(--r-sm);
            border: none;
            cursor: pointer;
            font-size: 14px;
            font-weight: 600;
            font-family: inherit;
            padding: 10px 16px;
            margin-bottom: 10px;
            background: linear-gradient(135deg, #1fc893, #0fa870);
            color: #fff;
            transition: opacity 0.15s, transform 0.1s;
        }
        button:hover  { opacity: 0.85; transform: translateY(-1px); }
        button:active { transform: translateY(0); }
        button.secondary { background: #1e3560; color: var(--text); }
        button.danger    { background: #7a2626; color: #ffc9c9; }
        /* ─── Service status rows ───────────────────────────────── */
        .status {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 9px 12px;
            border-radius: var(--r-sm);
            margin-bottom: 8px;
            background: var(--status-bg);
            border: 1px solid var(--line-sub);
            font-size: 14px;
        }
        .dot {
            width: 9px; height: 9px;
            border-radius: 50%;
            display: inline-block;
            margin-right: 8px;
            flex-shrink: 0;
        }
        .ok   { color: var(--accent); }
        .warn { color: var(--warn); }
        .bad  { color: var(--bad); }
        .ok .dot   { background: var(--accent); box-shadow: 0 0 6px var(--accent); }
        .warn .dot { background: var(--warn);   box-shadow: 0 0 6px var(--warn); }
        .bad .dot  { background: var(--bad);    box-shadow: 0 0 6px var(--bad); }
        /* ─── Project rows ──────────────────────────────────────── */
        .project {
            display: flex;
            flex-direction: column;
            border: 1px solid var(--line-sub);
            border-radius: var(--r-md);
            padding: 12px 14px;
            margin-bottom: 10px;
            background: var(--project-bg);
            gap: 0;
        }
        .project a { color: var(--link); text-decoration: none; font-weight: 600; }
        .project a:hover { text-decoration: underline; }
        /* ─── Alerts ────────────────────────────────────────────── */
        .msg, .err {
            padding: 12px 16px;
            border-radius: var(--r-md);
            margin-bottom: 18px;
            font-size: 14px;
            line-height: 1.5;
        }
        .msg { border: 1px solid #1d8f6e; background: #0c2d24; color: #7ef5c8; }
        .err { border: 1px solid #a63939; background: #2c1212; color: #ffaaaa; }
        /* ─── Command log ───────────────────────────────────────── */
        pre {
            white-space: pre-wrap;
            word-break: break-word;
            background: #06101e;
            border: 1px solid var(--line);
            border-radius: var(--r-md);
            padding: 14px 16px;
            margin-top: 10px;
            color: #c0d8f8;
            font-family: "SFMono-Regular", Consolas, monospace;
            font-size: 12.5px;
            line-height: 1.6;
            max-height: 280px;
            overflow: auto;
        }
        /* ─── Layout helpers ────────────────────────────────────── */
        .inline {
            display: flex;
            gap: 8px;
            margin-bottom: 4px;
        }
        .inline form { flex: 1; margin: 0; }
        .inline button { margin-bottom: 0; }
        .two-col {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0 12px;
        }
        /* ─── DB config accordion ───────────────────────────────── */
        details.db-form {
            margin-top: 10px;
            border: 1px solid var(--line-sub);
            border-radius: var(--r-sm);
            background: rgba(6,14,28,0.5);
        }
        details.db-form summary {
            cursor: pointer;
            padding: 8px 12px;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--muted);
            list-style: none;
            user-select: none;
            border-radius: var(--r-sm);
        }
        details.db-form summary::-webkit-details-marker { display: none; }
        details.db-form summary::before { content: "▶ "; font-size: 9px; opacity: 0.7; }
        details.db-form[open] summary { border-radius: var(--r-sm) var(--r-sm) 0 0; }
        details.db-form[open] summary::before { content: "▼ "; }
        details.db-form .db-form-body {
            padding: 14px;
            border-top: 1px solid var(--line-sub);
        }
        details.db-form input, details.db-form select { margin-bottom: 10px; }
        /* ─── Badges & meta ─────────────────────────────────────── */
        .tag-linked {
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            padding: 2px 7px;
            border-radius: 5px;
            background: rgba(126,214,245,0.12);
            color: var(--link);
            margin-left: 6px;
            vertical-align: middle;
        }
        .settings-path {
            font-size: 12px;
            color: var(--muted);
            margin-bottom: 16px;
            word-break: break-all;
        }
        /* ─── Page header ───────────────────────────────────────── */
        .page-header {
            margin-bottom: 24px;
            display: flex;
            align-items: center;
            gap: 14px;
        }
        .page-header-logo { flex-shrink: 0; }
        .page-header-text { display: flex; flex-direction: column; }
        .page-header h1 { color: var(--text); margin-bottom: 0; }
        .page-header .hint { margin-top: 4px; }
        /* ─── Responsive breakpoints ────────────────────────────── */
        /* Tablet: 640px – 1024px  →  two-column grid */
        @media (min-width: 640px) and (max-width: 1024px) {
            .wrap { grid-template-columns: 1fr 1fr; }
            input, select, button { font-size: 14px; }
        }
        /* Desktop: > 1024px  →  auto-fill, wider minimum */
        @media (min-width: 1025px) {
            body { padding: 36px 32px 60px; }
            .wrap { grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); }
        }
        /* Mobile: < 640px  →  single column, reordered panels */
        @media (max-width: 639px) {
            body { padding: 16px 12px 40px; }
            .wrap { grid-template-columns: 1fr; gap: 14px; }
            .panel { padding: 18px 14px 16px; }
            .two-col { grid-template-columns: 1fr; gap: 0; }
            .inline { flex-direction: column; }
            .inline form { width: 100%; }
            input, select { font-size: 16px; } /* prevents iOS zoom */
            button { width: 100%; }
            h1 { font-size: 22px; }
            /* Panel visual order on mobile */
            #panel-status   { order: 1; }
            #panel-optional { order: 2; }
            #panel-create   { order: 3; }
            #panel-link     { order: 4; }
            #panel-projects { order: 5; }
            #panel-settings { order: 6; }
        }
    </style>
</head>
<body>
    <header class="page-header">
        <svg class="page-header-logo" width="40" height="40" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <rect width="40" height="40" rx="10" fill="#0c1c36" stroke="#2dd4a0" stroke-width="1.5"/>
            <path d="M12 10 L12 30 L28 30 L28 26 L16 26 L16 10 Z" fill="#2dd4a0"/>
            <rect x="12" y="10" width="4" height="4" rx="1" fill="#2dd4a0" opacity="0.35"/>
        </svg>
        <div class="page-header-text">
            <h1>Laravel Dev</h1>
            <p class="hint">Local development panel for Linux &mdash; run with <code>laravel-dev app</code></p>
        </div>
    </header>

    <?php if ($message !== ''): ?>
        <div class="msg"><?= htmlspecialchars($message, ENT_QUOTES, 'UTF-8') ?></div>
    <?php endif; ?>

    <?php if ($error !== ''): ?>
        <div class="err"><?= nl2br(htmlspecialchars($error, ENT_QUOTES, 'UTF-8')) ?></div>
    <?php endif; ?>

    <div class="wrap">
        <section class="panel" id="panel-create">
            <h2>Create Project</h2>
            <p class="hint" style="font-size:12px; margin-bottom:10px;">
                New projects are created inside: <code><?= htmlspecialchars($sitesDir, ENT_QUOTES, 'UTF-8') ?></code><br>
                Change this in the <strong>Settings</strong> panel below.
            </p>
            <form method="post">
                <input type="hidden" name="action" value="create">
                <label>Project name</label>
                <input type="text" name="project_name" placeholder="e.g. blog" required>
                <label>PHP version</label>
                <select name="php_version">
                    <?php foreach ($availablePhpVersions as $version): ?>
                        <option value="<?= htmlspecialchars($version, ENT_QUOTES, 'UTF-8') ?>" <?= $version === $defaultPhpVersion ? 'selected' : '' ?>>
                            PHP <?= htmlspecialchars($version, ENT_QUOTES, 'UTF-8') ?>
                        </option>
                    <?php endforeach; ?>
                </select>
                <button type="submit">Create New</button>
            </form>
        </section>

        <section class="panel" id="panel-link">
            <h2>Link Existing Project</h2>
            <p class="hint" style="font-size:12px; margin-bottom:10px;">
                Point to an existing Laravel project on disk. The app will detect it,
                configure Nginx, and set up a database connection without touching your files.
            </p>
            <form method="post">
                <input type="hidden" name="action" value="link">
                <label>Project name <span style="color:var(--muted)">(used as the <em>name</em>.test domain)</span></label>
                <input type="text" name="project_name" placeholder="e.g. legacy-site" required>
                <label>Full path to project root</label>
                <input type="text" name="project_path" placeholder="e.g. /var/www/site" required>
                <label>PHP version</label>
                <select name="php_version">
                    <?php foreach ($availablePhpVersions as $version): ?>
                        <option value="<?= htmlspecialchars($version, ENT_QUOTES, 'UTF-8') ?>" <?= $version === $defaultPhpVersion ? 'selected' : '' ?>>
                            PHP <?= htmlspecialchars($version, ENT_QUOTES, 'UTF-8') ?>
                        </option>
                    <?php endforeach; ?>
                </select>
                <button type="submit" class="secondary">Link Existing</button>
            </form>
        </section>

        <section class="panel" id="panel-status">
            <h2>Service Status</h2>
            <?php foreach ($services as $name => $status): ?>
                <?php $class = status_class($status); ?>
                <div class="status <?= htmlspecialchars($class, ENT_QUOTES, 'UTF-8') ?>">
                    <span><span class="dot"></span><?= htmlspecialchars($name, ENT_QUOTES, 'UTF-8') ?></span>
                    <strong><?= htmlspecialchars($status, ENT_QUOTES, 'UTF-8') ?></strong>
                </div>
            <?php endforeach; ?>
            <div class="inline" style="margin-top:12px;">
                <form method="post">
                    <input type="hidden" name="action" value="services_start">
                    <button type="submit">Start Core</button>
                </form>
                <form method="post">
                    <input type="hidden" name="action" value="services_stop">
                    <button class="secondary" type="submit">Stop Core</button>
                </form>
            </div>
        </section>

        <?php if (!empty($optionalServices)): ?>
        <section class="panel" id="panel-optional">
            <h2>Optional Services</h2>
            <?php foreach ($optionalServices as $svc): ?>
                <?php $class = status_class($svc['status']); ?>
                <div class="status <?= htmlspecialchars($class, ENT_QUOTES, 'UTF-8') ?>">
                    <span><span class="dot"></span><?= htmlspecialchars($svc['name'], ENT_QUOTES, 'UTF-8') ?></span>
                    <div style="display:flex; align-items:center; gap:8px; flex-shrink:0;">
                        <strong><?= htmlspecialchars($svc['status'], ENT_QUOTES, 'UTF-8') ?></strong>
                        <?php if ($svc['status'] === 'active'): ?>
                            <form method="post" style="margin:0;">
                                <input type="hidden" name="action" value="optional_service_stop">
                                <input type="hidden" name="service_unit" value="<?= htmlspecialchars($svc['unit'], ENT_QUOTES, 'UTF-8') ?>">
                                <button class="secondary" type="submit" style="margin:0; padding:4px 10px; font-size:11px; width:auto;">Stop</button>
                            </form>
                        <?php else: ?>
                            <form method="post" style="margin:0;">
                                <input type="hidden" name="action" value="optional_service_start">
                                <input type="hidden" name="service_unit" value="<?= htmlspecialchars($svc['unit'], ENT_QUOTES, 'UTF-8') ?>">
                                <button type="submit" style="margin:0; padding:4px 10px; font-size:11px; width:auto;">Start</button>
                            </form>
                        <?php endif; ?>
                    </div>
                </div>
            <?php endforeach; ?>
            <p class="hint" style="font-size:11px; margin-top:10px;">
                Only services whose binary is installed on this system are shown.
                Use <code>systemctl enable SERVICE</code> to auto-start on boot.
            </p>
        </section>
        <?php endif; ?>

        <section class="panel" id="panel-projects">
            <h2>Projects</h2>
            <?php if (count($projects) === 0): ?>
                <p class="hint">No projects found in <?= htmlspecialchars($sitesDir, ENT_QUOTES, 'UTF-8') ?></p>
            <?php else: ?>
                <?php foreach ($projects as $pname => $ppath): ?>
                    <?php
                        $isLinked  = !str_starts_with($ppath, $sitesDir);
                        $envFile   = $ppath . '/.env';
                        $projEnv   = read_project_env($envFile);
                    ?>
                    <div class="project">
                        <div style="display:flex; align-items:flex-start; justify-content:space-between; gap:10px;">
                            <div style="min-width:0;">
                                <a href="http://<?= rawurlencode($pname) ?>.test" target="_blank" rel="noreferrer">
                                    <?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>
                                </a>
                                <?php if ($isLinked): ?><span class="tag-linked">linked</span><?php endif; ?>
                                <div class="hint" style="margin-top:3px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;"><?= htmlspecialchars($ppath, ENT_QUOTES, 'UTF-8') ?></div>
                            </div>
                            <div style="display:flex; gap:6px; flex-shrink:0; margin-top:2px;">
                                <form method="post" style="margin:0;">
                                    <input type="hidden" name="action" value="repair">
                                    <input type="hidden" name="project_name" value="<?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>">
                                    <button class="secondary" type="submit" style="margin:0; padding:6px 12px; font-size:12px; width:auto;">Repair</button>
                                </form>
                                <form method="post" onsubmit="return confirm('Delete project <?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>?');" style="margin:0;">
                                    <input type="hidden" name="action" value="delete">
                                    <input type="hidden" name="project_name" value="<?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>">
                                    <button class="danger" type="submit" style="margin:0; padding:6px 12px; font-size:12px; width:auto;">Delete</button>
                                </form>
                            </div>
                        </div>

                        <!-- Per-project DB configuration -->
                        <details class="db-form">
                            <summary>Database config</summary>
                            <div class="db-form-body">
                                <form method="post">
                                    <input type="hidden" name="action" value="configure_db">
                                    <input type="hidden" name="project_name" value="<?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>">
                                    <div class="two-col">
                                        <div>
                                            <label>Driver</label>
                                            <select name="db_connection">
                                                <?php foreach (['mysql','mariadb','pgsql','sqlite'] as $drv): ?>
                                                    <option value="<?= $drv ?>" <?= $projEnv['DB_CONNECTION'] === $drv ? 'selected' : '' ?>><?= $drv ?></option>
                                                <?php endforeach; ?>
                                            </select>
                                        </div>
                                        <div>
                                            <label>Port</label>
                                            <input type="text" name="db_port" value="<?= htmlspecialchars($projEnv['DB_PORT'] ?: '3306', ENT_QUOTES, 'UTF-8') ?>">
                                        </div>
                                    </div>
                                    <label>Host</label>
                                    <input type="text" name="db_host" value="<?= htmlspecialchars($projEnv['DB_HOST'] ?: '127.0.0.1', ENT_QUOTES, 'UTF-8') ?>">
                                    <label>Database name</label>
                                    <input type="text" name="db_database" value="<?= htmlspecialchars($projEnv['DB_DATABASE'] ?: $pname, ENT_QUOTES, 'UTF-8') ?>">
                                    <label>Username</label>
                                    <input type="text" name="db_username" value="<?= htmlspecialchars($projEnv['DB_USERNAME'], ENT_QUOTES, 'UTF-8') ?>">
                                    <label>Password</label>
                                    <input type="password" name="db_password" value="<?= htmlspecialchars($projEnv['DB_PASSWORD'], ENT_QUOTES, 'UTF-8') ?>">
                                    <div style="display:flex; gap:8px;">
                                        <button type="submit" style="flex:1;">Save DB Config</button>
                                        <button type="submit" form="applyGlobalDb-<?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>" class="secondary" style="flex:1; font-size:12px;">Apply Global</button>
                                    </div>
                                </form>
                                <form id="applyGlobalDb-<?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>" method="post" style="display:none;">
                                    <input type="hidden" name="action" value="apply_global_db">
                                    <input type="hidden" name="project_name" value="<?= htmlspecialchars($pname, ENT_QUOTES, 'UTF-8') ?>">
                                </form>
                                <p class="hint" style="font-size:11px; margin-top:6px;">
                                    <em>Apply Global</em> copies the global DB settings from the Settings panel into this project's .env.
                                </p>
                            </div>
                        </details>

                        <!-- Per-project Cron Jobs -->
                        <details class="db-form" style="margin-top:6px;">
                            <summary>Cron Jobs</summary>
                            <div class="db-form-body">
                                <?php $projectCrons = read_project_crons($ppath); ?>
                                <?php if (!empty($projectCrons)): ?>
                                    <div style="margin-bottom:12px;">
                                        <?php foreach ($projectCrons as $cronLine): ?>
                                            <div style="display:flex; align-items:flex-start; gap:8px; margin-bottom:6px; padding:7px 9px; background:rgba(0,0,0,0.3); border-radius:4px;">
                                                <code style="font-size:11px; color:#c0d8f8; word-break:break-all; flex:1; line-height:1.5;"><?= htmlspecialchars($cronLine, ENT_QUOTES, 'UTF-8') ?></code>
                                                <form method="post" style="margin:0; flex-shrink:0;" onsubmit="return confirm('Remove this cron job?');">
                                                    <input type="hidden" name="action" value="remove_cron">
                                                    <input type="hidden" name="cron_line" value="<?= htmlspecialchars($cronLine, ENT_QUOTES, 'UTF-8') ?>">
                                                    <button class="danger" type="submit" style="margin:0; padding:4px 8px; font-size:11px; width:auto;" title="Remove">✕</button>
                                                </form>
                                            </div>
                                        <?php endforeach; ?>
                                    </div>
                                <?php else: ?>
                                    <p class="hint" style="font-size:12px; margin-bottom:10px;">No cron jobs found for this project path.</p>
                                <?php endif; ?>
                                <form method="post">
                                    <input type="hidden" name="action" value="add_cron">
                                    <input type="hidden" name="project_path" value="<?= htmlspecialchars($ppath, ENT_QUOTES, 'UTF-8') ?>">
                                    <label>Schedule <span style="color:var(--muted); font-weight:400;">(5 fields: min hour day month weekday)</span></label>
                                    <input type="text" name="cron_schedule" value="* * * * *" placeholder="* * * * *" required>
                                    <label>Command</label>
                                    <input type="text" name="cron_command" placeholder="php artisan schedule:run >> /dev/null 2>&1" required>
                                    <button type="submit">Add Cron Job</button>
                                </form>
                                <p class="hint" style="font-size:11px; margin-top:6px;">
                                    Command is prefixed with <code>cd <?= htmlspecialchars($ppath, ENT_QUOTES, 'UTF-8') ?> &amp;&amp;</code> automatically.
                                </p>
                            </div>
                        </details>
                    </div>
                <?php endforeach; ?>
            <?php endif; ?>
        </section>

        <section class="panel" id="panel-settings">
            <h2>Settings</h2>
            <p class="settings-path">
                Saved to: <code><?= htmlspecialchars($userConfigFile, ENT_QUOTES, 'UTF-8') ?></code>
            </p>
            <form method="post">
                <input type="hidden" name="action" value="save_settings">

                <label>Default sites directory</label>
                <input type="text" name="sites_dir" value="<?= htmlspecialchars($settings['SITES_DIR'], ENT_QUOTES, 'UTF-8') ?>" required>

                <label>Database type</label>
                <select name="db_type">
                    <?php
                    $dbTypes = [
                        'mysql'    => 'MySQL',
                        'mariadb'  => 'MariaDB',
                        'pgsql'    => 'PostgreSQL',
                        'sqlite'   => 'SQLite',
                    ];
                    foreach ($dbTypes as $val => $label):
                    ?>
                        <option value="<?= htmlspecialchars($val, ENT_QUOTES, 'UTF-8') ?>"
                            <?= $settings['DB_TYPE'] === $val ? 'selected' : '' ?>>
                            <?= htmlspecialchars($label, ENT_QUOTES, 'UTF-8') ?>
                        </option>
                    <?php endforeach; ?>
                </select>

                <div class="two-col">
                    <div>
                        <label>DB host</label>
                        <input type="text" name="db_host" value="<?= htmlspecialchars($settings['DB_HOST'], ENT_QUOTES, 'UTF-8') ?>" required>
                    </div>
                    <div>
                        <label>DB port</label>
                        <input type="text" name="db_port" value="<?= htmlspecialchars($settings['DB_PORT'], ENT_QUOTES, 'UTF-8') ?>" required>
                    </div>
                </div>

                <div class="two-col">
                    <div>
                        <label>DB username</label>
                        <input type="text" name="db_user" value="<?= htmlspecialchars($settings['DB_USER'], ENT_QUOTES, 'UTF-8') ?>" required>
                    </div>
                    <div>
                        <label>DB password</label>
                        <input type="password" name="db_password" value="<?= htmlspecialchars($settings['DB_PASSWORD'], ENT_QUOTES, 'UTF-8') ?>">
                    </div>
                </div>

                <label>Dashboard port</label>
                <input type="text" name="web_port" value="<?= htmlspecialchars($settings['WEB_PORT'], ENT_QUOTES, 'UTF-8') ?>" required>

                <button type="submit">Save Settings</button>
            </form>
            <p class="hint" style="margin-top:8px;">
                Privileged actions (create/delete/repair) require sudo.
                If the GUI password prompt is missing, run <code>sudo -v</code> in a terminal first,
                or install an askpass package (e.g. <code>ssh-askpass</code>).
            </p>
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
