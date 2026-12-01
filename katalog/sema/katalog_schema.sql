-- ============================================================================
-- NEXUS Akıllı Medya & Sinema Katalog Veritabanı Şeması (SQLite + FTS5)
-- Sürüm: 1.0 (K-01)
-- Kapsam: 478 Arkaplan + 150 Animasyon + 75 Tipografi + 36 Geçiş + 28 Parçacık
--         + 24 Kamera + 5 Üslup + 1.953 CC0 Ses Kütüphanesi + 114 Sûre/Âyet Köprüsü
-- Kurallar: %100 Hanefî Fıkhı (figürsüz) · Varsayılan Melodisiz (gurultu+tonal)
-- ============================================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS katalog_meta (
    anahtar TEXT PRIMARY KEY,
    deger TEXT NOT NULL,
    guncellendi TEXT NOT NULL
);

-- 1. Tüm Görsel, Tipografi, Kamera, Geçiş, Parçacık, Üslup ve Ses Varlıkları
CREATE TABLE IF NOT EXISTS varliklar (
    id TEXT PRIMARY KEY,
    tur TEXT NOT NULL CHECK (tur IN ('bg', 'anim', 'text', 'transition', 'particle', 'camera', 'style', 'sfx')),
    alt_tur TEXT NOT NULL DEFAULT '',
    kategori TEXT NOT NULL DEFAULT '',
    kategori_ad TEXT NOT NULL DEFAULT '',
    aile TEXT NOT NULL DEFAULT '',
    renderer_ailesi TEXT NOT NULL DEFAULT '',
    ad TEXT NOT NULL,
    aciklama TEXT NOT NULL DEFAULT '',
    dosya_yolu TEXT NOT NULL DEFAULT '',
    kaynak_kodu_yolu TEXT NOT NULL DEFAULT '',
    kalite_sinifi TEXT NOT NULL DEFAULT 'standart', -- flagship_faz2 | elmalili_6katman | cc0_sentez | standart
    hanefi_figursiz INTEGER NOT NULL DEFAULT 1,
    melodisiz_uygun INTEGER NOT NULL DEFAULT 1,
    zaman_dilimi TEXT NOT NULL DEFAULT '',
    renk_sicakligi REAL NOT NULL DEFAULT 0.0,
    meta_json TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_varliklar_tur ON varliklar(tur);
CREATE INDEX IF NOT EXISTS idx_varliklar_kategori ON varliklar(tur, kategori);
CREATE INDEX IF NOT EXISTS idx_varliklar_renderer ON varliklar(renderer_ailesi);
CREATE INDEX IF NOT EXISTS idx_varliklar_kalite ON varliklar(tur, kalite_sinifi);

-- 2. 1.953 CC0 Ses Kütüphanesi Teknik & Miksaj Detayları
CREATE TABLE IF NOT EXISTS ses_detaylari (
    varlik_id TEXT PRIMARY KEY REFERENCES varliklar(id) ON DELETE CASCADE,
    sure_sn REAL NOT NULL DEFAULT 0.0,
    ornek_hizi_hz INTEGER NOT NULL DEFAULT 44100,
    kanal_sayisi INTEGER NOT NULL DEFAULT 1,
    sure_sinifi TEXT NOT NULL DEFAULT '',
    parlaklik TEXT NOT NULL DEFAULT '',
    spektral_merkez_hz REAL NOT NULL DEFAULT 0.0,
    rms_db REAL NOT NULL DEFAULT -20.0,
    peak_db REAL NOT NULL DEFAULT -1.5,
    karakter TEXT NOT NULL DEFAULT '',
    kullanim TEXT NOT NULL DEFAULT '',
    video_turleri TEXT NOT NULL DEFAULT '',
    sahne_ani TEXT NOT NULL DEFAULT '',
    mood TEXT NOT NULL DEFAULT '',
    yogunluk_1_5 INTEGER NOT NULL DEFAULT 2,
    ses_tipi TEXT NOT NULL DEFAULT 'tonal' CHECK (ses_tipi IN ('gurultu', 'tonal', 'melodik')),
    dongu INTEGER NOT NULL DEFAULT 0,
    onerilen_seviye TEXT NOT NULL DEFAULT '',
    onerilen_fader_db REAL NOT NULL DEFAULT -18.0,
    kacin_kurallari TEXT NOT NULL DEFAULT '',
    birlikte_kullan TEXT NOT NULL DEFAULT '',
    lisans TEXT NOT NULL DEFAULT 'CC0-1.0'
);

CREATE INDEX IF NOT EXISTS idx_ses_tipi_dongu ON ses_detaylari(ses_tipi, dongu);
CREATE INDEX IF NOT EXISTS idx_ses_sahne_ani ON ses_detaylari(sahne_ani);
CREATE INDEX IF NOT EXISTS idx_ses_yogunluk ON ses_detaylari(yogunluk_1_5);

-- 3. Kanonik Etiket Sözlüğü ve Çoktan-Çoğa Varlık-Etiket Grafiği
CREATE TABLE IF NOT EXISTS etiketler (
    etiket TEXT PRIMARY KEY,
    grup TEXT NOT NULL DEFAULT 'genel',
    aciklama TEXT NOT NULL DEFAULT '',
    es_anlamlar TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS varlik_etiketleri (
    varlik_id TEXT NOT NULL REFERENCES varliklar(id) ON DELETE CASCADE,
    etiket TEXT NOT NULL,
    agirlik REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (varlik_id, etiket)
);

CREATE INDEX IF NOT EXISTS idx_varlik_etiketleri_etk ON varlik_etiketleri(etiket, agirlik DESC);

-- 4. 114 Sûre ve Önemli Âyet/Siyer Temaları → Öncelikli Görsel & 3-Katman Ses Eşleşmeleri
CREATE TABLE IF NOT EXISTS sure_ayet_eslesmeleri (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sure_no INTEGER NOT NULL,
    ayet_no INTEGER, -- NULL ise tüm sûre için genel tema eşleşmesi
    sure_adi TEXT NOT NULL DEFAULT '',
    tema_ozeti TEXT NOT NULL DEFAULT '',
    oncelikli_bg_ids TEXT NOT NULL DEFAULT '[]',       -- JSON dizi
    oncelikli_sfx_zemin TEXT NOT NULL DEFAULT '[]',    -- JSON dizi (dongu=1)
    oncelikli_sfx_gecis TEXT NOT NULL DEFAULT '[]',    -- JSON dizi
    oncelikli_sfx_vurgu TEXT NOT NULL DEFAULT '[]',    -- JSON dizi
    yasakli_etiketler TEXT NOT NULL DEFAULT '[]',      -- JSON dizi
    notlar TEXT NOT NULL DEFAULT ''
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_sure_ayet_uniq ON sure_ayet_eslesmeleri(sure_no, IFNULL(ayet_no, -1));

-- 5. Makine Tarafından Okunabilen Üretim & Güvenlik Kuralları
CREATE TABLE IF NOT EXISTS kurallar (
    kod TEXT PRIMARY KEY,
    kategori TEXT NOT NULL,
    oncelik INTEGER NOT NULL DEFAULT 100,
    zorunlu INTEGER NOT NULL DEFAULT 1,
    aciklama TEXT NOT NULL,
    parametre_json TEXT NOT NULL DEFAULT '{}'
);

-- 6. Varlıklar Arası Uyumlu Eşleşme / Birlikte Kullanım Grafiği
CREATE TABLE IF NOT EXISTS varlik_iliskileri (
    kaynak_id TEXT NOT NULL REFERENCES varliklar(id) ON DELETE CASCADE,
    hedef_id TEXT NOT NULL REFERENCES varliklar(id) ON DELETE CASCADE,
    iliski_turu TEXT NOT NULL DEFAULT 'birlikte_kullan', -- birlikte_kullan | ayni_aile | kacin
    agirlik REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (kaynak_id, hedef_id, iliski_turu)
);

-- 7. SQLite FTS5 Tam-Metin Arama Sanal Tablosu (Türkçe diyakritik + ASCII normalize destekli)
CREATE VIRTUAL TABLE IF NOT EXISTS varliklar_fts USING fts5(
    varlik_id UNINDEXED,
    tur UNINDEXED,
    kategori,
    ad,
    aciklama,
    etiketler_metni,
    kullanim_ve_mood,
    arama_metni_norm,
    tokenize = 'unicode61 remove_diacritics 2'
);
