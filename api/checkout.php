<?php
// Cart -> Stripe Checkout. Everything is priced on the server; the browser is never trusted for prices.
declare(strict_types=1);
require __DIR__ . '/lib.php';
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') fail(405, 'Use POST.');
$cfg = cfg();
$sk = $cfg['stripe_secret_key'] ?? '';
if ($sk === '' || str_contains($sk, 'PASTE')) fail(503, 'Checkout is not set up yet. Please contact us to order.');
$tiers = tiers();
if (!$tiers) fail(503, 'Checkout is not set up yet. Please contact us to order.');
$autoTax = !empty(settings()['tax']['enabled']);
$allowedHosts = $cfg['allowed_hosts'] ?? ['mariossupersoil.ca', 'www.mariossupersoil.ca'];

$host = strtolower(preg_replace('/:\d+$/', '', $_SERVER['HTTP_HOST'] ?? ''));
$hostOk = in_array($host, $allowedHosts, true) || str_ends_with($host, '.hostingersite.com') || $host === 'localhost';
if (!$hostOk) fail(403, 'Not allowed.');
$origin = $_SERVER['HTTP_ORIGIN'] ?? ($_SERVER['HTTP_REFERER'] ?? '');
if ($origin !== '' && (parse_url($origin, PHP_URL_HOST) ?: '') !== $host) fail(403, 'Not allowed.');
$base = (($host === 'localhost') ? 'http' : 'https') . '://' . ($_SERVER['HTTP_HOST'] ?? $host);

$in = json_decode((string)file_get_contents('php://input', false, null, 0, 65536), true) ?: [];
$cart = price_cart(is_array($in['items'] ?? null) ? $in['items'] : [], catalog(), (string)($in['gift_choice'] ?? ''));

$disc = best_discount(trim((string)($in['code'] ?? '')), $cart['subtotal_cents']);
if ($disc['amount_cents'] <= 0 && !$disc['free_shipping'] && $disc['code'] === '') $disc = null;

$pickup = !empty($in['pickup']);   // local pickup in Mississauga: no shipping address, no shipping charge
$prov = strtoupper(preg_replace('/[^A-Za-z]/', '', (string)($in['province'] ?? '')));
$zone = $pickup ? 'near' : ship_zone($prov);
if (!$pickup && $zone === '') fail(400, 'Please choose the province you are shipping to.');
if ($zone === 'north') fail(400, 'For Yukon, the Northwest Territories and Nunavut, please email us for a shipping quote.');
$shipPrice = $pickup ? 0.0 : ship_price($cart['kg'], $tiers, $zone);
if ($shipPrice === null) fail(400, 'This order is too heavy for online checkout. Please email us to arrange shipping.');
if ($disc && $disc['free_shipping']) $shipPrice = 0.0;

