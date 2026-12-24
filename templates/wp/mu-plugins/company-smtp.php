<?php
/**
 * Plugin Name: Company SMTP
 * Description: WP メールを共通 SMTP へ送る。設定は環境変数。
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('phpmailer_init', function ($phpmailer) {
    $host = getenv('SMTP_HOST');
    if (!is_string($host) || $host === '') {
        return;
    }

    $phpmailer->isSMTP();
    $phpmailer->Host = $host;
    $phpmailer->Port = (int) (getenv('SMTP_PORT') ?: 587);
    $phpmailer->SMTPAuth = true;
    $phpmailer->Username = (string) getenv('SMTP_USER');
    $phpmailer->Password = (string) getenv('SMTP_PASSWORD');
    $secure = (string) (getenv('SMTP_SECURE') ?: 'tls');
    $phpmailer->SMTPSecure = $secure;

    $from = (string) getenv('SMTP_FROM');
    if ($from !== '') {
        $phpmailer->setFrom($from, (string) (getenv('SMTP_FROM_NAME') ?: 'WordPress'), false);
    }
});
