<?php
// GET ?token=...  -> the items of a saved cart (from a reminder email link). No email or personal details are returned.
require __DIR__ . '/lib.php';
$t = (string)($_GET['token'] ?? '');
if (!preg_match('/^[a-f0-9]{32}$/', $t)) fail(400, 'Bad link.');
if (!rate_ok('cart_restore', 60, 3600)) fail(429, 'Too many tries.');
$c = store()['carts'][$t] ?? null;
if (!$c) fail(404, 'This cart link has expired.');
out_json(['items' => $c['items'], 'code' => (string)($c['code'] ?? ''), 'pickup' => !empty($c['pickup'])]);
