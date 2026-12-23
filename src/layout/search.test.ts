/** La recherche dans le vrai catalogue, avec les mots d'un visiteur : ceux de tous les jours, une faute de frappe, une couleur. */
import { describe, expect, test } from 'vitest';
import type { FurnitureDef } from '../types';
import { fakeDef, realCatalog } from './__fixtures__/realData';
import { askedAs, isOffered, normalizeText, searchCatalog, variantAsked } from './catalog';
import { SHADES, SYNONYMS } from './synonyms';

const { items } = realCatalog();
const search = (query: string) => searchCatalog(items, { query });
const ids = (query: string) => search(query).map((d) => d.id);
/** « emplacement:identifiant », pour dire en une fois ce qu'on attend. */
const firstOf = (query: string) => search(query).slice(0, 1).map((d) => `${d.slot}:${d.id}`).join();

/** Ce qui doit arriver en tête, et les recherches qui y mènent. */
const ORDINARY: readonly [RegExp, string][] = [
  [/^sofa:/, 'canapé, canape, CANAPÉS, sofa, divan, canapé gris, canapé bleu, canapé beige, canapé en velours, canapé scandinave, canapé moderne, grand canapé, petit canapé, canapé turquoise, canapé marine, canapé de couleur bleue, canapé confortable, canapé long, canapé 200 cm, canapé pas cher, canapé avec rangement, canapé 4 personnes, canapé xxl, canapé ikea, beau canapé, canapé de chambre'],
  [/^sofa:canape_3p/, 'canapé 3 places, canapé trois places'],
  [/^sofa:canape_2p/, 'canapé 2 places, canapé deux places'],
  [/^sofa:canape_angle/, 'canapé d’angle, canapé angle, canapé panoramique'],
  [/^sofa:canape_boucle/, 'canapé rond'],
  [/^sofa:banquette_lit/, 'canapé convertible, canapé lit, canapé-lit, clic-clac, bz'],
  [/^sofa:(sofa_indus|canape_cuir)/, 'canapé cuir, canapé en cuir, cuir noir'],
  [/^sofa:meridienne/, 'méridienne'],
  [/^armchair:/, 'fauteuil, fauteil, fauteuils, fauteuil en cuir, fauteuil vert, fauteuil bordeaux, fauteuil émeraude, fauteuil large, siège'],
  [/^armchair:fauteuil_rotin/, 'fauteuil en rotin'],
  [/^armchair:fauteuil_bascule/, 'rocking chair, fauteuil à bascule, chaise à bascule, fauteuil violet à bascule'],
  [/^stool:pouf/, 'pouf'],
  [/^stool:tabouret/, 'tabouret, tabouret de bar, tabouret haut, tabouret réglable, chaise de bar'],
  [/^(dining|coffee)_table:/, 'table, table en bois, table blanche, grande table, table ancienne, table rectangulaire, table noyer, table étroite, table 180 x 90, table 10 personnes, table longue, longue table, table pas chère, table solide'],
  [/^coffee_table:/, 'table basse, table de salon, table basse en verre'],
  [/^coffee_table:table_basse_ronde/, 'table basse ronde'],
  [/^dining_table:/, 'table à manger, table de salle à manger, table de cuisine, table extensible'],
  [/^dining_table:table_ronde/, 'table ronde'],
  [/^dining_table:table_haute/, 'table haute'],
  [/^side_table:/, 'bout de canapé, table d’appoint, guéridon, desserte'],
  [/^chair:/, 'chaise, chaises, chaisse, chaise en bois, chaise noire, chaises blanches, chaise en plastique, chaise confortable, chaise empilable, chaise légère, chaise de salle de bain'],
  [/^chair:chaise_haute/, 'chaise haute, chaise bébé'],
  [/^bench:/, 'banc, banc d’entrée'],
  [/^(sofa|bench):banquette/, 'banquette'],
  [/^media:/, 'meuble tv, meuble télé, meuble télévision, meuble de télé'],
  [/^decor:television/, 'tv, télé, télévision, écran plat, téléviseur'],
  [/^shelf:/, 'bibliothèque, bibliotheque, étagère, étagères, étagère murale, étagère salon'],
  [/:etagere_/, 'étagère bois, étagère cuisine, étagère salle de bain, étagère enfant, étagère haute, étagère étroite'],
  [/^shelf:porte_manteau/, 'porte manteau, portemanteau, porte-manteaux, patère'],
  [/^sideboard:/, 'buffet, bahut, vaisselier, vitrine, enfilade, buffet long, buffet 2 portes, buffet en métal'],
  [/^(sideboard|media):/, 'buffet bas'],
  [/^console:/, 'console, console d’entrée, console étroite'],
  [/^wardrobe:/, 'armoire, armoire haute, armoire étroite, armoir, penderie, dressing, placard, garde-robe, portant, armoire blanche, armoire taupe, armoire d’angle, armoire enfant'],
  [/^dresser:commode/, 'commode, comode, comodde, commode blanche, commode anthracite, commode basse, commode ronde, commode de salon, commode d’entrée, semainier'],
  [/^dresser:commode_6/, 'commode 6 tiroirs, commode six tiroirs'],
  [/^dresser:meuble_chaussures/, 'meuble à chaussures, range chaussures, rangement chaussures'],
  [/^dresser:(coiffeuse|table_a_langer)/, 'coiffeuse, table à langer'],
  [/^bed:/, 'lit, lits, matelas, lit enfant, lit 140, tête de lit, sommier, lit noir, lit en bois, lit 120x190, lit rond, lit en tissu, lit pas cher'],
  [/^bed:lit_(cabane|bebe)/, 'lit rouge enfant'],
  [/^bed:(lit_|futon_)(double|1[46]0|140)/, 'lit double, lit 2 places, lit deux places, grand lit, lit coffre, lit 140x190, lit 160 x 200, lit king size'],
  [/^bed:lit_simple/, 'lit simple, lit 1 place, lit une place, lit 90x190, lits jumeaux'],
  [/^bed:lit_bebe/, 'lit bébé, berceau, lit à barreaux'],
  [/^bed:lit(s_superposes|_mezzanine|_cabane)/, 'lits superposés, lit superposé, lit mezzanine, lit cabane'],
  [/^nightstand:/, 'chevet, table de nuit, table de chevet, chevet enfant, chevet double, chevet en verre'],
  [/^desk:/, 'bureau, bureau blanc, bureau d’angle, bureau étroit, bureau gamer, bureau gaming, bureau long, bureau rond, bureau en verre, grand bureau avec rangement, secrétaire'],
  [/^desk:bureau_enfant/, 'bureau enfant'],
  [/^desk_chair:/, 'chaise de bureau, chaisse de bureau, fauteuil de bureau, chaise gamer, fauteuil gaming, chaise ergonomique, fauteuil ergonomique'],
  [/^rug:tapis_(?!bain)/, 'tapis, tapis be, tapis rond, tapis berbère, tapis de salon, tapis 160x230, tapis 200 x 300 cm, tapis long, carpette'],
  [/^rug:tapis_bain/, 'tapis de bain, tapis salle de bain'],
  [/^rug:paillasson/, 'paillasson'],
  [/^curtain:/, 'rideau, rideaux, rideaux blancs, rideau occultant, voilage, store, volet, tringle à rideau, rideau long'],
  [/^cushion:/, 'coussin, coussins, coussin carré, coussin couleur moutarde, oreiller'],
  [/^throw:/, 'plaid, couverture, jeté de canapé'],
  [/^mirror:/, 'miroir, miroire, glace, miroir rond, grand miroir, miroir salle de bain, miroir doré, miroir long, miroir 80 cm'],
  [/^wall_art:/, 'cadre, cadres, tableau, tableau coloré, affiche, poster, déco murale, peinture'],
  [/^plant:/, 'plante, plantes, plante verte, plante grasse, cactus, bonsaï, palmier, plante artificielle, plante tombante'],
  [/^decor:/, 'horloge, horloge murale, pendule, vase, vase haut, bougie, réveil, statue, paravent, cadre photo'],
  [/:livre/, 'livre, livres'],
  [/:(bouquet|vase_fleurs)/, 'bouquet, bouquet de fleurs'],
  [/^decor:poele_bois/, 'cheminée, poêle, poêle à bois, poêle à granulés'],
  [/^decor:(piano|guitare|batterie|enceinte|platine)/, 'piano, guitare, batterie, enceinte, chaîne hifi'],
  [/^decor:ordinateur/, 'ordinateur, ordi, pc'],
  [/^lamp_/, 'lampe, lampes, luminaire, éclairage, abat-jour, lampe noire, lampe en cuivre, lampe industrielle'],
  [/^lamp_table:/, 'lampe de chevet, lampe à poser, veilleuse, lampe de table, lampe sans fil'],
  [/^lamp_table:lampe_bureau/, 'lampe de bureau, lampe bureau'],
  [/^lamp_floor:/, 'lampadaire, lampe sur pied, liseuse, halogène'],
  [/^lamp_ceiling:/, 'suspension, lustre, plafonnier, spot, spots, lampe plafond, plafonier, lampe de cuisine'],
  [/^lamp_wall:/, 'applique, applique murale, lampe murale, lampe salle de bain'],
  [/^kitchen_base:/, 'évier, meuble de cuisine, meuble bas, plan de travail, îlot central, ilot, four, plaque de cuisson, lave vaisselle, lave-vaisselle'],
  [/^kitchen_wall:/, 'hotte, meuble haut, crédence, placard de cuisine'],
  [/^appliance:frigo/, 'frigo, réfrigérateur, refrigerateur, frigidaire, congélateur, frigo américain'],
  [/^appliance:cuisiniere/, 'cuisinière, gazinière'],
  [/^worktop_decor:/, 'cafetière, machine à café, bouilloire, grille pain, grille-pain, micro-ondes, micro onde, mixeur, planche à découper, panier de fruits'],
  [/:.*assiettes/, 'assiettes'],
  [/^toilet:/, 'wc, toilette, toilettes'],
  [/^washbasin:/, 'lavabo, vasque, double vasque, lave main, meuble salle de bain'],
  [/^shower:/, 'douche, cabine de douche, douche italienne'],
  [/^bathtub:/, 'baignoire, baignoir'],
  [/^radiator:/, 'radiateur, sèche serviette, chauffage'],
  [/^(bath_accessory|utility):pan/, 'panier à linge, corbeille à linge'],
  [/^appliance:lave_linge/, 'lave linge, lave-linge, machine à lav, machine à laver'],
  [/^utility:/, 'sèche linge, aspirateur, aspirateur robot, table à repasser, étendoir, chauffe eau, vélo, voiture, établi, escabeau, tondeuse'],
  [/^utility:velo/, 'vélo électrique, vélo adulte'],
  [/^utility:tondeuse/, 'tondeuse à gazon, tondeuse électrique'],
  [/:.*outils/, 'outils, caisse à outils, caise à outils'],
  [/^toy:/, 'jouet, jouets, jeux, jeu, jeu de société, jeux enfant, peluche, doudou, nounours, maison de poupée, train, poussette, parc bébé'],
  [/^toy:(babyfoot|billard|console|borne)/, 'baby foot, babyfoot, billard, console de jeux, jeux vidéo, playstation'],
  [/^decor:.*(chat|chien|aquarium|poisson)/, 'chat, chien, aquarium, poisson rouge'],
  [/^decor:.*(yoga|haltere|rameur|velo)/, 'tapis de yoga, haltères, rameur, vélo d’appartement, tapis de sport'],
  [/^decor:(sac_sport|velo|rameur|tapis_yoga|halteres)/, 'matériel de sport, vélo rouge'],
  [/^outdoor_table:/, 'table de jardin, table pique nique'],
  [/^outdoor_seat:/, 'salon de jardin, chaise de jardin, chaise de camping, transat, bain de soleil, hamac, fauteuil de jardin, balancelle, banc de jardin'],
  [/^(outdoor_seat|sofa:meridienne)/, 'chaise longue'],
  [/^outdoor_decor:/, 'parasol, barbecue, bbq, piscine, trampoline, balançoire, toboggan, cabane, pergola, serre, jacuzzi, clôture, bac à sable, éclairage extérieur, boîte aux lettres, arrosoir'],
  [/^outdoor_/, 'meuble de jardin, meubles de jardin, mobilier de jardin, mobilier d’extérieur, barbecue gaz, barbecue au charbon'],
  [/^outdoor_decor:abri_jardin/, 'abri de jardin, cabane de jardin'],
  [/^outdoor_decor:jardiniere/, 'jardinière, pot de fleurs, bac à fleurs'],
  [/^outdoor_decor:portillon/, 'portillon, portail'],
  [/^(tree|hedge):/, 'arbre, olivier de jardin, haie, buisson, sapin, sapin de noël, pelouse, fleurs, plante fleurie'],
];
const EVERY = ORDINARY.flatMap(([wanted, queries]) => queries.split(', ').map((query) => [query, wanted] as const));

