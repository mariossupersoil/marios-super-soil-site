<?php
// Shared shop code: catalog (base prices.json + admin overrides in store.json), shipping tiers, discount codes.
declare(strict_types=1);
const STORE_FILE = __DIR__ . '/store.json';

function cfg(): array {
    static $c = null;
    if ($c === null) { $f = __DIR__ . '/config.php'; $c = is_file($f) ? (require $f) : []; }
    return $c;
}
function jread(string $f): array { $d = json_decode((string)@file_get_contents($f), true); return is_array($d) ? $d : []; }
function out_json(array $a, int $code = 200): void {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8'); header('Cache-Control: no-store'); header('X-Content-Type-Options: nosniff');
    echo json_encode($a, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES); exit;
}
function fail(int $code, string $msg): void { out_json(['error' => $msg], $code); }
function store(): array { return jread(STORE_FILE); }

/** Read-modify-write under a lock. $fn receives the current store array and returns the new one. */
function store_update(callable $fn): bool {
    $fp = @fopen(STORE_FILE . '.lock', 'c'); if (!$fp) return false;
    flock($fp, LOCK_EX);
    $new = $fn(store());
    if (is_file(STORE_FILE)) @copy(STORE_FILE, STORE_FILE . '.bak');
    $json = json_encode($new, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    $tmp = STORE_FILE . '.tmp';
    $ok = file_put_contents($tmp, $json) !== false && rename($tmp, STORE_FILE);
    flock($fp, LOCK_UN); fclose($fp);
    return $ok;
}

function today_toronto(): string { return (new DateTime('now', new DateTimeZone('America/Toronto')))->format('Y-m-d'); }

/** Sales running today that apply to this product+size. Returns the best (lowest resulting price) or null. */
function best_sale(array $sales, string $slug, string $key, float $price): ?array {
    $today = today_toronto(); $best = null;
    foreach ($sales as $s) {
        if (empty($s['active'])) continue;
        if (($s['product'] ?? 'all') !== 'all' && $s['product'] !== $slug) continue;
        if (($s['size'] ?? 'all') !== 'all' && $s['size'] !== $key) continue;
        if (!empty($s['starts']) && $today < $s['starts']) continue;
        if (!empty($s['ends']) && $today > $s['ends']) continue;
        $v = (float)($s['value'] ?? 0); if ($v <= 0) continue;
        $np = ($s['type'] ?? '') === 'fixed' ? $price - $v : $price * (1 - min($v, 99) / 100);
        $np = round(max(0.5, $np), 2);
        if ($np >= $price) continue;
        if ($best === null || $np < $best['price']) $best = ['price' => $np, 'label' => (string)($s['label'] ?? ''), 'ends' => (string)($s['ends'] ?? '')];
    }
    return $best;
}

function catalog(bool $admin = false): array {
    $base = jread(__DIR__ . '/prices.json')['products'] ?? [];
    $st = store(); $out = []; $sales = $st['sales'] ?? [];
    foreach ($base as $slug => $p) {
        $sizes = [];
        foreach ($p['sizes'] as $k => $s) {
            $pack = (int)($s['pack_of'] ?? 0); $from = (string)($s['pack_from'] ?? '');
            $price = $s['price'] ?? null;
            if (isset($st['prices'][$slug]) && array_key_exists($k, $st['prices'][$slug])) $price = $st['prices'][$slug][$k];
            if ($pack > 1 && $from !== '' && !(is_numeric($price) && $price > 0)) {   // packed as several smaller bags: derived from the base size
                $bp = $p['sizes'][$from]['price'] ?? null;
                if (isset($st['prices'][$slug]) && array_key_exists($from, $st['prices'][$slug])) $bp = $st['prices'][$slug][$from];
                $price = (is_numeric($bp) && $bp > 0) ? round((float)$bp * $pack, 2) : null;
            }
            $price = (is_numeric($price) && $price > 0) ? round((float)$price, 2) : null;
            $soon = !empty($s['coming_soon']) || ($pack > 1 && $from !== '' && !empty($p['sizes'][$from]['coming_soon']));
            $avail = !in_array($k, $st['unavailable_sizes'][$slug] ?? [], true);
            if (!$admin && !$avail) continue;
            $sale = $price !== null ? best_sale($sales, $slug, $k, $price) : null;
            if ($soon && !$admin) { $price = null; $sale = null; }   // coming soon: shown on the site but cannot be bought
            $sizes[$k] = ['coming_soon' => $soon, 'label' => $s['label'], 'price' => $price, 'sale_price' => $sale['price'] ?? null, 'sale_label' => $sale['label'] ?? '', 'sale_ends' => $sale['ends'] ?? '', 'weight_kg' => (float)($s['weight_kg'] ?? 0), 'available' => $avail, 'derived' => $pack > 1, 'stock' => ($pack > 1 && $from !== '') ? ((isset($st['stock'][$slug][$from]) && is_int($st['stock'][$slug][$from])) ? intdiv($st['stock'][$slug][$from], $pack) : null) : ((isset($st['stock'][$slug][$k]) && is_int($st['stock'][$slug][$k])) ? $st['stock'][$slug][$k] : null)];
        }
        $out[$slug] = ['name' => $p['name'], 'img' => $p['img'], 'enabled' => !in_array($slug, $st['disabled_products'] ?? [], true), 'sizes' => $sizes];
    }
    return $out;
}

function tiers(): array {
    $st = store();
    $t = $st['shipping_tiers'] ?? (jread(__DIR__ . '/shipping.json')['tiers'] ?? []);
    $t = array_values(array_filter($t, fn($x) => is_array($x) && isset($x['max_kg'], $x['price'])));
    foreach ($t as &$x) {   // far provinces: their own price if set, else the near price x FAR_SHIP_FACTOR rounded to the dollar
        $x['far_price'] = (isset($x['far_price']) && is_numeric($x['far_price'])) ? round((float)$x['far_price'], 2) : round((float)$x['price'] * FAR_SHIP_FACTOR);
    }
    unset($x);
    usort($t, fn($a, $b) => $a['max_kg'] <=> $b['max_kg']);
    return $t;
}
// Shipping zones by province. Near: Ontario and Quebec. Far: the West and Atlantic Canada. North: territories, quote by email.
const SHIP_NEAR = ['ON', 'QC'];
const SHIP_FAR = ['BC', 'AB', 'SK', 'MB', 'NB', 'NS', 'PE', 'NL'];
const SHIP_NORTH = ['YT', 'NT', 'NU'];
const FAR_SHIP_FACTOR = 1.28;
function ship_zone(string $prov): string {
    $p = strtoupper(trim($prov));
    if (in_array($p, SHIP_NEAR, true)) return 'near';
    if (in_array($p, SHIP_FAR, true)) return 'far';
    if (in_array($p, SHIP_NORTH, true)) return 'north';
    return '';
}
function ship_price(float $kg, array $tiers, string $zone = 'near'): ?float {
    if ($zone === 'north' || $zone === '') return null;
    foreach ($tiers as $t) { if ($kg <= $t['max_kg']) return (float)($zone === 'far' ? $t['far_price'] : $t['price']); }
    return null;
}

function norm_code(string $c): string { return strtoupper(preg_replace('/[^A-Za-z0-9_-]/', '', trim($c))); }

/** Validate cart items against the catalog. Returns lines + totals, or fails with a message. */
// Starter Pack add-on: with a 2 lb Super Starter Pack in the cart, one 2.5 L Worm Castings per kit is this price
// (set only when it is lower than the castings' normal or sale price). Applies to the 2 lb kit only, so the 5 lb kit's shipping tier never changes.
const ADDON_KIT = ['super-starter-pack', '2lb'];
const ADDON_ITEM = ['worm-castings', '2.5l'];
const ADDON_PRICE = 9.99;
const ADDON_LABEL = ' (Starter Pack add-on price)';

function price_cart(array $items, array $cat, string $giftChoice = ''): array {
    $items = array_slice($items, 0, 30); if (!$items) fail(400, 'Your cart is empty.');
    $lines = []; $sub = 0; $kg = 0.0;
    foreach ($items as $it) {
        $slug = (string)($it['slug'] ?? ''); $key = (string)($it['size'] ?? ''); $qty = (int)($it['qty'] ?? 0);
        $p = $cat[$slug] ?? null; $s = $p['sizes'][$key] ?? null;
        if (!$p || !$s || !$p['enabled']) fail(400, 'An item in your cart is no longer available. Please refresh the page.');
        if (!empty($s['coming_soon'])) fail(400, $p['name'] . ' (' . $s['label'] . ') is coming soon and cannot be ordered yet. Please remove it from your cart.');
        if ($s['price'] === null) fail(400, $p['name'] . ' (' . $s['label'] . ') does not have a price yet.');
        if ($qty < 1 || $qty > 20) fail(400, 'Quantity must be between 1 and 20.');
        if ($s['stock'] !== null && $s['stock'] <= 0) fail(400, $p['name'] . ' (' . $s['label'] . ') is out of stock.');
        if ($s['stock'] !== null && $qty > $s['stock']) fail(400, 'Only ' . $s['stock'] . ' of ' . $p['name'] . ' (' . $s['label'] . ') left. Please lower the quantity.');
        $cents = (int)round(($s['sale_price'] ?? $s['price']) * 100);
        $lines[] = ['name' => $p['name'] . ' - ' . $s['label'], 'unit_cents' => $cents, 'qty' => $qty, 'slug' => $slug, 'key' => $key];
        $sub += $cents * $qty; $kg += $s['weight_kg'] * $qty;
    }
    // Starter Pack add-on: one castings bag per 2 lb kit at ADDON_PRICE, the rest at the normal price. Split into two lines so Stripe charges exactly this.
    $kits = 0; $addonCents = (int)round(ADDON_PRICE * 100);
    foreach ($lines as $l) { if ($l['slug'] === ADDON_KIT[0] && $l['key'] === ADDON_KIT[1]) $kits += $l['qty']; }
    if ($kits > 0) {
        $split = [];
        foreach ($lines as $l) {
            if ($l['slug'] === ADDON_ITEM[0] && $l['key'] === ADDON_ITEM[1] && $kits > 0 && $addonCents < $l['unit_cents']) {
                $n = min($kits, $l['qty']); $kits -= $n;
                $split[] = ['name' => $l['name'] . ADDON_LABEL, 'unit_cents' => $addonCents, 'qty' => $n, 'slug' => $l['slug'], 'key' => $l['key']];
                $sub -= ($l['unit_cents'] - $addonCents) * $n;
                if ($l['qty'] > $n) { $l['qty'] -= $n; $split[] = $l; }
            } else $split[] = $l;
        }
        $lines = $split;
    }
    $gift = settings()['gift']; $giftOn = false;
    if (!empty($gift['enabled']) && $sub >= (int)round($gift['threshold'] * 100) && ($gift['stock'] === null || $gift['stock'] > 0)) {
        $giftOn = true; $kg += (float)$gift['weight_kg'];
    }
    $gid = null; $gname = null;
    if ($giftOn) {
        $chs = $gift['choices'];
        $pick = $chs[0];
        foreach ($chs as $ch) { if (($ch['id'] ?? '') === $giftChoice) { $pick = $ch; break; } }
        $gid = $pick['id']; $gname = $pick['name'];
    }
    return ['lines' => $lines, 'subtotal_cents' => $sub, 'kg' => round($kg, 2), 'gift' => $gname, 'gift_id' => $gid];
}

// ---- Customer accounts and the loyalty reward --------------------------------------------------
const ACCT_COOKIE = 'msa_session';
// Member tiers by lifetime spend on goods (shipping, tax and refunds do not count). The percent applies to every order.
const LOYALTY_TIERS = [['name' => 'Seedling', 'at' => 0, 'percent' => 0], ['name' => 'Sprout', 'at' => 200, 'percent' => 10],
                       ['name' => 'Grower', 'at' => 500, 'percent' => 15], ['name' => 'Master Grower', 'at' => 1000, 'percent' => 20]];

function acct_email(string $e): string { return strtolower(trim($e)); }
function acct_hash(string $s): string { return hash('sha256', $s); }

/** The email of the logged-in customer, or '' when there is no valid login cookie. */
function acct_session_email(): string {
    $tok = (string)($_COOKIE[ACCT_COOKIE] ?? '');
    if (!preg_match('/^[a-f0-9]{64}$/', $tok)) return '';
    $h = acct_hash($tok);
    foreach (store()['sessions'] ?? [] as $s) {
        if (hash_equals((string)($s['h'] ?? ''), $h) && (int)($s['exp'] ?? 0) > time()) return (string)$s['email'];
    }
    return '';
}

/** What an order counts toward the tiers: goods only. Shipping and tax are left out, and refunds come off. */
function order_net(array $o): float {
    $goods = (float)($o['total'] ?? 0) - (float)($o['shipping'] ?? 0) - (float)($o['tax'] ?? 0);
    return max(0.0, $goods - (float)($o['refunded'] ?? 0));
}

/** Orders that used a partner (commission) code, with the commission on each. Commission is on goods paid after the discount, not shipping or tax, and refunds come off. */
function partner_stats(array $d, array $orders): array {
    $code = norm_code((string)($d['code'] ?? '')); $pct = (float)($d['commission'] ?? 0); $rows = []; $sales = 0.0; $earned = 0.0;
    foreach (array_reverse($orders) as $o) {
        if ($code === '' || norm_code((string)($o['code'] ?? '')) !== $code) continue;
        $net = round(order_net($o), 2); $c = round($net * $pct / 100, 2); $sales += $net; $earned += $c;
        $rows[] = ['number' => (int)($o['number'] ?? 0), 'date' => (string)($o['date'] ?? ''), 'sale' => $net, 'refunded' => round((float)($o['refunded'] ?? 0), 2), 'commission' => $c];
    }
    $paid = round((float)($d['paid_out'] ?? 0), 2); $earned = round($earned, 2);
    return ['code' => $code, 'percent' => $pct, 'orders' => count($rows), 'sales' => round($sales, 2), 'earned' => $earned, 'paid' => $paid, 'owed' => round(max(0, $earned - $paid), 2), 'rows' => $rows];
}
/** The commission codes that belong to this email address. */
function partner_codes(string $email): array {
    $out = []; if ($email === '') return $out;
    foreach (store()['discounts'] ?? [] as $d) { if (acct_email((string)($d['affiliate_email'] ?? '')) === $email) $out[] = $d; }
    return $out;
}

/** Index in LOYALTY_TIERS for an amount spent. */
function loyalty_rank(float $spent): int { $r = 0; foreach (LOYALTY_TIERS as $i => $t) { if ($spent + 0.001 >= $t['at']) $r = $i; } return $r; }

/** Tier status for an email: spend on goods, current tier and percent, and the next tier to unlock. */
function loyalty_status(string $email): array {
    $spent = 0.0;
    if ($email !== '') foreach (store()['orders'] ?? [] as $o) { if (acct_email((string)($o['email'] ?? '')) === $email) $spent += order_net($o); }
    $spent = round($spent, 2); $r = loyalty_rank($spent); $t = LOYALTY_TIERS[$r]; $n = LOYALTY_TIERS[$r + 1] ?? null;
    return ['spent' => $spent, 'tier' => $t['name'], 'percent' => $t['percent'], 'eligible' => $t['percent'] > 0, 'rank' => $r,
        'next' => $n, 'remaining' => $n ? round($n['at'] - $spent, 2) : 0.0, 'tiers' => LOYALTY_TIERS];
}

/**
 * The one discount a cart gets: an entered code and the member reward never stack, the bigger saving wins
 * (a code with free shipping always wins). Fails (400) only when a code was entered and it is not valid.
 */
function best_discount(string $raw, int $subtotalCents): array {
    $email = acct_session_email();
    $acct = ['logged_in' => $email !== ''] + ($email !== '' ? loyalty_status($email) : ['percent' => 0, 'eligible' => false, 'tiers' => LOYALTY_TIERS]);
    $code = trim($raw) !== '' ? apply_code($raw, $subtotalCents) : null;
    $mem = !empty($acct['eligible']) ? (int)round($subtotalCents * $acct['percent'] / 100) : 0;
    if ($code && ($code['amount_cents'] >= $mem || $code['free_shipping'])) return $code + ['loyalty' => false, 'account' => $acct];
    if ($mem > 0) return ['code' => '', 'd' => null, 'amount_cents' => $mem, 'free_shipping' => false, 'loyalty' => true, 'percent' => $acct['percent'], 'account' => $acct];
    return ['code' => '', 'd' => null, 'amount_cents' => 0, 'free_shipping' => false, 'loyalty' => false, 'account' => $acct];
}

/** Check a discount code against the store. Returns ['d'=>discount row,'amount_cents'=>int,'free_shipping'=>bool] or fails. */
/** Friend codes: every customer has a personal code. A friend gets $10 off a first order of $50+; the customer gets a $10 code once that order ships. */
const REFERRAL_FRIEND_OFF = 10.0; const REFERRAL_MIN = 50.0; const REFERRAL_REWARD = 10.0;
function apply_code(string $raw, int $subtotalCents): array {
    $code = norm_code($raw);
    $d = null;
    foreach (store()['discounts'] ?? [] as $x) { if (norm_code((string)($x['code'] ?? '')) === $code && $code !== '') { $d = $x; break; } }
    if (!$d && $code !== '' && isset((store()['referrals'] ?? [])[$code])) {   // a friend's personal referral code
        $ref = store()['referrals'][$code]; $me = acct_session_email();
        if ($me !== '' && $me === acct_email((string)$ref['email'])) fail(400, 'That is your own friend code. Share it with a friend instead.');
        if ($me !== '') foreach (store()['orders'] ?? [] as $po) { if (empty($po['test']) && acct_email((string)($po['email'] ?? '')) === $me) fail(400, 'Friend codes are for a first order only.'); }
        $d = ['code' => $code, 'type' => 'fixed', 'value' => REFERRAL_FRIEND_OFF, 'active' => true, 'min_subtotal' => REFERRAL_MIN, 'referral' => true];
    }
    if (!$d || empty($d['active'])) fail(400, 'That discount code is not valid.');
    $today = (new DateTime('now', new DateTimeZone('America/Toronto')))->format('Y-m-d');
    if (!empty($d['starts']) && $today < $d['starts']) fail(400, 'That discount code is not active yet.');
    if (!empty($d['expires']) && $today > $d['expires']) fail(400, 'That discount code has expired.');
    if (!empty($d['max_uses']) && (int)($d['uses'] ?? 0) >= (int)$d['max_uses']) fail(400, 'That discount code has been fully used.');
    $min = (float)($d['min_subtotal'] ?? 0);
    if ($min > 0 && $subtotalCents < $min * 100) fail(400, 'That code needs an order of at least $' . number_format($min, 2) . ' before shipping and tax.');
    $val = (float)($d['value'] ?? 0);
    $amount = ($d['type'] ?? '') === 'percent' ? (int)round($subtotalCents * min($val, 100) / 100) : (int)round($val * 100);
    $amount = max(0, min($amount, $subtotalCents));
    return ['d' => $d, 'code' => $code, 'amount_cents' => $amount, 'free_shipping' => !empty($d['free_shipping'])];
}

const PICKUP_TAX_PERCENT = 13;   // Ontario HST, charged on local pickup orders

/** Stripe tax-rate id for the pickup HST. Created once, then remembered in the store. */
function pickup_tax_rate_id(): string {
    $id = (string)(store()['pickup_tax_rate'][PICKUP_TAX_PERCENT] ?? '');
    if ($id !== '') return $id;
    $r = stripe_call('POST', '/v1/tax_rates', ['display_name' => 'HST', 'description' => 'Ontario HST (local pickup)', 'jurisdiction' => 'Ontario',
        'percentage' => (string)PICKUP_TAX_PERCENT, 'inclusive' => 'false', 'country' => 'CA', 'state' => 'ON']);
    $id = (string)($r['id'] ?? ''); if ($id === '') fail(502, 'Could not set up the pickup tax. Please try again or choose shipping.');
    store_update(function (array $st) use ($id) { $st['pickup_tax_rate'][PICKUP_TAX_PERCENT] = $id; return $st; });
    return $id;
}

function stripe_call(string $method, string $path, array $params = []): array {
    $c = cfg(); $sk = $c['stripe_secret_key'] ?? '';
    $base = $c['stripe_base'] ?? 'https://api.stripe.com';
    $ch = curl_init($base . $path . ($method === 'GET' && $params ? '?' . http_build_query($params) : ''));
    $o = [CURLOPT_USERPWD => $sk . ':', CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 30];
    if ($method === 'POST') { $o[CURLOPT_POST] = true; $o[CURLOPT_POSTFIELDS] = http_build_query($params); }
    curl_setopt_array($ch, $o);
    $resp = curl_exec($ch); $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
    $data = is_string($resp) ? json_decode($resp, true) : null;
    if ($code < 200 || $code >= 300 || !is_array($data)) { error_log("stripe $method $path $code: " . substr((string)$resp, 0, 300)); return []; }
    return $data;
}

/** A paid Stripe session: count the discount code use and take the items off stock, once per session. */
/** Pass a paid order to the owner's n8n "New order" webhook so the Orders sheet (review and reorder bots) stays in step. Never blocks or breaks an order. */
function forward_order_to_n8n(array $o): void {
    $c = cfg();
    if (empty($c['n8n_order_url']) || !function_exists('curl_init')) return;
    $names = []; $qty = 0;
    foreach (($o['items'] ?? []) as $i) { $names[(string)$i['name']] = true; $qty += (int)$i['qty']; }
    $ch = curl_init((string)$c['n8n_order_url']);
    curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 5, CURLOPT_CONNECTTIMEOUT => 3,
        CURLOPT_HTTPHEADER => ['Content-Type: application/json', 'X-Site-Secret: ' . (string)($c['n8n_secret'] ?? '')],
        CURLOPT_POSTFIELDS => json_encode(['orderId' => (string)($o['id'] ?? ''), 'date' => (string)($o['date'] ?? ''), 'name' => (string)($o['name'] ?? ''),
            'email' => (string)($o['email'] ?? ''), 'product' => implode(', ', array_keys($names)), 'qty' => $qty])]);
    $r = curl_exec($ch); $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
    if ($r === false || $code >= 300) error_log("n8n order forward failed: HTTP $code");
}

