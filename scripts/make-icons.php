<?php
/**
 * TWRAR Website: builds the site icon set from assets/icon-512.png (512x512, transparent).
 * Run by hand after the icon changes, then commit the results: php scripts/make-icons.php
 * Needs PHP with the GD extension. Nothing here runs on the live site (it's static).
 *
 *   favicon.ico                  16, 32 and 48 px (PNG inside ICO), at the web root: browsers and
 *                                crawlers ask for /favicon.ico whatever the page says
 *   apple-touch-icon.png         180 px on the site's dark background, at the web root (iOS asks for
 *                                it there too); iOS would otherwise fill transparency with black
 *   assets/icon-32.png           tab icon for browsers that prefer a PNG
 *   assets/icon-192.png          web manifest / Android
 *   assets/icon-maskable-512.png Android home screen: the glyph in the middle ~80% on a solid
 *                                background, so any mask shape (circle, squircle...) keeps it whole
 *
 * assets/icon-512.png itself is the source and stays the manifest's plain 512 entry.
 * The pages link them through the favicon block scripts/build-head.py writes.
 */
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
if (!function_exists('imagecreatefrompng')) { fwrite(STDERR, "PHP's GD extension is needed.\n"); exit(1); }

const BG = [0x1a, 0x14, 0x14]; // --bg (#1a1414) of the dark theme in style.css
$root = dirname(__DIR__);
$src  = imagecreatefrompng("$root/assets/icon-512.png");
if (!$src) { fwrite(STDERR, "Couldn't read assets/icon-512.png.\n"); exit(1); }

/** $size x $size image: the icon scaled to $scale of it and centred, on a transparent or solid background. */
function render($src, int $size, float $scale = 1.0, ?array $bg = null) {
    $im = imagecreatetruecolor($size, $size);
    imagealphablending($im, false);
    imagesavealpha($im, true);
    imagefill($im, 0, 0, $bg ? imagecolorallocate($im, ...$bg) : imagecolorallocatealpha($im, 0, 0, 0, 127));
    imagealphablending($im, true);
    $glyph = (int) round($size * $scale);
    $off   = (int) round(($size - $glyph) / 2);
    imagecopyresampled($im, $src, $off, $off, 0, 0, $glyph, $glyph, imagesx($src), imagesy($src));
    return $im;
}

function png($im): string {
    ob_start();
    imagepng($im, null, 9);
    return ob_get_clean();
}

$write = function (string $path, string $data) use ($root) {
    file_put_contents("$root/$path", $data);
    echo str_pad($path, 30), strlen($data), " bytes\n";
};

$write('assets/icon-32.png', png(render($src, 32)));
$write('assets/icon-192.png', png(render($src, 192)));
$write('assets/icon-maskable-512.png', png(render($src, 512, 0.8, BG)));
$write('apple-touch-icon.png', png(render($src, 180, 0.89, BG)));

// ICO: a directory of entries, each pointing at a PNG (supported by every current browser)
$images = [];
foreach ([16, 32, 48] as $size) $images[$size] = png(render($src, $size));
$ico    = pack('vvv', 0, 1, count($images));
$offset = 6 + 16 * count($images);
foreach ($images as $size => $data) {
    $ico    .= pack('CCCCvvVV', $size, $size, 0, 0, 1, 32, strlen($data), $offset);
    $offset += strlen($data);
}
$write('favicon.ico', $ico . implode('', $images));
