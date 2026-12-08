<?php
// Invoice PDF for one order, drawn with plain PDF commands (no libraries needed on the server).
// Used by the admin "Download invoice" button and attached to the shipped / ready-for-pickup email.
declare(strict_types=1);

/** The goods lines of an order with unit prices. Orders saved before prices were stored use today's catalog price, and any gap shows as a price adjustment so the invoice always adds up to what the customer paid. */
function invoice_lines(array $o): array {
    $cat = null; $rows = []; $sum = 0.0;
    foreach ($o['items'] ?? [] as $it) {
        $price = isset($it['price']) ? (float)$it['price'] : null;
        if ($price === null) {
            if ($cat === null) $cat = catalog(true);
            $s = $cat[$it['slug'] ?? '']['sizes'][$it['size'] ?? ''] ?? null;
            $price = $s ? (float)($s['sale_price'] ?? $s['price'] ?? 0) : 0.0;
        }
        $qty = (int)($it['qty'] ?? 0); $line = round($price * $qty, 2); $sum += $line;
        $rows[] = ['name' => (string)($it['name'] ?? ''), 'size' => (string)($it['label'] ?? ''), 'qty' => $qty, 'unit' => round($price, 2), 'total' => $line];
    }
    if (!empty($o['gift'])) $rows[] = ['name' => (string)$o['gift'] . ' (free gift)', 'size' => '', 'qty' => 1, 'unit' => 0.0, 'total' => 0.0];
    $ship = round((float)($o['shipping'] ?? 0), 2); $tax = round((float)($o['tax'] ?? 0), 2); $disc = round((float)($o['discount'] ?? 0), 2); $total = round((float)($o['total'] ?? 0), 2);
    $goods = round($total - $ship - $tax + $disc, 2);
    $gap = round($goods - $sum, 2);
    if (abs($gap) >= 0.01 && !empty($o['items'])) { $rows[] = ['name' => 'Price adjustment', 'size' => '', 'qty' => 0, 'unit' => 0.0, 'total' => $gap]; $sum += $gap; }
    return ['rows' => $rows, 'subtotal' => round($sum, 2), 'discount' => $disc, 'shipping' => $ship, 'tax' => $tax, 'total' => $total];
}

final class MiniPdf {
    private array $w = [278,278,355,556,556,889,667,191,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,278,278,584,584,584,556,1015,667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611,278,278,278,469,556,333,556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500,334,260,334,584];
    private string $c = '';
    public function width(string $s, float $size, bool $bold = false): float {
        $t = 0.0; $s = $this->enc($s);
        for ($i = 0, $n = strlen($s); $i < $n; $i++) { $o = ord($s[$i]); $t += ($o >= 32 && $o <= 126) ? $this->w[$o - 32] : 556; }
        return $t * $size / 1000 * ($bold ? 1.04 : 1);
    }
    private function enc(string $s): string {
        if (function_exists('mb_convert_encoding')) return (string)mb_convert_encoding($s, 'Windows-1252', 'UTF-8');
        return (string)preg_replace('/[^\x20-\x7E]/', '?', $s);
    }
    private function col(array $rgb, bool $fill): string { return sprintf('%.3f %.3f %.3f %s ', $rgb[0] / 255, $rgb[1] / 255, $rgb[2] / 255, $fill ? 'rg' : 'RG'); }
    /** y is measured from the top of the page. align: l, r or c around x. */
    public function text(float $x, float $y, string $s, float $size = 10, bool $bold = false, string $align = 'l', array $rgb = [20, 20, 20]): void {
        $s = $this->enc($s); $wd = $this->width($s, $size, $bold);
        if ($align === 'r') $x -= $wd; elseif ($align === 'c') $x -= $wd / 2;
        $s = str_replace(['\\', '(', ')', "\r", "\n"], ['\\\\', '\\(', '\\)', '', ' '], $s);
        $this->c .= 'BT ' . $this->col($rgb, true) . '/' . ($bold ? 'F2' : 'F1') . sprintf(' %.2f Tf %.2f %.2f Td (', $size, $x, 792 - $y) . $s . ") Tj ET\n";
    }
    public function rect(float $x, float $y, float $w, float $h, array $rgb): void { $this->c .= $this->col($rgb, true) . sprintf('%.2f %.2f %.2f %.2f re f', $x, 792 - $y - $h, $w, $h) . "\n"; }
    public function line(float $x1, float $y1, float $x2, float $y2, array $rgb = [200, 200, 200], float $wd = 0.6): void { $this->c .= $this->col($rgb, false) . sprintf('%.2f w %.2f %.2f m %.2f %.2f l S', $wd, $x1, 792 - $y1, $x2, 792 - $y2) . "\n"; }
    public function output(string $title): string {
        $o = [1 => '<< /Type /Catalog /Pages 2 0 R >>', 2 => '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            3 => '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>',
            4 => '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>', 5 => '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>',
            6 => '<< /Length ' . strlen($this->c) . " >>\nstream\n" . $this->c . "endstream",
            7 => '<< /Title (' . str_replace(['\\', '(', ')'], ['\\\\', '\\(', '\\)'], $this->enc($title)) . ') /Producer (Mario\'s Super Soil) >>'];
        $pdf = "%PDF-1.4\n"; $off = [];
        foreach ($o as $n => $body) { $off[$n] = strlen($pdf); $pdf .= "$n 0 obj\n$body\nendobj\n"; }
        $x = strlen($pdf); $pdf .= "xref\n0 " . (count($o) + 1) . "\n0000000000 65535 f \n";
        foreach ($off as $f) $pdf .= sprintf("%010d 00000 n \n", $f);
        return $pdf . 'trailer << /Size ' . (count($o) + 1) . ' /Root 1 0 R /Info 7 0 R >>' . "\nstartxref\n$x\n%%EOF";
    }
}

