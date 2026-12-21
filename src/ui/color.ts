/** Couleurs saisies par le visiteur : lecture d'un code et choix d'un texte lisible par-dessus. */

/** « 2a5da8 », « #2A5DA8 » ou « #fff » → « #rrggbb » en minuscules ; null si ce n'est pas une couleur. */
export function parseHex(text: string): string | null {
  const digits = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(text.trim())?.[1];
  if (!digits) return null;
  const full = digits.length === 3 ? [...digits].map((d) => d + d).join('') : digits;
  return `#${full.toLowerCase()}`;
}

/** Luminance relative (WCAG), de 0 à 1. */
export function luminance(hex: string): number {
  const channel = (start: number) => {
    const v = parseInt(hex.slice(start, start + 2), 16) / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5);
}

/** L'encre ou le blanc : celui qui se lit le mieux sur ce fond. */
export function inkOn(hex: string): '#16203a' | '#ffffff' {
  const back = luminance(hex) + 0.05;
  return back / (luminance('#16203a') + 0.05) >= 1.05 / back ? '#16203a' : '#ffffff';
}

/** Écart entre deux couleurs, de 0 (identiques) à environ 441. */
function distance(a: string, b: string): number {
  return Math.hypot(...[1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16) - parseInt(b.slice(i, i + 2), 16)));
}

/** Nom de la teinte la plus proche dans un nuancier ; null si aucune ne ressemble vraiment. */
export function nearestName(hex: string, colors: readonly { name: string; hex: string }[], tolerance = 24): string | null {
  const best = colors.reduce<{ name: string; d: number } | null>((found, c) => {
    const d = distance(hex, c.hex);
    return !found || d < found.d ? { name: c.name, d } : found;
  }, null);
  return best && best.d <= tolerance ? best.name : null;
}