describe('recherches ordinaires', () => {
  test('chacune met en tête ce que l’on cherche', () => {
    expect(EVERY.length).toBeGreaterThan(150);
    const missed = EVERY.filter(([query, wanted]) => !wanted.test(firstOf(query))).map(([query]) => `${query} → ${firstOf(query) || 'rien'}`);
    expect(missed).toEqual([]);
  });

  test('sans réponse exacte, on montre ceux à qui il manque le moins de mots, et jamais plus de meubles qu’avant le mot de trop', () => {
    for (const [asked, shown] of [
      ['table basse turquoise', 'table basse'], ['canapé d’angle confortable', 'canapé d’angle'], ['tabouret haut 80 cm', 'tabouret haut'], ['buffet long', 'buffet'],
    ] as const) expect(ids(asked), asked).toEqual(ids(shown));
  });

  test('« table » ne propose pas le bac à sable, et un mot inconnu ne propose rien', () => {
    expect(ids('table')).not.toContain('bac_a_sable');
    for (const query of ['hélicoptère', 'constructor', 'zzz', 'hélicoptère bleu']) expect(ids(query), query).toEqual([]);
  });

  test('un mot que le catalogue n’a pas n’écarte rien : le nom du meuble décide', () => {
    for (const [asked, shown] of [['canapé hélicoptère', 'canapé'], ['joli canapé', 'canapé'], ['nouveau canapé', 'canapé'], ['armoire ikea', 'armoire'], ['tabouret réglable', 'tabouret'], ['vélo électrique', 'vélo']] as const)
      expect(ids(asked), asked).toEqual(ids(shown));
    expect(ids('nouvelle armoire haute').sort(), 'ni la colonne de salle de bains, qui a un mot de plus').toEqual(ids('armoire').sort());
  });

  test('aucun meuble n’est proposé deux fois', () => {
    const twice = EVERY.filter(([query]) => new Set(ids(query)).size !== ids(query).length).map(([query]) => query);
    expect(twice).toEqual([]);
  });

  test('ce qui a tous les mots sans être ce que l’on cherche vient après : « suspension pour table longue »', () => {
    const LAMP = 'suspension_ligne_120', tables = search('table').filter((d) => d.name.startsWith('Table ')).map((d) => d.id);
    expect(ids('table longue')).toEqual(expect.arrayContaining([...tables, LAMP]));
    expect(ids('table longue').indexOf(LAMP)).toBeGreaterThan(Math.max(...tables.map((id) => ids('table longue').indexOf(id))));
    expect(ids('vase en verre'), 'un trio de vases en grès est d’abord un vase').toContain('vase_trio');
    expect(ids('lampe murale'), 'une applique, elle, est bien une lampe murale').toEqual(ids('applique'));
  });

  test('chaque synonyme mène à un meuble du catalogue', () => {
    const lost = SYNONYMS.flatMap(([catalogue, typed]) => [catalogue, ...typed.split(', ')]).filter((query) => !ids(query).length);
    expect(lost).toEqual([]);
  });
});

