<?php
/**
 * KAM Estética: recibe el pedido de turno del formulario y lo manda por mail.
 * Corre en el hosting de SiteGround (PHP con mail() habilitado).
 */
declare(strict_types=1);

// A dónde llegan los pedidos. Para sumar otra casilla: 'a@x.com, b@y.com'
const LEAD_TO   = 'ejfdirie@gmail.com';
// Remitente: tiene que ser una casilla del dominio para no caer en spam.
const LEAD_FROM = 'web@kamestetica.com';
const MAX_PER_HOUR = 6;

header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex');

function reply(bool $ok, string $error = '', int $code = 200): void {
    http_response_code($code);
    echo json_encode(['ok' => $ok, 'error' => $error], JSON_UNESCAPED_UNICODE);
    exit;
}

function field(string $key, int $max = 300): string {
    $v = isset($_POST[$key]) ? (string) $_POST[$key] : '';
    $v = trim(strip_tags($v));
    $v = preg_replace('/[\x00-\x09\x0B-\x1F\x7F]/u', '', $v) ?? '';
    return mb_substr($v, 0, $max);
}

function oneline(string $v): string {
    return trim(preg_replace('/[\r\n]+/', ' ', $v) ?? '');
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    reply(false, 'method', 405);
}

// Trampas para bots: campo oculto y envíos demasiado rápidos.
if (field('empresa') !== '') {
    reply(true);
}
$t = (int) field('_t', 20);
if ($t > 0 && (time() - $t) < 3) {
    reply(true);
}

// Límite simple por IP.
$ip = $_SERVER['REMOTE_ADDR'] ?? 'x';
$bucket = sys_get_temp_dir() . '/kam_' . hash('sha256', $ip . date('YmdH'));
$count = is_file($bucket) ? (int) file_get_contents($bucket) : 0;
if ($count >= MAX_PER_HOUR) {
    reply(false, 'rate', 429);
}
@file_put_contents($bucket, (string) ($count + 1));

$nombre      = oneline(field('nombre', 80));
$telefono    = oneline(field('telefono', 30));
$email       = oneline(field('email', 120));
$tratamiento = oneline(field('tratamiento', 120));
$categoria   = oneline(field('categoria', 60));
$dias        = oneline(field('dias', 120));
$franja      = oneline(field('franja', 60));
$primera     = oneline(field('primera_vez', 10));
$mensaje     = field('mensaje', 800);
$pagina      = oneline(field('pagina', 120));

if (mb_strlen($nombre) < 2 || strlen(preg_replace('/\D/', '', $telefono) ?? '') < 8 || $tratamiento === '') {
    reply(false, 'invalid', 422);
}
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) {
    $email = '';
}

$digits = ltrim(preg_replace('/\D/', '', $telefono) ?? '', '0');
$wa = 'https://wa.me/' . (str_starts_with($digits, '54') ? $digits : '549' . $digits);

$lines = [
    'Nuevo pedido de turno desde kamestetica.com',
    '',
    'Nombre:       ' . $nombre,
    'Celular:      ' . $telefono,
    'WhatsApp:     ' . $wa,
    'Email:        ' . ($email ?: '-'),
    'Tratamiento:  ' . $tratamiento . ($categoria ? " ($categoria)" : ''),
    'Días:         ' . ($dias ?: 'Cualquiera'),
    'Horario:      ' . ($franja ?: '-'),
    'Primera vez:  ' . ($primera ?: '-'),
    '',
    'Mensaje:',
    $mensaje !== '' ? $mensaje : '-',
    '',
    '---',
    'Página: ' . $pagina,
    'Fecha:  ' . (new DateTime('now', new DateTimeZone('America/Argentina/Buenos_Aires')))->format('d/m/Y H:i'),
];
$body = implode("\r\n", $lines);

$subject = '=?UTF-8?B?' . base64_encode('Pedido de turno: ' . $tratamiento . ' · ' . $nombre) . '?=';
$fromName = '=?UTF-8?B?' . base64_encode('Web KAM Estética') . '?=';
$headers = [
    'From: ' . $fromName . ' <' . LEAD_FROM . '>',
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: 8bit',
    'X-Mailer: kamestetica.com',
];
if ($email !== '') {
    $headers[] = 'Reply-To: ' . $email;
}

$sent = mail(LEAD_TO, $subject, $body, implode("\r\n", $headers), '-f' . LEAD_FROM);
if (!$sent) {
    reply(false, 'mail', 500);
}
reply(true);
