/** Les mots des visiteurs et ceux du catalogue. Rien que des listes : `words.ts` s'en sert pour lire une recherche. */

type Entry = readonly [string, string];

/** [ce qu'écrit le catalogue, ce que l'on tape]. Inutile d'y mettre un mot déjà présent dans les noms ou les mots-clés. */
export const SYNONYMS: readonly Entry[] = [
  // Assises
  ['canapé', 'sofa, sopha, divan, causeuse'],
  ['canapé convertible', 'canapé lit, clic clac, bz'],
  ['canapé d’angle', 'canapé 4 places, canapé 5 places, canapé 6 places, canapé panoramique'],
  ['canapé arrondi', 'canapé rond'],
  ['fauteuil', 'siège'],
  ['fauteuil lounge', 'fauteuil relax, fauteuil relaxation'],
  ['fauteuil à bascule', 'chaise à bascule'],
  ['fauteuil de bureau', 'chaise gamer, fauteuil gamer, siège de bureau, chaise ergonomique, fauteuil ergonomique, siège ergonomique'],
  ['tabouret de bar', 'chaise de bar, siège de bar'],
  ['chaise coque', 'chaise plastique'],
  // Tables et rangements
  ['bureau', 'meuble de bureau'],
  ['garage', 'meuble de garage'],
  ['table basse', 'table de salon'],
  ['table à manger', 'table extensible, table à rallonge'],
  ['bout de canapé', 'guéridon, table d’appoint'],
  ['desserte', 'table roulante'],
  ['meuble télé', 'meuble tv, meuble télévision, meuble hifi, banc tv, banc télé'],
  ['chevet', 'table de nuit, table de chevet'],
  ['armoire', 'garde robe'],
  ['commode', 'semainier'],
  ['buffet', 'bahut'],
  ['porte manteau', 'portemanteau, patère, vestiaire'],
  // Lits et textiles
  ['lit', 'matelas, literie'],
  ['lit double', 'grand lit, lit 2 places, lit 2 personnes, lit parental'],
  ['lit simple', 'petit lit, lit 1 place, lit une place, lit 1 personne, lit une personne, lit 90 x 190, lit 90 x 200, lit jumeaux'],
  ['lit 140', 'lit 140 x 190, lit 140 x 200, 140 x 190'],
  ['lit 160', 'lit 160 x 200, lit 180, lit 180 x 200, 160 x 200, lit king size'],
  ['lit à tiroirs', 'lit coffre'],
  ['lit bébé', 'berceau, couffin'],
  ['rideau', 'rideau occultant, double rideau'],
  ['store vénitien', 'persienne'],
  ['store', 'volet, volet roulant'],
  ['tapis', 'moquette, carpette, descente de lit'],
  ['coussin', 'oreiller, traversin'],
  ['plaid', 'jeté de canapé, jeté de lit, dessus de lit, couvre lit, couette'],
  // Décoration
  ['décoration', 'déco, accessoire'],
  ['miroir', 'glace'],
  ['affiche', 'poster'],
  ['tableau', 'peinture'],
  ['cadre', 'déco murale, décoration murale'],
  ['paravent', 'cloison'],
  ['bougie', 'bougeoir, chandelier'],
  ['télévision', 'tv, télé, téléviseur, écran plat, home cinéma'],
  ['hi fi', 'hifi, chaîne hifi, chaîne stéréo, stéréo'],
  ['ordinateur', 'pc'],
  ['poêle à bois', 'poêle à granulés, cheminée, insert'],
  ['horloge', 'horloge murale, pendule'],
  ['piano droit', 'piano à queue'],
  ['cactus', 'plante grasse'],
  ['plante', 'plante artificielle, fausse plante, plante d’intérieur'],
  ['plante retombante', 'plante tombante'],
  ['fleur', 'plante fleurie, plante à fleurs, plante en fleurs, plante de jardin, plante d’extérieur'],
  // Luminaires
  ['luminaire', 'éclairage, lumière'],
  ['lampe', 'lampe à poser'],
  ['lampe nomade', 'lampe baladeuse, lampe portable, lampe sans fil'],
  ['lampadaire', 'lampe sur pied, lampe de sol, halogène'],
  ['suspension', 'lampe suspendue'],
  ['plafonnier', 'lampe de plafond'],
  ['applique', 'lampe murale, applique murale'],
  ['lumière extérieur', 'lampe de jardin, lampe d’extérieur, lampe solaire, éclairage de jardin, éclairage extérieur, luminaire extérieur'],
  // Cuisine, salle de bains, buanderie
  ['électroménager', 'appareil, appareil ménager'],
  ['cuisine', 'cuisine équipée, cuisine complète'],
  ['réfrigérateur', 'frigo, frigidaire'],
  ['congélateur', 'congélo'],
  ['cuisinière', 'gazinière'],
  ['plaque de cuisson', 'table de cuisson'],
  ['hotte', 'hotte aspirante'],
  ['meuble haut', 'placard de cuisine, armoire de cuisine'],
  ['îlot', 'îlot central, comptoir'],
  ['micro ondes', 'microondes'],
  ['grille pain', 'toaster'],
  ['planche à pain', 'planche à découper'],
  ['coupe de fruits', 'panier de fruits, corbeille de fruits'],
  ['machine à expresso', 'nespresso'],
  ['wc', 'toilettes'],
  ['douche', 'bac à douche, paroi de douche, rideau de douche'],
  ['panier à linge', 'corbeille à linge'],
  ['chauffe eau', 'chaudière'],
  ['aspirateur', 'aspirateur robot'],
  // Jeux, sport et animaux
  ['ours en peluche', 'nounours'],
  ['cubes en bois', 'lego, duplo, kapla'],
  ['console de jeux', 'playstation, ps4, ps5, xbox, nintendo, switch, wii'],
  ['vélo d’appartement', 'vélo elliptique, home trainer'],
  ['fitness', 'tapis de course, tapis roulant, banc de musculation'],
  // Jardin
  ['jardin', 'meuble de jardin, mobilier de jardin, meuble d’extérieur, mobilier d’extérieur'],
  ['transat', 'chaise longue'],
  ['chaise pliante', 'chaise de camping'],
  ['barbecue', 'bbq'],
  ['voile d’ombrage', 'store banne'],
  ['clôture', 'grillage'],
  ['herbe', 'pelouse, gazon'],
  ['arbre pin', 'sapin, sapin de noël, arbre de noël'],
  ['jardinière', 'pot de fleurs, bac à fleurs, bac à plantes'],
  ['pot', 'cache pot'],
  ['cabanon de jardin', 'abri de jardin, cabane de jardin'],
  ['portillon', 'portail'],
  // Styles
  ['contemporain', 'moderne, design'],
  ['classique', 'ancien'],
  ['rétro', 'vintage'],
];

