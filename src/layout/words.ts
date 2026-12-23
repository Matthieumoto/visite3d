/** Les mots d'une recherche, comparés à ceux du catalogue : sans accent ni accord, avec leurs synonymes, et s'il le faut à une faute près. */
import { normalizeText } from './rooms';
import { DETAILS, FORMS, PLACES, QUALITIES, SHADES, SYNONYMS, TONES } from './synonyms';

/** Petits mots qui ne disent rien de ce que l'on cherche. « x » et « cm » vont avec une mesure. */
const SMALL: ReadonlySet<string> = new Set('a au aux avec cm couleur d dans de des du en et l la le les pour sous sur un une x'.split(' '));
/** Derrière eux vient l'usage ou le contenu d'un meuble. */
const BEFORE_USE: ReadonlySet<string> = new Set('a au aux d de des du'.split(' '));
/** Plus court, un mot ressemble à trop d'autres pour qu'on lui pardonne une faute. */
const LONG_ENOUGH = 5;
/** Ce que vaut un mot dont on n'a que le début, ou une faute près. */
const PARTLY = 0.25;
/** Plus court, le début d'une couleur est aussi celui de trop d'autres mots : « ro » de « rond ». */
const COLOUR_START = 3;

/** Un mot cherché. */
export interface Word {
  readonly typed: string;
  /** Sa forme simple. */
  readonly stem: string;
  /** Celles dont il commence une autre forme : « mura » pour « mur », à cause de « murale ». */
  readonly begins: readonly string[];
  /** Il précise sans écarter : « grand », la couleur après le nom (« canapé rouge », s'il n'y en a pas de rouge), ou ce qui la nuance. */
  readonly optional: boolean;
  /** Une couleur, tapée en entier. */
  readonly colour: boolean;
  /** En tête de la recherche, il dit d'abord ce que l'on cherche : « sapin » n'est pas « Vert sapin ». */
  readonly thing: boolean;
  /** La couleur qu'il suit et ne fait que nuancer : « bleu foncé » n'est pas « Vert bouteille ». */
  readonly nuanced: string | undefined;
  /** Clair ou foncé. */
  readonly tone: boolean;
  /** Il décrit sans rien nommer : une mesure, une qualité, ou le début d'une s'il est le dernier. */
  readonly describes: boolean;
  /** Le catalogue ne l'écrit nulle part : c'est peut-être une faute. */
  readonly typo?: boolean;
  /** Il peut manquer. */
  readonly spare?: boolean;
}

const splitList = (list: string): string[] => list.split(',').map((text) => text.trim());

/**
 * Un mot sans son accord : « rondes » et « rond », « jeux » et « jeu », « industrielle » et « industriel » n'en font qu'un. Mais « cassé » n'est
 * pas « cases », ni « roux » « roue » : deux « s » restent, et un « x » ne marque le pluriel qu'après « au » ou « eu ».
 */
const rootOf = (word: string): string =>
  word.replace(/([ae]u)x$/, '$1').replace(/^(.+?ss|.{3,}?)[es]+$/, '$1').replace(/([lnt])\1$/, '$1');
/** [forme irrégulière, forme simple]. */
const IRREGULAR = FORMS.flatMap(([kept, others]) => splitList(others).map((form) => [normalizeText(form), rootOf(normalizeText(kept))] as const));
const SIMPLE: ReadonlyMap<string, string> = new Map(IRREGULAR.map(([form, kept]) => [rootOf(form), kept]));

/** Forme simple d'un mot : sans accord, ni forme irrégulière. */
const stemOf = (word: string): string => SIMPLE.get(rootOf(word)) ?? rootOf(word);

/** Tous les mots d'un texte ; « 160x200 » en fait deux, « 160x » un seul. */
const splitText = (text: string): string[] => normalizeText(text).replace(/(\d)x(?![a-z])/g, '$1 ').split(' ').filter(Boolean);

/** Ses mots qui disent quelque chose. Les petits mots ne comptent que s'il n'y a qu'eux. */
function wordsOf(text: string): string[] {
  const all = splitText(text);
  const telling = all.filter((word) => !SMALL.has(word));
  return telling.length ? telling : all;
}

/** Mots d'un texte, réduits à leur forme simple. */
export const stemsOf = (text: string): string[] => wordsOf(text).map(stemOf);