describe('à chaque lettre tapée', () => {
  /** Les meubles d'un mot, sous chacun de ses débuts : « mur », « mura », « mural », « murale ». */
  const startsOf = (defs: readonly FurnitureDef[]) => {
    const starts = new Map<string, Set<FurnitureDef>>();
    for (const def of defs)
      for (const word of normalizeText([def.name, ...(def.tags ?? [])].join(' ')).split(' ').filter((w) => !/^(aux|avec|dans|des|pour|sous|sur|une)$/.test(w)))
        for (let end = 3; end <= word.length; end++) starts.set(word.slice(0, end), (starts.get(word.slice(0, end)) ?? new Set()).add(def));
    return starts;
  };

  test('un mot du nom ou un mot-clé mène à son meuble dès sa troisième lettre', () => {
    const colours = new Set(SHADES.map(([colour]) => normalizeText(colour)));   // « vert » n'est pas le début de « vertical »
    const lost = [...startsOf(items.filter(isOffered))].filter(([start, owners]) => {
      const other = fakeDef('autre', { name: start });   // lui répond toujours : aucune faute n'est alors pardonnée, comme dans le vrai catalogue
      return !colours.has(start) && searchCatalog([...owners, other], { query: start }).length <= owners.size;
    }).map(([start]) => start);
    expect(lost).toEqual([]);
  });

  test('les toutes premières lettres montrent d’abord ce qui commence ainsi, sans choisir de coloris', () => {
    for (const typed of ['a', 'b', 'ba', 'br', 'd', 'de', 'e', 'l', 'm', 'o', 'r', 't', 'tr']) {   // « t » n'est pas encore « trois », ni « b » « blanche »
      const found = search(typed);
      expect(normalizeText(found[0]!.name), typed).toMatch(new RegExp(`^${typed}`));
      expect(found.filter((def) => variantAsked(def, typed)).map((def) => def.id), typed).toEqual([]);
    }
  });

  test('un mot inachevé ne vide pas la liste, qu’il soit au féminin, au pluriel, un synonyme, une couleur ou une taille', () => {
    const QUERIES = [
      'murale', 'canapé trois places', 'sapin', 'canard', 'cerise',
      'bahut', 'portemanteau', 'clic-clac', 'gazinière', 'lit 2 places', 'lits jumeaux', 'lit 140x190', 'chaise en plastique', 'table ancienne', 'canapé moderne',
      'canapé turquoise', 'commode anthracite', 'armoire taupe', 'lampe en cuivre', 'canapé de couleur bleue', 'commode blanche', 'chaise brune', 'coussin carré',
    ];
    const typed = QUERIES.flatMap((query) => Array.from({ length: query.length - 2 }, (_, i) => query.slice(0, i + 3)));
    expect(typed.filter((start) => !ids(start).length)).toEqual([]);
    expect(ids('mura')).toEqual(ids('mural'));
    expect(ids('canapé tro')).toContain('canape_3p_tissu');
    expect(ids('bah'), 'début de « bahut »').toEqual(ids('bahut'));
    expect(ids('lit 140x'), 'début de « lit 140x190 »').toEqual(ids('lit 140'));
    expect(ids('canapé turq'), 'aucun n’est turquoise').toEqual(ids('canapé'));
  });

  test('un début de couleur ne retire aucun meuble : « canapé bla » montre déjà tous les canapés, « canapé blanc » aussi', () => {
    for (const [thing, colour] of [['canapé', 'blanche'], ['canapé', 'noir'], ['fauteuil', 'verte'], ['commode', 'grise'], ['table', 'rouge'], ['tapis', 'bleu']] as const)
      for (let end = 3; end <= colour.length; end++) {
        const query = `${thing} ${colour.slice(0, end)}`;
        expect(ids(query).sort(), query).toEqual(ids(thing).sort());
      }
  });

  test('une qualité inachevée ne cache pas non plus ce que l’on cherche', () => {
    for (const [query, slot] of [['armoire haute', 'wardrobe'], ['bureau long', 'desk'], ['étagère étroite', 'shelf']] as const)
      for (let end = query.indexOf(' ') + 2; end <= query.length; end++) expect(search(query.slice(0, end))[0]?.slot, query.slice(0, end)).toBe(slot);
  });

  test('un féminin irrégulier trouve la même chose que son masculin', () => {
    const PAIRS = [['meuble basse', 'meuble bas'], ['tapis épaisse', 'tapis épais'], ['chatte rousse', 'chat roux'], ['table longue', 'table long']] as const;
    for (const [feminine, masculine] of PAIRS) expect(ids(feminine), feminine).toEqual(ids(masculine));
  });
});