/** Formes d'un même mot que ni l'accord ni le pluriel n'expliquent, et couleurs qui ont deux noms : [forme retenue, autres formes]. */
export const FORMS: readonly Entry[] = [
  ['blanc', 'blanche'], ['long', 'longue'], ['bas', 'basse'], ['épais', 'épaisse'], ['roux', 'rousse'], ['mur', 'mural, muraux'], ['animal', 'animaux'],
  ['2', 'deux'], ['3', 'trois'], ['4', 'quatre'], ['5', 'cinq'], ['6', 'six'], ['marron', 'brun'], ['doré', 'or'], ['gamer', 'gaming'], ['beau', 'belle'],
];

/** [couleur ou matière, ce qui y répond dans un coloris, un nom ou un mot-clé] : un lit « en noyer » est en bois, et marron. */
export const SHADES: readonly Entry[] = [
  ['beige', 'sable, lin, écru, crème, cachemire, grège'],
  ['marron', 'chocolat, cognac, camel, noyer, noisette, acajou, fauve, taupe'],
  ['gris', 'anthracite, ardoise, graphite, zinc'],
  ['noir', 'ébène, graphite'],
  ['blanc', 'ivoire, écume'],
  ['bleu', 'indigo, lagon, turquoise, marine'],
  ['vert', 'kaki, céladon, émeraude'],
  ['rouge', 'brique, bordeaux, pourpre'],
  ['rose', 'corail'],
  ['orange', 'terracotta, corail, rouille, abricot, brique, roux'],
  ['jaune', 'moutarde, ocre, miel'],
  ['violet', 'prune, mauve, lavande, pourpre'],
  ['doré', 'laiton, bronze, cuivre'],
  ['argenté', 'chrome, nickel, inox, acier'],
  ['bois', 'chêne, noyer, pin, teck, hêtre'],
];

/** [aspect, ce qui y répond]. Ces mots nuancent une couleur, sans en nommer une : « sapin » seul est un arbre. */
export const TONES: readonly Entry[] = [
  ['clair', 'ciel, perle, tendre, pâle, poudré, sauge, écru, crème, camel, chêne, pin, naturel'],
  ['foncé', 'nuit, marine, indigo, canard, pétrole, anthracite, ardoise, graphite, sapin, forêt, bouteille, chocolat, noyer, acajou'],
];

/** Mots qui précisent sans écarter : une « grande table » reste une table, un « canapé moderne » un canapé. */
export const DETAILS = 'beau, joli, grand, petit, carré, rectangulaire, clair, foncé, scandinave, classique, industriel, contemporain, rétro, japandi, méditerranéen';

/** Qualités que peu de fiches précisent : elles comptent, sauf si rien n'y répond. Un « buffet long » reste un buffet. */
export const QUALITIES = `long, large, étroit, haut, bas, épais, profond, rond, ovale, mural, angle, pliant, extensible, empilable, simple, double,
  confortable, relax, léger, lourd, solide, rangement, tiroir, porte, roulette, pied, place, personne, enfant, ado, bébé, gamer, verre, marbre,
  métal, cuir, tissu, velours, rotin, plastique`;

/** Mots qui disent où va un meuble. */
export const PLACES = 'salon, séjour, salle, bain, manger, chambre, cuisine, bureau, entrée, couloir, garage, jardin, terrasse';
