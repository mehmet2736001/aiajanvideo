import React from 'react';
import { Img, staticFile } from 'remotion';

export type RigAction =
  | 'walk'             // Dinamik adım atarak yürüme (profil claymation adımlama)
  | 'walk_slow'        // Yavaş, tefekkür ve iç muhasebe yürüyüşü
  | 'clutch_head'      // İki elle başı/şakakları sıkıştırma, keder ve pişmanlıkla titreme
  | 'panic'            // Panik ve dehşet (clutch_head ile eşdeğer)
  | 'bow_head'         // Mahcubiyet ve acziyetle boyun bükme, omuzlar düşer
  | 'rub_eyes'         // Gözleri ovuşturma, gafletten uyanış
  | 'cover_mouth'      // İki elle ağzı kapatma, dehşet ve şok
  | 'reach'            // Kol ileriye doğru uzanır (perdeye/nesneye uzanma)
  | 'look_up_awe'      // Semaya hayranlıkla bakış ve açılan kollar
  | 'look_up'          // Baş yukarı kalkar, semaya bakar
  | 'pray_hands'       // Semaya açılan ellerle huşu dolu dua ve niyaz
  | 'pray'             // Dua duruşu
  | 'kneel_repentance' // Diz çöküş, semaya açık eller ve tövbe gözyaşı
  | 'kneel'            // Diz çökmüş duruş
  | 'secde'            // Huşu dolu tam secde (seccadede altın Selçuklu nur halesiyle)
  | 'wave_gratitude'   // Kurtuluş ve şükürle canlı el sallama
  | 'wave'             // El sallama
  | 'phone'            // Mavi telefon ekranına dalış
  | 'idle_breathe'     // Canlı nefes alma ve hafif salınım
  | 'idle_stand';      // Ayakta canlı duruş

interface RiggedClayCharacterProps {
  action: RigAction;
  x?: number;
  y?: number;
  scale?: number;
  time?: number;
  walkProgress?: number; // 0..1 arası yürüyüş ilerlemesi (ekranda ilerleme)
  walkSpeed?: number;
  mirror?: boolean;      // Sağa veya sola bakış
  glowColor?: string;
}

