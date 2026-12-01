import os
import subprocess
from typing import TYPE_CHECKING, Dict, List

if TYPE_CHECKING:
    import numpy as np

TILE_COLS, TILE_ROWS = 8, 6
TILE_COUNT = TILE_COLS * TILE_ROWS


def evaluate_tiles(tiles: List["np.ndarray"]) -> Dict:
    """Gri tonlamalı karelerden (np.ndarray) puan ve notlar üretir. Saf fonksiyon, test edilebilir.

    Kriterler:
      - Boş/siyah kare oranı (ilk kare hariç; fade-in normal kabul edilir)
      - Ardışık kare benzerliği (donmuş/tekrarlayan görüntü)
      - Kare başına kontrast (yazı okunabilirliği için gerekli parlaklık aralığı)
      - Son karenin dolu olması (erken kesilme)
    """
    import numpy as np

    valid_tiles = [t for t in (tiles or []) if t is not None and getattr(t, "size", 0) > 0]
    score, notes = 100, []
    n = len(valid_tiles)
    if n == 0:
        return {"score": 0, "notes": ["Hiç kare çıkarılamadı."]}

    means = [float(t.mean()) for t in valid_tiles]
    stds = [float(t.std()) for t in valid_tiles]
    sub_means: List[float] = []
    sub_stds: List[float] = []
    for t in valid_tiles:
        h = t.shape[0] if t.ndim >= 1 else 0
        band = t[int(h * 0.65) :, ...] if h >= 4 else t
        sub_means.append(float(band.mean()))
        sub_stds.append(float(band.std()))

    blank = [i for i in range(1, n) if means[i] < 5.0]
    if blank:
        pen = min(30, 4 * len(blank))
        score -= pen
        notes.append(f"{len(blank)} karede içerik yok (siyah): {blank[:6]}")

    flat = [i for i in range(n) if stds[i] < 6.0 and means[i] >= 5.0]
    if len(flat) > n * 0.25:
        score -= 10
        notes.append(f"{len(flat)} kare düz/kontrastsız görünüyor.")

    frozen = 0
    motion_diffs: List[float] = []
    for a, b in zip(valid_tiles, valid_tiles[1:]):
        if a.shape == b.shape:
            diff = float(np.abs(a.astype(np.int16) - b.astype(np.int16)).mean())
            motion_diffs.append(diff)
            if diff < 0.8:
                frozen += 1
    if frozen > n * 0.35:
        score -= 12
        notes.append(f"Ardışık {frozen} kare neredeyse aynı: hareket yetersiz olabilir.")

    overexposed = [i for i in range(n) if means[i] > 242.0]
    if len(overexposed) > max(2, int(n * 0.12)):
        score -= 8
        notes.append(f"{len(overexposed)} kare aşırı parlak (patlak ışık): alt yazı kontrastı düşebilir.")

    underlit = [i for i in range(1, n) if 5.0 <= means[i] < 12.0]
    if len(underlit) > n * 0.30:
        score -= 7
        notes.append(f"{len(underlit)} kare aşırı karanlık (ortalama<12): sahne aydınlatma katmanı zayıf.")

    brightness_arc = round(max(means) - min(means), 2)
    if n >= 12 and brightness_arc < 3.5:
        score -= 6
        notes.append(f"Görsel ışık yayı düz ({brightness_arc}): 3-perdeli sinematik ışık değişimi yetersiz.")

    if means[-1] < 5.0:
        score -= 15
        notes.append("Son kare boş: video erken kesilmiş olabilir.")

    if n < TILE_COUNT * 0.8:
        score -= 10
        notes.append(f"Pano eksik: {n}/{TILE_COUNT} kare.")

    final_score = max(40, score)
    avg_mean = round(sum(means) / n, 2)
    avg_std = round(sum(stds) / n, 2)
    avg_motion = round(sum(motion_diffs) / max(1, len(motion_diffs)), 2)
    grade = "SİNEMA USTASI" if final_score >= 95 and avg_std >= 18.0 and avg_motion >= 3.0 and brightness_arc >= 6.0 else (
        "YÜKSEK KALİTE" if final_score >= 85 else ("ORTA" if final_score >= 70 else "DÜZELTME GEREKLİ")
    )

    if not notes:
        notes.append("Kareler dolu, kontrast, ışık yayı ve hareket yeterli.")
    return {
        "score": final_score,
        "notes": notes,
        "metrics": {
            "mean_brightness": avg_mean,
            "mean_contrast": avg_std,
            "motion_index": avg_motion,
            "brightness_arc": brightness_arc,
            "blank_frames": len(blank),
            "underlit_frames": len(underlit),
            "frozen_pairs": frozen,
            "overexposed_frames": len(overexposed),
            "subtitle_band_mean": round(sum(sub_means) / n, 2),
            "subtitle_band_std": round(sum(sub_stds) / n, 2),
            "dark_ratio": round(len(underlit) / float(n), 3),
            "bright_ratio": round(len(overexposed) / float(n), 3),
            "cinematic_grade": grade,
        },
    }


def evaluate_pano_image(pano_path: str) -> Dict:
    """Mevcut 8x6 görsel pano JPG/PNG dosyasını doğrudan okuyup sinematik kalite puanı çıkarır."""
    try:
        import numpy as np
        from PIL import Image
    except ImportError as e:
        return {"status": "error", "message": f"Pillow/numpy eksik: {e}"}

    if not pano_path or not os.path.exists(pano_path):
        return {"status": "error", "message": f"Pano görseli bulunamadı: {pano_path}"}

    with Image.open(pano_path) as raw_im:
        im = raw_im.convert("L")
    w, h = im.size
    tw, th = w // TILE_COLS, h // TILE_ROWS
    if tw <= 0 or th <= 0:
        return {"status": "error", "message": f"Geçersiz pano boyutu: {w}x{h}"}
    arr = np.array(im)
    tiles = []
    for r in range(TILE_ROWS):
        for c in range(TILE_COLS):
            tiles.append(arr[r * th:(r + 1) * th, c * tw:(c + 1) * tw])

    # fps yuvarlaması nedeniyle sondaki kareler boş kalabilir: tamamen siyah kuyruk karelerini at
    while tiles and float(tiles[-1].max()) == 0.0 and len(tiles) > 1:
        tiles.pop()

    res = evaluate_tiles(tiles)
    res.update({
        "status": "success",
        "pano_path": pano_path,
        "resolution": f"{w}x{h}",
        "file_size_bytes": os.path.getsize(pano_path),
        "frames_checked": len(tiles),
    })
    return res


def generate_and_evaluate_pano(video_path: str, output_pano_path: str, duration: float) -> Dict:
    """FFmpeg ile 8x6'lık 48 karelik pano üretir ve karelerini değerlendirir.

    Hata durumunda {"status": "error", ...} döner; çağıran taraf bunu başarı saymamalıdır.
    """
    fps_sample = TILE_COUNT / max(1.0, float(duration or 5.0))
    cmd = [
        "ffmpeg", "-y", "-i", video_path,
        "-vf", f"fps={fps_sample:.5f},scale=240:-2,tile={TILE_COLS}x{TILE_ROWS}",
        "-frames:v", "1", output_pano_path,
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True, timeout=300)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        return {"status": "error", "message": f"Pano üretilemedi: {e}"}

    if not os.path.exists(output_pano_path):
        return {"status": "error", "message": "Pano görseli oluşturulamadı."}

    return evaluate_pano_image(output_pano_path)
