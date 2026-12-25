<?php
/**
 * Plugin Name: Company Hardening
 * Description: 共通基盤向け。ログイン入口のランダム化、XML-RPC 無効、編集者運用の補助。
 */

if (!defined('ABSPATH')) {
    exit;
}

function company_login_path()
{
    $path = getenv('WP_LOGIN_PATH');
    if (!is_string($path) || $path === '') {
        return '';
    }
    return trim($path, '/');
}

function company_request_path()
{
    $uri = isset($_SERVER['REQUEST_URI']) ? (string) $_SERVER['REQUEST_URI'] : '';
    $path = (string) parse_url($uri, PHP_URL_PATH);
    return trim($path, '/');
}

add_filter('xmlrpc_enabled', '__return_false');

add_action('init', function () {
    $login = company_login_path();
    if ($login === '') {
        return;
    }

    $path = company_request_path();
    $is_default_login = (bool) preg_match('#(^|/)wp-login\.php$#', $path);
    $is_custom_login = ($path === $login || str_ends_with($path, '/' . $login));

    if ($is_custom_login) {
        $_SERVER['SCRIPT_NAME'] = '/wp-login.php';
        require ABSPATH . 'wp-login.php';
        exit;
    }

    if ($is_default_login && !is_user_logged_in()) {
        status_header(404);
        nocache_headers();
        exit;
    }
});

add_action('login_init', function () {
    $login = company_login_path();
    if ($login === '' || is_user_logged_in()) {
        return;
    }
    $path = company_request_path();
    if (preg_match('#(^|/)wp-login\.php$#', $path)) {
        status_header(404);
        exit;
    }
});

add_filter('login_url', function ($url) {
    $login = company_login_path();
    if ($login === '') {
        return $url;
    }
    return home_url('/' . $login . '/');
}, 10, 1);

add_filter('site_url', function ($url, $path) {
    $login = company_login_path();
    if ($login === '' || !is_string($path)) {
        return $url;
    }
    if (str_starts_with(ltrim($path, '/'), 'wp-login.php')) {
        return str_replace('wp-login.php', $login . '/', $url);
    }
    return $url;
}, 10, 2);

add_action('admin_init', function () {
    if (!is_user_logged_in() && company_login_path() !== '') {
        $script = basename((string) ($_SERVER['SCRIPT_NAME'] ?? ''));
        if (in_array($script, ['install.php', 'upgrade.php'], true)) {
            return;
        }
        status_header(404);
        exit;
    }
});

add_filter('rest_endpoints', function ($endpoints) {
    unset($endpoints['/wp/v2/users']);
    unset($endpoints['/wp/v2/users/(?P<id>[\d]+)']);
    return $endpoints;
});
