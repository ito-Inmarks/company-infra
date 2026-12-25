<?php
/**
 * Plugin Name: Company Cache Purge
 * Description: 投稿更新時にフロントの REST キャッシュを捨てる。
 */

if (!defined('ABSPATH')) {
    exit;
}

function company_cache_purge()
{
    $url = getenv('CACHE_PURGE_URL');
    $token = getenv('CACHE_PURGE_TOKEN');
    $host = getenv('CACHE_PURGE_HOST');
    if (!is_string($url) || $url === '' || !is_string($token) || $token === '') {
        return;
    }

    $response = wp_remote_post(
        $url,
        [
            'timeout' => 5,
            'headers' => [
                'X-Cache-Purge-Token' => $token,
                'Content-Type' => 'application/json',
            ],
            'body' => wp_json_encode(['host' => is_string($host) ? $host : '']),
        ]
    );
    if (is_wp_error($response) || (int) wp_remote_retrieve_response_code($response) >= 300) {
        error_log('company cache purge failed for ' . (is_string($host) ? $host : ''));
    }
}

add_action('save_post', 'company_cache_purge');
add_action('deleted_post', 'company_cache_purge');
add_action('transition_post_status', 'company_cache_purge');
add_action('edited_term', 'company_cache_purge');
add_action('switch_theme', 'company_cache_purge');
