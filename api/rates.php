<?php
// Public CSV of the shipping prices and bag weights from the admin page, so the invoice Google Sheet can read them live (IMPORTDATA).
// ?t=tiers -> max_kg,price,far_price (ON/QC, then West & Atlantic)   ?t=weights -> product|size,kg
declare(strict_types=1);
require __DIR__ . '/lib.php';
header('Content-Type: text/csv; charset=utf-8'); header('Cache-Control: no-store');
$t = (string)($_GET['t'] ?? 'tiers'); $o = fopen('php://output', 'w');
if ($t === 'weights') {
    foreach (catalog(true) as $p) foreach ($p['sizes'] as $s) { $kg = (float)($s['weight_kg'] ?? 0); if ($kg > 0) fputcsv($o, [$p['name'] . '|' . $s['label'], $kg], ',', '"', '\\'); }
} else {
    foreach (tiers() as $x) fputcsv($o, [$x['max_kg'], $x['price'], $x['far_price']], ',', '"', '\\');
}