function record_paid_session(array $s): void {
    if (($s['payment_status'] ?? '') !== 'paid' || empty($s['id'])) return;
    $sid = (string)$s['id']; $md = is_array($s['metadata'] ?? null) ? $s['metadata'] : [];
    if (!empty($md['cart'])) cart_mark_paid((string)$md['cart']);
    $code = norm_code((string)($md['discount_code'] ?? ''));
    $items = [];
    foreach ($md as $k => $v) {
        if (!preg_match('/^items_\d+$/', (string)$k)) continue;
        foreach (explode(';', (string)$v) as $e) { $q = explode(':', $e); if (count($q) === 3) $items[] = [$q[0], $q[1], (int)$q[2]]; }
    }
    $cd = is_array($s['customer_details'] ?? null) ? $s['customer_details'] : [];
    $gift = !empty($md['gift']); $giftId = preg_replace('/[^a-z-]/', '', (string)($md['gift'] ?? ''));
    $new = false; $summary = []; $tierUp = null;
    $cat0 = catalog(true); $oitems = []; $lines = [];
    foreach ($items as [$slug, $key, $qty]) {
        $nm = $cat0[$slug]['name'] ?? $slug; $lb = $cat0[$slug]['sizes'][$key]['label'] ?? $key;
        $oitems[] = ['slug' => $slug, 'size' => $key, 'qty' => $qty, 'name' => $nm, 'label' => $lb, 'price' => (float)($cat0[$slug]['sizes'][$key]['sale_price'] ?? $cat0[$slug]['sizes'][$key]['price'] ?? 0)];
        $lines[] = $qty . ' x ' . $nm . ' - ' . $lb;
    }
    $gname = '';
    if ($gift) { foreach (settings()['gift']['choices'] as $ch) { if ($ch['id'] === $giftId) $gname = $ch['name']; } if ($gname === '') $gname = $giftId ?: 'free gift'; }
    $sd = $s['shipping_details'] ?? ($s['collected_information']['shipping_details'] ?? []); $ad = is_array($sd['address'] ?? null) ? $sd['address'] : (is_array($cd['address'] ?? null) ? $cd['address'] : []);
    $td = is_array($s['total_details'] ?? null) ? $s['total_details'] : [];
    $orderRec = ['id' => $sid, 'created' => date('c'), 'date' => today_toronto(),
        'name' => clean_line((string)($sd['name'] ?? $cd['name'] ?? ''), 80), 'email' => strtolower(trim((string)($cd['email'] ?? ''))), 'phone' => clean_line((string)($cd['phone'] ?? ''), 30),
        'address' => ['line1' => clean_line((string)($ad['line1'] ?? ''), 80), 'line2' => clean_line((string)($ad['line2'] ?? ''), 80), 'city' => clean_line((string)($ad['city'] ?? ''), 60),
            'state' => clean_line((string)($ad['state'] ?? ''), 30), 'postal_code' => clean_line((string)($ad['postal_code'] ?? ''), 15), 'country' => clean_line((string)($ad['country'] ?? ''), 4)],
        'items' => $oitems, 'gift' => $gname, 'code' => $code,
        'total' => round(((int)($s['amount_total'] ?? 0)) / 100, 2), 'discount' => round(((int)($td['amount_discount'] ?? 0)) / 100, 2),
        'shipping' => round(((int)($td['amount_shipping'] ?? 0)) / 100, 2), 'tax' => round(((int)($td['amount_tax'] ?? 0)) / 100, 2),
        'status' => 'new', 'carrier' => '', 'tracking' => '', 'shipped_at' => '', 'notified' => false, 'refunded' => 0.0, 'pi' => (string)($s['payment_intent'] ?? ''), 'pickup' => (($s['metadata']['pickup'] ?? '') === '1')];
    store_update(function (array $st) use ($sid, $code, $items, $cd, $gift, $giftId, &$new, &$tierUp, $orderRec) {
        $done = $st['processed_sessions'] ?? [];
        if (in_array($sid, $done, true)) return $st;
        $new = true; $done[] = $sid; $st['processed_sessions'] = array_slice($done, -500);
        $seq = (int)($st['order_seq'] ?? 1000) + 1; $st['order_seq'] = $seq; $orderRec['number'] = $seq;
        $refc = $st['referrals'][$code] ?? null; $buyer = acct_email($orderRec['email']);   // a friend's first order earns the referrer a reward when it ships
        if ($refc && $code !== '' && $buyer !== '' && $buyer !== acct_email((string)$refc['email'])) {
            $prior = false; foreach ($st['orders'] ?? [] as $po) { if (empty($po['test']) && acct_email((string)($po['email'] ?? '')) === $buyer) { $prior = true; break; } }
            if (!$prior) $orderRec['referral'] = ['code' => $code, 'referrer' => acct_email((string)$refc['email']), 'rewarded' => false];
        }
        $before = 0.0; foreach ($st['orders'] ?? [] as $po) { if (acct_email((string)($po['email'] ?? '')) === acct_email($orderRec['email'])) $before += order_net($po); }
        $st['orders'] = array_slice(array_merge($st['orders'] ?? [], [$orderRec]), -3000);
        $em = acct_email($orderRec['email']);
        if ($em !== '' && valid_email($em)) {   // reached a new tier: remember it so the congratulations email goes out once
            $rBefore = loyalty_rank($before); $rAfter = loyalty_rank($before + order_net($orderRec)); $seen = (int)($st['tier_notified'][$em] ?? $rBefore);
            if ($rAfter > $seen) $tierUp = $rAfter;
            $st['tier_notified'][$em] = max($seen, $rAfter);
        }
        if ($code !== '' && !empty($st['discounts'])) {
            foreach ($st['discounts'] as &$d) { if (norm_code((string)($d['code'] ?? '')) === $code) $d['uses'] = (int)($d['uses'] ?? 0) + 1; }
            unset($d);
        }
        $baseP = jread(__DIR__ . '/prices.json')['products'] ?? [];
        foreach ($items as [$slug, $key, $qty]) {
            $pk = $baseP[$slug]['sizes'][$key] ?? [];
            if ((int)($pk['pack_of'] ?? 0) > 1 && !empty($pk['pack_from'])) { $key = (string)$pk['pack_from']; $qty *= (int)$pk['pack_of']; }
            if (isset($st['stock'][$slug][$key]) && is_int($st['stock'][$slug][$key])) $st['stock'][$slug][$key] = max(0, $st['stock'][$slug][$key] - $qty);
        }
        if ($gift && isset($st['settings']['gift']['stock']) && is_int($st['settings']['gift']['stock'])) $st['settings']['gift']['stock'] = max(0, $st['settings']['gift']['stock'] - 1);
        $email = strtolower(trim((string)($cd['email'] ?? '')));
        if ($email !== '' && valid_email($email) && $items) {
            $days = (int)(($st['settings']['reminders']['days'] ?? 60));
            $st['customers'][] = ['email' => $email, 'name' => clean_line((string)($cd['name'] ?? ''), 60), 'date' => today_toronto(),
                'remind_on' => (new DateTime('now', new DateTimeZone('America/Toronto')))->modify('+' . max(7, $days) . ' days')->format('Y-m-d'),
                'gift' => $gift ? $giftId : '', 'items' => array_map(fn($i) => ['slug' => $i[0], 'size' => $i[1], 'qty' => $i[2]], $items), 'reminded' => false, 'unsub' => false, 'token' => bin2hex(random_bytes(12))];
            $st['customers'] = array_slice($st['customers'], -5000);
        }
        return $st;
    });
    if ($tierUp !== null && $tierUp > 0 && $orderRec['email'] !== '') { try { send_tier_email($orderRec['email'], (string)$orderRec['name'], (int)$tierUp); } catch (Throwable $e) { error_log('tier email error'); } }
    if ($new && $orderRec['email'] !== '') { try { forward_order_to_n8n($orderRec); } catch (Throwable $e) { error_log('n8n order forward error'); } }
    $provChosen = strtoupper((string)($s['metadata']['ship_prov'] ?? '')); $provReal = strtoupper((string)($orderRec['address']['state'] ?? ''));
    $provNote = ($provChosen !== '' && $provReal !== '' && empty($orderRec['pickup']) && ship_zone($provChosen) !== ship_zone($provReal))
        ? "\nCHECK SHIPPING: the customer picked " . $provChosen . " in the cart but the address is in " . $provReal . ". They paid the " . $provChosen . " shipping rate.\n" : '';
    if ($new) {   // tell the owner about the order, including which free gift was picked
        $body = (!empty($orderRec['pickup']) ? "LOCAL PICKUP ORDER (no shipping needed). Email the customer the pickup details from the admin page when it is ready.\n\n" : '') . "New paid order" . ($cd['name'] ?? '' ? ' from ' . clean_line((string)$cd['name'], 60) : '') . ".\n\n" . implode("\n", $lines) . "\n"
            . ($gift ? "\nFREE GIFT TO PACK: " . $gname . "\n" : '') . $provNote . "\nCustomer email: " . ($cd['email'] ?? '') . "\nStripe order: " . $sid . "\nSee the full order and send the shipping update here: " . site_url() . "/admin/ (Orders section).\n";
        send_mail(notify_email(), ($gift ? 'New order (free gift: ' . $gname . ')' : 'New order'), $body);
    }
}


