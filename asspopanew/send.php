<?php
header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: POST, GET, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

// Handle preflight requests
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    exit;
}

// Only allow POST requests
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(501);
    echo json_encode(['ok' => false, 'error' => 'Unsupported method']);
    exit;
}

// Get client IP
function getClientIP() {
    $ip = '';
    if (!empty($_SERVER['HTTP_X_FORWARDED_FOR'])) {
        $ip = explode(',', $_SERVER['HTTP_X_FORWARDED_FOR'])[0];
    } elseif (!empty($_SERVER['HTTP_CLIENT_IP'])) {
        $ip = $_SERVER['HTTP_CLIENT_IP'];
    } else {
        $ip = $_SERVER['REMOTE_ADDR'];
    }
    return trim($ip);
}

$ip = getClientIP();
$ipFile = __DIR__ . '/ip_submissions.json';

// Load existing submissions
$submissions = [];
if (file_exists($ipFile)) {
    $content = file_get_contents($ipFile);
    $submissions = json_decode($content, true) ?: [];
}

// Check if this IP has submitted in the last 24 hours
$now = time();
$twentyFourHoursAgo = $now - (24 * 60 * 60);

if (isset($submissions[$ip]) && $submissions[$ip] > $twentyFourHoursAgo) {
    // IP has submitted recently - deny
    $timeLeft = $submissions[$ip] + (24 * 60 * 60) - $now;
    $hoursLeft = ceil($timeLeft / 3600);
    http_response_code(200);
    echo json_encode([
        'ok' => false, 
        'error' => 'Заявка уже была отправлена с этого адреса. Попробуйте через ' . $hoursLeft . ' ч.',
        'blocked' => true
    ]);
    exit;
}

// Get form data
$name = isset($_POST['Имя']) ? trim($_POST['Имя']) : '';
$phone = isset($_POST['Телефон']) ? trim($_POST['Телефон']) : '';
$contact = isset($_POST['ВК/Telegram']) ? trim($_POST['ВК/Telegram']) : '';

// Validate
if (empty($name) || empty($phone)) {
    http_response_code(200);
    echo json_encode(['ok' => false, 'error' => 'Пожалуйста, заполните имя и телефон']);
    exit;
}

// Telegram configuration (можно задать через переменные окружения)
$botToken = getenv('TELEGRAM_BOT_TOKEN') ?: '8205831359:AAHBk-BCmUMoLvmimaOJl1OReY3OfmBQ7dU';
$chatId = getenv('TELEGRAM_CHAT_ID') ?: '-5121448835';

// Get browser and device info
$userAgent = isset($_SERVER['HTTP_USER_AGENT']) ? $_SERVER['HTTP_USER_AGENT'] : 'Неизвестно';

$browser = 'Неизвестно';
if (strpos($userAgent, 'Chrome') !== false && strpos($userAgent, 'Chromium') === false) {
    $browser = 'Chrome';
} elseif (strpos($userAgent, 'Firefox') !== false) {
    $browser = 'Firefox';
} elseif (strpos($userAgent, 'Safari') !== false && strpos($userAgent, 'Chrome') === false) {
    $browser = 'Safari';
} elseif (strpos($userAgent, 'Edge') !== false || strpos($userAgent, 'Edg') !== false) {
    $browser = 'Edge';
} elseif (strpos($userAgent, 'Opera') !== false || strpos($userAgent, 'OPR') !== false) {
    $browser = 'Opera';
}

$device = 'Неизвестно';
if (strpos($userAgent, 'Mobile') !== false || strpos($userAgent, 'Android') !== false) {
    $device = 'Мобильный';
} elseif (strpos($userAgent, 'Tablet') !== false || strpos($userAgent, 'iPad') !== false) {
    $device = 'Планшет';
} else {
    $device = 'Десктоп';
}

// Get geo location
$geo = 'Не определено';
try {
    $geoUrl = "http://ip-api.com/json/" . urlencode($ip) . "?fields=status,country,city";
    $geoResponse = @file_get_contents($geoUrl);
    if ($geoResponse) {
        $geoData = json_decode($geoResponse, true);
        if ($geoData && $geoData['status'] === 'success') {
            $city = isset($geoData['city']) ? $geoData['city'] : '';
            $country = isset($geoData['country']) ? $geoData['country'] : '';
            $geo = trim($city . ', ' . $country, ', ');
            if (empty($geo)) {
                $geo = 'Не определено';
            }
        }
    }
} catch (Exception $e) {
    $geo = 'Не определено';
}

// Format message
$message = "📝 Новая заявка!\n\n";
$message .= "👤 Имя: " . ($name ? $name : 'Не указано') . "\n";
$message .= "📱 Телефон: " . ($phone ? $phone : 'Не указано');

if ($contact) {
    $message .= "\n🔗 ВК/Telegram: " . $contact;
}

$message .= "\n\n━━━━━ ЛОГИ ━━━━━\n";
$message .= "🌐 IP адрес: " . $ip . "\n";
$message .= "📍 Геолокация: " . $geo . "\n";
$message .= "🌍 Браузер: " . $browser . "\n";
$message .= "📱 Устройство: " . $device . "\n";
$message .= "⏰ Время: " . date('d.m.Y H:i:s') . " (UTC+3)";

// Send to Telegram
$telegramUrl = "https://api.telegram.org/bot" . $botToken . "/sendMessage";
$postData = [
    'chat_id' => $chatId,
    'text' => $message,
    'parse_mode' => 'HTML'
];

$ch = curl_init($telegramUrl);
curl_setopt($ch, CURLOPT_POST, true);
curl_setopt($ch, CURLOPT_POSTFIELDS, $postData);
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_TIMEOUT, 10);
$response = curl_exec($ch);
curl_close($ch);

$result = json_decode($response, true);

if ($result && isset($result['ok']) && $result['ok']) {
    // Save IP submission timestamp
    $submissions[$ip] = $now;
    file_put_contents($ipFile, json_encode($submissions));
    
    http_response_code(200);
    echo json_encode(['ok' => true, 'message' => '✅ Заявка отправлена!']);
} else {
    http_response_code(200);
    echo json_encode(['ok' => false, 'error' => '❌ Ошибка отправки']);
}