describe('une couleur', () => {
  /** Nom du coloris demandé, vide si le meuble ne l'a pas. */
  const colourOf = (def: FurnitureDef, query: string) => def.variants.find((v) => v.id === variantAsked(def, query))?.name ?? '';

  test('se cherche au féminin comme au pluriel', () => {
    for (const [query, name] of [['chaises noires', /noir/i], ['commode blanche', /blanc/i], ['armoire grise', /gris/i], ['fauteuil verte', /vert/i], ['canapés bleus', /bleu/i]] as const)
      expect(colourOf(search(query)[0]!, query), query).toMatch(name);
  });

  test('« canapé bleu » : d’abord les canapés qui existent en bleu, et l’on sait lequel de leurs coloris', () => {
    // Foncé, mat ou non : un canapé « Brun foncé », une chaise « en bois foncé » ou « Noir mat » ne passent pas devant.
    for (const [query, name] of [['canapé bleu', 'Canapé'], ['canapé bleu foncé', 'Canapé'], ['chaise bleu foncé', 'Chaise'], ['chaise bleu mat', 'Chaise']] as const) {
      const blue = search(query).filter((d) => d.name.startsWith(name)).map((d) => /bleu/i.test(colourOf(d, query)));
      expect(blue.lastIndexOf(true), query).toBe(blue.filter(Boolean).length - 1);
      expect(blue.filter(Boolean).length, query).toBeGreaterThan(2);
      expect(blue, query).toContain(false);
    }
  });

  test('que rien n’a : on montre quand même le meuble, sans lui prêter de coloris', () => {
    for (const [query, slot] of [['canapé rouge', 'sofa'], ['rideau noir', 'curtain'], ['commode grise', 'dresser'], ['bouilloire rouge', 'worktop_decor']] as const) {
      const [first] = search(query);
      expect(first?.slot, query).toBe(slot);
      expect(colourOf(first!, query), query).toBe('');
    }
  });

  test('en tête, elle est ce que l’on cherche : « bois de chauffage » ne montre pas tout ce qui est en bois', () => {
    expect(ids('bois de chauffage')).toContain('abri_buches');
    expect(ids('bois de chauffage').length).toBeLessThan(ids('bois').length / 10);
  });

  test('« vert » n’est pas le début de « vertical »', () => {
    expect(ids('vert')).not.toContain('radiateur_vertical');
    expect(ids('vertical')).toContain('radiateur_vertical');
  });

  const sofa = fakeDef('canape', {
    name: 'Canapé en velours', tags: ['salon', 'tissu blanc'],
    variants: [{ id: 'nuit', name: 'Bleu nuit', color: '#223' }, { id: 'ciel', name: 'Bleu ciel', color: '#acf' }, { id: 'lin', name: 'Lin naturel', color: '#dcb' }, { id: 'craie', name: 'Blanc craie', color: '#fff' }],
  });

  test('le coloris demandé : le plus précis, sinon le premier qui convient', () => {
    expect(variantAsked(sofa, 'canapé bleu')).toBe('nuit');
    expect(variantAsked(sofa, 'canapé bleu ciel')).toBe('ciel');
    expect(variantAsked(sofa, 'canapé beige')).toBe('lin');
    expect(variantAsked(sofa, 'canapés bleues')).toBe('nuit');
  });

  test('la recherche propose le meuble dans ce seul coloris ; sinon tel qu’il est au catalogue', () => {
    const asked = askedAs(sofa, 'canapé bleu');
    expect(asked).toMatchObject({ id: 'canape', defaultVariant: 'nuit', variants: [{ name: 'Bleu nuit' }] });
    expect(asked.variants).toHaveLength(1);
    expect(sofa.variants, 'le catalogue ne change pas').toHaveLength(4);
    for (const query of ['', 'canapé', 'canapé vert']) expect(askedAs(sofa, query), query).toBe(sofa);
  });

  test('aucun, si la recherche n’en nomme pas ou si le mot parle du meuble lui-même', () => {
    expect(variantAsked(sofa, 'canapé')).toBeUndefined();
    expect(variantAsked(sofa, '')).toBeUndefined();
    expect(variantAsked(sofa, 'canapé vert')).toBeUndefined();
    expect(variantAsked(sofa, 'canapé blanc'), 'le tissu est blanc dans tous les coloris').toBeUndefined();
    for (const def of search('plante verte').filter((d) => d.category === 'plant')) expect(variantAsked(def, 'plante verte'), `${def.id} : la plante est verte, pas son pot`).toBeUndefined();
  });

  test('aucun non plus pour un mot qui dit autre chose : une forme, un usage, un contenu, une matière', () => {
    const OTHER = [
      'étagère à cases', 'cases', 'roue',                                                    // ni « blanc cassé », ni « roux »
      'table de nuit', 'bac à sable', 'rideau de perles', 'chaise de jardin',                // ni « bleu nuit », ni « sable »
      'poêle à bois', 'cubes en bois', 'étagère en bois', 'table bois',                      // un lit blanc est en bois aussi
      'lego', 'cheminée', 'poêle à granulés', 'insert',                                      // ni les mots du catalogue, que le visiteur n'a pas tapés
      'sapin', 'canard', 'perles', 'nuit', 'eau', 'olives', 'bouteilles', 'thé',             // seuls, ce sont des choses
    ];
    const wrong = OTHER.flatMap((query) => search(query).map((def) => [query, def.name, colourOf(def, query)] as const)).filter(([, , colour]) => colour);
    expect(wrong.map((r) => r.join(' → '))).toEqual([]);
  });

  test('en tête, un mot qui n’en est pas une ne ramène un meuble pour son coloris que si rien d’autre ne répond', () => {
    expect(ids('sapin')).toEqual(['arbre_pin']);
    expect(ids('bout de canapé'), 'il existe en « vert bouteille »').not.toContain('canape_cuir_indus');
    expect(search('cerise').map((def) => colourOf(def, 'cerise'))).toContain('Rouge cerise');
  });

  test('le nom entier d’un coloris : d’abord ce qui l’a, avant ce qui n’en a qu’un bout dans son nom', () => {
    for (const query of ['blanc cassé', 'bleu canard', 'blanc craie', 'vert sapin', 'lit vert sapin', 'gris perle', 'bleu nuit', 'vert bouteille'])
      expect(normalizeText(colourOf(search(query)[0]!, query)), query).toBe(normalizeText(query.replace('lit ', '')));
  });

  test('claire, on ne propose pas un coloris foncé, ni l’inverse', () => {
    for (const [query, wrong] of [['gris clair', /anthracite|ardoise|graphite/i], ['gris foncé', /perle/i], ['vert clair', /sapin|bouteille|forêt/i], ['bleu clair', /nuit|marine|pétrole|canard/i]] as const)
      for (const thing of ['', 'canapé ', 'tuyau ', 'commode ', 'tapis ']) {
        const colours = search(thing + query).map((def) => colourOf(def, thing + query)).filter((name) => wrong.test(name));
        expect(colours, thing + query).toEqual([]);
      }
  });

  test('seule, elle montre tout ce qui existe dans ce coloris', () => {
    for (const colour of ['gris', 'noyer', 'anthracite']) {
      const shown = search(colour);
      const owners = items.filter((def) => isOffered(def) && def.variants.some((v) => normalizeText(v.name).split(' ').includes(colour)));
      expect(owners.filter((def) => !shown.includes(def)).map((def) => def.id), colour).toEqual([]);
    }
  });

  test('claire, foncée ou mate, elle reste celle que l’on demande', () => {
    const TONED: readonly [string, RegExp][] = [
      ['canapé bleu foncé', /bleu/i], ['canapé gris clair', /gris/i], ['fauteuil rouge foncé', /rouge|brique|bordeaux/i], ['commode vert clair', /vert/i],
      ['chevet bois foncé', /noyer|acajou/i], ['table bois clair', /chêne|pin|teck/i], ['meuble bas bleu mat', /bleu/i],
    ];
    const wrong = TONED.flatMap(([query, right]) =>
      search(query).map((def) => colourOf(def, query)).filter((colour) => colour && !right.test(colour)).map((colour) => `${query} → ${colour}`));
    expect(wrong).toEqual([]);
    expect(colourOf(search('canapé bleu foncé')[0]!, 'canapé bleu foncé')).toBe('Bleu nuit');
    const dark = items.filter((def) => isOffered(def) && def.variants.some((v) => /foncé/.test(v.name))).map((def) => def.id);
    expect(ids('foncé'), 'un ton cherché seul se lit aussi dans les coloris').toEqual(expect.arrayContaining(dark));
  });

  test('peu courante, elle n’écarte les autres meubles que si l’un d’eux l’a', () => {
    expect(ids('table en chêne').length).toBeLessThan(ids('table').length);
    expect(ids('canapé turquoise')).toEqual(ids('canapé'));
  });

  test('comprise autrement que par son nom courant : une matière, une nuance, un autre mot', () => {
    const names = [
      'Rose poudré', 'Vieux rose', 'Vert sauge', 'Vert d’eau', 'Blanc', 'Blanc cassé', 'Camel', 'Chêne', 'Noyer', 'Moutarde', 'Laiton', 'Terre cuite',
    ];
    const chair = fakeDef('fauteuil', { name: 'Fauteuil', tags: ['salon'], variants: names.map((name) => ({ id: name, name, color: '#888' })) });
    const ASKED: readonly [string, string][] = [
      ['fauteuil vieux rose', 'Vieux rose'], ['vieux rose', 'Vieux rose'], ['fauteuil poudré', 'Rose poudré'], ['rose', 'Rose poudré'],
      ['fauteuil vert d’eau', 'Vert d’eau'], ['fauteuil vert', 'Vert sauge'], ['fauteuil sauge', 'Vert sauge'], ['sauge', 'Vert sauge'],
      ['blanc cassé', 'Blanc cassé'], ['fauteuil blanc', 'Blanc'], ['fauteuil brun', 'Camel'], ['fauteuil or', 'Laiton'], ['fauteuil doré', 'Laiton'],
      ['fauteuil en chêne', 'Chêne'], ['fauteuil bois foncé', 'Noyer'], ['foncé', 'Noyer'], ['fauteuil beige camel', 'Camel'],
      ['moutarde', 'Moutarde'], ['fauteuil de salon moutarde', 'Moutarde'], ['terre cuite', 'Terre cuite'],
    ];
    expect(ASKED.map(([query]) => [query, colourOf(chair, query)])).toEqual(ASKED);
  });
});