$params = [
    'mode' => 'payment',
    'success_url' => $base . '/order-complete/?session_id={CHECKOUT_SESSION_ID}' . ($pickup ? '&pickup=1' : ''),
    'cancel_url' => $base . '/cart/',
    'phone_number_collection' => ['enabled' => 'true'],
    'billing_address_collection' => 'auto',
    'line_items' => [],
    'shipping_options' => [[
        'shipping_rate_data' => [
            'type' => 'fixed_amount',
            'fixed_amount' => ['amount' => (int)round($shipPrice * 100), 'currency' => 'cad'],
            'display_name' => ($shipPrice == 0.0 && $disc ? 'Free shipping' : 'Shipping to ' . $prov) . ' (' . rtrim(rtrim(number_format($cart['kg'], 1), '0'), '.') . ' kg)',
            'tax_behavior' => 'exclusive',
        ],
    ]],
];
if ($pickup) { unset($params['shipping_options']); }
else $params['shipping_address_collection'] = ['allowed_countries' => ['CA']];
// Local pickup is always taxed at the Ontario rate, since the sale happens in Mississauga. Shipped orders use Stripe's automatic tax.
$pickupTax = $pickup ? pickup_tax_rate_id() : '';
if ($autoTax && !$pickup) $params['automatic_tax'] = ['enabled' => 'true'];
foreach ($cart['lines'] as $l) {
    $li = ['quantity' => $l['qty'], 'price_data' => [
        'currency' => 'cad', 'unit_amount' => $l['unit_cents'], 'tax_behavior' => 'exclusive', 'product_data' => ['name' => $l['name']]]];
    if ($pickupTax !== '') $li['tax_rates'] = [$pickupTax];
    $params['line_items'][] = $li;
}
$chunks = []; $cur = '';
$merged = [];   // the add-on split can make two lines for one product and size: stock and order records want one entry
foreach ($cart['lines'] as $l) { $mk = $l['slug'] . ':' . $l['key']; $merged[$mk] = ($merged[$mk] ?? 0) + $l['qty']; }
foreach ($merged as $mk => $mq) { $e = $mk . ':' . $mq . ';'; if (strlen($cur) + strlen($e) > 450) { $chunks[] = $cur; $cur = ''; } $cur .= $e; }
if ($cur !== '') $chunks[] = $cur;
$params['metadata'] = [];
if ($pickup) $params['metadata']['pickup'] = '1'; else $params['metadata']['ship_prov'] = $prov;
foreach ($chunks as $i => $ch) $params['metadata']['items_' . ($i + 1)] = $ch;
if ($cart['gift']) {
    $params['line_items'][] = ['quantity' => 1, 'price_data' => ['currency' => 'cad', 'unit_amount' => 0, 'tax_behavior' => 'exclusive', 'product_data' => ['name' => 'FREE GIFT: ' . $cart['gift']]]];
    $params['metadata']['gift'] = $cart['gift_id'];
}
if ($disc) {
    if ($disc['code'] !== '') $params['metadata']['discount_code'] = $disc['code'];
    if ($disc['loyalty']) $params['metadata']['member_reward'] = '1';
    if ($disc['amount_cents'] > 0) {
        $coupon = ['duration' => 'once', 'name' => $disc['loyalty'] ? 'Member ' . $disc['percent'] . '% off' : $disc['code'], 'max_redemptions' => 1];
        if ($disc['loyalty']) $coupon['percent_off'] = (float)$disc['percent'];
        elseif (($disc['d']['type'] ?? '') === 'percent') $coupon['percent_off'] = (float)min((float)$disc['d']['value'], 100);
        else { $coupon['amount_off'] = $disc['amount_cents']; $coupon['currency'] = 'cad'; }
        $c = stripe_call('POST', '/v1/coupons', $coupon);
        if (empty($c['id'])) fail(502, 'Could not apply the discount. Please try again.');
        $params['discounts'] = [['coupon' => $c['id']]];
    }
}
// Abandoned-cart reminder: only when the shopper ticked our "email me a reminder" box and gave a valid email.
$remindEmail = !empty($in['remind']) ? strtolower(trim((string)($in['remind_email'] ?? ''))) : '';
$cartToken = valid_email($remindEmail) ? bin2hex(random_bytes(16)) : '';
if ($cartToken !== '') $params['metadata']['cart'] = $cartToken;
$s = stripe_call('POST', '/v1/checkout/sessions', $params);
if ($cartToken !== '' && !empty($s['url'])) {
    $saved = []; foreach ($merged as $mk => $mq) { [$ms, $mz] = explode(':', $mk, 2); $saved[] = ['slug' => $ms, 'size' => $mz, 'qty' => (int)$mq]; }
    if ($saved) cart_pending_add($cartToken, $remindEmail, $saved, (string)($disc['code'] ?? ''), $pickup);
}
if (empty($s['url'])) fail(502, 'Could not start checkout. Please try again, or contact us to order.');
out_json(['url' => $s['url']]);
