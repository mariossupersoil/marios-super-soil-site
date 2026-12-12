<?php
// Customer accounts: passwordless login with an emailed 6-digit code, then a "My orders" view.
// An account exists automatically for any email address that has a paid order. No passwords are stored.
//   POST {action:"request_code", email}   -> always answers ok (never says whether the email has orders)
//   POST {action:"verify_code", email, code} -> sets the login cookie
//   POST {action:"orders"}                -> the logged-in customer's orders (needs the cookie)
//   POST {action:"logout"}
require __DIR__ . '/lib.php';

const ACCT_CODE_MINUTES = 10;
const ACCT_SESSION_DAYS = 14;

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') fail(405, 'Use POST.');
// A cross-site <form> can't send JSON, so this also blocks forged requests.
if (stripos((string)($_SERVER['CONTENT_TYPE'] ?? ''), 'application/json') === false) fail(415, 'Send JSON.');
$in = json_decode((string)file_get_contents('php://input', false, null, 0, 4096), true);
if (!is_array($in)) fail(400, 'Bad request.');
$action = (string)($in['action'] ?? '');

function acct_set_cookie(string $value, int $expires): void {
    setcookie(ACCT_COOKIE, $value, ['expires' => $expires, 'path' => '/api/', 'secure' => !empty($_SERVER['HTTPS']), 'httponly' => true, 'samesite' => 'Lax']);
}

if ($action === 'request_code') {
    $email = acct_email((string)($in['email'] ?? ''));
    if (!valid_email($email)) fail(400, 'Please enter a valid email address.');
    if (!rate_ok('acct_req', 8, 3600)) fail(429, 'Too many tries. Please try again in a little while.');
    $code = ''; $send = false;
    store_update(function (array $st) use ($email, &$code, &$send) {
        $now = time();
        $st['login_codes'] = array_filter($st['login_codes'] ?? [], fn($c) => (int)($c['exp'] ?? 0) > $now - 3600);
        $rec = $st['login_codes'][$email] ?? ['sent' => []];
        $sent = array_values(array_filter($rec['sent'] ?? [], fn($t) => $t > $now - 900));
        if (count($sent) >= 3) return $st;   // at most 3 codes per address per 15 minutes
        $sent[] = $now;
        $code = (string)random_int(100000, 999999); $salt = bin2hex(random_bytes(8));
        $st['login_codes'][$email] = ['salt' => $salt, 'h' => acct_hash($salt . $code), 'exp' => $now + ACCT_CODE_MINUTES * 60, 'tries' => 0, 'sent' => $sent];
        $send = true;
        return $st;
    });
    if ($send) {
        $body = "Your Mario's Super Soil login code is: $code\n\nIt works for " . ACCT_CODE_MINUTES . " minutes. Enter it on the My account page to see your past orders.\n\n"
              . "If you did not ask for this code, you can ignore this email. Nobody can see your orders without it.\n\nMario's Super Soil\n";
        if (!send_mail($email, "Your Mario's Super Soil login code: $code", $body, null, reply_email())) error_log('account login code email failed');
    }
    out_json(['ok' => true]);   // same answer whether or not the email has orders
}

if ($action === 'verify_code') {
    $email = acct_email((string)($in['email'] ?? '')); $code = preg_replace('/\D/', '', (string)($in['code'] ?? ''));
    if (!valid_email($email) || strlen($code) !== 6) fail(400, 'Enter your email and the 6-digit code.');
    if (!rate_ok('acct_ver', 20, 3600)) fail(429, 'Too many tries. Please try again in a little while.');
    $token = ''; $ok = false;
    store_update(function (array $st) use ($email, $code, &$token, &$ok) {
        $now = time(); $rec = $st['login_codes'][$email] ?? null;
        if (!$rec || (int)$rec['exp'] <= $now || (int)$rec['tries'] >= 5) return $st;
        $st['login_codes'][$email]['tries'] = (int)$rec['tries'] + 1;
        if (!hash_equals((string)$rec['h'], acct_hash((string)$rec['salt'] . $code))) return $st;
        unset($st['login_codes'][$email]);   // a code works once
        $token = bin2hex(random_bytes(32)); $ok = true;
        $sessions = array_values(array_filter($st['sessions'] ?? [], fn($s) => (int)($s['exp'] ?? 0) > $now));
        $sessions[] = ['h' => acct_hash($token), 'email' => $email, 'exp' => $now + ACCT_SESSION_DAYS * 86400, 'made' => $now];
        $st['sessions'] = array_slice($sessions, -5000);
        return $st;
    });
    if (!$ok) fail(400, 'That code is not right or has expired. Ask for a new one.');
    acct_set_cookie($token, time() + ACCT_SESSION_DAYS * 86400);
    // Logging in puts the address on the email list (the login code proves it is theirs); a brand-new address also gets the welcome email.
    try { if (subscribe_new($email, 'account login')) forward_subscribe_to_n8n($email, 'account-login'); } catch (Throwable $e) { error_log('login subscribe error'); }
    out_json(['ok' => true]);
}