describe('une faute de frappe', () => {
  const chairs = [fakeDef('fauteuil', { name: 'Fauteuil club' }), fakeDef('buffet', { name: 'Buffet' }), fakeDef('tapis', { name: 'Tapis' })];
  const found = (query: string) => searchCatalog(chairs, { query }).map((d) => d.id);

  test('une lettre oubliée, en trop, changée, ou deux voisines échangées', () => {
    for (const query of ['fauteil', 'fauteuuil', 'fautauil', 'fauetuil', 'fauteiul']) expect(found(query), query).toEqual(['fauteuil']);
    expect(found('bufet')).toEqual(['buffet']);
  });

  test('une lettre doublée à tort, ou l’inverse, trouve tout ce que trouve le mot juste', () => {
    for (const [typed, right] of [['chaisse', 'chaise'], ['tappis', 'tapis'], ['comodde', 'commode'], ['fautteuil', 'fauteuil'], ['comode', 'commode']] as const)
      expect(ids(typed), typed).toEqual(expect.arrayContaining(ids(right)));
  });

  test('pas deux fautes, ni un mot court, ni une autre première lettre', () => {
    for (const query of ['fotauil', 'tapi', 'taps', 'vauteuil', 'muffet']) expect(found(query), query).toEqual(query === 'tapi' ? ['tapis'] : []);
  });

  test('seulement si rien n’est écrit comme ça', () => {
    const both = [fakeDef('comode', { name: 'Comode' }), fakeDef('commode', { name: 'Commode' })];
    expect(searchCatalog(both, { query: 'commode' }).map((d) => d.id)).toEqual(['commode']);
  });

  test('jamais dans un mot bien écrit, même si l’autre ne donne rien', () => {
    expect(ids('chaise crème'), '« chaise » n’est pas « chat »').toEqual(ids('chaise'));
    expect(ids('table moutarde')[0], 'ni « table » « taille »').toBe(ids('table')[0]);
    expect(ids('fauteil turquoise').sort(), 'mais une vraie faute reste pardonnée').toEqual(ids('fauteuil').sort());
  });
});
