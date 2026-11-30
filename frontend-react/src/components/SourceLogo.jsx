import { useEffect, useState } from 'react';

// Teintes douces, distinctes du vert/rouge réservé à l'ancienneté des offres.
const TONES = [
  { color: '#7aa2ff', soft: 'rgba(79, 125, 243, .14)' },
  { color: '#2dd4bf', soft: 'rgba(45, 212, 191, .12)' },
  { color: '#a78bfa', soft: 'rgba(167, 139, 250, .12)' },
  { color: '#fbbf24', soft: 'rgba(251, 191, 36, .12)' },
];

function safeHost(url) {
  if (typeof url !== 'string' || !/^https?:\/\//i.test(url.trim())) return null;
  try {
    return new URL(url.trim()).hostname;
  } catch {
    return null;
  }
}

function initials(name) {
  const words = String(name || 'Source')
    .trim()
    .split(/[\s·–-]+/)
    .filter(Boolean);
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return (words[0][0] + words[1][0]).toUpperCase();
}

function toneFor(name) {
  const key = String(name || '');
  let hash = 0;
  for (let index = 0; index < key.length; index += 1) {
    hash = (hash * 31 + key.charCodeAt(index)) >>> 0;
  }
  return TONES[hash % TONES.length];
}

/** Favicon du domaine de la source, avec repli sur des initiales colorées. */
export default function SourceLogo({ sourceName, sourceUrl, size = 26 }) {
  const host = safeHost(sourceUrl);
  const candidates = host
    ? [
        `https://www.google.com/s2/favicons?domain=${encodeURIComponent(host)}&sz=64`,
        `https://${host}/favicon.ico`,
      ]
    : [];
  const [index, setIndex] = useState(0);
  const tone = toneFor(sourceName);

  useEffect(() => {
    setIndex(0);
  }, [sourceUrl]);

  const src = candidates[index] || null;

  return (
    <span
      className="source-logo"
      style={{
        '--logo-size': `${size}px`,
        '--logo-color': tone.color,
        '--logo-soft': tone.soft,
      }}
      title={sourceName || 'Source externe'}
      aria-hidden="true"
    >
      {src ? (
        <img src={src} alt="" loading="lazy" onError={() => setIndex((value) => value + 1)} />
      ) : (
        <span className="source-logo-initials">{initials(sourceName)}</span>
      )}
    </span>
  );
}