// ---------------------------------------------------------------- settings, mail, rate limits
function settings(): array {
    $d = [
        'gift' => ['enabled' => true, 'threshold' => 120.0, 'name' => 'Free 2 lb bag', 'weight_kg' => 0.91, 'stock' => null,
            'choices' => [['id' => 'level-up', 'name' => 'Level Up 3-3-3 (2 lb)'], ['id' => 'flower-power', 'name' => 'Flower Power 2-6-4 (2 lb)']]],
        'reminders' => ['enabled' => true, 'days' => 60],
        'review_requests' => ['enabled' => true, 'days' => 7, 'start_on' => '2026-12-16', 'reward' => 5.0, 'reward_min' => 40.0],
        'promo' => ['enabled' => false, 'title' => 'Black Friday', 'text' => '25% off everything', 'code' => 'BlackFriday', 'ends' => '', 'theme' => ''],
        'tax' => ['enabled' => (bool)(cfg()['automatic_tax'] ?? true)],
    ];
    $s = store()['settings'] ?? [];
    foreach ($d as $k => $v) $d[$k] = array_merge($v, is_array($s[$k] ?? null) ? $s[$k] : []);
    return $d;
}
function site_url(): string { return rtrim((string)(cfg()['site_url'] ?? 'https://mariossupersoil.ca'), '/'); }
function owner_email(): string { return (string)(cfg()['owner_email'] ?? 'mario@mariossupersoil.ca'); }
/** Where alerts for the owner are delivered. Normally the same as owner_email(); set 'notify_email' in config.php to use another inbox for a while. */
function notify_email(): string { $e = (string)(cfg()['notify_email'] ?? ''); return valid_email($e) ? $e : owner_email(); }
/** Where customer replies go. Normally owner_email(); set 'reply_email' in config.php to use another inbox for a while. */
function reply_email(): string { $e = (string)(cfg()['reply_email'] ?? ''); return valid_email($e) ? $e : owner_email(); }

