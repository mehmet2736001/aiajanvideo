#!/usr/bin/env python3
"""
Veo 3 Çok Sahnelik Film Üretim & Ses Senkronizasyon Hattı
- 136'lık API key havuzuyla Veo 3'ten 10'ar saniyelik klipler üretir.
- Orijinal Turso Derviş 114 Hz ses motoruyla seslendirir.
- FFmpeg ile ses + video + Whisper altyazıyı birleştirir.
"""

import argparse
import json
import os
import subprocess
import sys
from typing import List, Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from core.voice_pipeline import synthesize_and_align
from veo_pool_client import generate_veo_video


def build_veo_prompt_for_line(line: str, scene_idx: int, total_scenes: int, character_style: str = "3d_clay") -> str:
    """Metne ve sahne indeksine göre sinematik 10-saniyelik Veo promptu oluşturur."""
    l = line.lower()
    
    # Kalabalık mı tekil mi?
    is_crowd = any(k in l for k in ["kalabalık", "insanlar", "sokak", "şehir", "dünya", "telaş", "koşuştur"])
    
    if character_style == "3d_clay":
        char_desc = (
            "A bustling street filled with dozens of stylized smooth white vinyl clay humanoid characters walking in opposite directions"
            if is_crowd
            else "A single lone smooth white vinyl clay humanoid character with expressive eyes and eyebrows"
        )
        style_desc = "high-end 3D claymation stop-motion cinema, smooth vinyl material, authentic contact shadows, soft rim lighting, photorealistic clay textures"
    else:
        char_desc = "cinematic photorealistic visuals"
        style_desc = "award-winning cinematography, atmospheric lighting, 35mm lens, 9:16 vertical cinema"

    return (
        f"A cinematic 10-second vertical video (9:16 aspect ratio): {char_desc}. "
        f"Atmosphere and story context: '{line}'. "
        f"Visual style: {style_desc}. Smooth camera motion, dramatic volumetric light, rich depth of field."
    )


def mux_videos_with_audio(video_clips: List[str], audio_file: str, output_file: str) -> str:
    """Video kliplerini ardışık bağlar ve Turso ses dosyasını ffmpeg ile miksler."""
    os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)
    
    # Geçici concat listesi
    concat_list_file = os.path.join(os.path.dirname(output_file), "concat_list.txt")
    with open(concat_list_file, "w", encoding="utf-8") as f:
        for clip in video_clips:
            # ffmpeg concat dosyasında ters eğik çizgi kaçışı
            safe_clip = os.path.abspath(clip).replace("\\", "/")
            f.write(f"file '{safe_clip}'\n")

    print(f"\n[FFmpeg] {len(video_clips)} klip birleştiriliyor ve Turso sesi ekleniyor...")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", concat_list_file,
        "-i", audio_file,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        output_file
    ]

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print("[FFmpeg Hata]:", res.stderr[-500:])
        raise RuntimeError("FFmpeg video ve ses birleştirme başarısız oldu.")

    # Temizlik
    if os.path.exists(concat_list_file):
        os.remove(concat_list_file)

    print(f"[FFmpeg] ✓ Nihai film hazır: {output_file} ({os.path.getsize(output_file) / (1024*1024):.2f} MB)")
    return output_file


def produce_veo_film(
    slug: str,
    title: str,
    lines: List[str],
    voice_id: str = "0001",
    output_dir: Optional[str] = None,
) -> dict:
    """Veo 3 ve Turso Derviş ses motoruyla tam tefekkür filmi üretir."""
    if not output_dir:
        output_dir = os.path.join(BASE_DIR, "out", slug)
    os.makedirs(output_dir, exist_ok=True)

    print(f"\n========================================================")
    print(f"🎬 VEO 3 FILM PRODÜKSİYONU: {title} ({slug})")
    print(f"   Toplam Sahne: {len(lines)} (Her biri 10 sn)")
    print(f"========================================================")

    # 1. Turso Derviş Seslendirmesi
    print("\n[1/3] Turso Derviş Seslendirmesi ve Whisper Hizalama...")
    voice_res = synthesize_and_align(lines, output_dir, voice_id=voice_id)
    audio_path = voice_res["audio_path"]
    duration = voice_res["duration_seconds"]
    print(f"   ✓ Seslendirme tamamlandı: {duration:.2f} sn ({voice_res['word_count']} kelime)")

    # 2. Veo 3 Video Klipleri (10'ar sn)
    print(f"\n[2/3] Veo 3 ile 10'ar Saniyelik Video Klipleri Üretiliyor...")
    video_clips = []
    for i, line in enumerate(lines):
        clip_path = os.path.join(output_dir, f"veo_scene_{i+1:02d}.mp4")
        prompt = build_veo_prompt_for_line(line, i, len(lines))
        print(f"\n--- Sahne {i+1}/{len(lines)} (10 sn) ---")
        
        # Eğer klip zaten varsa yeniden üretme (cache)
        if os.path.exists(clip_path) and os.path.getsize(clip_path) > 10000:
            print(f"   (Önbellekten kullanılıyor: {clip_path})")
            video_clips.append(clip_path)
            continue

        try:
            generate_veo_video(
                prompt=prompt,
                output_path=clip_path,
                duration_seconds=10,
                aspect_ratio="9:16",
            )
            video_clips.append(clip_path)
        except Exception as e:
            print(f"   ⚠️ Sahne {i+1} üretilemedi: {e}")

    if not video_clips:
        raise RuntimeError("Hiçbir Veo video klibi üretilemedi.")

    # 3. FFmpeg ile Birleştirme
    print("\n[3/3] Video Klipleri ve Turso Sesi Birleştiriliyor...")
    final_mp4 = os.path.join(output_dir, f"{slug}.mp4")
    mux_videos_with_audio(video_clips, audio_path, final_mp4)

    return {
        "status": "success",
        "slug": slug,
        "title": title,
        "video_path": final_mp4,
        "audio_path": audio_path,
        "scenes_count": len(video_clips),
    }


def main():
    parser = argparse.ArgumentParser(description="Veo 3 Film Üretim Hattı")
    parser.add_argument("--slug", type=str, required=True, help="Proje slug adı")
    parser.add_argument("--title", type=str, required=True, help="Video başlığı")
    parser.add_argument("--voice", type=str, default="0001", help="Turso ses ID'si (varsayılan: 0001 Derviş)")
    parser.add_argument("--lines", nargs="+", required=True, help="Sahne metinleri dizisi")

    args = parser.parse_args()
    produce_veo_film(
        slug=args.slug,
        title=args.title,
        lines=args.lines,
        voice_id=args.voice,
    )


if __name__ == "__main__":
    main()