export const RiggedClayCharacter: React.FC<RiggedClayCharacterProps> = ({
  action,
  x = 540,
  y = 1200,
  scale = 1.0,
  time = 0,
  walkProgress = 0,
  walkSpeed = 7.0,
  mirror = false,
  glowColor,
}) => {
  // Normalize action
  const normAction: RigAction =
    action === 'panic' ? 'clutch_head' :
    action === 'pray' ? 'pray_hands' :
    action === 'look_up' ? 'look_up_awe' :
    action === 'kneel' ? 'kneel_repentance' :
    action === 'wave' ? 'wave_gratitude' :
    action === 'idle_stand' ? 'idle_breathe' :
    action;

  // =========================================================================
  // 1. İKİ ELLE BAŞI SIKIŞTIRMA & KEDER / PİŞMANLIK (clutch_head)
  // =========================================================================
  if (normAction === 'clutch_head') {
    // Kederden titreyen kafa ve omuzlar, derin nefes alma
    const griefJitter = Math.sin(time * 26) * 1.8;
    const heaveY = Math.sin(time * 3.2) * 4;

    return (
      <div
        style={{
          position: 'absolute',
          left: x - 170,
          top: y - 480 + heaveY,
          width: 340,
          height: 520,
          transform: `scale(${scale * 1.05}) ${mirror ? 'scaleX(-1)' : ''}`,
          transformOrigin: 'bottom center',
          pointerEvents: 'none',
          filter: glowColor
            ? `drop-shadow(0 0 35px ${glowColor})`
            : 'drop-shadow(0 20px 35px rgba(0,0,0,0.65))',
        }}
      >
        {/* Zemin Temas Gölgesi */}
        <div
          style={{
            position: 'absolute',
            left: 70,
            top: 485,
            width: 200,
            height: 26,
            borderRadius: '50%',
            background: 'rgba(0, 0, 0, 0.75)',
            filter: 'blur(7px)',
            transform: `scale(${1.0 - Math.abs(heaveY) / 30})`,
          }}
        />
        {/* Titreyen Gerçek 3D Karakter */}
        <div
          style={{
            width: '100%',
            height: '100%',
            transform: `rotate(${griefJitter}deg)`,
            transformOrigin: '50% 70%',
          }}
        >
          <Img
            src={staticFile('character/char_clutch_head.png')}
            style={{ width: '100%', height: '100%', objectFit: 'contain' }}
          />
        </div>
      </div>
    );
  }

  // =========================================================================
  // 2. DİZ ÇÖKÜŞ & TÖVBE GÖZYAŞLARI / DUA (kneel_repentance, pray_hands)
  // =========================================================================
  if (normAction === 'kneel_repentance' || normAction === 'pray_hands') {
    const prayerFloat = Math.sin(time * 2.2) * 3;
    const handTremor = Math.sin(time * 18) * 0.8;

    return (
      <div
        style={{
          position: 'absolute',
          left: x - 200,
          top: y - 430 + prayerFloat,
          width: 400,
          height: 480,
          transform: `scale(${scale * 1.08}) ${mirror ? 'scaleX(-1)' : ''}`,
          transformOrigin: 'bottom center',
          pointerEvents: 'none',
          filter: glowColor
            ? `drop-shadow(0 0 35px ${glowColor})`
            : 'drop-shadow(0 20px 35px rgba(0,0,0,0.65))',
        }}
      >
        {/* Zemin Temas Gölgesi */}
        <div
          style={{
            position: 'absolute',
            left: 70,
            top: 445,
            width: 260,
            height: 32,
            borderRadius: '50%',
            background: 'rgba(0, 0, 0, 0.75)',
            filter: 'blur(8px)',
          }}
        />
        {/* Huşu içinde semaya dua eden karakter */}
        <div
          style={{
            width: '100%',
            height: '100%',
            transform: `rotate(${handTremor}deg)`,
            transformOrigin: '50% 80%',
          }}
        >
          <Img
            src={staticFile('character/char_kneeling.png')}
            style={{ width: '100%', height: '100%', objectFit: 'contain' }}
          />
        </div>
      </div>
    );
  }

  // =========================================================================
  // 3. KURTULUŞ & ŞÜKÜRLE EL SALLAMA (wave_gratitude)
  // =========================================================================
  if (normAction === 'wave_gratitude') {
    const waveBounce = Math.sin(time * 4) * 4;
    const armTilt = Math.sin(time * 9) * 4;

    return (
      <div
        style={{
          position: 'absolute',
          left: x - 220,
          top: y - 480 + waveBounce,
          width: 440,
          height: 520,
          transform: `scale(${scale * 1.05}) ${mirror ? 'scaleX(-1)' : ''}`,
          transformOrigin: 'bottom center',
          pointerEvents: 'none',
          filter: glowColor
            ? `drop-shadow(0 0 35px ${glowColor})`
            : 'drop-shadow(0 20px 35px rgba(0,0,0,0.65))',
        }}
      >
        <div
          style={{
            position: 'absolute',
            left: 110,
            top: 485,
            width: 220,
            height: 28,
            borderRadius: '50%',
            background: 'rgba(0, 0, 0, 0.65)',
            filter: 'blur(7px)',
          }}
        />
        <div
          style={{
            width: '100%',
            height: '100%',
            transform: `rotate(${armTilt}deg)`,
            transformOrigin: '50% 80%',
          }}
        >
          <Img
            src={staticFile('character/char_waving.png')}
            style={{ width: '100%', height: '100%', objectFit: 'contain' }}
          />
        </div>
      </div>
    );
  }

  // =========================================================================
  // 4. HUŞU DOLU SECDE VE NAMAZ (secde)
  // =========================================================================
  if (normAction === 'secde') {
    const secdePulse = Math.sin(time * 1.8) * 2;

    return (
      <div
        style={{
          position: 'absolute',
          left: x - 200,
          top: y - 440 + secdePulse,
          width: 400,
          height: 480,
          transform: `scale(${scale * 1.08}) ${mirror ? 'scaleX(-1)' : ''}`,
          transformOrigin: 'bottom center',
          pointerEvents: 'none',
          filter: glowColor
            ? `drop-shadow(0 0 35px ${glowColor})`
            : 'drop-shadow(0 20px 35px rgba(255,223,115,0.45))',
        }}
      >
        {/* Seccade Üstü Zemin Gölgesi */}
        <div
          style={{
            position: 'absolute',
            left: 70,
            top: 445,
            width: 260,
            height: 32,
            borderRadius: '50%',
            background: 'rgba(0, 0, 0, 0.75)',
            filter: 'blur(9px)',
          }}
        />
        {/* Seccadede huşu ve niyaz içinde duran asil karakter */}
        <div
          style={{
            width: '100%',
            height: '100%',
          }}
        >
          <Img
            src={staticFile('character/char_kneeling.png')}
            style={{ width: '100%', height: '100%', objectFit: 'contain' }}
          />
        </div>
      </div>
    );
  }

  // =========================================================================
  // 5. YÜRÜYÜŞ VE YAN HAREKET MOTORU (walk, walk_slow, reach)
  // =========================================================================
  if (normAction === 'walk' || normAction === 'walk_slow' || normAction === 'reach') {
    const isSlow = normAction === 'walk_slow';
    const isReach = normAction === 'reach';
    const activeSpeed = isSlow ? 4.2 : walkSpeed;
    const walkPhase = time * activeSpeed;

    // Dinamik adım atma yaylanması (Walk bounce)
    const walkBounce = isReach ? 0 : Math.abs(Math.sin(walkPhase)) * (isSlow ? 5.5 : 8.5);

    // Ekranda yatay yol alma
    const walkDistance = isReach ? 0 : (isSlow ? 180 : 260);
    const posX = isReach ? x : (x - (walkDistance / 2) + walkProgress * walkDistance);

    // Yürüyüşte gövdenin hafif öne yatması ve adım salınımı
    const leanAngle = isReach ? 8 : (isSlow ? 6 : 4) + Math.sin(walkPhase) * 1.5;

    return (
      <div
        style={{
          position: 'absolute',
          left: posX - 110,
          top: y - 480 - walkBounce,
          width: 220,
          height: 510,
          transform: `scale(${scale * 1.05}) ${mirror ? 'scaleX(-1)' : ''}`,
          transformOrigin: 'bottom center',
          pointerEvents: 'none',
          filter: glowColor
            ? `drop-shadow(0 0 30px ${glowColor})`
            : 'drop-shadow(0 20px 30px rgba(0,0,0,0.60))',
        }}
      >
        {/* Zemin Temas Gölgesi (Adım atarken yaylanır ve küçülüp büyür) */}
        <div
          style={{
            position: 'absolute',
            left: 30,
            top: 485 + walkBounce * 0.8,
            width: 160,
            height: 24,
            borderRadius: '50%',
            background: 'rgba(0, 0, 0, 0.70)',
            filter: 'blur(6px)',
            transform: `scale(${1.0 - (walkBounce / 22)})`,
          }}
        />
        {/* Kusursuz 3D Yan Profil Modeli */}
        <div
          style={{
            width: '100%',
            height: '100%',
            transform: `rotate(${leanAngle}deg)`,
            transformOrigin: '50% 85%',
          }}
        >
          <Img
            src={staticFile('character/char_side.png')}
            style={{ width: '100%', height: '100%', objectFit: 'contain' }}
          />
        </div>
      </div>
    );
  }

  // =========================================================================
  // 6. ÖN PLAN CANLI TEFEKKÜR & DİNLENME (idle_breathe, look_up_awe, rub_eyes, cover_mouth, bow_head)
  // =========================================================================
  const chestBreathe = Math.sin(time * 2.2) * 3.5;
  const headSway = Math.sin(time * 1.5) * 1.5;

  let extraRotate = 0;
  let extraScale = 1.0;
  let extraTranslateY = 0;

  if (normAction === 'look_up_awe') {
    extraScale = 1.04;
    extraTranslateY = -8;
  } else if (normAction === 'bow_head') {
    extraRotate = 4;
    extraTranslateY = 6;
  } else if (normAction === 'rub_eyes') {
    extraRotate = Math.sin(time * 4) * 2;
  } else if (normAction === 'cover_mouth') {
    extraTranslateY = Math.sin(time * 24) * 1.2;
  }

  return (
    <div
      style={{
        position: 'absolute',
        left: x - 150,
        top: y - 480 + chestBreathe + extraTranslateY,
        width: 300,
        height: 510,
        transform: `scale(${scale * 1.05 * extraScale}) ${mirror ? 'scaleX(-1)' : ''}`,
        transformOrigin: 'bottom center',
        pointerEvents: 'none',
        filter: glowColor
          ? `drop-shadow(0 0 30px ${glowColor})`
          : 'drop-shadow(0 20px 30px rgba(0,0,0,0.60))',
      }}
    >
      {/* Zemin Temas Gölgesi */}
      <div
        style={{
          position: 'absolute',
          left: 50,
          top: 485,
          width: 200,
          height: 26,
          borderRadius: '50%',
          background: 'rgba(0, 0, 0, 0.70)',
          filter: 'blur(7px)',
          transform: `scale(${1.0 - Math.abs(chestBreathe) / 25})`,
        }}
      />
      {/* Doğal Nefes Alan ve Hareket Eden Gerçek 3D Karakter */}
      <div
        style={{
          width: '100%',
          height: '100%',
          transform: `rotate(${headSway + extraRotate}deg)`,
          transformOrigin: '50% 80%',
        }}
      >
        <Img
          src={staticFile('character/char_front.png')}
          style={{ width: '100%', height: '100%', objectFit: 'contain' }}
        />
      </div>
    </div>
  );
};