function invoice_money(float $n): string { return ($n < 0 ? '-$' : '$') . number_format(abs($n), 2); }

function invoice_pdf(array $o): string {
    $L = invoice_lines($o); $p = new MiniPdf(); $green = [20, 80, 29]; $ink = [20, 20, 20]; $mut = [105, 105, 105]; $X0 = 48.0; $X1 = 564.0;
    $p->rect(0, 0, 612, 78, $green);
    $p->text($X0, 40, "Mario's Super Soil", 22, true, 'l', [255, 255, 255]);
    $p->text($X0, 59, 'Mississauga, Ontario  |  647 839 7645  |  mariossupersoil.ca', 9.5, false, 'l', [225, 240, 220]);
    $p->text($X1, 46, 'INVOICE', 24, true, 'r', [255, 255, 255]);
    $hst = trim((string)(cfg()['hst_number'] ?? ''));
    $p->text($X1, 112, 'Invoice # ' . ($o['number'] ?? ''), 11, true, 'r', $ink);
    $p->text($X1, 128, 'Date: ' . ($o['date'] ?? ''), 10, false, 'r', $ink);
    $p->text($X1, 143, 'Paid in full', 10, true, 'r', $green);
    if ($hst !== '') $p->text($X1, 158, 'GST/HST #: ' . $hst, 9.5, false, 'r', $mut);
    $p->text($X0, 112, 'INVOICE FOR', 8.5, true, 'l', $mut);
    $y = 128; $p->text($X0, $y, (string)(($o['name'] ?? '') !== '' ? $o['name'] : 'Customer'), 12, true); $y += 15;
    if (!empty($o['pickup'])) { $p->text($X0, $y, 'Local pickup', 10); $y += 13; }
    else { $a = $o['address'] ?? []; foreach ([$a['line1'] ?? '', $a['line2'] ?? '', trim(($a['city'] ?? '') . (($a['state'] ?? '') !== '' ? ', ' . $a['state'] : '') . ' ' . ($a['postal_code'] ?? '')), $a['country'] ?? ''] as $ln) { if (trim((string)$ln) !== '') { $p->text($X0, $y, trim((string)$ln), 10); $y += 13; } } }
    if (!empty($o['phone'])) { $p->text($X0, $y, 'Phone: ' . $o['phone'], 10); $y += 13; }
    if (!empty($o['email'])) { $p->text($X0, $y, 'Email: ' . $o['email'], 10); $y += 13; }
    $ty = max(190.0, $y + 18);
    $p->rect($X0, $ty, $X1 - $X0, 22, [236, 241, 233]);
    $cx = ['size' => 318.0, 'qty' => 392.0, 'unit' => 478.0, 'tot' => $X1]; $hy = $ty + 15;
    $p->text($X0 + 8, $hy, 'Description', 9, true); $p->text($cx['size'], $hy, 'Bag size', 9, true); $p->text($cx['qty'], $hy, 'Qty', 9, true, 'r'); $p->text($cx['unit'], $hy, 'Unit price', 9, true, 'r'); $p->text($cx['tot'] - 6, $hy, 'Total', 9, true, 'r');
    $rows = $L['rows']; $avail = 640.0 - ($ty + 22); $rh = min(22.0, $avail / max(1, count($rows))); $fs = $rh < 18 ? 9.0 : 10.0; $ry = $ty + 22;
    foreach ($rows as $r) {
        $base = $ry + $rh * 0.68;
        $p->text($X0 + 8, $base, $r['name'], $fs); $p->text($cx['size'], $base, $r['size'], $fs - 0.5, false, 'l', $mut);
        if ($r['qty'] > 0) { $p->text($cx['qty'], $base, (string)$r['qty'], $fs, false, 'r'); $p->text($cx['unit'], $base, invoice_money($r['unit']), $fs, false, 'r'); }
        $p->text($cx['tot'] - 6, $base, invoice_money($r['total']), $fs, false, 'r');
        $ry += $rh; $p->line($X0, $ry, $X1, $ry, [225, 225, 225]);
    }
    $y = max($ry + 24, 0.0); $lx = 370.0;
    $tr = function (string $k, string $v, bool $b = false, array $c = [20, 20, 20]) use ($p, &$y, $lx, $X1) { $p->text($lx, $y, $k, $b ? 11 : 10, $b, 'l', $c); $p->text($X1 - 6, $y, $v, $b ? 11 : 10, $b, 'r', $c); $y += $b ? 20 : 16; };
    $tr('Subtotal', invoice_money($L['subtotal']));
    if ($L['discount'] > 0) $tr('Discount' . (!empty($o['code']) ? ' (' . $o['code'] . ')' : ''), '-' . invoice_money($L['discount']));
    $tr(!empty($o['pickup']) ? 'Shipping (pickup)' : 'Shipping', invoice_money($L['shipping']));
    $tr('Tax', invoice_money($L['tax']));
    $p->line($lx, $y - 6, $X1, $y - 6, $green, 1.0); $y += 6;
    $tr('Total (CAD)', invoice_money($L['total']), true, $green);
    if ((float)($o['refunded'] ?? 0) > 0) $tr('Refunded', '-' . invoice_money((float)$o['refunded']), false, $mut);
    $ny = max($y + 22, 690.0);
    $p->text($X0, $ny, 'Thank you for growing with us.', 11, true, 'l', $green);
    $p->text($X0, $ny + 15, "Questions about this order? Reply to the email it came with or call 647 839 7645.", 9.5, false, 'l', $mut);
    $p->line($X0, 748, $X1, 748, [210, 210, 210]);
    $p->text(306, 762, "Mario's Super Soil  |  Mississauga, Ontario  |  mariossupersoil.ca", 8.5, false, 'c', $mut);
    return $p->output("Invoice " . ($o['number'] ?? '') . " - Mario's Super Soil");
}

