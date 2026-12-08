<?php
// Stripe webhook: checkout.session.completed -> take stock off; checkout.session.expired -> abandoned-cart reminder; charge.refunded -> record the refund; and count discount codes (signature checked).
require __DIR__ . '/lib.php';
$secret = (string)(cfg()['stripe_webhook_secret'] ?? '');
if ($secret === '' || str_contains($secret, 'PASTE')) fail(503, 'Webhook not set up.');
$payload = (string)file_get_contents('php://input', false, null, 0, 1048576);
$hdr = (string)($_SERVER['HTTP_STRIPE_SIGNATURE'] ?? '');
$t = ''; $sigs = [];
foreach (explode(',', $hdr) as $part) { $kv = explode('=', trim($part), 2); if (count($kv) === 2) { if ($kv[0] === 't') $t = $kv[1]; if ($kv[0] === 'v1') $sigs[] = $kv[1]; } }
$calc = hash_hmac('sha256', $t . '.' . $payload, $secret);
$ok = false; foreach ($sigs as $s) { if (hash_equals($calc, $s)) $ok = true; }
if (!$ok || $t === '' || abs(time() - (int)$t) > 600) fail(400, 'Bad signature.');
$ev = json_decode($payload, true);
$note = '';
// Anything that goes wrong after the signature check is logged and reported in the response (visible in Stripe's delivery page) instead of a blank crash.
try {
    if (is_array($ev) && in_array($ev['type'] ?? '', ['checkout.session.completed', 'checkout.session.async_payment_succeeded'], true)) {
        record_paid_session($ev['data']['object'] ?? []);
    }
    if (is_array($ev) && ($ev['type'] ?? '') === 'checkout.session.expired') {
        $note = send_abandoned_email(is_array($ev['data']['object'] ?? null) ? $ev['data']['object'] : []);
        error_log('abandoned-cart reminder: ' . $note);
    }
    if (is_array($ev) && ($ev['type'] ?? '') === 'charge.refunded') {
        // keep the order's refunded amount in step with Stripe so refunds stop counting toward the member reward
        $ch = $ev['data']['object'] ?? []; $pi = (string)($ch['payment_intent'] ?? ''); $amt = round(((int)($ch['amount_refunded'] ?? 0)) / 100, 2);
        if ($pi !== '') store_update(function (array $st) use ($pi, $amt) {
            foreach ($st['orders'] ?? [] as $i => $o) { if (($o['pi'] ?? '') === $pi) $st['orders'][$i]['refunded'] = min($amt, (float)($o['total'] ?? 0)); }
            return $st; });
    }
} catch (Throwable $e) {
    error_log('webhook ' . ($ev['type'] ?? '?') . ': ' . $e->getMessage() . ' @' . basename($e->getFile()) . ':' . $e->getLine());
    out_json(['error' => 'Webhook handler failed: ' . $e->getMessage() . ' (' . basename($e->getFile()) . ':' . $e->getLine() . ')'], 500);
}
out_json($note !== '' ? ['received' => true, 'reminder' => $note] : ['received' => true]);
