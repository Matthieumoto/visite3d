/** L'heure, la saison et les lampes d'une visite, et le code court qui les porte dans l'adresse : « 2-2230-on ». */
import type { LampMode } from '../../three/render/lighting';

export interface Moment {
  /** Rang dans SEASONS. */
  readonly season: number;
  /** Heure légale, en heures décimales. */
  readonly hour: number;
}

export interface LightSetting {
  readonly moment: Moment;
  readonly lamps: LampMode;
}

export type DayPart = 'matin' | 'midi' | 'fin' | 'soir';

/** Solstices et équinoxe : le soleil le plus bas, moyen, le plus haut. En fin de journée, il est à une dizaine de degrés. */
export const SEASONS: readonly { label: string; month: number; day: number; hours: Record<DayPart, number> }[] = [
  { label: 'Hiver', month: 11, day: 21, hours: { matin: 9.75, midi: 12.75, fin: 15.5, soir: 18.5 } },
  { label: 'Mi-saison', month: 8, day: 21, hours: { matin: 9, midi: 13.75, fin: 18.5, soir: 20.5 } },
  { label: 'Été', month: 5, day: 21, hours: { matin: 8, midi: 13.75, fin: 20.5, soir: 22.5 } },
];

/** Course du curseur de l'heure. */
export const HOURS = { min: 6, max: 23, step: 0.25 } as const;

/** Un soir d'été : assez bas pour entrer par les portes-fenêtres, assez haut pour éclairer la façade. */
export const DEFAULT_LIGHT: LightSetting = { moment: { season: 2, hour: 19 }, lamps: 'auto' };

const minutesOf = (hour: number): number => Math.round((hour % 1) * 60);

/** Date du calendrier de cette année-là. */
export const dateOf = ({ season, hour }: Moment, year: number): Date => {
  const s = SEASONS[season]!;
  return new Date(year, s.month, s.day, Math.floor(hour), minutesOf(hour));
};

export const momentOf = (season: number, part: DayPart): Moment => ({ season, hour: SEASONS[season]!.hours[part] });

const twoDigits = (n: number): string => String(n).padStart(2, '0');

/** Rien si le visiteur n'a rien changé : l'adresse reste courte. */
export function momentCode({ season, hour }: Moment, lamps: LampMode): string | undefined {
  const usual = DEFAULT_LIGHT.moment;
  if (season === usual.season && hour === usual.hour && lamps === DEFAULT_LIGHT.lamps) return undefined;
  return `${season}-${twoDigits(Math.floor(hour))}${twoDigits(minutesOf(hour))}${lamps === 'auto' ? '' : `-${lamps}`}`;
}

/** null si le code n'est pas de ceux que le volet Lumière peut donner : il vient de l'adresse, donc de n'importe qui. */
export function momentFrom(code: string | null): LightSetting | null {
  const read = /^(\d)-(\d\d)([0-5]\d)(?:-(on|off))?$/.exec(code ?? '');
  if (!read) return null;
  const season = Number(read[1]);
  const hour = Number(read[2]) + Number(read[3]) / 60;
  if (season >= SEASONS.length || hour < HOURS.min || hour > HOURS.max || !Number.isInteger(hour / HOURS.step)) return null;
  return { moment: { season, hour }, lamps: read[4] === 'on' || read[4] === 'off' ? read[4] : 'auto' };
}
