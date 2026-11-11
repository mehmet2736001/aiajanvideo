#!/usr/bin/env python3
"""
Veo 3 AI Video Üretici & API Key Havuzu İstemcisi
136 adet Gemini API anahtarını havuz olarak yönetir; 429 quota aşımında otomatik olarak
bir sonraki anahtara geçer. 10'ar saniyelik 9:16 dikey sinematik videolar üretir.
"""

import argparse
import json
import os
import sys
import time
from typing import List, Optional

try:
    from google import genai
    from google.genai import types, errors
except ImportError:
    print("HATA: google-genai kütüphanesi kurulu değil. `pip install -U google-genai` çalıştırın.")
    sys.exit(1)


BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
KEYS_FILE = os.path.join(BASE_DIR, "api_keys.json")

VEO_MODELS = [
    "veo-3.1-generate-preview",
    "veo-3.0-generate-001",
    "veo-2.0-generate-001",
    "gemini-omni-1.2-flash",
]


class KeyPoolManager:
    """136'lık API anahtarı havuzunu yükler ve rotasyonla yönetir."""

    def __init__(self, keys_file: str = KEYS_FILE):
        self.keys_file = keys_file
        self.keys = self._load_keys()
        self.current_idx = 0
        self.failed_keys = set()

    def _load_keys(self) -> List[str]:
        if os.path.exists(self.keys_file):
            try:
                with open(self.keys_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    keys = data.get("keys", [])
                    if isinstance(keys, list) and len(keys) > 0:
                        return keys
            except Exception as e:
                print(f"[KeyPool] api_keys.json okunamadı: {e}")

        # Ortam değişkeni kontrolü
        env_keys = os.environ.get("GEMINI_API_KEYS", "") or os.environ.get("GEMINI_API_KEY", "")
        if env_keys:
            return [k.strip() for k in env_keys.split(",") if k.strip()]

        raise RuntimeError("Hiçbir API anahtarı bulunamadı! api_keys.json dosyasını kontrol edin.")

    def get_client(self) -> tuple[genai.Client, str, int]:
        """Sıradaki geçerli anahtarla bir genai.Client döndürür."""
        if not self.keys:
            raise RuntimeError("Anahtar havuzu boş!")

        total = len(self.keys)
        for _ in range(total):
            idx = self.current_idx % total
            key = self.keys[idx]
            self.current_idx = (idx + 1) % total

            if key not in self.failed_keys:
                client = genai.Client(api_key=key)
                return client, key, idx

        # Tüm anahtarlar denendi ama başarısız olduysa havuzu sıfırla
        print("[KeyPool] Tüm anahtarlar denendi, havuz sıfırlanıyor...")
        self.failed_keys.clear()
        idx = self.current_idx % total
        key = self.keys[idx]
        return genai.Client(api_key=key), key, idx

    def mark_failed(self, key: str, reason: str = "Quota"):
        self.failed_keys.add(key)
        masked = key[:6] + "..." + key[-4:] if len(key) > 10 else "***"
        print(f"[KeyPool] Anahtar {masked} başarısız işaretlendi ({reason}). Kalan aktif anahtarlar: {len(self.keys) - len(self.failed_keys)}/{len(self.keys)}")


def generate_veo_video(
    prompt: str,
    output_path: str,
    duration_seconds: int = 10,
    aspect_ratio: str = "9:16",
    image_path: Optional[str] = None,
    preferred_model: Optional[str] = None,
    max_retries: int = 15,
) -> str:
    """
    Veo 3 ile 10 saniyelik video üretir.
    API key havuzunu kullanarak 429 hatalarında otomatik failover yapar.
    """
    pool = KeyPoolManager()
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    models_to_try = [preferred_model] if preferred_model else VEO_MODELS

    attempts = 0
    while attempts < max_retries:
        attempts += 1
        client, key, idx = pool.get_client()
        masked_key = key[:6] + "..." + key[-4:] if len(key) > 10 else "***"

        for model_name in models_to_try:
            if not model_name:
                continue

            print(f"\n[Veo] Model: {model_name} | Anahtar #{idx+1} ({masked_key}) | Süre: {duration_seconds}s | En-Boy: {aspect_ratio}")
            print(f"[Veo] Prompt: {prompt[:80]}...")

            try:
                # 1. Kaynak oluştur (Text veya Image-to-Video)
                source_args = {"prompt": prompt}
                if image_path and os.path.exists(image_path):
                    print(f"[Veo] Başlangıç karesi ekleniyor: {image_path}")
                    source_args["image"] = types.Image.from_file(location=image_path)

                source = types.GenerateVideosSource(**source_args)

                # 2. Konfigürasyon (10 saniye dikey sinema)
                config = types.GenerateVideosConfig(
                    number_of_videos=1,
                    duration_seconds=duration_seconds,
                    aspect_ratio=aspect_ratio,
                    enhance_prompt=True,
                )

                # 3. Operasyonu başlat
                operation = client.models.generate_videos(
                    model=model_name,
                    source=source,
                    config=config,
                )
                print(f"[Veo] Operasyon başlatıldı: {operation.name}")

                # 4. Operasyonu bekle (polling)
                poll_count = 0
                while not operation.done:
                    time.sleep(10)
                    poll_count += 1
                    operation = client.operations.get(operation)
                    sys.stdout.write(f"\r[Veo] Üretim sürüyor... ({poll_count * 10} sn)")
                    sys.stdout.flush()

                print("\n[Veo] Üretim tamamlandı!")

                # 5. Videoyu kaydet
                if operation.response and operation.response.generated_videos:
                    video_obj = operation.response.generated_videos[0].video
                    with open(output_path, "wb") as vf:
                        vf.write(video_obj.video_bytes if hasattr(video_obj, "video_bytes") else video_obj.data)

                    size_mb = os.path.getsize(output_path) / (1024 * 1024)
                    print(f"[Veo] ✓ Video başarıyla kaydedildi: {output_path} ({size_mb:.2f} MB)")
                    return output_path
                else:
                    raise RuntimeError("Operasyon bitti ama video çıktısı bulunamadı.")

            except errors.ClientError as ce:
                err_str = str(ce)
                if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    print(f"[Veo] ⚠️ 429 Kota Sınırı: Anahtar #{idx+1} değiştiriliyor...")
                    pool.mark_failed(key, "429 Quota")
                    break  # Bir sonraki anahtara geç
                elif "404" in err_str or "NOT_FOUND" in err_str:
                    print(f"[Veo] ⚠️ {model_name} bu anahtar/bölge için aktif değil, sıradaki model deneniyor...")
                    continue
                else:
                    print(f"[Veo] Hata ({model_name}): {ce}")
                    continue

            except Exception as e:
                print(f"[Veo] Beklenmeyen hata: {e}")
                if "429" in str(e) or "quota" in str(e).lower():
                    pool.mark_failed(key, "429 Quota")
                    break
                continue

    raise RuntimeError(f"Veo video üretimi {max_retries} deneme sonrasında tamamlanamadı.")


def main():
    parser = argparse.ArgumentParser(description="Veo 3 10-saniyelik video üretici (API Key Havuzu destekli)")
    parser.add_argument("--prompt", type=str, required=True, help="Sahne prompt metni")
    parser.add_argument("--output", type=str, required=True, help="Çıktı mp4 dosya yolu")
    parser.add_argument("--duration", type=int, default=10, help="Süre (varsayılan: 10 saniye)")
    parser.add_argument("--aspect-ratio", type=str, default="9:16", help="En-boy oranı (9:16 veya 16:9)")
    parser.add_argument("--image", type=str, default=None, help="Başlangıç görseli yolu (isteğe bağlı)")
    parser.add_argument("--model", type=str, default=None, help="Öncelikli model adı")

    args = parser.parse_args()
    generate_veo_video(
        prompt=args.prompt,
        output_path=args.output,
        duration_seconds=args.duration,
        aspect_ratio=args.aspect_ratio,
        image_path=args.image,
        preferred_model=args.model,
    )


if __name__ == "__main__":
    main()
