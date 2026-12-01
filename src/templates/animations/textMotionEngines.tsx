import React from "react";
import { interpolate, spring } from "remotion";
import { clamp, finiteOr, withAlpha } from "./mathUtils";
import { ZAKIRUN_ARABIC_FONT } from "../../fonts";
import { AyetEndRosette } from "../../components/AyetEndRosette";

export const EXTRA_TEXT_ENGINES = [
  "ayet_gold_foil_tablet",
  "hadis_green_crescent_card",
  "quote_obsidian_engraving",
  "quote_stained_glass_frame",
  "calligraphy_ink_reveal",
  "carved_stone_chisel",
  "matrix_noor_decode",
  "telegraph_dispatch",
  "scroll_type_ribbon",
  "petal_drift_words",
  "horizon_rise_blur",
  "letter_spacing_breathe",
  "glass_prism_refract",
  "mirror_reflection_text",
  "halo_orbit_subtitle",
  "gold_shimmer_sweep",
  "scale_whisper_focus",
  "curtain_word_drop",
  "mist_unveil_serif",
  "chapter_roman_card",
  "magazine_pull_quote",
  "split_badge_ticker",
  "doc_footnote_slate",
  "illuminated_drop_cap",
  "arch_caption_plaque",
  "dual_accent_pill_bar",
  "staircase_verse_cascade",
  "pendulum_couplet",
  "centered_halo_stanza",
  "echo_shadow_couplet",
  "rising_breath_lines",
  "radial_insight_ring",
  "stat_callout_pillar",
  "cause_effect_bridge",
  "capcut_3d_flip",
  "capcut_slam_gold",
] as const;

export type ExtraTextEngineId = (typeof EXTRA_TEXT_ENGINES)[number];

export interface TextWordTiming {
  w: string;
  s: number;
  e: number;
  c?: number;
}

export interface ExtraTextRenderProps {
  engine: string;
  words: TextWordTiming[];
  activeWordIdx: number;
  sceneFrame: number;
  fps: number;
  palette: [string, string, string, string, string];
  sceneIndex: number;
  sceneCaption?: string;
  textSkillName?: string;
  arabicText?: string;
  ayahNo?: number;
  quoteSource?: string;
  quoteBadge?: string;
  quoteType?: "verse" | "hadith" | "hikmet" | null;
}

export interface SacredQuoteHeaderLabels {
  epigraphTitle: string;
  footerLabel: string;
}

export function formatSacredQuoteHeaders(params: {
  isHadith: boolean;
  quoteSource?: string;
  quoteBadge?: string;
  fallbackBadge: string;
  fallbackFooter?: string;
}): SacredQuoteHeaderLabels {
  const { isHadith, quoteSource, quoteBadge, fallbackBadge, fallbackFooter = "" } = params;
  const cleanBadge = (quoteBadge || fallbackBadge).replace(/✦|☾/g, "").trim();
  const cleanSource = (quoteSource || "").trim();
  if (!cleanSource) {
    return {
      epigraphTitle: cleanBadge,
      footerLabel: fallbackFooter,
    };
  }
  const upperSource = cleanSource.toLocaleUpperCase("tr-TR");
  const alreadyHasHadithPrefix =
    upperSource.includes("HADİS") || upperSource.includes("HADÎS");
  const epigraphTitle =
    isHadith && !alreadyHasHadithPrefix
      ? `HADÎS-İ ŞERÎF · ${cleanSource}`
      : cleanSource;
  const upperBadge = cleanBadge.toLocaleUpperCase("tr-TR");
  const footerLabel =
    cleanBadge &&
    cleanBadge !== epigraphTitle &&
    !(isHadith && (upperBadge.includes("HADİS") || upperBadge.includes("HADÎS")))
      ? cleanBadge
      : "";
  return { epigraphTitle, footerLabel };
}

const ROMAN_NUMERALS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"];