const SHADES_OF: ReadonlyMap<string, readonly string[]> = new Map([...SHADES, ...TONES].map(([colour, shades]) => [stemsOf(colour)[0]!, stemsOf(shades)]));
/** Leur nom entier : « gri » peut encore devenir « grille ». */
const COLOUR_NAMES: readonly string[] = [...SHADES, ...TONES].map(([colour]) => normalizeText(colour));
const COLOURS: ReadonlySet<string> = new Set(stemsOf(SHADES.flat().join(' ')));
/** Ce mot nomme une couleur : « bleu », « moutarde », et non « nuit » ou « perle », qui la précisent. */
export const isColourName = (stem: string): boolean => COLOURS.has(stem);
/** La matière n'est pas une couleur : un lit blanc est en bois aussi. */
const WOOD = stemOf('bois');
const DETAIL: ReadonlySet<string> = new Set(stemsOf(DETAILS));
const QUALITY_NAMES: readonly string[] = splitText(QUALITIES);
const QUALITY: ReadonlySet<string> = new Set([...DETAIL, ...stemsOf(QUALITIES)]);
const PLACE: ReadonlySet<string> = new Set(stemsOf(PLACES));
/** Ce mot peut dire où va un meuble. */
export const isPlace = (stem: string): boolean => PLACE.has(stem);
/** Ce mot décrit sans rien nommer : une mesure, une qualité. */
const isQuality = (stem: string): boolean => QUALITY.has(stem) || /^\d/.test(stem);
/** Le mot d'un nom qui dit ce que c'est : « bureau » pour « Petit bureau et sa chaise », « bout » pour « bout de canapé ». */
export const nounOf = (name: string): string | undefined => stemsOf(name).find((stem) => !isQuality(stem));

const keyOf = (words: readonly string[]): string => words.map(stemOf).join(' ');
const MEANINGS: ReadonlyMap<string, readonly string[]> = new Map(
  SYNONYMS.flatMap(([catalogue, typed]) => splitList(typed).map((phrase) => [keyOf(wordsOf(phrase)), wordsOf(catalogue)] as const)),
);
const LONGEST = Math.max(...[...MEANINGS.keys()].map((key) => key.split(' ').length));

/** Ce que veut dire une expression ou, `unfinished`, la première qui commence ainsi : « bah » deviendra « bahut », donc « buffet ». */
function meaningOf(words: readonly string[], unfinished: boolean): readonly string[] | undefined {
  const key = keyOf(words);
  return MEANINGS.get(key) ?? (unfinished ? [...MEANINGS].find(([known]) => known.startsWith(key))?.[1] : undefined);
}

const NUANCES: ReadonlySet<string> = new Set(stemsOf(TONES.map(([, shades]) => shades).join(' ')));
/** Les mêmes mots, dits comme le catalogue. Le plus long synonyme d'abord : un « meuble tv » n'est pas une télévision, ni « vert sapin » un arbre. */
function translated(words: readonly string[], unfinished: boolean): string[] {
  if (!words.length) return [];
  for (let size = Math.min(LONGEST, words.length); size > 0; size--) {
    const meaning = meaningOf(words.slice(0, size), unfinished && size === words.length);
    if (meaning) return [...meaning, ...translated(words.slice(size), unfinished)];
  }
  const kept = isColourName(stemOf(words[0]!)) && NUANCES.has(stemOf(words[1] ?? '')) ? 2 : 1;
  return [...words.slice(0, kept), ...translated(words.slice(kept), unfinished)];
}

/** Le début d'une couleur : « bla » deviendra « blanc » ou « blanche ». Pas d'une nuance : « lav » n'est pas « lavande ». */
const startsColour = (typed: string): boolean => typed.length >= COLOUR_START
  && (COLOUR_NAMES.some((name) => name.startsWith(typed)) || IRREGULAR.some(([form, kept]) => form.startsWith(typed) && SHADES_OF.has(kept)));

/** Ce que chaque mot fait dans la recherche. */
function read(words: readonly string[]): Word[] {
  const stems = words.map(stemOf);
  const isColour = (i: number) => SHADES_OF.has(stems[i] ?? '');
  return words.map((typed, i) => {
    const stem = stems[i]!, tone = isColour(i) && !isColourName(stem);
    const optional = DETAIL.has(stem) || (i > 0 && (isColour(i) || startsColour(typed))) || (i > 1 && isColour(i - 1));   // en tête, « bois de chauffage » parle du bois
    const unfinished = i === words.length - 1 && QUALITY_NAMES.some((name) => name.startsWith(typed));
    return {
      typed, stem, optional,
      describes: optional || unfinished || isQuality(stem),
      begins: IRREGULAR.filter(([form]) => form.startsWith(typed)).map(([, kept]) => kept),
      colour: isColour(i) && COLOUR_NAMES.some((name) => typed.startsWith(name)),
      thing: i === 0 && !isColourName(stem) && !tone,
      nuanced: isColour(i - 1) && !isColourName(stem) ? stems[i - 1] : undefined,
      tone,
    };
  });
}