/** One CSV row per order for the admin download. $ym is "2026-11" or "all". Test orders are left out. */
function orders_csv(string $ym): string {
    $f = fopen('php://temp', 'w+'); fwrite($f, "\xEF\xBB\xBF");
    fputcsv($f, ['Order #', 'Date', 'Status', 'Name', 'Email', 'Phone', 'Delivery', 'Address line 1', 'Address line 2', 'City', 'Province/State', 'Postal code', 'Country', 'Items', 'Free gift', 'Discount code',
        'Goods subtotal', 'Discount', 'Shipping', 'Tax', 'Total paid', 'Refunded', 'Carrier', 'Tracking', 'Shipped / ready date', 'Customer emailed', 'Stripe session'], ',', '"', '\\');
    $safe = fn($v) => preg_match('/^[=+\-@\t\r]/', (string)$v) ? "'" . $v : (string)$v;
    foreach (store()['orders'] ?? [] as $o) {
        if (!empty($o['test'])) continue;
        if ($ym !== 'all' && substr((string)($o['date'] ?? ''), 0, 7) !== $ym) continue;
        $a = $o['address'] ?? []; $items = []; foreach ($o['items'] ?? [] as $i) $items[] = $i['qty'] . ' x ' . $i['name'] . ' - ' . $i['label'];
        $ship = round((float)($o['shipping'] ?? 0), 2); $tax = round((float)($o['tax'] ?? 0), 2); $disc = round((float)($o['discount'] ?? 0), 2); $tot = round((float)($o['total'] ?? 0), 2);
        fputcsv($f, array_map($safe, [$o['number'] ?? '', $o['date'] ?? '', $o['status'] ?? '', $o['name'] ?? '', $o['email'] ?? '', $o['phone'] ?? '', !empty($o['pickup']) ? 'Local pickup' : 'Shipping',
            $a['line1'] ?? '', $a['line2'] ?? '', $a['city'] ?? '', $a['state'] ?? '', $a['postal_code'] ?? '', $a['country'] ?? '', implode('; ', $items), $o['gift'] ?? '', $o['code'] ?? '',
            number_format($tot - $ship - $tax + $disc, 2, '.', ''), number_format($disc, 2, '.', ''), number_format($ship, 2, '.', ''), number_format($tax, 2, '.', ''), number_format($tot, 2, '.', ''),
            number_format((float)($o['refunded'] ?? 0), 2, '.', ''), $o['carrier'] ?? '', $o['tracking'] ?? '', substr((string)($o['shipped_at'] ?? ''), 0, 10), !empty($o['notified']) ? 'yes' : 'no', $o['id'] ?? '']), ',', '"', '\\');
    }
    rewind($f); return (string)stream_get_contents($f);
}

/** Months that have orders, newest first, for the admin download buttons. */
function order_months(): array {
    $m = []; foreach (store()['orders'] ?? [] as $o) { if (!empty($o['test'])) continue; $k = substr((string)($o['date'] ?? ''), 0, 7); if (preg_match('/^\d{4}-\d{2}$/', $k)) $m[$k] = ($m[$k] ?? 0) + 1; }
    krsort($m); $out = []; foreach ($m as $k => $n) $out[] = ['ym' => $k, 'count' => $n]; return $out;
}
