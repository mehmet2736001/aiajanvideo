import { loadFont as loadCinzel } from '@remotion/google-fonts/Cinzel';
import { loadFont as loadCormorant } from '@remotion/google-fonts/CormorantGaramond';

export type LoadedFontHandle = {
  fontFamily: string;
  waitUntilDone?: () => Promise<void>;
};

export const OFFLINE_SERIF_FALLBACK = "Georgia, 'Times New Roman', serif";
export const OFFLINE_SANS_FALLBACK = "'Segoe UI', Roboto, Arial, sans-serif";
export const ZAKIRUN_ARABIC_FONT =
  "'Zakirun', 'Zakirun-Regular', 'Amiri', 'Traditional Arabic', Georgia, serif";
export const OFFLINE_ARABIC_FALLBACK = ZAKIRUN_ARABIC_FONT;

/**
 * Çevrimdışı ortamda veya `FontFace` API yokluğunda `delayRender` kilitlenmesini önler;
 * ağ erişimi varsa Google Fonts alt kümesini güvenle yükler ve promise reddi sızdırmaz.
 */
export function loadGoogleFontSafe(
  loader: () => LoadedFontHandle,
  fallbackFamily: string,
): string {
  const isOffline = typeof navigator !== 'undefined' && navigator.onLine === false;
  if (isOffline || typeof FontFace === 'undefined') {
    return fallbackFamily;
  }
  try {
    const loaded = loader();
    loaded.waitUntilDone?.().catch(() => undefined);
    return loaded.fontFamily || fallbackFamily;
  } catch {
    return fallbackFamily;
  }
}

export function buildFontFamilyChain(
  families: readonly string[],
  fallbackChain: string,
): string {
  const seen = new Set<string>();
  const clean: string[] = [];
  for (const raw of families) {
    const trimmed = raw.trim();
    if (!trimmed || seen.has(trimmed)) continue;
    seen.add(trimmed);
    clean.push(trimmed);
  }
  const suffix = fallbackChain.trim();
  return suffix ? [...clean, suffix].join(', ') : clean.join(', ');
}

// Fontlar render sırasında bir kez yüklenir. Cinzel'de bulunmayan Türkçe harfler için
// Cormorant Garamond yedek olarak zincire eklenir (glif bazında devreye girer).
const cinzelFamily = loadGoogleFontSafe(
  () =>
    loadCinzel("normal", {
      weights: ["600", "700", "800"],
      subsets: ["latin", "latin-ext"],
    }),
  "Cinzel",
);
const cormorantFamily = loadGoogleFontSafe(
  () =>
    loadCormorant("normal", {
      weights: ["300", "400", "500", "600", "700"],
      subsets: ["latin", "latin-ext"],
    }),
  "Cormorant Garamond",
);

const cormorantItalicFamily = loadGoogleFontSafe(
  () =>
    loadCormorant("italic", {
      weights: ["400", "500"],
      subsets: ["latin", "latin-ext"],
    }),
  "Cormorant Garamond",
);

export const SERIF = buildFontFamilyChain(
  [cinzelFamily, cormorantFamily],
  OFFLINE_SERIF_FALLBACK,
);

/** Müze kalitesinde zarif ince/orta editoryal serif (Veri-Sanat & Âyet Meâli için). */
export const EDITORIAL_SERIF = buildFontFamilyChain(
  [cormorantFamily, cormorantItalicFamily],
  OFFLINE_SERIF_FALLBACK,
);