/** Allow at most $max hits per $window seconds for this key (per visitor). Returns false when over the limit. */
function rate_ok(string $name, int $max, int $window = 3600): bool {
    $dir = __DIR__ . '/.rl'; if (!is_dir($dir)) @mkdir($dir, 0700, true);
    $f = $dir . '/' . $name . '-' . substr(hash('sha256', $_SERVER['REMOTE_ADDR'] ?? 'x'), 0, 16);
    $fp = @fopen($f, 'c+'); if (!$fp) return true;
    flock($fp, LOCK_EX);
    $rec = json_decode((string)stream_get_contents($fp), true) ?: [];
    $rec = array_values(array_filter($rec, fn($t) => $t > time() - $window));
    $ok = count($rec) < $max;
    if ($ok) $rec[] = time();
    ftruncate($fp, 0); rewind($fp); fwrite($fp, json_encode($rec));
    flock($fp, LOCK_UN); fclose($fp);
    return $ok;
}

function valid_email(string $e): bool { return strlen($e) <= 120 && filter_var($e, FILTER_VALIDATE_EMAIL) !== false && !preg_match('/[\r\n]/', $e); }
function clean_line(string $s, int $max): string { return mb_substr(trim(preg_replace('/[\r\n\t]+/', ' ', $s)), 0, $max); }

/** Plain-text email (optionally with one attachment). Always sends From owner_email() (mario@mariossupersoil.ca). Uses PHP mail() unless smtp_* is set in config.php. */
function send_mail(string $to, string $subject, string $body, ?array $attach = null, ?string $replyTo = null, ?string $html = null): bool {
    if (!valid_email($to)) return false;
    $host = parse_url(site_url(), PHP_URL_HOST) ?: 'localhost';
    $from = owner_email();
    $h = ['From: ' . "Mario's Super Soil <$from>", 'MIME-Version: 1.0'];
    if ($replyTo && valid_email($replyTo)) $h[] = 'Reply-To: ' . $replyTo;
    $subj = '=?UTF-8?B?' . base64_encode($subject) . '?=';
    if ($attach) {
        $b = bin2hex(random_bytes(8));
        $h[] = "Content-Type: multipart/mixed; boundary=\"$b\"";
        $msg = "--$b\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($body))
             . "--$b\r\nContent-Type: " . ($attach['type'] ?? 'application/json') . "; name=\"{$attach['name']}\"\r\nContent-Transfer-Encoding: base64\r\nContent-Disposition: attachment; filename=\"{$attach['name']}\"\r\n\r\n" . chunk_split(base64_encode($attach['data'])) . "--$b--";
    } elseif ($html !== null) {   // text + clickable HTML version; mail apps show the HTML one
        $b = bin2hex(random_bytes(8));
        $h[] = "Content-Type: multipart/alternative; boundary=\"$b\"";
        $msg = "--$b\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($body))
             . "--$b\r\nContent-Type: text/html; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" . chunk_split(base64_encode($html)) . "--$b--\r\n";
    } else {
        $h[] = 'Content-Type: text/plain; charset=UTF-8'; $h[] = 'Content-Transfer-Encoding: base64';
        $msg = chunk_split(base64_encode($body));
    }
    $log = cfg()['mail_log'] ?? null;
    if ($log) { @file_put_contents($log, "TO:$to\nSUBJ:$subject\n$body\n---\n", FILE_APPEND); return true; }
    $c = cfg();
    if (!empty($c['smtp_host']) && !empty($c['smtp_user']) && !empty($c['smtp_pass'])) {
        $fa = !empty($c['smtp_from']) ? $c['smtp_from'] : $c['smtp_user']; $h[0] = 'From: ' . "Mario's Super Soil <$fa>";
        return smtp_deliver($c, $from, $to, "To: $to\r\nSubject: $subj\r\nDate: " . date('r') . "\r\n" . implode("\r\n", $h) . "\r\n\r\n" . $msg);
    }
    return @mail($to, $subj, $msg, implode("\r\n", $h), '-f' . $from);
}