if ($action === 'whoami') {   // for the review form: who is logged in and which products they bought
    $email = acct_session_email();
    if ($email === '') fail(401, 'Please log in.');
    $name = ''; foreach (array_reverse(store()['orders'] ?? []) as $o) { if (acct_email((string)($o['email'] ?? '')) === $email && trim((string)($o['name'] ?? '')) !== '') { $name = (string)$o['name']; break; } }
    out_json(['email' => $email, 'first' => trim(explode(' ', trim($name))[0] ?? ''), 'bought' => verified_buyer_slugs($email)]);
}

if ($action === 'orders') {
    $email = acct_session_email();
    if ($email === '') fail(401, 'Please log in.');
    $st = store(); $rows = []; $spent = 0.0; $name = '';
    foreach (array_reverse($st['orders'] ?? []) as $o) {
        if (acct_email((string)($o['email'] ?? '')) !== $email) continue;
        if ($name === '') $name = (string)($o['name'] ?? '');
        $spent += order_net($o);
        $carrier = (string)($o['carrier'] ?? ''); $trk = (string)($o['tracking'] ?? '');
        $rows[] = [
            'number' => (int)($o['number'] ?? 0), 'date' => (string)($o['date'] ?? ''), 'status' => (string)($o['status'] ?? 'new'),
            'pickup' => !empty($o['pickup']), 'shipped_at' => substr((string)($o['shipped_at'] ?? ''), 0, 10), 'carrier' => $carrier, 'tracking' => $trk,
            'tracking_url' => $trk !== '' ? tracking_url($carrier, $trk) : '',
            'items' => array_map(fn($i) => ['name' => (string)($i['name'] ?? ''), 'label' => (string)($i['label'] ?? ''), 'qty' => (int)($i['qty'] ?? 1)], (array)($o['items'] ?? [])),
            'gift' => (string)($o['gift'] ?? ''), 'code' => (string)($o['code'] ?? ''),
            'total' => (float)($o['total'] ?? 0), 'refunded' => round((float)($o['refunded'] ?? 0), 2), 'discount' => (float)($o['discount'] ?? 0), 'shipping' => (float)($o['shipping'] ?? 0), 'tax' => (float)($o['tax'] ?? 0),
        ];   // the address, phone and Stripe id are never sent
    }
    $friends = 0; $earned = 0; foreach ($st['orders'] ?? [] as $o) { if (empty($o['test']) && acct_email((string)($o['referral']['referrer'] ?? '')) === $email) { $friends++; if (!empty($o['referral']['rewarded'])) $earned++; } }
    $rewards = []; foreach ($st['discounts'] ?? [] as $d) { if (!empty($d['referral_reward']) && acct_email((string)($d['for'] ?? '')) === $email) $rewards[] = ['code' => (string)$d['code'], 'expires' => (string)($d['expires'] ?? ''), 'used' => (int)($d['uses'] ?? 0) >= 1]; }
    $myCode = referral_code_for($email); $stores = [];
    foreach (array_reverse($st['wholesale_leads'] ?? []) as $l) {
        if ($myCode === '' || referral_code_in((string)($l['referred_by'] ?? '')) !== $myCode) continue;
        $rs = (string)($l['referral_status'] ?? '');
        $stores[] = ['business' => (string)($l['business'] ?? ''), 'date' => (string)($l['date'] ?? ''), 'status' => $rs === 'rewarded' ? 'rewarded' : ($rs === 'qualified' ? 'qualified' : 'applied'), 'reward_code' => (string)($l['referral_reward_code'] ?? '')];
    }
    $referral = ['code' => $myCode, 'friends' => $friends, 'earned' => $earned, 'stores' => $stores, 'kit_value' => REFERRAL_KIT_VALUE, 'friend_off' => REFERRAL_FRIEND_OFF, 'reward' => REFERRAL_REWARD, 'min' => REFERRAL_MIN, 'rewards' => $rewards];
    out_json(['email' => $email, 'name' => $name, 'count' => count($rows), 'spent' => round($spent, 2), 'loyalty' => loyalty_status($email), 'referral' => $referral, 'orders' => $rows]);
}

if ($action === 'partner') {
    $email = acct_session_email();
    if ($email === '') fail(401, 'Please log in.');
    $codes = partner_codes($email); if (!$codes) fail(403, 'This email does not have a partner code.');
    $orders = store()['orders'] ?? []; $out = [];
    foreach ($codes as $d) {
        $r = partner_stats($d, $orders);
        $out[] = $r + ['active' => !empty($d['active']), 'discount' => ($d['type'] ?? '') === 'fixed' ? ('$' . number_format((float)$d['value'], 2) . ' off') : ((float)$d['value'] . '% off'), 'expires' => (string)($d['expires'] ?? '')];
    }
    out_json(['email' => $email, 'codes' => $out]);   // customer names, emails and addresses are never sent
}

if ($action === 'logout') {
    $tok = (string)($_COOKIE[ACCT_COOKIE] ?? '');
    if (preg_match('/^[a-f0-9]{64}$/', $tok)) {
        $h = acct_hash($tok);
        store_update(function (array $st) use ($h) { $st['sessions'] = array_values(array_filter($st['sessions'] ?? [], fn($s) => !hash_equals((string)($s['h'] ?? ''), $h))); return $st; });
    }
    acct_set_cookie('', time() - 3600);
    out_json(['ok' => true]);
}

fail(400, 'Unknown action.');
