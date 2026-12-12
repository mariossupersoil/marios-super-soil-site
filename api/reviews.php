<?php
// GET ?slug=bone-meal -> approved reviews (and the thank-you code on offer). POST -> a review from a logged-in customer who bought this product, held for the owner to approve.
// Everyone who sends a review gets a thank-you code (one per order), whatever the rating: see issue_review_reward().
require __DIR__ . '/lib.php';
$base = jread(__DIR__ . '/prices.json')['products'] ?? [];
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'GET') {
    $slug = (string)($_GET['slug'] ?? ''); if (!isset($base[$slug])) fail(404, 'Unknown product.');
    $out = [];
    foreach (store()['reviews'] ?? [] as $r) {
        if ($r['slug'] !== $slug || ($r['status'] ?? '') !== 'approved') continue;
        $out[] = ['name' => $r['name'], 'rating' => (int)$r['rating'], 'title' => $r['title'] ?? '', 'text' => $r['text'], 'date' => $r['date']];
    }
    foreach ((jread(__DIR__ . '/../data/imported-reviews.json')['reviews'] ?? []) as $r) {
        if (!in_array($slug, $r['slugs'] ?? [], true)) continue;
        $out[] = ['name' => $r['name'], 'rating' => (int)$r['rating'], 'title' => $r['title'] ?? '', 'text' => $r['text'], 'date' => $r['date']];
    }
    usort($out, fn($a, $b) => strcmp($b['date'], $a['date']));
    $rs = settings()['review_requests'];
    header('Cache-Control: no-cache'); out_json(['reviews' => array_slice($out, 0, 50), 'reward' => ((float)($rs['reward'] ?? 0) > 0) ? ['amount' => (float)$rs['reward'], 'min' => (float)($rs['reward_min'] ?? 0)] : null]);
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') fail(405, 'Use GET or POST.');
$in = json_decode((string)file_get_contents('php://input', false, null, 0, 16384), true) ?: [];
if (!empty($in['website'])) out_json(['ok' => true]);
$slug = (string)($in['slug'] ?? ''); if (!isset($base[$slug])) fail(400, 'Unknown product.');
$name = clean_line((string)($in['name'] ?? ''), 40); $rating = (int)($in['rating'] ?? 0);
$title = clean_line((string)($in['title'] ?? ''), 80); $text = trim((string)($in['text'] ?? ''));
$contact = acct_session_email();   // reviews need a login: the email is the verified account, not something typed in
if ($contact === '') fail(401, 'Please log in with the email you ordered with to leave a review.');
if (!in_array($slug, verified_buyer_slugs($contact), true)) fail(403, 'Reviews are for customers who bought this product. If you ordered with a different email, log in with that one.');
foreach (store()['reviews'] ?? [] as $pr) { if ($pr['slug'] === $slug && strtolower((string)($pr['contact'] ?? '')) === $contact) fail(409, 'You have already reviewed this product. Thank you!'); }
// only logged-in buyers count against the hourly limit, so a failed login never uses up a real customer's tries
if (!rate_ok('rev', 3, 3600)) fail(429, 'Too many tries. Please try again later.');
if ($name === '') fail(400, 'Please enter your name.');
if ($rating < 1 || $rating > 5) fail(400, 'Please choose a star rating.');
if (mb_strlen($text) < 15) fail(400, 'Please write at least a sentence or two.');
if (mb_strlen($text) > 1000) fail(400, 'Please keep your review under 1000 characters.');
if (preg_match('#https?://|www\.|<a\s#i', $title . ' ' . $text . ' ' . $name)) fail(400, 'Please leave links out of your review.');
$r = ['id' => bin2hex(random_bytes(5)), 'slug' => $slug, 'name' => $name, 'rating' => $rating, 'title' => $title, 'text' => $text, 'date' => today_toronto(), 'status' => 'pending', 'source' => 'customer', 'verified' => true, 'contact' => $contact];
store_update(function (array $st) use ($r) { $st['reviews'][] = $r; $st['reviews'] = array_slice($st['reviews'], -2000); return $st; });
send_mail(notify_email(), 'New review waiting for approval', "{$r['name']} left {$r['rating']} stars on {$base[$slug]['name']}:\n\n{$r['text']}\n\nApprove or delete it in your admin page: " . site_url() . "/admin/\n");
$reward = null; try { $reward = issue_review_reward($contact, $slug); } catch (Throwable $e) { error_log('review reward: ' . $e->getMessage()); }
out_json(['ok' => true, 'reward' => $reward ? ['amount' => $reward['amount'], 'min' => $reward['min']] : null]);