/** Send one message through an authenticated SMTP mailbox (config: smtp_host, smtp_user, smtp_pass, smtp_port). */
function smtp_deliver(array $c, string $from, string $to, string $raw): bool {
    $port = (int)($c['smtp_port'] ?? 465);
    $fp = @stream_socket_client(($port === 465 ? 'ssl://' : 'tcp://') . $c['smtp_host'] . ':' . $port, $en, $es, 15);
    if (!$fp) { $GLOBALS['mail_err'] = "connect: $es"; return false; }
    stream_set_timeout($fp, 15);
    $rd = function() use ($fp) { $o = ''; while (($l = fgets($fp, 1024)) !== false) { $o .= $l; if (strlen($l) < 4 || $l[3] === ' ') break; } return $o; };
    $cmd = function(string $x, string $ok) use ($fp, $rd) { fwrite($fp, $x . "\r\n"); $r = $rd(); if (strpos($r, $ok) !== 0) { $GLOBALS['mail_err'] = trim($r); return false; } return true; };
    $r = $rd(); if (strpos($r, '220') !== 0) { $GLOBALS['mail_err'] = trim($r); return false; }
    $host = parse_url(site_url(), PHP_URL_HOST) ?: 'localhost';
    if (!$cmd("EHLO $host", '250')) return false;
    if ($port !== 465 && $port !== 25) { if (!$cmd('STARTTLS', '220')) return false; stream_socket_enable_crypto($fp, true, STREAM_CRYPTO_METHOD_TLS_CLIENT); if (!$cmd("EHLO $host", '250')) return false; }
    $ok = $cmd('AUTH LOGIN', '334') && $cmd(base64_encode($c['smtp_user']), '334') && $cmd(base64_encode($c['smtp_pass']), '235')
       && $cmd("MAIL FROM:<" . (!empty($c['smtp_from']) ? $c['smtp_from'] : $c['smtp_user']) . ">", '250') && $cmd("RCPT TO:<$to>", '250') && $cmd('DATA', '354');
    if (!$ok) { fclose($fp); return false; }
    fwrite($fp, preg_replace('/^\./m', '..', str_replace("\n", "\r\n", str_replace("\r\n", "\n", $raw))) . "\r\n.\r\n");
    $r = $rd(); $good = strpos($r, '250') === 0; if (!$good) $GLOBALS['mail_err'] = trim($r);
    @fwrite($fp, "QUIT\r\n"); fclose($fp);
    return $good;
}

/** Copy store.json into api/backups/ (keep the newest 12) and optionally email it to the owner. */
function do_backup(bool $email): string {
    $dir = __DIR__ . '/backups'; if (!is_dir($dir)) @mkdir($dir, 0700, true);
    if (!is_file(STORE_FILE)) return 'nothing to back up yet';
    $name = 'store-' . today_toronto() . '.json'; $data = (string)file_get_contents(STORE_FILE);
    file_put_contents($dir . '/' . $name, $data);
    $all = glob($dir . '/store-*.json') ?: []; sort($all);
    foreach (array_slice($all, 0, max(0, count($all) - 12)) as $old) @unlink($old);
    if ($email) {
        $ok = send_mail(notify_email(), "Weekly backup of your shop data ($name)", "Attached is this week's backup of your shop data (prices, stock, sales, discount codes, subscribers, reviews, wholesale leads, customers). Keep it somewhere safe; it contains customer email addresses.\n", ['name' => $name, 'data' => $data]);
        return $ok ? "saved $name and emailed it" : "saved $name (email failed)";
    }
    return "saved $name";
}

/** The deal of the month shown on the site, only while it is on, not ended, and its discount code is live. */
function active_promo(): ?array {
    $p = settings()['promo']; if (empty($p['enabled']) || trim((string)$p['code']) === '') return null;
    if (!empty($p['ends']) && today_toronto() > $p['ends']) return null;
    $code = norm_code((string)$p['code']); $live = false;
    foreach (store()['discounts'] ?? [] as $x) { if (norm_code((string)($x['code'] ?? '')) === $code && !empty($x['active']) && (empty($x['starts']) || today_toronto() >= $x['starts']) && (empty($x['expires']) || today_toronto() <= $x['expires'])) { $live = true; break; } }
    return $live ? ['title' => $p['title'], 'text' => $p['text'], 'code' => (string)$p['code'], 'ends' => (string)$p['ends'], 'theme' => promo_theme((string)$p['title'], (string)$p['code'], (string)($p['theme'] ?? ''))] : null;
}

const PROMO_THEMES = ['christmas', 'winter', 'newyear', 'blackfriday', 'valentine', 'spring', 'plain'];
/** The look of the deal on the site. An explicit pick wins; otherwise it is read from the title and code (Christmas, New Year, Black Friday...). */
function promo_theme(string $title, string $code, string $pick): string {
    if (in_array($pick, PROMO_THEMES, true)) return $pick;
    $t = strtolower($title . ' ' . $code);
    if (preg_match('/christmas|xmas|noel|holiday|santa|merry/', $t)) return 'christmas';
    if (preg_match('/new ?year|nye|newyear/', $t)) return 'newyear';
    if (preg_match('/black ?friday|cyber|bfcm/', $t)) return 'blackfriday';
    if (preg_match('/valentin|love|heart/', $t)) return 'valentine';
    if (preg_match('/spring|easter/', $t)) return 'spring';
    if (preg_match('/winter|snow|frost|boxing/', $t)) return 'winter';
    return 'plain';
}

/** Carrier tracking link for the shipped email. */
function tracking_url(string $carrier, string $num): string {
    $n = rawurlencode(str_replace(' ', '', $num));
    switch (strtolower($carrier)) {
        case 'canada post': return "https://www.canadapost-postescanada.ca/track-reperage/en#/search?searchFor=$n";
        case 'purolator': return "https://www.purolator.com/en/shipping/tracker?pin=$n";
        case 'canpar': return "https://www.canpar.com/en/tracking/track.htm?barcode=$n";
        case 'ups': return "https://www.ups.com/track?tracknum=$n";
        case 'fedex': return "https://www.fedex.com/fedextrack/?trknbr=$n";
        case 'dhl': return "https://www.dhl.com/ca-en/home/tracking.html?tracking-id=$n";
    }
    return '';
}

/** Email the customer that their order has shipped, with the tracking number. */
/** Congratulate a customer who just reached a member tier. */
function send_tier_email(string $to, string $name, int $rank): bool {
    $t = LOYALTY_TIERS[$rank]; $n = LOYALTY_TIERS[$rank + 1] ?? null; $first = trim(explode(' ', trim($name))[0] ?? '');
    $body = ($first !== '' ? "Hi $first,\n\n" : "Hi,\n\n") . "You just reached " . $t['name'] . " with Mario's Super Soil.\n\n"
        . "That means " . $t['percent'] . "% off every order from now on. Log in at " . site_url() . "/account/ with this email and it is applied automatically in your cart.\n\n"
        . ($n ? "Next up: " . $n['name'] . " at $" . number_format($n['at'], 0) . " spent in total (" . $n['percent'] . "% off). Your progress is on the My account page.\n\n" : "That is our top tier. Thank you for growing with us.\n\n")
        . "The member discount is not combined with discount codes: you get whichever saves you more. Shipping and tax do not count toward tiers.\n\nMario's Super Soil\n";
    return send_mail($to, "You reached " . $t['name'] . ": " . $t['percent'] . "% off every order", $body);
}

/** Abandoned-cart reminders. When a shopper ticks "email me a reminder" and gives an email in the cart, checkout.php saves the cart here.
 *  An hour later (if they still have not paid) we email them a link that puts the same items back in their cart. Nobody is emailed twice in a week. */
