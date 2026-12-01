# 06 — TESLİM PROTOKOLÜ: Temiz ZIP Paketleme & Dış AI Devri

> **Amaç:** Bu klasörü başka bir yapay zekâ ajanına ZIP hâlinde verirken paketin hafif, gizli anahtarlardan tamamen arındırılmış ve ajanın tek başına video üretip geliştirebileceği kadar tam olmasını sağlamak.

---

## 1. ZIP Paketine Mutlaka Dahil Edilecekler
- [`00_ONCE_BUNU_OKU.md`](../00_ONCE_BUNU_OKU.md) (Anasayfa) + [`AGENTS.md`](../AGENTS.md), [`CLAUDE.md`](../CLAUDE.md), [`GEMINI.md`](../GEMINI.md), [`README.md`](../README.md)
- Tüm [`yol_haritasi/`](.) klasörü (Anayasa, Kanunlar, Yönetmelikler + [`ornek_yapilandirma/`](ornek_yapilandirma/))
- `core/`, `web/`, `src/`, `katalog/`, `brain/` (yalnızca `studio_rules.json`, `agents/`, `agent_system_prompt.txt`, `katalog_master_plan.json` — sohbet arşivleri hariç), `public/` (yalnızca `fonts/`, `sfx/`, `assets/`), `skills/`, `.agents/skills/`, `tests/`
- `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `package.json`, `package-lock.json`, `tsconfig.json`, `BASLAT.bat`

## 2. ZIP Paketinden Hariç Tutulacaklar (ASLA Eklenmez)
1. **Gizli Anahtarlar & Tokenlar:** `api_keys.json`, `turso_credentials.json`, `data/turso_quran_secret.json`, `.env*`, `*.pem`, `*.key`
2. **Ağır Önbellekler & Önceki Çalışmalar:** `cache/` içeriği (`cache/projeler/*`, `cache/arsiv/*`, `cache/test_ciktilari/*`, `cache/uploads/*`, `cache/tooling/*` — yalnızca boş klasör iskeleti `.gitkeep` bırakılır)
3. **Bağımlılık Klasörleri & Arka Plan:** `node_modules/`, `.venv/`, `venv/`, `__pycache__/`, `brain/chat_archives/`, `brain/director_chat_history.json`

---

## 3. Yeni Ortamda Kurulum & Örnek Yapılandırma Dosyaları

Dış makine veya yeni ajan paketi açtığında şablonları [`yol_haritasi/ornek_yapilandirma/`](ornek_yapilandirma/) içinden kopyalayıp veya ortam değişkeni tanımlayarak 2 dakikada ayağa kalkar:

| Bileşen | Şablon Konumu | Hedef Dosya veya Ortam Değişkeni |
|---|---|---|
| Cloudflare VoxAtelier TTS | `brain/user_settings.json` (`cloud_tts_url`) | Varsayılan `https://aiseslendirmeg-ncel.asliortabakan40.workers.dev` veya `VOXATELIER_API_URL` / `VOXATELIER_CLOUD_URL` (`POST /api/v1/automate-tts`) |
| Gemini API | `yol_haritasi/ornek_yapilandirma/api_keys.example.json` | Kök `api_keys.json` veya `GEMINI_API_KEYS` |
| Turso Ses | `yol_haritasi/ornek_yapilandirma/turso_credentials.example.json` | Kök `turso_credentials.json` |
| Turso Kur'ân DB | `yol_haritasi/ornek_yapilandirma/turso_quran_secret.example.json` | `data/turso_quran_secret.json` veya `QURAN_TURSO_URL` & `QURAN_TURSO_TOKEN` |
| Yerel Fihrist (Ops.) | `KURAN_FIHRIST_DB_PATH` | Yerel SQLite `kuran_master_fihrist_v2.db` yolu |
| Harici SFX (Ops.) | `NEXUS_SFX_SOURCE_DIR` | Projedeki yerleşik `katalog/veri/sfx_kutuphanesi/` |
| Çevrimdışı Bayraklar | `NEXUS_OFFLINE_QURAN=1`, `NEXUS_BLOCK_TTS_NETWORK=1` | Testler ve internetsiz doğrulama için |

Kurulum adımları:
```powershell
pip install -r requirements-dev.txt
npm install
python katalog/araclar/dogrula.py
python -m pytest -q
```