/** Les deux façons de lire une recherche : comme on la tape, et dans les mots du catalogue (« sofa bleu » : « canapé bleu »). */
export function readingsOf(query: string, unfinished = false): Word[][] {
  const words = wordsOf(query);
  return [words, translated(words, unfinished)].map(read);
}

/** Ce que le catalogue sait d'un mot. */
export interface Lexicon {
  /** Il l'écrit : ce n'est pas une faute, « chaise » n'est pas « chat ». */
  readonly writes: (stem: string) => boolean;
  /** L'un de ses mots y ressemble, ou commence ainsi. */
  readonly knows: (word: Word) => boolean;
}

/** Le mot qui dit ce que l'on cherche, le premier que le catalogue connaît : « table » pour « longue table basse ». Aucun, si tous décrivent. */
export const subjectOf = (words: readonly Word[], { knows }: Lexicon): Word | undefined => words.find((word) => !word.describes && knows(word));

/**
 * Les mêmes, quand rien ne répond : le dernier mot n'est peut-être pas fini, celui que le catalogue n'écrit pas est peut-être une faute, et ce
 * que l'on cherche se lit aussi dans les coloris (« cerise »). Seul le mot qui dit ce que l'on cherche est alors obligatoire : un « vélo
 * électrique » reste un vélo.
 */
export function guessesOf(query: string, lexicon: Lexicon): Word[][] {
  const unfinished = !lexicon.writes(stemsOf(query).at(-1) ?? '');
  return readingsOf(query, unfinished).map((words) => {
    const guessed = words.map((word) => ({ ...word, typo: !lexicon.writes(word.stem), thing: false }));
    const subject = subjectOf(guessed, lexicon);
    return guessed.map((word) => ({ ...word, spare: word !== subject }));
  });
}

/**
 * Les mots tapés qui peuvent nommer une couleur. Ni la matière, ni l'usage ou le contenu d'un meuble (« table de nuit », « bac à sable »), sauf
 * derrière une couleur : « vert d'eau ».
 */
export function hintsOf(query: string): Word[] {
  const all = splitText(query);
  const isUse = (i: number) => BEFORE_USE.has(all[i - 1] ?? '') && !SHADES_OF.has(stemOf(all[i - 2] ?? ''));
  return read(all.filter((word, i) => !SMALL.has(word) && !isUse(i))).filter(({ stem }) => stem !== WOOD);
}

/** L'un de ces mots est une nuance de celui-ci : « Sable » pour beige. */
export const isShade = (stems: readonly string[], stem: string): boolean => !!SHADES_OF.get(stem)?.some((shade) => stems.includes(shade));

const [LIGHT, DARK] = TONES.map(([tone]) => stemsOf(tone)[0]!);
/** Ce coloris est foncé quand on le veut clair, ou l'inverse : « Anthracite » pour « gris clair ». */
export function clashes(stems: readonly string[], { stem }: Word): boolean {
  const opposite = stem === LIGHT ? DARK : stem === DARK ? LIGHT : undefined;
  const has = (tone: string) => stems.includes(tone) || isShade(stems, tone);
  return !!opposite && has(opposite) && !has(stem);
}

/** Une faute au plus sépare ces mots : une lettre oubliée, en trop ou changée, ou deux voisines échangées. La première est la bonne. */
function almostSame(a: string, b: string): boolean {
  if (a[0] !== b[0]) return false;
  let i = 1;
  while (i < a.length && a[i] === b[i]) i++;
  const swapped = a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2);
  return swapped || a.slice(i + 1) === b.slice(i) || a.slice(i) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i + 1);
}

/** Un mot sans ses lettres doubles : « chaisse » et « chaise » n'en font qu'un, alors que leurs formes simples diffèrent de deux lettres. */
const singled = (stem: string): string => rootOf(stem.replace(/(.)\1/g, '$1'));

/** À quel point ce mot du catalogue est le mot cherché : 1 si c'est lui, un peu s'il commence pareil, ou à une faute près. */
export function likeness(stem: string, asked: Word): number {
  if (stem === asked.stem) return 1;
  if (asked.colour) return 0;   // « vert » n'est pas le début de « vertical »
  if (stem.startsWith(asked.typed) || asked.begins.includes(stem)) return PARTLY;
  if (!asked.typo || asked.typed.length < LONG_ENOUGH) return 0;
  return almostSame(stem, asked.stem) || singled(stem) === singled(asked.stem) ? PARTLY : 0;
}