function cart_pending_add(string $token, string $email, array $items, string $code, bool $pickup): void {
    store_update(function (array $st) use ($token, $email, $items, $code, $pickup) {
        $cut = time() - 30 * 86400; $st['carts'] = array_filter($st['carts'] ?? [], fn($c) => (int)($c['at'] ?? 0) > $cut);
        $st['carts'][$token] = ['email' => $email, 'items' => $items, 'code' => $code, 'pickup' => $pickup, 'at' => time(), 'status' => 'pending'];
        return $st;
    });
}
function cart_mark_paid(string $token): void {
    if (!preg_match('/^[a-f0-9]{32}$/', $token)) return;
    store_update(function (array $st) use ($token) { if (isset($st['carts'][$token])) $st['carts'][$token]['status'] = 'paid'; return $st; });
}
/** Send due reminders (at most 20 per run). Returns how many went out. */
function cart_reminders_run(?string $only = null): int {
    $st = store(); $now = time(); $cat = catalog(); $sent = 0; $done = [];
    $unsub = []; foreach (array_merge($st['customers'] ?? [], $st['subscribers'] ?? []) as $c) if (!empty($c['unsub'])) $unsub[strtolower((string)$c['email'])] = 1;
    $why = []; $force = $only !== null;   // "send now" from admin skips the 1 hour wait and the weekly limit
    foreach ($st['carts'] ?? [] as $tok => $c) {
        if ($force && $tok !== $only) continue;
        if ((!$force && !in_array($c['status'] ?? '', ['pending', 'failed'], true)) || ($force && !in_array($c['status'] ?? '', ['pending', 'failed', 'skipped', 'sent'], true)) || (!$force && $now - (int)$c['at'] < 3600) || $sent >= 20) continue;
        $email = strtolower((string)$c['email']); $reason = '';
        if (!$force && $now - (int)$c['at'] > 3 * 86400) { $reason = 'expired'; $why[$tok] = 'older than 3 days'; }
        elseif (isset($unsub[$email])) { $reason = 'skipped'; $why[$tok] = 'unsubscribed'; }
        else {
            if (!$force) {
                foreach ($st['orders'] ?? [] as $o) if (strtolower((string)($o['email'] ?? '')) === $email && strtotime((string)($o['date'] ?? '')) >= (int)$c['at'] - 86400) { $reason = 'paid'; $why[$tok] = 'they ordered since'; break; }
                foreach ($st['carts'] as $t2 => $c2) if ($t2 !== $tok && strtolower((string)$c2['email']) === $email && ($c2['status'] ?? '') === 'sent' && $now - (int)($c2['sent_at'] ?? 0) < 7 * 86400) { $reason = 'skipped'; $why[$tok] = 'already emailed this week'; break; }
            }
        }
        if ($reason === '') {
            $lines = [];
            foreach ($c['items'] as $it) { $pr = $cat[$it['slug']] ?? null; if ($pr) $lines[] = (int)$it['qty'] . ' x ' . $pr['name'] . ' - ' . ($pr['sizes'][$it['size']]['label'] ?? $it['size']); }
            if (!$lines) { $reason = 'skipped'; $why[$tok] = 'items no longer for sale'; }
            else {
                $body = "Hi,\n\nYou left a few things in your Mario's Super Soil cart:\n\n" . implode("\n", $lines) . "\n\nYour cart is saved. Pick up where you left off:\n" . site_url() . "/cart/?restore=$tok\n\n"
                    . "Not sure which size or blend you need? Just reply to this email and I will help you pick.\n\nMario\nMario's Super Soil\n\n"
                    . "You are getting this one reminder because you ticked the box in your cart. Reply STOP and I will not email you again.\n";
                $link = site_url() . "/cart/?restore=$tok"; $e = fn($x) => htmlspecialchars((string)$x, ENT_QUOTES, 'UTF-8');
                $html = '<div style="font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.5;color:#111;max-width:520px"><p>Hi,</p><p>You left a few things in your Mario\'s Super Soil cart:</p><ul>'
                    . implode('', array_map(fn($l) => '<li>' . $e($l) . '</li>', $lines)) . '</ul>'
                    . '<p><a href="' . $e($link) . '" style="display:inline-block;background:#8fd673;color:#111;font-weight:bold;text-decoration:none;padding:12px 22px;border-radius:6px">Go back to my cart</a></p>'
                    . '<p style="font-size:14px;color:#555">Button not working? Copy this link into your browser:<br><a href="' . $e($link) . '">' . $e($link) . '</a></p>'
                    . '<p>Not sure which size or blend you need? Just reply to this email and I will help you pick.</p><p>Mario<br>Mario\'s Super Soil</p>'
                    . '<p style="font-size:13px;color:#777">You are getting this one reminder because you ticked the box in your cart. Reply STOP and I will not email you again.</p></div>';
                if (send_mail($email, "You left something in your cart", $body, null, reply_email(), $html)) { $reason = 'sent'; $sent++; $why[$tok] = ''; } else { $reason = 'failed'; $why[$tok] = 'email could not be sent: ' . ($GLOBALS['mail_err'] ?? 'unknown'); error_log('cart reminder email failed'); }
            }
        }
        if ($reason !== '') $done[$tok] = $reason;
    }
    if ($done) store_update(function (array $st) use ($done, $now, $why) { foreach ($done as $t => $r) if (isset($st['carts'][$t])) { $st['carts'][$t]['status'] = $r; $st['carts'][$t]['why'] = $why[$t] ?? ''; if ($r === 'sent') $st['carts'][$t]['sent_at'] = $now; } return $st; });
    return $sent;
}
/**
 * Review requests: one email per customer, N days after their order ships, asking for a review of each product they bought
 * (a link straight to that product's review section). Skips test, unshipped and fully refunded orders, unsubscribed people,
 * products they already reviewed, and orders that shipped more than 30 days before the due date. Each order is asked once.
 * $dry = true sends nothing and changes nothing; it just reports who would get an email.
 */
function review_requests_run(bool $dry = false): array {
    $set = settings()['review_requests'];
    if (empty($set['enabled'])) return ['sent' => 0, 'note' => 'review requests are off'];
    $days = max(3, min(30, (int)($set['days'] ?? 7)));
    $startOn = (string)($set['start_on'] ?? '');   // nothing is sent before this date (lets you hold the first round back)
    if (preg_match('/^\d{4}-\d{2}-\d{2}$/', $startOn) && today_toronto() < $startOn) return ['sent' => 0, 'note' => "waiting until $startOn"];
    $st = store(); $cat = catalog(); $tz = new DateTimeZone('America/Toronto');
    $today = new DateTime('today', $tz); $oldest = (clone $today)->modify('-30 days');
    $unsub = []; $tok = [];
    foreach (['customers', 'subscribers'] as $k) foreach ($st[$k] ?? [] as $c) { $e = strtolower((string)($c['email'] ?? '')); if (!empty($c['unsub'])) $unsub[$e] = 1; if ($k === 'customers' && !isset($tok[$e])) $tok[$e] = (string)($c['token'] ?? ''); }
    $reviewed = [];
    foreach ($st['reviews'] ?? [] as $r) { $e = strtolower((string)($r['contact'] ?? '')); if ($e !== '') $reviewed[$e][(string)$r['slug']] = 1; }
    $due = [];
    foreach ($st['orders'] ?? [] as $o) {
        if (!empty($o['test']) || !empty($o['review_asked'])) continue;
        if (($o['status'] ?? '') !== 'shipped' || empty($o['shipped_at'])) continue;
        $email = strtolower(trim((string)($o['email'] ?? ''))); if (!valid_email($email)) continue;
        if (order_net($o) <= 0) continue;
        try { $dueOn = (new DateTime(substr((string)$o['shipped_at'], 0, 10), $tz))->modify("+$days days"); } catch (Throwable $e) { continue; }
        if ($dueOn > $today || $dueOn < $oldest) continue;
        $due[$email][] = $o;
    }
    $site = json_decode((string)@file_get_contents(__DIR__ . '/../data/site.json'), true) ?: [];
    $a = $site['address'] ?? []; $addr = trim(($a['street'] ?? '') . ', ' . ($a['city'] ?? '') . ' ' . ($a['region'] ?? '') . ', Canada', ' ,');
    $sent = 0; $skipped = 0; $planned = []; $asked = [];
    foreach ($due as $email => $orders) {
        if ($sent + count($planned) >= 25) break;
        if (isset($unsub[$email]) || ($tok[$email] ?? '') === '') { $skipped++; foreach ($orders as $o) $asked[(string)$o['id']] = 1; continue; }
        $links = [];
        foreach ($orders as $o) foreach ($o['items'] ?? [] as $it) {
            $slug = (string)($it['slug'] ?? ''); if ($slug === '' || !isset($cat[$slug]) || isset($reviewed[$email][$slug])) continue;
            $links[$slug] = ['name' => (string)($cat[$slug]['name'] ?? $it['name'] ?? $slug), 'url' => site_url() . '/products/' . $slug . '/#reviews'];
        }
        foreach ($orders as $o) $asked[(string)$o['id']] = 1;
        if (!$links) continue;
        $first = trim(explode(' ', trim((string)($orders[0]['name'] ?? '')))[0] ?? '');
        $when = $days <= 9 ? 'about a week' : ($days <= 16 ? 'about two weeks' : 'a few weeks');
        $one = count($links) === 1; $firstLink = reset($links);
        $subject = $one ? 'How is your ' . $firstLink['name'] . ' working?' : 'How are your plants doing?';
        $body = 'Hi' . ($first !== '' ? " $first" : '') . ",\n\nIt's Mario from Mario's Super Soil in Mississauga. It has been " . $when . " since your order shipped, so I'm curious how things are going.\n\n"
            . "If you have a minute, a quick review of " . ($one ? 'it' : 'what you bought') . " helps other gardeners and a small local business like mine. You will log in with the email you ordered with (we send you a 6-digit code), then write your review on the product page:\n\n";
        foreach ($links as $l) $body .= $l['name'] . ': ' . $l['url'] . "\n";
        $rw = (float)($set['reward'] ?? 0); $rwMin = (float)($set['reward_min'] ?? 0);
        if ($rw > 0) $body .= "\nAs a thank-you, everyone who sends a review gets a $" . number_format($rw, 0) . " code for their next order" . ($rwMin > 0 ? " of $" . number_format($rwMin, 0) . " or more" : '') . ", whatever rating you give. We email it to you as soon as you send your review.\n";
        $body .= "\nAnd if something is not working the way you hoped, just reply to this email and I will help.\n\nThank you for growing with us.\n\nMario\nMario's Super Soil\n$addr\n\n"
            . "You are getting this because you bought from us. Unsubscribe any time: " . site_url() . '/api/unsubscribe.php?t=' . $tok[$email] . "\n";
        if ($dry) { $planned[] = ['to' => substr($email, 0, 1) . '***@' . (explode('@', $email)[1] ?? ''), 'subject' => $subject, 'products' => array_column($links, 'name')]; continue; }
        if (send_mail($email, $subject, $body, null, reply_email())) $sent++; else { foreach ($orders as $o) unset($asked[(string)$o['id']]); }
    }
    if (!$dry && $asked) store_update(function (array $s) use ($asked) { foreach ($s['orders'] ?? [] as $i => $o) { if (isset($asked[(string)($o['id'] ?? '')])) $s['orders'][$i]['review_asked'] = date('c'); } return $s; });
    return $dry ? ['dry_run' => true, 'would_send' => $planned, 'skipped_unsubscribed_or_no_token' => $skipped] : ['sent' => $sent, 'skipped' => $skipped];
}