function chunkWords(words: TextWordTiming[], perLine: number): TextWordTiming[][] {
  if (!Array.isArray(words) || words.length === 0) return [];
  const step = Math.max(1, Math.floor(finiteOr(perLine, 1)));
  const rows: TextWordTiming[][] = [];
  for (let i = 0; i < words.length; i += step) {
    rows.push(words.slice(i, i + step));
  }
  return rows;
}

export function renderExtraTextEngine(props: ExtraTextRenderProps): React.ReactNode | null {
  const {
    engine,
    words: rawWords,
    activeWordIdx,
    sceneFrame: rawSceneFrame,
    fps: rawFps,
    palette,
    sceneIndex,
    sceneCaption,
    textSkillName,
    arabicText,
    ayahNo,
    quoteSource,
    quoteBadge,
    quoteType,
  } = props;

  if (!EXTRA_TEXT_ENGINES.includes(engine as ExtraTextEngineId)) {
    return null;
  }

  const fps = clamp(rawFps, 1, 120);
  const sceneFrame = Math.max(0, finiteOr(rawSceneFrame, 0));
  const words: TextWordTiming[] = Array.isArray(rawWords)
    ? rawWords.filter((w): w is TextWordTiming => Boolean(w && typeof w.w === "string"))
    : [];
  const cAccent = palette?.[3] || "#d4af37";
  const cGlow = palette?.[4] || "#fef3c7";
  const enter = spring({ frame: sceneFrame, fps, config: { damping: 16, stiffness: 95 } });
  const currentIdx = Math.max(0, Math.floor(finiteOr(activeWordIdx, 0)));
  const fullText = words.map((w) => w.w).join(" ");

  // --------------------------------------------------------------------------
  // 1B. KUTSAL PENCERE & KİTABE MOTORLARI — Yükseltme #138 + #164: Optik scrim + kademeli hat girişi & merkez mücevher çizgisi
  // --------------------------------------------------------------------------
  if (
    engine === "ayet_gold_foil_tablet" ||
    engine === "hadis_green_crescent_card" ||
    engine === "quote_obsidian_engraving" ||
    engine === "quote_stained_glass_frame"
  ) {
    const isCrescent = engine === "hadis_green_crescent_card" || quoteType === "hadith";
    const borderCol = isCrescent ? "#34d399" : cAccent;
    const { epigraphTitle: epigraph, footerLabel } = formatSacredQuoteHeaders({
      isHadith: isCrescent,
      quoteSource,
      quoteBadge,
      fallbackBadge: isCrescent ? "HADÎS-İ ŞERÎF" : arabicText ? "ÂYET-İ KERÎME" : "HİKMET",
    });
    const ruleGrow = Math.round(14 + enter * 68);
    const arabicLead = spring({ frame: Math.max(0, sceneFrame - 2), fps, config: { damping: 18, stiffness: 88 } });

    return (
      <div
        style={{
          position: "absolute",
          top: 560,
          left: 64,
          right: 64,
          opacity: enter,
          transform: `translateY(${Math.round((1 - enter) * 28)}px)`,
          background:
            "radial-gradient(ellipse at center, rgba(4, 8, 18, 0.56) 0%, rgba(4, 8, 18, 0.22) 60%, transparent 100%)",
          padding: "32px 26px",
          textAlign: "center",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 12,
            marginBottom: 22,
          }}
        >
          <div style={{ width: ruleGrow, height: 1, background: `linear-gradient(90deg, transparent, ${borderCol})` }} />
          <div style={{ width: 6, height: 6, transform: "rotate(45deg)", background: borderCol, opacity: 0.85 }} />
          <span
            style={{
              color: isCrescent ? "#6ee7b7" : "#fef3c7",
              fontSize: 18,
              fontWeight: 800,
              letterSpacing: 4,
              textShadow: "0 2px 14px rgba(0,0,0,0.96)",
            }}
          >
            {epigraph}
          </span>
          <div style={{ width: 6, height: 6, transform: "rotate(45deg)", background: borderCol, opacity: 0.85 }} />
          <div style={{ width: ruleGrow, height: 1, background: `linear-gradient(90deg, ${borderCol}, transparent)` }} />
        </div>

        {arabicText && (() => {
          const parsedFromSrc =
            quoteSource?.match(/:\s*(\d+)/)?.[1] ??
            quoteSource?.match(/(\d+)(?!.*\d)/)?.[1];
          const resolvedAyahNo = ayahNo ?? (parsedFromSrc ? Number(parsedFromSrc) : 1);
          const rosetteSize = arabicText.length > 260 ? 32 : arabicText.length > 120 ? 38 : 44;
          return (
            <div
              dir="rtl"
              style={{
                fontFamily: ZAKIRUN_ARABIC_FONT,
                fontSize:
                  arabicText.length > 380
                    ? 22
                    : arabicText.length > 260
                      ? 25
                      : arabicText.length > 140
                        ? 30
                        : arabicText.length > 80
                          ? 36
                          : 48,
                lineHeight: arabicText.length > 260 ? 1.42 : arabicText.length > 80 ? 1.52 : 1.65,
                maxWidth: "100%",
                overflowWrap: "anywhere",
                unicodeBidi: "plaintext",
                color: cGlow,
                opacity: arabicLead,
                transform: `translateY(${Math.round((1 - arabicLead) * 14)}px)`,
                marginBottom: 20,
                textShadow: `0 0 28px ${withAlpha(borderCol, 0.55)}, 0 4px 18px rgba(0,0,0,0.98)`,
              }}
            >
              {arabicText}{" "}
              <AyetEndRosette
                ayahNo={resolvedAyahNo}
                size={rosetteSize}
                color={cGlow}
                glowColor={withAlpha(borderCol, 0.55)}
                style={{ marginInlineStart: 8 }}
              />
            </div>
          );
        })()}

        <div
          style={{
            fontFamily: "'Merriweather', Georgia, serif",
            fontSize: 40,
            lineHeight: 1.56,
            fontWeight: 700,
            color: "#f8fafc",
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "8px 12px",
          }}
        >
          {words.map((w, idx) => {
            const isCur = idx === currentIdx;
            const isPast = idx < currentIdx;
            return (
              <span
                key={idx}
                style={{
                  color: isCur ? "#fef9c3" : isPast ? "#ffffff" : "rgba(226,232,240,0.52)",
                  borderBottom: isCur ? `2px solid ${borderCol}` : "2px solid transparent",
                  paddingBottom: 2,
                  textShadow: isCur
                    ? `0 0 24px ${borderCol}, 0 3px 16px rgba(0,0,0,0.98)`
                    : "0 3px 16px rgba(0,0,0,0.96)",
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>

        {footerLabel && (
          <div
            style={{
              marginTop: 22,
              color: withAlpha(cGlow, 0.88),
              fontSize: 19,
              fontWeight: 700,
              letterSpacing: 3,
              textShadow: "0 2px 14px rgba(0,0,0,0.96)",
            }}
          >
            — {footerLabel} —
          </div>
        )}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // 2B. DAKTİLO, HAT & YAZIM MOTORLARI (5 MOTOR) — Sinema Motoru Yükseltmesi #20: Alt 1/3 çerçevesiz, blur->net sinema yazımı
  // --------------------------------------------------------------------------
  if (
    engine === "calligraphy_ink_reveal" ||
    engine === "carved_stone_chisel" ||
    engine === "matrix_noor_decode" ||
    engine === "telegraph_dispatch" ||
    engine === "scroll_type_ribbon"
  ) {
    const isStone = engine === "carved_stone_chisel";
    const isDecode = engine === "matrix_noor_decode";
    const blockBlur = interpolate(enter, [0, 1], [5, 0]);
    const blockLift = interpolate(enter, [0, 1], [16, 0]);
    const adaptiveFont = words.length > 15 ? 35 : words.length > 10 ? 39 : 43;

    return (
      <div
        style={{
          position: "absolute",
          bottom: 300,
          left: 68,
          right: 116,
          opacity: enter,
          transform: `translateY(${blockLift.toFixed(1)}px)`,
          filter: blockBlur > 0.2 ? `blur(${blockBlur.toFixed(1)}px)` : "none",
          background: "transparent",
          border: "none",
          padding: "8px 10px",
          textAlign: "center",
        }}
      >
        {engine === "scroll_type_ribbon" && (
          <div
            style={{
              height: 1.5,
              width: `${Math.round(enter * 52)}%`,
              margin: "0 auto 16px",
              background: `linear-gradient(90deg, transparent, ${withAlpha(cAccent, 0.85)}, transparent)`,
            }}
          />
        )}
        <div
          style={{
            fontFamily: "'Merriweather', Georgia, serif",
            fontSize: adaptiveFont,
            lineHeight: 1.48,
            fontWeight: 700,
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "9px 13px",
          }}
        >
          {words.map((w, idx) => {
            const revealed = idx <= currentIdx;
            const isCurr = idx === currentIdx;
            const wordSpring = spring({ frame: Math.max(0, sceneFrame - idx * 3), fps, config: { damping: 14, stiffness: 110 } });
            return (
              <span
                key={idx}
                style={{
                  opacity: isDecode ? (revealed ? 1 : 0.68) : 0.68 + wordSpring * 0.32,
                  color: isCurr ? "#fef9c3" : revealed ? "#f8fafc" : "rgba(241,245,249,0.76)",
                  textShadow: isCurr
                    ? `0 0 26px ${withAlpha(cAccent, 0.85)}, 0 4px 18px rgba(0,0,0,0.98), 0 1px 4px rgba(0,0,0,1)`
                    : "0 4px 18px rgba(0,0,0,0.96), 0 1px 4px rgba(0,0,0,1)",
                  transform: `translateY(${isStone ? (1 - wordSpring) * 10 : 0}px)`,
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // 3B. ZARİF & SİNEMATİK MİNİMAL TİPOGRAFİ (10 MOTOR)
  // --------------------------------------------------------------------------
  if (
    engine === "petal_drift_words" ||
    engine === "horizon_rise_blur" ||
    engine === "letter_spacing_breathe" ||
    engine === "glass_prism_refract" ||
    engine === "mirror_reflection_text" ||
    engine === "halo_orbit_subtitle" ||
    engine === "gold_shimmer_sweep" ||
    engine === "scale_whisper_focus" ||
    engine === "curtain_word_drop" ||
    engine === "mist_unveil_serif"
  ) {
    const isCentered =
      engine === "letter_spacing_breathe" ||
      engine === "mirror_reflection_text" ||
      engine === "mist_unveil_serif";

    const shimmerPos = ((sceneFrame * 2.6) % 160) - 30;
    const kerningPx = engine === "letter_spacing_breathe" ? interpolate(enter, [0, 1], [8, 1.6]) : 0.4;
    const blockBlur = interpolate(enter, [0, 1], [6, 0]);
    const blockLift = interpolate(enter, [0, 1], [18, 0]);
    const adaptiveFont = words.length > 15 ? 36 : words.length > 10 ? 40 : 44;

    // Sinema Motoru Yükseltmesi #18: 10 ZARİF ekstra metin motoru çerçevesiz, blur->net sinema altyazısına dönüştürüldü
    return (
      <div
        style={{
          position: "absolute",
          bottom: isCentered ? 430 : 300,
          left: 68,
          right: 116,
          opacity: enter,
          transform: `translateY(${blockLift.toFixed(1)}px)`,
          filter: blockBlur > 0.2 ? `blur(${blockBlur.toFixed(1)}px)` : "none",
          textAlign: "center",
          background: isCentered
            ? "radial-gradient(ellipse at center, rgba(4, 8, 18, 0.58) 0%, rgba(4, 8, 18, 0.26) 60%, transparent 100%)"
            : "radial-gradient(ellipse at center, rgba(4, 8, 18, 0.38) 0%, rgba(4, 8, 18, 0.12) 64%, transparent 100%)",
          border: "none",
          padding: isCentered ? "22px 28px" : "14px 20px",
        }}
      >
        {(engine === "horizon_rise_blur" || engine === "glass_prism_refract") && (
          <div
            style={{
              height: 1.5,
              width: `${Math.round(enter * 54)}%`,
              margin: "0 auto 18px",
              background: `linear-gradient(90deg, transparent, ${withAlpha(cAccent, 0.85)}, ${withAlpha(cGlow, 0.9)}, transparent)`,
            }}
          />
        )}

        <div
          style={{
            fontFamily: "'Merriweather', Georgia, serif",
            fontSize: adaptiveFont,
            lineHeight: 1.48,
            fontWeight: 700,
            letterSpacing: kerningPx,
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: "9px 13px",
          }}
        >
          {words.map((w, idx) => {
            const isCurr = idx === currentIdx;
            const past = idx < currentIdx;
            const driftY =
              engine === "petal_drift_words"
                ? Math.sin(sceneFrame * 0.06 + idx) * 3.5
                : engine === "curtain_word_drop"
                ? (1 - spring({ frame: Math.max(0, sceneFrame - idx * 2), fps, config: { damping: 18 } })) * -18
                : 0;
            const sc = engine === "scale_whisper_focus" && isCurr ? 1.07 : isCurr ? 1.03 : 1.0;
            const blurVal =
              engine === "mist_unveil_serif" && !past && !isCurr ? 3.2 : 0;

            return (
              <span
                key={idx}
                style={{
                  display: "inline-block",
                  padding: "2px 4px",
                  color: isCurr
                    ? "#fef9c3"
                    : past
                    ? "#f8fafc"
                    : "rgba(226,232,240,0.42)",
                  transform: `translateY(${driftY.toFixed(1)}px) scale(${sc})`,
                  filter: blurVal ? `blur(${blurVal}px)` : "none",
                  textShadow: isCurr
                    ? `0 0 28px ${withAlpha(cAccent, 0.85)}, 0 4px 18px rgba(0,0,0,0.98), 0 1px 4px rgba(0,0,0,1)`
                    : "0 4px 18px rgba(0,0,0,0.96), 0 1px 4px rgba(0,0,0,1)",
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>

        {engine === "gold_shimmer_sweep" && (
          <div
            style={{
              marginTop: 14,
              height: 1.5,
              opacity: 0.72,
              width: "100%",
              background: `linear-gradient(90deg, transparent ${shimmerPos}%, ${withAlpha(cAccent, 0.7)} ${shimmerPos + 15}%, #ffffff ${shimmerPos + 20}%, ${withAlpha(cAccent, 0.7)} ${shimmerPos + 25}%, transparent ${shimmerPos + 40}%)`,
            }}
          />
        )}

        {engine === "mirror_reflection_text" && (
          <div
            style={{
              marginTop: 12,
              fontFamily: "'Merriweather', Georgia, serif",
              fontSize: 36,
              fontWeight: 700,
              color: withAlpha(cGlow, 0.22),
              transform: "scaleY(-0.68)",
              filter: "blur(2.2px)",
              maskImage: "linear-gradient(to bottom, rgba(0,0,0,0.6), transparent)",
            }}
          >
            {fullText}
          </div>
        )}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // 4B. BELGESEL, DERGİ & EDİTORYAL MOTORLAR (7 MOTOR) — Yükseltme #138: Kutusuz & hap-rozetsiz saf sinema tipografisi
  // --------------------------------------------------------------------------
  if (
    engine === "chapter_roman_card" ||
    engine === "magazine_pull_quote" ||
    engine === "split_badge_ticker" ||
    engine === "doc_footnote_slate" ||
    engine === "illuminated_drop_cap" ||
    engine === "arch_caption_plaque" ||
    engine === "dual_accent_pill_bar"
  ) {
    const roman = ROMAN_NUMERALS[sceneIndex % ROMAN_NUMERALS.length];
    const progressPct = Math.round(((currentIdx + 1) / Math.max(1, words.length)) * 100);
    const firstWord = words[0]?.w || "H";
    const firstChar = firstWord.slice(0, 1);
    const restFirst = firstWord.slice(1);
    const blockBlur = interpolate(enter, [0, 1], [5.5, 0]);
    const blockLift = interpolate(enter, [0, 1], [18, 0]);
    const adaptiveFont = words.length > 15 ? 35 : words.length > 10 ? 39 : 43;

    return (
      <div
        style={{
          position: "absolute",
          bottom: 300,
          left: 68,
          right: 116,
          opacity: enter,
          transform: `translateY(${blockLift.toFixed(1)}px)`,
          filter: blockBlur > 0.2 ? `blur(${blockBlur.toFixed(1)}px)` : "none",
          padding: "12px 18px",
          textAlign: "center",
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 12,
            marginBottom: 12,
            color: withAlpha(cGlow, 0.88),
            fontSize: 16,
            fontWeight: 700,
            letterSpacing: 3.5,
            textShadow: "0 2px 14px rgba(0,0,0,0.98)",
          }}
        >
          <span>
            {/* Yükseltme #165: 7 editoryal motorda CSS uppercase yerine Türkçe İ/I uyumlu toLocaleUpperCase("tr-TR") */}
            {(engine === "chapter_roman_card"
              ? `${roman} · ${sceneCaption || "TEFEKKÜR"}`
              : sceneCaption || textSkillName || "HİKMET & TEFEKKÜR"
            ).toLocaleUpperCase("tr-TR")}
          </span>
        </div>

        <div
          style={{
            fontFamily: "'Merriweather', Georgia, serif",
            fontSize: adaptiveFont,
            lineHeight: 1.48,
            fontWeight: 700,
            color: "#f8fafc",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "center",
            gap: "8px 12px",
          }}
        >
          {words.map((w, idx) => {
            const isCurr = idx === currentIdx;
            const past = idx < currentIdx;
            if (engine === "illuminated_drop_cap" && idx === 0) {
              return (
                <span key={idx} style={{ display: "inline-flex", alignItems: "baseline", gap: 2 }}>
                  <span
                    style={{
                      color: cGlow,
                      fontSize: Math.round(adaptiveFont * 1.32),
                      fontWeight: 900,
                      textShadow: `0 0 22px ${withAlpha(cAccent, 0.85)}, 0 4px 16px rgba(0,0,0,0.98)`,
                    }}
                  >
                    {firstChar}
                  </span>
                  <span
                    style={{
                      color: isCurr ? "#fef9c3" : "#f8fafc",
                      textShadow: "0 4px 18px rgba(0,0,0,0.98)",
                    }}
                  >
                    {restFirst}
                  </span>
                </span>
              );
            }
            return (
              <span
                key={idx}
                style={{
                  padding: "0 2px",
                  color: isCurr ? "#fef9c3" : past ? "#f8fafc" : "rgba(226,232,240,0.48)",
                  borderBottom: isCurr ? `2px solid ${withAlpha(cAccent, 0.9)}` : "2px solid transparent",
                  textShadow: isCurr
                    ? `0 0 26px ${withAlpha(cAccent, 0.85)}, 0 4px 18px rgba(0,0,0,0.98)`
                    : "0 4px 18px rgba(0,0,0,0.96), 0 1px 4px rgba(0,0,0,1)",
                }}
              >
                {w.w}
              </span>
            );
          })}
        </div>

        {engine === "split_badge_ticker" && (
          <div
            style={{
              margin: "16px auto 0",
              width: `${Math.max(12, Math.round(progressPct * 0.45))}%`,
              height: 1.5,
              background: `linear-gradient(90deg, transparent, ${cAccent}, transparent)`,
            }}
          />
        )}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // 5B. ŞİİRSEL & DİZE AKIŞI (5 MOTOR) — Sinema Motoru Yükseltmesi #19: Alt 1/3 çerçevesiz, blur->net sinematik dize akışı
  // --------------------------------------------------------------------------
  if (
    engine === "staircase_verse_cascade" ||
    engine === "pendulum_couplet" ||
    engine === "centered_halo_stanza" ||
    engine === "echo_shadow_couplet" ||
    engine === "rising_breath_lines"
  ) {
    const perRow = words.length > 12 ? 4 : 3;
    const lines = chunkWords(words, perRow);
    const activeLine = Math.floor(currentIdx / perRow);
    const blockBlur = interpolate(enter, [0, 1], [5, 0]);
    const blockLift = interpolate(enter, [0, 1], [16, 0]);
    const activeSize = lines.length >= 4 ? 38 : 42;
    const idleSize = lines.length >= 4 ? 33 : 36;

    return (
      <div
        style={{
          position: "absolute",
          bottom: 300,
          left: 68,
          right: 116,
          opacity: enter,
          transform: `translateY(${blockLift.toFixed(1)}px)`,
          filter: blockBlur > 0.2 ? `blur(${blockBlur.toFixed(1)}px)` : "none",
          display: "flex",
          flexDirection: "column",
          alignItems: engine === "staircase_verse_cascade" ? "flex-start" : "center",
          gap: 12,
        }}
      >
        {lines.map((row, rIdx) => {
          const isActiveRow = rIdx === activeLine;
          const isPastRow = rIdx < activeLine;
          const indentPx = engine === "staircase_verse_cascade" ? Math.min(rIdx, 3) * 26 : 0;
          const swingX =
            engine === "pendulum_couplet" ? (rIdx % 2 === 0 ? -1 : 1) * (1 - enter) * 44 : 0;
          return (
            <div
              key={rIdx}
              style={{
                marginLeft: indentPx,
                transform: `translateX(${Math.round(swingX)}px)`,
                fontFamily: "'Merriweather', Georgia, serif",
                fontSize: isActiveRow ? activeSize : idleSize,
                lineHeight: 1.38,
                fontWeight: 700,
                padding: "2px 6px",
                background: "transparent",
                border: "none",
                borderBottom:
                  engine === "centered_halo_stanza" && isActiveRow
                    ? `1.5px solid ${withAlpha(cAccent, 0.72)}`
                    : "1.5px solid transparent",
                color: isActiveRow ? "#fef9c3" : isPastRow ? "#f8fafc" : "rgba(226,232,240,0.44)",
                textShadow: isActiveRow
                  ? `0 0 26px ${withAlpha(cAccent, 0.8)}, 0 4px 18px rgba(0,0,0,0.98), 0 1px 4px rgba(0,0,0,1)`
                  : "0 4px 18px rgba(0,0,0,0.96), 0 1px 4px rgba(0,0,0,1)",
              }}
            >
              {row.map((x) => x.w).join(" ")}
            </div>
          );
        })}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // 6B. İNFOGRAFİK & HİKMET DİZELERİ (3 MOTOR) — Yükseltme #138: Kart kutuları ve slayt numaraları kaldırıldı
  // --------------------------------------------------------------------------
  if (
    engine === "radial_insight_ring" ||
    engine === "stat_callout_pillar" ||
    engine === "cause_effect_bridge"
  ) {
    const groups =
      engine === "cause_effect_bridge"
        ? chunkWords(words, Math.max(2, Math.ceil(words.length / 2)))
        : chunkWords(words, Math.max(2, Math.ceil(words.length / 3))).slice(0, 3);
    const blockBlur = interpolate(enter, [0, 1], [5, 0]);
    const blockLift = interpolate(enter, [0, 1], [18, 0]);

    return (
      <div
        style={{
          position: "absolute",
          bottom: 300,
          left: 68,
          right: 116,
          opacity: enter,
          transform: `translateY(${blockLift.toFixed(1)}px)`,
          filter: blockBlur > 0.2 ? `blur(${blockBlur.toFixed(1)}px)` : "none",
          display: "flex",
          flexDirection: engine === "stat_callout_pillar" || engine === "cause_effect_bridge" ? "row" : "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 18,
        }}
      >
        {(() => {
          // Yükseltme #166: Eşit bölünmeyen kelime gruplarında kümülatif başlangıç indeksi ile son grup vurgusunu asla kaçırma
          let cursor = 0;
          return groups.map((grp, idx) => {
            const gStart = cursor;
            const gEnd = gStart + grp.length;
            cursor = gEnd;
            const isCurrGroup = currentIdx >= gStart && (idx === groups.length - 1 || currentIdx < gEnd);
            return (
              <div
                key={idx}
                style={{
                  flex: 1,
                  padding: "8px 12px",
                  textAlign: "center",
                }}
              >
                <div
                  style={{
                    margin: "0 auto 10px",
                    width: isCurrGroup ? 64 : 28,
                    height: 1.5,
                    background: isCurrGroup
                      ? `linear-gradient(90deg, transparent, ${cAccent}, transparent)`
                      : withAlpha(cAccent, 0.28),
                  }}
                />
                <div
                  style={{
                    fontFamily: "'Merriweather', Georgia, serif",
                    fontSize: isCurrGroup ? 33 : 29,
                    lineHeight: 1.4,
                    fontWeight: 700,
                    color: isCurrGroup ? "#fef9c3" : "rgba(248, 250, 252, 0.6)",
                    textShadow: isCurrGroup
                      ? `0 0 24px ${withAlpha(cAccent, 0.8)}, 0 4px 16px rgba(0,0,0,0.98)`
                      : "0 4px 16px rgba(0,0,0,0.96)",
                  }}
                >
                  {grp.map((w) => w.w).join(" ")}
                </div>
              </div>
            );
          });
        })()}
      </div>
    );
  }

  // --------------------------------------------------------------------------
  // 7B. CAPCUT & KİNETİK VURGU (2 MOTOR) — Yükseltme #138: Kutu bloklar kaldırıldı, saf parlak altın kinetik + Türkçe İ/I
  // --------------------------------------------------------------------------
  const chunkStart = Math.floor(currentIdx / 3) * 3;
  const chunkWordsList = words.slice(chunkStart, chunkStart + 3);
  const popSpring = spring({ frame: sceneFrame % 18, fps, config: { damping: 12, stiffness: 160 } });
  const isFlip = engine === "capcut_3d_flip";

  return (
    <div
      style={{
        position: "absolute",
        bottom: 300,
        left: 68,
        right: 116,
        display: "flex",
        justifyContent: "center",
        flexWrap: "wrap",
        gap: "12px 18px",
        perspective: 1000,
      }}
    >
      {chunkWordsList.map((w, idx) => {
        const gIdx = chunkStart + idx;
        const isCurrent = gIdx === currentIdx;
        const rot = isFlip && isCurrent ? `${Math.round((1 - popSpring) * 55)}deg` : "0deg";
        const upperWord = w.w.toLocaleUpperCase("tr-TR");
        return (
          <span
            key={gIdx}
            style={{
              fontFamily: "'Montserrat', 'Inter', sans-serif",
              fontSize: isCurrent ? 74 : 56,
              fontWeight: 900,
              color: isCurrent ? (isFlip ? "#fef08a" : cAccent) : "#ffffff",
              padding: "2px 8px 4px",
              borderBottom: isCurrent ? `3px solid ${cAccent}` : "3px solid transparent",
              transform: `rotateX(${rot}) scale(${isCurrent ? 0.96 + popSpring * 0.12 : 0.95})`,
              textShadow: isCurrent
                ? `0 0 34px ${withAlpha(cAccent, 0.85)}, 0 6px 22px rgba(0,0,0,0.98)`
                : "0 6px 18px rgba(0,0,0,0.95)",
            }}
          >
            {upperWord}
          </span>
        );
      })}
    </div>
  );
}
