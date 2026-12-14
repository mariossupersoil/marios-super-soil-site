<?php
// Public product feed for the Meta (Facebook/Instagram) catalog. Built live from the same catalog as the shop,
// so prices, sale prices and availability always match the website. In Meta Commerce Manager: Catalog > Data sources >
// Data feed > "Scheduled feed", and paste https://mariossupersoil.ca/api/feed.php
declare(strict_types=1);
require __DIR__ . '/lib.php';
header('Content-Type: text/csv; charset=utf-8'); header('Cache-Control: no-store');
$base = 'https://mariossupersoil.ca';
$desc = []; foreach (jread(dirname(__DIR__) . '/data/products.json') ?: [] as $p) { if (isset($p['slug'])) $desc[$p['slug']] = ['f' => (string)($p['f'] ?? ''), 'd' => trim((string)($p['desc'][0] ?? ''))]; }
$kitText = 'The Super Starter Pack: six bags in one kit (Level Up, Flower Power, Kelp, Alfalfa, Compost and Worm Castings), packed in Mississauga, Ontario.';
$o = fopen('php://output', 'w');
$cols = ['id', 'title', 'description', 'availability', 'condition', 'price', 'sale_price', 'link', 'image_link', 'brand', 'item_group_id', 'size', 'product_type'];
fputcsv($o, $cols, ',', '"', '\\');
foreach (catalog(false) as $slug => $p) {
    if (empty($p['enabled'])) continue;
    $f = $slug === 'super-starter-pack' ? 'starter-kit' : ($desc[$slug]['f'] ?? '') . '-front';
    $text = $slug === 'super-starter-pack' ? $kitText : ($desc[$slug]['d'] ?? '');
    if ($text === '') $text = $p['name'] . ' from Mario\'s Super Soil, packed in Mississauga, Ontario.';
    foreach ($p['sizes'] as $k => $s) {
        if (!empty($s['coming_soon']) || !is_numeric($s['price'] ?? null) || (float)$s['price'] <= 0) continue;
        $sale = is_numeric($s['sale_price'] ?? null) && (float)$s['sale_price'] > 0 && (float)$s['sale_price'] < (float)$s['price'] ? number_format((float)$s['sale_price'], 2, '.', '') . ' CAD' : '';
        fputcsv($o, [$slug . '-' . $k, $p['name'] . ' - ' . $s['label'], $text, 'in stock', 'new', number_format((float)$s['price'], 2, '.', '') . ' CAD', $sale,
            $base . '/products/' . $slug . '/', $base . '/img/catalog/' . $f . '.jpg?v=2', "Mario's Super Soil", $slug, (string)$s['label'], 'Soil amendments'], ',', '"', '\\');
    }
}