/** Product slugs this customer has bought (paid, not a test, not fully refunded). Used to let only real buyers review. */
function verified_buyer_slugs(string $email): array {
    $email = acct_email($email); $out = [];
    foreach (store()['orders'] ?? [] as $o) {
        if (!empty($o['test']) || acct_email((string)($o['email'] ?? '')) !== $email || order_net($o) <= 0) continue;
        foreach ($o['items'] ?? [] as $it) if (!empty($it['slug'])) $out[(string)$it['slug']] = 1;
    }
    return array_keys($out);
}

/**
 * A thank-you code for a customer's review: one per order (the first review of anything on that order), single use, tied to their email.
 * It does not depend on the rating or the text, and is paid when the review is sent, not when it is approved. Returns the code info, or null if none was due.
 */
function issue_review_reward(string $email, string $slug): ?array {
    $set = settings()['review_requests']; $amt = (float)($set['reward'] ?? 0); $min = (float)($set['reward_min'] ?? 0);
    if ($amt <= 0) return null;
    $email = acct_email($email); $info = null;
    store_update(function (array $st) use ($email, $slug, $amt, $min, &$info) {
        $pick = null;
        foreach (array_reverse(array_keys($st['orders'] ?? [])) as $i) {
            $o = $st['orders'][$i];
            if (!empty($o['test']) || !empty($o['review_reward']) || acct_email((string)($o['email'] ?? '')) !== $email || order_net($o) <= 0) continue;
            foreach ($o['items'] ?? [] as $it) if (($it['slug'] ?? '') === $slug) { $pick = $i; break 2; }
        }
        if ($pick === null) return $st;
        $code = 'REVIEW-' . strtoupper(bin2hex(random_bytes(3)));
        $exp = (new DateTime('now', new DateTimeZone('America/Toronto')))->modify('+60 days')->format('Y-m-d');
        $st['discounts'][] = ['code' => $code, 'type' => 'fixed', 'value' => $amt, 'active' => true, 'min_subtotal' => $min, 'starts' => '', 'expires' => $exp, 'max_uses' => 1, 'uses' => 0, 'free_shipping' => false, 'review_reward' => true, 'for' => $email];
        $st['orders'][$pick]['review_reward'] = $code;
        $info = ['code' => $code, 'expires' => $exp, 'amount' => $amt, 'min' => $min];
        return $st;
    });
    if ($info) {
        $tok = ''; foreach (store()['customers'] ?? [] as $c) { if (acct_email((string)$c['email']) === $email) { $tok = (string)$c['token']; break; } }
        $body = "Thank you for your review!\n\nAs promised, here is $" . number_format($info['amount'], 0) . " off your next order.\n\nYour code: " . $info['code'] . "\nIt takes $" . number_format($info['amount'], 0) . " off an order of $" . number_format($info['min'], 0) . " or more (before shipping and tax), works once, and is good until " . $info['expires'] . ".\n\n"
              . "Enter it in your cart at " . site_url() . "/cart/\n\nMario's Super Soil\n"
              . ($tok !== '' ? "\nYou are getting this because you bought from us. Unsubscribe any time: " . site_url() . '/api/unsubscribe.php?t=' . $tok . "\n" : '');
        send_mail($email, "Thank you! Here is your $" . number_format($info['amount'], 0) . " code", $body, null, reply_email());
    }
    return $info;
}

/** Called from shop.php (every cart and shop page load) so reminders still go out without a cron job. */
function cart_reminders_maybe(): void {
    $st = store(); if (time() - (int)($st['carts_checked_at'] ?? 0) < 300) return;
    store_update(function (array $st) { $st['carts_checked_at'] = time(); return $st; });
    try { cart_reminders_run(); } catch (Throwable $e) { error_log('cart reminders: ' . $e->getMessage()); }
}

/** Tell a local-pickup customer their order is ready, with the pickup details the owner typed in. */
function send_pickup_ready_email(array $o, string $note): bool {
    $lines = []; foreach ($o['items'] as $i) $lines[] = $i['qty'] . ' x ' . $i['name'] . ' - ' . $i['label'];
    if (!empty($o['gift'])) $lines[] = '1 x ' . $o['gift'] . ' (free gift)';
    $body = 'Hi' . ($o['name'] !== '' ? ' ' . $o['name'] : '') . ",\n\nYour Mario's Super Soil order #" . $o['number'] . " is ready for local pickup.\n\n" . implode("\n", $lines) . "\n\n"
        . "Pickup details:\n" . trim($note) . "\n\nPlease bring this email or your order number. If the time does not work, just reply to this email.\n\nThank you for growing with us.\nMario's Super Soil\n";
    $inv = order_invoice_attachment($o); if ($inv) $body = str_replace("\n\nThank you for growing with us.", "\n\nYour invoice is attached to this email.\n\nThank you for growing with us.", $body);
    return send_mail($o['email'], "Your Mario's Super Soil order #" . $o['number'] . ' is ready for pickup', $body, $inv, reply_email());
}

function send_shipped_email(array $o): bool {
    $lines = []; foreach ($o['items'] as $i) $lines[] = $i['qty'] . ' x ' . $i['name'] . ' - ' . $i['label'];
    if (!empty($o['gift'])) $lines[] = '1 x ' . $o['gift'] . ' (free gift)';
    $url = $o['tracking'] !== '' ? tracking_url((string)$o['carrier'], (string)$o['tracking']) : '';
    $body = 'Hi' . ($o['name'] !== '' ? ' ' . $o['name'] : '') . ",\n\nGood news: your Mario's Super Soil order #" . $o['number'] . " is on its way.\n\n" . implode("\n", $lines) . "\n\n"
        . ($o['tracking'] !== '' ? 'Carrier: ' . ($o['carrier'] ?: 'see tracking') . "\nTracking number: " . $o['tracking'] . "\n" . ($url ? 'Track it here: ' . $url . "\n" : '') . "\n" : '')
        . "Shipping within Canada usually takes 2 to 10 business days. If anything looks wrong when it arrives, just reply to this email.\n\nThank you for growing with us.\nMario's Super Soil\n";
    // unsubscribe link (stops restock reminders and sale emails; this shipping notice is only sent once per order)
    $tok = ''; foreach (store()['customers'] ?? [] as $c) { if (strtolower($c['email']) === strtolower((string)$o['email'])) { $tok = (string)$c['token']; break; } }
    if ($tok !== '') $body .= "\nDon't want sale or restock emails from us? Unsubscribe any time: " . site_url() . '/api/unsubscribe.php?t=' . $tok . "\n";
    $inv = order_invoice_attachment($o); if ($inv) $body = str_replace("\n\nThank you for growing with us.", "\n\nYour invoice is attached to this email.\n\nThank you for growing with us.", $body);
    return send_mail($o['email'], "Your Mario's Super Soil order #" . $o['number'] . ' has shipped', $body, $inv, reply_email());
}

/** The invoice PDF for an order, ready to attach to an email. Returns null (and the email goes without it) if the PDF could not be made. */
function order_invoice_attachment(array $o): ?array {
    try { require_once __DIR__ . '/invoice.php'; return ['name' => 'Invoice-' . $o['number'] . '.pdf', 'data' => invoice_pdf($o), 'type' => 'application/pdf']; }
    catch (Throwable $e) { error_log('invoice pdf: ' . $e->getMessage()); return null; }
}

/** The customer's personal friend code (made the first time it is asked for). */
function referral_code_for(string $email): string {
    $email = acct_email($email); if ($email === '') return '';
    foreach (store()['referrals'] ?? [] as $c => $r) { if (($r['email'] ?? '') === $email) return (string)$c; }
    $code = '';
    store_update(function (array $st) use ($email, &$code) {
        foreach ($st['referrals'] ?? [] as $c => $r) { if (($r['email'] ?? '') === $email) { $code = (string)$c; return $st; } }
        for ($i = 0; $i < 20; $i++) {
            $c = 'GROW-' . strtoupper(substr(bin2hex(random_bytes(4)), 0, 5));
            if (!isset($st['referrals'][$c])) { $st['referrals'][$c] = ['email' => $email, 'created' => today_toronto()]; $code = $c; break; }
        }
        return $st;
    });
    return $code;
}

