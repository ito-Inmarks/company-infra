<?php
/**
 * サイトごとの CPT は、このファイルで管理する。
 * プラグインでは持たない。正本は案件リポジトリの _wp/wp-content/themes/。
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('after_setup_theme', function () {
    add_theme_support('post-thumbnails');
    add_theme_support('editor-styles');
});

/**
 * CPT を足すときは、この下へ register_post_type を書く。
 * 公開フロントから取るので show_in_rest を true にする。
 *
 * 例:
 * add_action('init', function () {
 *     register_post_type('works', [
 *         'label' => '施工事例',
 *         'public' => true,
 *         'show_in_rest' => true,
 *         'supports' => ['title', 'editor', 'thumbnail'],
 *     ]);
 * });
 */
