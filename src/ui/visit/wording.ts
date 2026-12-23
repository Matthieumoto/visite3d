/** Les noms du plan et de l'aménagement dans une phrase : « au séjour », « dans la chambre 2 », « le canapé ». */

/** Ce qui se met devant ces mots-là. */
type Rule = readonly [start: string, words: RegExp];

const PLACES: readonly Rule[] = [
  ['au ', /^(séjour|salon|garage|jardin|grenier|sous-sol|rez-de-chaussée|\d)/i],
  ['aux ', /^(wc|toilettes)/i],
  ['sur le ', /^(palier|balcon)/i],
  ['sur la ', /^(terrasse|mezzanine)/i],
  ['à l’', /^étage/i],
  ['dans le ', /^(bureau|cellier|couloir|dégagement|dressing|hall|rangement|studio|vestibule)/i],
  ['dans l’', /^[aeiouéèê]/i],
  ['dans la ', /./],
];

/** Meubles qu'on reconnaît à leur premier mot. */
const FURNITURE: readonly Rule[] = [
  ['le ', /^(banc|buffet|bureau|cadre|canapé|chevet|convecteur|fauteuil|ficus|four|lampadaire|lavabo|lave-linge|lave-vaisselle|lit|meuble|miroir|placard|plafonnier|radiateur|réfrigérateur|sèche-serviettes|store|tableau|tapis)$/i],
  ['la ', /^(baignoire|bibliothèque|cabine|chaise|colonne|commode|console|crédence|douche|guirlande|hotte|lampe|plante|suspension|table|voiture)$/i],
  ['l’', /^(affiche|applique|armoire|étagère|évier|îlot)$/i],
  ['les ', /^(rideaux|wc)$/i],
];

const startOf = (rules: readonly Rule[], name: string): string | undefined => rules.find(([, words]) => words.test(name))?.[0];

/** Sans sa majuscule : « séjour ». Un sigle garde les siennes. */
export const inText = (name: string): string => (/^\p{Lu}{2}/u.test(name) ? name : name.charAt(0).toLowerCase() + name.slice(1));

export const inPlace = (name: string): string => startOf(PLACES, name) + inText(name);

/** Nom court d'un meuble, avec son article ; son nom entier entre guillemets si le premier mot ne suffit pas. */
export function named(label: string): string {
  const [word = ''] = label.split(/[ ,]/);
  const article = startOf(FURNITURE, word);
  return article ? article + inText(word) : `« ${label} »`;
}