/** When a friend's first order ships, give the referrer a one-time $10 code (orders of $50+) and email it. Safe to call again: it only pays once per order. */
function issue_referral_reward(string $orderId): ?array {
    $info = null;
    store_update(function (array $st) use ($orderId, &$info) {
        foreach ($st['orders'] ?? [] as $i => $o) {
            if (($o['id'] ?? '') !== $orderId) continue;
            $r = $o['referral'] ?? null;
            if (!$r || !empty($r['rewarded']) || !empty($o['test']) || (float)($o['refunded'] ?? 0) >= (float)($o['total'] ?? 0) - 0.005 && (float)($o['total'] ?? 0) > 0) break;
            $code = 'THANKS-' . strtoupper(bin2hex(random_bytes(3)));
            $exp = (new DateTime('now', new DateTimeZone('America/Toronto')))->modify('+120 days')->format('Y-m-d');
            $st['discounts'][] = ['code' => $code, 'type' => 'fixed', 'value' => REFERRAL_REWARD, 'active' => true, 'min_subtotal' => REFERRAL_MIN, 'starts' => '', 'expires' => $exp, 'max_uses' => 1, 'uses' => 0, 'free_shipping' => false, 'referral_reward' => true, 'for' => (string)$r['referrer']];
            $st['orders'][$i]['referral']['rewarded'] = true; $st['orders'][$i]['referral']['reward_code'] = $code;
            $info = ['to' => (string)$r['referrer'], 'code' => $code, 'expires' => $exp];
            break;
        }
        return $st;
    });
    if ($info && valid_email($info['to'])) {
        $body = "Good news: a friend you referred just had their first order shipped.\n\nThank you for spreading the word. Here is your thank-you: " . number_format(REFERRAL_REWARD, 0) . " dollars off your next order.\n\n"
              . "Your code: " . $info['code'] . "\nIt takes $" . number_format(REFERRAL_REWARD, 0) . " off an order of $" . number_format(REFERRAL_MIN, 0) . " or more (before shipping and tax), works once, and is good until " . $info['expires'] . ".\n\n"
              . "Enter it in your cart at " . site_url() . "/cart/\n\nYour own friend code is still on your account page, so you can keep sharing: " . site_url() . "/account/\n\nMario's Super Soil\n";
        send_mail($info['to'], "Thank you! Here is your $" . number_format(REFERRAL_REWARD, 0) . " reward", $body, null, reply_email());
    }
    return $info;
}

/** Add an address to the email list unless it is already on it (subscriber or customer, including people who unsubscribed). A brand-new address gets the welcome email. Returns true when it was added. */
function subscribe_new(string $email, string $source): bool {
    $email = strtolower(trim($email)); if (!valid_email($email)) return false;
$newToken = null;
store_update(function (array $st) use ($email, $source, &$newToken) {
    foreach ($st['subscribers'] ?? [] as $s) { if ($s['email'] === $email) return $st; }
    if ($source === 'account login') foreach ($st['customers'] ?? [] as $c) { if (strtolower((string)($c['email'] ?? '')) === $email) return $st; }   // customers are already on the list; a login must not re-add someone who unsubscribed
    $newToken = bin2hex(random_bytes(12));
    $st['subscribers'][] = ['email' => $email, 'date' => today_toronto(), 'token' => $newToken, 'unsub' => false, 'source' => $source];
    return $st;
});
// Welcome email: only for a brand-new address (so repeat sign-ups can't be used to spam someone). A failed send never breaks the signup.
if ($newToken !== null) {
    $u = site_url();
    $a = ['street' => '', 'city' => '', 'region' => ''];
    $site = json_decode((string)@file_get_contents(__DIR__ . '/../data/site.json'), true) ?: [];
    $a = array_merge($a, $site['address'] ?? []);
    $addr = trim($a['street'] . ', ' . $a['city'] . ' ' . $a['region'] . ', Canada', ' ,');
    $promo = active_promo();
    $g = settings()['gift'];
    $body = "Welcome to Mario's Super Soil!\n\n"
        . "Thanks for joining. We make natural dry soil amendments in Mississauga, Ontario, and ship across Canada. Here is how to get started.\n\n"
        . ($promo ? "RIGHT NOW: " . $promo['title'] . ": " . $promo['text'] . ". Use code " . $promo['code'] . " at checkout.\n\n" : '')
        . "NEW TO GROWING?\nThe Super Starter Pack has six of our bags in one kit, so you can feed your plants from seed to harvest:\n" . $u . "/products/super-starter-pack/\n\n"
        . "THE QUICK VERSION\n"
        . "- Level Up 3-3-3 is our all-round blend. Flower Power 2-6-4 is for blooms and fruit.\n"
        . "- Both use about 1 tablespoon per gallon of soil. The directions are printed on every bag, in English and French.\n\n"
        . "NOT SURE HOW MUCH TO USE?\nThe soil amendment calculator works it out for your pots or bed:\n" . $u . "/soil-calculator/\n\n"
        . "GROWING QUESTIONS?\nAsk Mario, the chat on our site, answers growing questions any time. Our guides are here: " . $u . "/guides/\n\n"
        . (!empty($g['enabled']) ? "FREE GIFT\nOrders of $" . number_format((float)$g['threshold'], 0) . " or more include a free 2 lb bag of Level Up or Flower Power.\n\n" : '')
        . "You will hear from us now and then with sale alerts, planting tips and restock reminders. No spam.\n\n"
        . "Happy growing,\nMario's Super Soil\n" . $addr . "\nReply to this email any time. We read every one.\n\n"
        . "Unsubscribe any time: " . $u . '/api/unsubscribe.php?t=' . $newToken . "\n";
    if (!send_mail($email, "Welcome to Mario's Super Soil", $body, null, reply_email())) error_log('welcome email failed');
    // Tell the owner about the new sign-up (never blocks the signup).
    @send_mail(notify_email(), 'New email subscriber: ' . $email, "Someone just joined your email list (" . $source . ").\n\nEmail: " . $email . "\nDate: " . today_toronto() . "\n\nThey have been sent the welcome email.\n");
}

    return $newToken !== null;
}

/** Pass an address to the owner's n8n email-list webhook (the Google Drive list), if one is set in config.php. Never blocks or breaks the caller. */
function forward_subscribe_to_n8n(string $email, string $source): void {
$c = cfg();
if (!empty($c['n8n_subscribe_url']) && function_exists('curl_init')) {
    $ch = curl_init((string)$c['n8n_subscribe_url']);
    curl_setopt_array($ch, [CURLOPT_POST => true, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 5, CURLOPT_CONNECTTIMEOUT => 3,
        CURLOPT_HTTPHEADER => ['Content-Type: application/json', 'X-Site-Secret: ' . (string)($c['n8n_secret'] ?? '')],
        CURLOPT_POSTFIELDS => json_encode(['email' => $email, 'source' => $source, 'date' => today_toronto()])]);
    $r = curl_exec($ch); $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE); curl_close($ch);
    if ($r === false || $code >= 300) error_log("n8n subscribe forward failed: HTTP $code");
}
}

const REFERRAL_KIT_VALUE = 59.99;   // the 2 lb Super Starter Pack

/** The customer friend code typed in a wholesale "referred by" box, or '' (e.g. "grow-5e0d8" -> "GROW-5E0D8"). */
function referral_code_in(string $text): string {
    return preg_match('/GROW-[A-Z0-9]{5}/i', $text, $m) ? strtoupper($m[0]) : '';
}

/** A customer sent a store that paid a $300+ first order: give them a one-time code for a free 2 lb Super Starter Pack and email it. */
function issue_store_referral_kit(string $customerEmail, string $business): ?string {
    $code = 'KIT-' . strtoupper(bin2hex(random_bytes(3)));
    $exp = (new DateTime('now', new DateTimeZone('America/Toronto')))->modify('+90 days')->format('Y-m-d');
    store_update(function (array $st) use ($code, $exp, $customerEmail) {
        $st['discounts'][] = ['code' => $code, 'type' => 'fixed', 'value' => REFERRAL_KIT_VALUE, 'active' => true, 'min_subtotal' => REFERRAL_KIT_VALUE, 'starts' => '', 'expires' => $exp, 'max_uses' => 1, 'uses' => 0, 'free_shipping' => true, 'referral_reward' => true, 'for' => $customerEmail];
        return $st;
    });
    if (!valid_email($customerEmail)) return $code;
    $body = "Thank you! The store you sent our way, " . $business . ", just placed its first order with us.\n\nAs promised, here is your free 2 lb Super Starter Pack (six of our bags in one kit):\n\nYour code: " . $code . "\n\n"
          . "How to use it: add the 2 lb kit to your cart at " . site_url() . "/products/super-starter-pack/ , enter the code in your cart, and it comes free with free shipping. The code works once and is good until " . $exp . ".\n\n"
          . "You can see all your referrals on your account page: " . site_url() . "/account/\n\nThank you for spreading the word.\nMario's Super Soil\n";
    send_mail($customerEmail, "Your free Super Starter Pack", $body, null, reply_email());
    return $code;
}
