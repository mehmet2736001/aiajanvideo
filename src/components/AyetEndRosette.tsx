import React from "react";
import { clamp, finiteOr } from "../templates/animations/mathUtils";

export interface AyetEndRosetteProps {
  ayahNo?: number | string | null;
  size?: number;
  color?: string;
  numberColor?: string;
  glowColor?: string;
  bgFill?: string;
  style?: React.CSSProperties;
}

const normalizeLocalizedDigits = (text: string): string =>
  text
    .replace(/[\u0660-\u0669]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[\u06F0-\u06F9]/g, (d) => String(d.charCodeAt(0) - 0x06f0));

const formatAyahDigits = (raw: number | string | null | undefined): string => {
  if (typeof raw === "number" && Number.isFinite(raw) && raw > 0) {
    return String(Math.floor(raw));
  }
  if (typeof raw === "string") {
    const cleaned = normalizeLocalizedDigits(raw).replace(/[^\d]/g, "");
    if (cleaned) return cleaned;
  }
  return "1";
};

/**
 * Mushaflardaki 4 yonlu tepe/nokta & ic noktalama halkali Ayet Sonu Gulu suslemesi.
 */
export const AyetEndRosette: React.FC<AyetEndRosetteProps> = ({
  ayahNo = 1,
  size = 46,
  color = "#fef3c7",
  numberColor,
  glowColor,
  bgFill = "transparent",
  style,
}) => {
  const safeSize = clamp(finiteOr(size, 46), 20, 180);
  const label = formatAyahDigits(ayahNo);
  const fontSize = label.length >= 3 ? 21 : label.length === 2 ? 25 : 29;
  const strokeColor = color || "#fef3c7";
  const textFill = numberColor || strokeColor;
  const shadowCss = glowColor
    ? `drop-shadow(0 0 8px ${glowColor}) drop-shadow(0 2px 6px rgba(0,0,0,0.9))`
    : "drop-shadow(0 2px 6px rgba(0,0,0,0.88))";

  return (
    <span
      dir="ltr"
      aria-label={`Ayet ${label}`}
      style={{
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        width: safeSize,
        height: safeSize,
        verticalAlign: "middle",
        flexShrink: 0,
        filter: shadowCss,
        ...style,
      }}
    >
      <svg
        width={safeSize}
        height={safeSize}
        viewBox="0 0 100 100"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Ana daire govdesi */}
        <circle
          cx={50}
          cy={50}
          r={32}
          fill={bgFill}
          stroke={strokeColor}
          strokeWidth={4.2}
        />

        {/* 4 Ana yon ucundaki gul tepecikleri (Kuzey, Dogu, Guney, Bati) */}
        {[0, 90, 180, 270].map((deg) => (
          <g key={deg} transform={`rotate(${deg} 50 50)`}>
            <path
              d="M 45.6 18.4 C 47.4 13.5 48.8 10 50 8.5 C 51.2 10 52.6 13.5 54.4 18.4 Z"
              fill={strokeColor}
            />
            <circle cx={50} cy={12} r={2.8} fill={strokeColor} />
          </g>
        ))}

        {/* 4 Capraz kose noktasi */}
        <circle cx={21.4} cy={21.4} r={2.5} fill={strokeColor} opacity={0.78} />
        <circle cx={78.6} cy={21.4} r={2.5} fill={strokeColor} opacity={0.78} />
        <circle cx={78.6} cy={78.6} r={2.5} fill={strokeColor} opacity={0.78} />
        <circle cx={21.4} cy={78.6} r={2.5} fill={strokeColor} opacity={0.78} />

        {/* Ic nokta halkasi */}
        <circle
          cx={50}
          cy={50}
          r={24.5}
          fill="none"
          stroke={strokeColor}
          strokeWidth={2.4}
          strokeDasharray="2.2 4.1"
          strokeLinecap="round"
          opacity={0.88}
        />

        {/* Merkez ayet numarasi */}
        <text
          x={50}
          y={51.5}
          textAnchor="middle"
          dominantBaseline="central"
          fill={textFill}
          fontFamily="'Inter', 'Georgia', serif"
          fontWeight={700}
          fontSize={fontSize}
        >
          {label}
        </text>
      </svg>
    </span>
  );
};

/** Canvas 2D sahneler icin ayni Ayet Sonu Gulu rozetini cizer. */
export function drawAyetEndRosette2D(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  radius: number,
  ayahNo: number | string | null | undefined = 1,
  color = "#fef3c7"
): void {
  const safeR = clamp(finiteOr(radius, 22), 10, 120);
  const label = formatAyahDigits(ayahNo);
  const scale = safeR / 32;

  ctx.save();
  ctx.translate(finiteOr(cx, 0), finiteOr(cy, 0));
  ctx.scale(scale, scale);

  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 4.2;
  ctx.beginPath();
  ctx.arc(0, 0, 32, 0, Math.PI * 2);
  ctx.stroke();

  for (let i = 0; i < 4; i++) {
    ctx.save();
    ctx.rotate((i * Math.PI) / 2);
    ctx.beginPath();
    ctx.moveTo(-4.4, -31.6);
    ctx.quadraticCurveTo(0, -42.5, 4.4, -31.6);
    ctx.closePath();
    ctx.fill();
    ctx.beginPath();
    ctx.arc(0, -38, 2.8, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  ctx.save();
  ctx.globalAlpha *= 0.78;
  for (const [dx, dy] of [
    [-28.6, -28.6],
    [28.6, -28.6],
    [28.6, 28.6],
    [-28.6, 28.6],
  ]) {
    ctx.beginPath();
    ctx.arc(dx, dy, 2.5, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();

  ctx.save();
  ctx.globalAlpha *= 0.88;
  ctx.lineWidth = 2.4;
  ctx.lineCap = "round";
  ctx.setLineDash([2.2, 4.1]);
  ctx.beginPath();
  ctx.arc(0, 0, 24.5, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();

  const fontSize = label.length >= 3 ? 21 : label.length === 2 ? 25 : 29;
  ctx.font = `700 ${fontSize}px 'Inter', 'Georgia', serif`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(label, 0, 1.5);

  ctx.restore();
}
