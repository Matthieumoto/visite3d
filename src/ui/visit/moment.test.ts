/** L'heure et les lampes voyagent dans l'adresse. Elle vient de n'importe qui : au moindre doute, c'est le réglage d'usage. */
import { describe, expect, test } from 'vitest';
import type { LampMode } from '../../three/render/lighting';
import { DEFAULT_LIGHT, HOURS, SEASONS, momentCode, momentFrom } from './moment';

const SUMMER_NIGHT = { season: 2, hour: 22.5 };
const LAMPS: readonly LampMode[] = ['auto', 'on', 'off'];

describe('l’heure et les lampes dans l’adresse', () => {
  test('un soir d’été, 22 h 30 : un code court, relu à l’identique', () => {
    expect(momentCode(SUMMER_NIGHT, 'auto')).toBe('2-2230');
    expect(momentFrom('2-2230')).toEqual({ moment: SUMMER_NIGHT, lamps: 'auto' });
  });

  test('les lampes allumées ou éteintes à la main s’y ajoutent', () => {
    expect(momentCode({ season: 0, hour: 9.75 }, 'on')).toBe('0-0945-on');
    expect(momentFrom('0-0945-on')).toEqual({ moment: { season: 0, hour: 9.75 }, lamps: 'on' });
    expect(momentFrom('2-2230-off')).toEqual({ moment: SUMMER_NIGHT, lamps: 'off' });
  });

  test('rien de changé : rien dans l’adresse', () => {
    expect(momentCode(DEFAULT_LIGHT.moment, DEFAULT_LIGHT.lamps)).toBeUndefined();
  });

  test('lampes touchées à l’heure d’usage : l’adresse le retient', () => {
    expect(momentCode(DEFAULT_LIGHT.moment, 'off')).toBe('2-1900-off');
  });

  test('un ancien lien, sans heure, s’ouvre à 19 h, un soir d’été', () => {
    expect(momentFrom(null) ?? DEFAULT_LIGHT).toEqual({ moment: { season: 2, hour: 19 }, lamps: 'auto' });
  });

  test('tout ce que permet le volet Lumière se relit à l’identique', () => {
    const cursor = Array.from({ length: (HOURS.max - HOURS.min) / HOURS.step + 1 }, (_, i) => HOURS.min + i * HOURS.step);
    SEASONS.forEach(({ hours }, season) => {
      for (const hour of [...cursor, ...Object.values(hours)]) {
        for (const lamps of LAMPS) {
          const moment = { season, hour };
          expect(momentFrom(momentCode(moment, lamps) ?? null) ?? DEFAULT_LIGHT).toEqual({ moment, lamps });
        }
      }
    });
  });

  test.each([
    ['saison inconnue', '3-2230'],
    ['heure impossible', '2-2510'],
    ['minutes que le curseur ne donne pas', '2-2207'],
    ['minutes impossibles', '2-2175'],
    ['avant le début du curseur', '2-0545'],
    ['après la fin du curseur', '2-2315'],
    ['lampes inconnues', '2-2230-auto'],
    ['code coupé', '2-22'],
    ['code suivi d’autre chose', '2-2230-on '],
    ['sur deux lignes', '2-2230\n'],
    ['saison négative', '-1-2230'],
    ['n’importe quoi', 'x'],
    ['vide', ''],
    ['chaîne très longue', '2-2230'.repeat(20_000)],
  ])('%s : le réglage d’usage', (_, code) => {
    expect(momentFrom(code)).toBeNull();
  });
});
