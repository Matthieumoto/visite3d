# Trame du projet : ce qui est décidé, corrigé, et à ne pas refaire

**À lire en premier, avant toute question et avant tout code.** Ce fichier évite de reposer les mêmes questions et de
refaire les mêmes erreurs. Il est tenu par Matt, Titox et Claude.

Règles de tenue :

1. Une question déjà tranchée ici ne se repose pas. On applique la réponse.
2. Une correction faite s'ajoute au tableau « Déjà corrigé », avec la cause.
3. Une erreur qui a coûté du temps s'ajoute à « Erreurs retenues », avec le bon réflexe.
4. Si une décision change, on barre l'ancienne et on écrit la nouvelle avec la date. On n'efface pas.

Sources : PR 1 à 5, messages de commit, `docs/`, demandes de Matt du 21/12/2026. La conversation claude.ai du projet n'est
pas lisible depuis le Mac : si une décision n'existe que là-bas, l'ajouter ici.

## 1. Le projet en trois lignes

- Transformer l'annonce d'une maison (plan coté + photos) en visite 3D meublée, dans le navigateur, sans rien installer.
- Public : agents immobiliers et acheteurs. Premier bien réel : vm3562, Romilly-sur-Seine, agent Claire Kremer (Joya).
- Équipe : Matt et Titox. Site : <https://matthieumoto.github.io/visite3d/>.

## 2. Décisions prises (ne pas rediscuter)

| Date | Décision | Par |
|---|---|---|
| 17/12 | Les maisons de test ne sont plus sur le site. Les fiches restent dans `blender/plans/` pour essayer le pipeline. | Matt |
| 20/12 | Le plan coté de l'annonce fait foi (photos 23 et 24). Dimensions exactes. | Matt |
| 20/12 | On n'invente aucune porte, fenêtre ni cloison. On aménage, on ne reconstruit pas. | Matt |
| 20/12 | Séjour, **option A** : salon côté jardin, repas côté rue. L'option B (canapé dos à la double porte) est refusée. | Matt |
| 20/12 | La petite pièce grise près de l'entrée est le **WC**. | Matt |
| 20/12 | Escalier : première volée vers l'est, deux quarts tournants à gauche, arrivée vers l'ouest sur le palier. | Matt, photo 2 |
| 20/12 | Chaque meuble a une raison d'être là (champ `why`). Jamais devant une porte ni dans un passage, 80 à 90 cm libres. | Matt |
| 20/12 | Assets gratuits et sans quota seulement (CC0, ou CC-BY crédité). Licence floue : on n'utilise pas. | Matt |
| 20/12 | IKEA sert de référence de cotes, jamais de modèle 3D ni de lien produit. Sketchfab non utilisé (compte et jeton obligatoires). | Titox |
| 20/12 | La géométrie passe par la fiche JSON puis Blender, jamais par une retouche du `.glb`. | Matt |
| 21/12 | L'accueil ne montre plus la maison de test. Il montre la vraie maison, meublée. | Matt |
| 21/12 | L'accueil doit être stylé et compréhensible (ce qu'on fait, pourquoi, exemples), sans « look IA ». | Matt |
| 21/12 | On doit pouvoir choisir n'importe quel meuble sur le côté, le poser, et composer la maison librement. | Matt |
| 21/12 | Après une ambiance, chaque couleur reste modifiable : pièce par pièce, meuble par meuble, couleur libre comprise. | Matt |
| 21/12 | Beaucoup plus de meubles : plusieurs modèles, tailles et styles par famille. | Matt |
| 22/12 | Les meubles sont **fabriqués par le projet** (`blender/furniture/`), pas téléchargés : aucune licence, aucun quota, un style cohérent. Restent 16 modèles Poly Haven (CC0). | Claude |
| 22/12 | Une seule façon de meubler : `public/data/layouts/<id>.json`. Plus de meubles dans la fiche plan ni dans le `.glb` de la maison. | Claude |
| 22/12 | Neuf ambiances (scandinave, japandi, loft, terracotta, jardin, classique, bord de mer, bleu nuit, rétro 70) remplacent les cinq anciennes. Au départ, aucune ambiance : on montre le bien. | Claude |
| 22/12 | Une ambiance ne touche que l'intérieur. Façade, toit et volets se changent à la main. | Matt (règle du 20/12) |
| 22/12 | Un meuble que le visiteur n'a pas touché garde la place prévue. Seuls les meubles qu'il a posés s'adaptent. Changer une couleur ne compte pas comme toucher. | Claude |
| 22/12 | Heure par défaut : 19 h en été. La lumière du soir montre le mieux la maison ; le visiteur peut changer. | Claude |
| 22/12 | Chambres : parents (ch1), ado (ch2), amis et bureau (ch3), enfants (ch4), bébé (ch5). | Claude, à valider |
| 22/12 | Accueil : murs peints, plaque de maison, police National Park, vraie maison en 3D. Pas de dégradé, de verre dépoli, de cartes à icônes ni de chiffres inventés. | Claude |
| 22/12 | Le jardin est planté : haies de 4 m, quatre arbres, massifs, potager, terrasse meublée. C'est une proposition, les photos de l'annonce ne montrent rien. | Claude, à valider |
| 22/12 | Arbres et haies restent quand on vide la maison ou qu'on cache les meubles : ils font partie du terrain. | Claude |
| 22/12 | Un arbre, une haie ou un meuble plus haut que le plafond ne se pose que dehors. | Claude |
| 22/12 | Un meuble de la maison peut sortir si le catalogue porte le mot « extérieur », « jardin » ou « terrasse » (vélo, voiture, chien, trottinette, tipi). Les autres restent dedans. | Claude |
| 22/12 | L'aménagement d'une maison se fait sur le site, puis `npm run layout -- "<lien partagé>"`. Le lien ne porte que des identifiants connus du catalogue. | Claude |
| 22/12 | Un aménagement publié n'impose le modèle d'un meuble que s'il a été choisi à la main. Les autres suivent toujours le style. | Claude |
| 22/12 | Un lien reçu devient la maison du visiteur seulement s'il n'avait rien changé. Sinon un bandeau lui demande de choisir, et reste jusqu'à la réponse. | Claude |
| 22/12 | À pied, les flèches gauche et droite tournent la tête. Pour marcher de côté : Q et D. | Claude |
| 22/12 | Une crédence compte comme le revêtement du mur : on accroche par-dessus. Un luminaire ne traverse ni un autre luminaire ni un meuble haut. | Claude |
| 22/12 | Fusionné dans `main` et mis en ligne à la demande de Matthieu (demande 6). La publication marche avec les droits réduits du workflow. | Matthieu |
| 22/12 | Jeux d'enfants, vélo, potager équipé, boîte aux lettres au jardin : pour que la maison ait l'air habitée. C'est une proposition. | Claude, à valider |
| 23/12 | Dans une recherche, une couleur ou un style précise sans écarter : « canapé rouge » montre les canapés, même si aucun n'est rouge. | Claude |
| 23/12 | Un mot ordinaire qui ne donne rien s'ajoute dans `src/layout/synonyms.ts` et dans la liste de `src/layout/search.test.ts`. | Claude |
| 23/12 | Le site ne remplace jamais un meuble sans demander, et ne refuse jamais une place montrée à la souris si elle est libre. | Claude |
| 23/12 | Une agence a deux façons de montrer une visite : le **lien** (case « visite virtuelle » de son logiciel ou d'un portail) ou le **code iframe** (page de son site). Les deux se copient sur la page « Les maisons ». | Claude |
| 23/12 | Dans une iframe (`?integre=1`), rien ne mène à l'accueil ni aux maisons des autres agences. Le bouton en haut à gauche ouvre la visite en grand. | Claude |
| 23/12 | Hébergement conseillé : **un seul sous-domaine neutre pour toutes les visites**, pas un par agence ni par maison. Nom à choisir. En attendant : GitHub Pages. | Claude, à valider |
| 23/12 | Sur c-claire.fr, la maison est branchée par sa référence dans `content/visites-3d.json` (hors synchronisation Netty). Le bloc ouvre un nouvel onglet : une iframe demande de changer `frame-src` dans `public/.htaccess`, à faire une fois l'adresse définitive connue. | Claude |
| 23/12 | **En ligne sur c-claire.fr** : bloc « La maison en 3D » dans la fiche VM3562, à côté de la visite Giraffe360 existante. Code : dépôt `c-claire.fr`, branche `feat/visite-3d` (part de `fix/securite-audit`, la version en ligne). Envoi par le connecteur PulseHeberg, chaque fichier sauvegardé (`pulse_restore`). | Matthieu |

## 3. Déjà corrigé (ne pas refaire)

| Sujet | Problème | Correction | Où |
|---|---|---|---|
| Emprise | 10 × 8 m au lieu de 7,97 × 8,27 m | Toute la maison recalée au pixel sur les plans, ± 3 cm | PR 2 et 3 |
| WC / salle d'eau RDC | Pièce inventée | Supprimée, puis la vraie pièce grise est devenue le WC | PR 1 et 3 |
| Escalier | Droit, trop long, puis dans le mauvais sens | Type `winder`, 15 × 18 cm, deux quarts tournants à gauche | PR 2 et 3 |
| Trémie | On tombait dans le vide et par-dessus les garde-corps | Un pas est refusé si le sol descend de plus de 35 cm | PR 4 |
| Montée bloquée | L'anti-chute voyait la fente de 5 cm en haut de l'escalier comme un vide | Sol sondé sous tout le pied (centre + 4 points) | PR 5 |
| Balustres | Ils s'arrêtaient 5 marches avant le haut | Jusqu'à la dernière marche | PR 5 |
| Poteaux d'escalier | Ils dépassaient au-dessus du palier | Limités à la hauteur du garde-corps | PR 4 et 5 |
| Pignon caché | Visible dans le palier | `skipGables` | PR 4 |
| Portes | Pas ouvrables | Clic ou touche E, le battant fermé bloque | PR 4 |
| Murs | Trop plats, murs et plafonds confondus | Plinthes bois, murs `#ebe4d8` | PR 4 |
| Soleil | Fixe | Position réelle selon saison et heure (exposition est) | PR 4 |
| Angles des murs extérieurs | Faces superposées qui scintillent | Onglets | 17/12 |
| Plafond RDC | Scintillement avec la dalle de l'étage | Plafond abaissé de 2 cm | PR 1 |
| Séjour | Canapé dans le passage | Aménagement refait d'après le plan, option A | PR 1 |
| Table basse classique | 1,44 × 1,44 m, trop grande | Modèle maison 1,10 × 0,60 m | PR 1 |
| Mobile 375 px | Barre des niveaux et fiche meuble sous le dock | Remontées | PR 1 |

### Corrigé les 21 et 22/12/2026 (branche `feat/maison-vivante`)

| Sujet | Problème | Correction |
|---|---|---|
| Portes | On restait bloqué contre un battant, ou il traversait un mur | La porte s'ouvre seule quand on marche vers elle, un battant ouvert ne bloque jamais, elle se referme 2,5 s après le passage et jamais sur le visiteur ; trois sens d'ouverture inversés |
| Portes | Aucun bouton sur ordinateur | Bouton « Ouvrir / Fermer » près de chaque porte, clic, touche E |
| Doubles portes | Les deux battants se touchaient | 4 mm de jeu |
| Escalier | Accrochages dans les quarts tournants | Collisions calculées sur les vrais triangles : 25 cm au plus à la montée, 30 cm à la descente, 1,70 m libre au-dessus de la tête ; caméra adoucie |
| Murs, sols | Une seule peinture pour toute la maison | Peinture et sol par pièce, boiseries, volets, porte d'entrée, garage, façade, toit |
| Plinthes | Une plinthe sans mur derrière, dans une ouverture | Retirée |
| Toits | Ils entraient dans les chambres, deux pans se croisaient, un bloc de cheminée flottait | Coupés au droit des pièces, fusionnés, bloc retiré |
| Toit levé | Cheminée et consoles restaient en l'air | Tout ce qui s'appelle `roof_*` suit |
| Tuiles | Posées à plat | Elles suivent la pente |
| Matières | Trop uniformes, trop « 3D » | 68 matières fabriquées à la vraie taille ; chêne, brique, béton et crépi calmés après essai |
| Lumière | Plate, pièces sans ambiance | Lumière calculée pièce par pièce (`npm run light`), coins adoucis, courbe de tons |
| Vitres | Elles bloquaient le soleil | Elles laissent passer la lumière |
| Lampes | Elles éclairaient à travers les murs et la façade le soir | Une lampe n'éclaire que sa pièce |
| Lampes de la pièce éteintes la nuit | Seules les cinq plus proches éclairent (deux sur téléphone), et celles d'à côté, derrière un mur, prenaient la place des chevets | Celles de la pièce du visiteur passent d'abord (`lamps.ts`) |
| Devant la maison, le pré ressemblait à la mer | Aplat vert bleuté jusqu'à l'horizon, et les allées ne menaient nulle part | Une rue avec son trottoir longe la parcelle, puis des champs et un bois (`render/sky.ts`). C'est illustratif, comme le ciel |
| Nuages blancs en pleine nuit | Leur clarté ne suivait pas l'heure | Ils s'assombrissent avec le ciel, et les étoiles sortent |
| Pont de baignoire et bougies qui flottaient au-dessus de l'eau | Le bord d'une baignoire comptait comme un plateau plein | Seul un pont tient sur une baignoire, et il se met en travers, à la souris comme aux flèches (`carries`, `bridges` dans `bodies.ts`, `holders` dans `support.ts`) |
| Suspension en verre ambré toute blanche une fois allumée | Le verre renvoyait la lumière de son ampoule, à 10 cm, comme un mur | Allumé, un verre teinté luit de sa propre couleur (`shine` dans `libMaterials.ts`) |
| Fil de suspension qui sortait d'un plafond nu | Le haut de l'objet se calait sur la hauteur du niveau, 2,6 cm plus haut que le plafond dessiné : la rosace était noyée | Calé sur le plafond que l'on voit (`CEILING_DROP` dans `snap.ts`) |
| Fenêtres blanches et froides la nuit, vues du jardin | La lumière dorée des pièces vues de dehors ne servait qu'à la maquette vue d'en haut | À pied dehors aussi, avec un passage en douceur quand on franchit la porte (`outside` dans `lighting.ts`) |
| Lampes qui sautaient en passant une porte | Chaque lumière changeait de lampe d'une image à l'autre | Elle s'éteint à sa place, puis s'allume ailleurs, en un tiers de seconde |
| Étagère posée de travers sur les WC : aucun avertissement | La règle ne comparait que les tailles, pas les places | La cuvette doit être entre les montants (`straddles`), sinon « Touche : WC » |
| Clavier perdu en sortant d'une famille pendant une recherche | La tuile visée n'est pas affichée à ce moment | Il va au titre des résultats |
| Lampes | Leur couleur comptait deux fois : lumière orange | Une seule fois |
| Nuit | Fenêtres grises, fond toujours clair | Fenêtres allumées, ciel qui suit l'heure |
| Miroirs | Gris | Vrais reflets, sans rallonger l'ouverture de la maison |
| Ombres sous les meubles | Carrées, et par-dessus les tapis | Vraie forme de chaque modèle (`npm run shades`) |
| Télévision | Deux télés superposées | Une seule |
| Rideaux | Froncés, trop chargés | Droits, courts ou longs, et stores |
| Ambiances | Essayées à la suite, elles tournaient le lit et déplaçaient les chevets | Un meuble que le visiteur n'a pas touché garde la place prévue par le style |
| Ambiances | Une annulation par couleur | Une ambiance = une seule annulation |
| Curseur de couleur | Une annulation par pixel | Un geste = une annulation |
| Changement de style | Un meuble plus profond entrait dans le mur | Le dos reste contre le mur |
| Recherche de meubles | Résultats sans rapport avec la pièce | La pièce regardée passe d'abord ; la salle de bains reste dans la salle de bains |
| Téléphone | Pièce coupée | La pièce entière tient à l'écran |
| Jardin | Meubles interdits dehors, puis enfoncés dans la terrasse | Tout le terrain, à la hauteur de la pelouse, de la terrasse ou de l'allée |
| Parasol, arbre | Tout leur ombrage bloquait le passage | Seul le pied bloque |
| Poids | 17 Mo de meubles téléchargés, 2,5 Mo de sols | 2,3 Mo et 0,5 Mo, sans différence visible ; décodeur KTX2 retiré |
| Catalogue | Faux liens de boutique, cotes IKEA inexactes, meubles générés dans le code | Retirés |
| Canapé, bureau, banquette d'angle | Comptés comme des rectangles pleins : rien n'entrait dans le creux, un vase y flottait | Deux bras (`feet`) ; table basse et chaise proposées dans le creux |
| Terrasse en bois, dalles | Les meubles s'y enfonçaient de 4 cm, les modules ne se touchaient pas | Tout ce qu'on pose dessus monte ; les modules s'aimantent bord à bord |
| Parasol | Impossible de le mettre dans une table | Il entre dans le trou du milieu, et on le propose là d'abord |
| Vu de dehors | Un massif planté dans le creux de la façade disparaissait | On cache ce qui est derrière les murs, pas ce qui est dans leur rectangle |
| Ombres du soleil | Le fond du jardin n'en avait pas | Cadrées sur tout le terrain |
| Accueil | Texte sur le toit, noms de pièces sur les portes du plan, menu coupé à 320 px | Texte en haut à gauche, noms écartés des portes et de l'escalier, menu sur une ligne |
| Visite à pied, meubles cachés | On butait dans des meubles invisibles | Seul ce qui reste à l'écran arrête le visiteur (placards, arbres, haies) |
| Import d'annonce (`npm run listing`) | La référence lue dans la page choisissait le dossier, les photos pouvaient viser le réseau local, le chemin d'une page enregistrée partait dans `properties.json` | Référence réduite à lettres, chiffres et tirets ; HTTPS obligatoire ; chemin jamais publié |
| Import de modèles (`npm run assets`) | Un fichier téléchargé pouvait en citer un autre hors de son dossier | Refusé |
| Publication | Toute la chaîne avait le droit de publier | Seul le job `deploy` |
| Chaises de jardin | Un siège entrait sous une table basse | Refusé, et proposé avec 35 cm pour les jambes |
| Page des maisons | Ancien rendu gris, titre coupé dans les guillemets | Photo de la maison plantée, titre sans guillemets |
| Zoom à deux doigts | Il déplaçait le meuble choisi | Deux doigts bougent la maison, jamais un meuble |
| Premier passage au soir | Image figée 3 à 5 secondes | Instantané : le jour, les lampes restent dans la scène, éteintes |
| Téléphone qui reprend la carte graphique | La maison revenait avec des couleurs fausses | Lumières et reflets redonnés au retour |
| Vue éclatée, étage retiré | Les lampes restaient en bas ou en l'air | Chaque lampe suit son meuble |
| Étage retiré | La barre du meuble choisi à cet étage restait ouverte | Elle se ferme |
| Lien ou sauvegarde d'avant une publication | Refusé, ou meubles en double | S'ouvre encore ; ce qui n'existe plus est compté et dit |
| Sauvegarde illisible, et un lien reçu | L'avertissement disparaissait avant d'être lu | Il reste jusqu'au premier geste |
| Lien de sa propre maison | « Voir celle d'origine » défaisait la dernière retouche | Plus de bouton ; ailleurs, il remet vraiment la maison d'origine |
| Serveur en panne (503) | Pris pour une maison sans meubles : la sauvegarde du visiteur était perdue | Message d'erreur, rien n'est touché |
| Lien reçu | La question « garder ou revenir » disparaissait au premier geste, et tout était perdu en rechargeant | Bandeau jusqu'à la réponse ; l'adresse garde le lien jusque-là |
| Maison reçue gardée, puis « Annuler » | Plus rien ne s'enregistrait | Tout l'historique devient le sien |
| Enregistrement refusé, meuble introuvable, sauvegarde abîmée | Rien n'était dit | Bandeau avec le lien de partage, ou message |
| Remeubler une maison vidée | Les meubles revenaient dans ceux du visiteur | Décalés de 60 cm au plus, sinon ils restent dans « Meubles retirés » |
| Murs | Deux cadres minces se superposaient, un plafonnier se posait au jardin | Refusé |
| Étagère au-dessus des WC | Le WC la bloquait, elle ne pouvait pas l'enjamber | Murale, posée à hauteur 0 ; elle se met à cheval sur les WC à réservoir bas, et on la propose là |
| Suspensions | Une armoire ou un placard mural les traversait sans que rien ne soit dit | L'armoire est signalée, le placard s'écarte |
| Changement de style | La couleur choisie se perdait | Gardée si le meuble reste le même |
| Catalogue | Chaque famille montrait 45 à 70 meubles en vrac | Des rayons (canapés, fauteuils, chaises…), au choix ou à la suite ; ceux dont la couleur se change d'abord |
| Clavier | On ne pouvait ni tourner la maison, ni choisir ou pousser un meuble | Flèches, + et -, liste des meubles de la pièce, boutons « Déplacer » |
| Échap | Fermait deux choses à la fois, ou arrêtait la marche au lieu de fermer les crédits | Une seule : d'abord la fenêtre, puis la marche, puis le volet |
| Écrans moyens et tablettes | Barres posées sur le mini-plan et sur le choix d'étage | Des zones qui ne se croisent pas, vérifiées à 60 tailles d'écran |
| Téléphone couché | Le volet ne laissait que 100 px à la maison | Colonne étroite à droite |
| Encoche des téléphones | Des boutons passaient dessous | Marges de sécurité partout |
| Première visite sur un réseau lent | Dix secondes de porte qui s'ouvre, puis une maison au sol noir, sans meubles ni jardin | La maison et ses images d'abord, puis les arbres et les haies, puis le reste par paquets, avec une barre « On emménage… » ; la pièce où l'on entre passe devant |
| Accueil sur écran bas ou petit téléphone | Bouton et teintes hors de l'écran, maison invisible | Tout tient dès 320 × 568 |
| Pont de baignoire remplacé par des bougies | Elles restaient sur le bord, au-dessus de l'eau | Elles se posent à côté ; le pont tient aussi sur la baignoire arrondie |
| Commencer la visite le soir | Une seconde de lumière fausse : l'œil était encore compté là-haut | Juste dès la première image |
| Tabourets de l'îlot | Posés au bout, sur le chemin : on s'arrêtait net en allant de l'entrée au jardin | Avancés sous le débord de l'îlot ; un test marche tout droit de la porte au jardin |
| Îlot à débord | Un tabouret ne pouvait pas s'avancer dessous | Il s'avance, de ce côté-là seulement (`legroom` au catalogue) |
| Arrivée à pied | Rien ne disait comment marcher | Consigne jusqu'aux premiers pas |
| Manette du téléphone | Posée sur la barre du meuble choisi | Elle passe au-dessus |
| Bande des meubles de l'accueil | Impossible à tirer à la souris | Elle suit la souris, avec un peu d'élan |
| Ombres au sol | Taches sombres sur le mur près d'un tapis d'éveil : l'ombre des meubles voisins montait à la hauteur de ses arches | Ce qui dépasse 5 cm ne compte plus comme un tapis où l'ombre se pose |
| Vider la maison | Les ajouts du visiteur restaient (un bouquet debout par terre) ; au retour, table, chaise et bibliothèque manquaient | Ses ajouts sont mis de côté avec les meubles (`AddedItem.away`) et reviennent à l'identique. Arbres et haies restent plantés ; ce qu'il ajoute dans la maison vide reste |
| Remettre les meubles | Un ajout sans place disparaissait sans un mot ; un vase au bord d'une table chassait la chaise dessous | Il cherche d'abord ailleurs dans la pièce ; s'il n'y a plus de place, le message le nomme (`leftOut.ts`) |
| Meuble écarté au retour des autres | L'îlot ou les poubelles pouvaient finir devant une porte | Il se décale sans jamais barrer une porte, sinon il reste retiré et le message le dit |
| Remettre les meubles, qui passe avant qui | Tout ce que le visiteur avait placé un jour chassait ce qui revenait | Seul passe avant ce qu'il a posé, déplacé ou remplacé depuis que la maison est vide (ajout sans `away`, équipement marqué `recent`) |
| Ambiance changée maison vide | Un objet mis de côté pouvait revenir en l'air | Ce qui est de côté s'adapte comme si la maison était meublée (`adaptAside`) |
| Objet tiré hors d'une table | Une fois sur trois il tombait derrière, hors de vue | Il attend au bord, cadre rouge, tant qu'on ne vise pas un sol où on le verrait |
| Objet tiré vers une porte fermée | Il passait derrière, et on ne pouvait plus le reprendre | Il s'arrête à la porte ; ouverte, il la passe (`withShutDoors`) |
| Tabouret ou chaise pris de face, à pied | On s'arrêtait net sans voir pourquoi | La marche s'incline et frôle le bord, s'il y a la place (`walk/sidestep.ts`). Un meuble de plus de 80 cm, adossé ou collé à un autre arrête comme avant |
| « D'en haut » puis « À pied » | On repartait toujours du vestibule | On revient où l'on était, avec le même regard, même après Échap ; une pièce choisie d'en haut passe avant (`walkBack.ts`) |
| Heure, saison et lampes | Le lien partagé et le rechargement remettaient 19 h | Réglage `h` dans l'adresse (`2-2230`, puis `-on` ou `-off`), absent à l'heure habituelle, vérifié à la lecture (`moment.ts`) |
| Ajout vu d'en haut | Canapé au vestibule, évier et table de jardin au garage, barbecue en cuisine | Seules les pièces conseillées sont essayées, même pleines (`roomsFor`) ; un meuble d'extérieur va dehors (`outside.ts`) |
| Meubles de jardin | Pergola à cheval sur la haie, trampoline et serre refusés | Table, sièges, parasol et barbecue sur la terrasse, le reste derrière la maison, tout entier dans le terrain ; rien sur l'allée |
| Meuble de jardin tiré par-dessus la clôture | « Sort de la maison. » | « Sort du terrain. » |
| Porte barrée par un ajout | Une place devant une porte coûtait des points sans être interdite | Une place proposée ne barre jamais une porte (`shutsDoor`, moins de 0,55 m de passage) |
| Plus de place | « Pas assez de place ici », sans issue | Le message nomme la pièce et propose « Remplacer le canapé » (`rivalFor`) |
| Meuble ajouté hors de vue | Il fallait le chercher | À pied la tête se tourne vers lui, d'en haut la vue va se placer devant lui (`src/three/onScreen.ts`) |
| Grand meuble posé à ses pieds, à pied | Dans une pièce pleine, la seule place libre est celle où l'on se tient : on ne voyait que l'assise | On recule d'un pas, dans la même pièce, pour le voir en entier (`src/layout/stance.ts`) |
| Seize meubles sans mots-clés (les premiers téléchargés) | « fauteuil » ne trouvait pas la bergère | Chacun a les siens, dans `furniture.json` |
| Recherche de meubles | « canapé bleu », « sofa », « fauteil », « tv » ne donnaient rien ou presque | Coloris, styles, synonymes, féminins et pluriels, une faute pardonnée si rien d'exact ; la couleur demandée est écrite sur la vignette et posée |
| Recherche, un mot de trop | « barbecue gaz », « meuble de jardin », « chaise ergonomique » : rien. « vélo électrique » : une guitare | Seul le mot qui dit ce que l'on cherche est obligatoire (`subjectOf`) ; un mot que rien n'a n'écarte plus personne |
| Recherche, une qualité qui cache les vrais meubles | « armoire haute » : une colonne de salle de bains. « table longue » : deux suspensions | Ceux qui s'appellent ainsi passent devant (`missesSubject`), les autres suivent |
| Recherche, coloris | « blanc cassé » : une échelle à casseroles d'abord. « gris clair » : Anthracite | Le nom entier d'un coloris passe devant ; clair et foncé s'excluent (`clashes`) |
| Recherche, pendant qu'on tape | « canapé bla » perdait 29 canapés sur 31, « chaisse » donnait des caisses à outils | Un début de couleur n'écarte personne dès trois lettres (`startsColour`), une lettre doublée à tort est pardonnée (`singled`) |
| « Pour cette pièce » | Porte-manteau et console d'entrée d'abord, au séjour comme dans les chambres | Un meuble par type, dans l'ordre où l'on meuble : canapé au séjour, lit dans une chambre (`suggestionsFor`) |
| Message avec un long bouton, sur téléphone | Le texte se réduisait à une colonne de mots | Le bouton passe sous le texte |
| Accueil, phrase sur le soleil | Elle promettait « l'heure qu'il est vraiment », alors que la visite s'ouvre un soir d'été | « À sa vraie place, à l'heure que vous choisissez » |
| Accueil, plan de la maison | Un bout de cloison barrait le nom d'une chambre | Aucun nom ne s'écrit sur un mur, une porte ou l'escalier (`planLabels.ts`) |

## 4. Erreurs retenues (pièges)

| Piège | Ce qui s'est passé | Bon réflexe |
|---|---|---|
| Une PR fusionnée dans une branche déjà fusionnée | La PR 2 n'est jamais arrivée sur `main`, il a fallu la PR 3 | Toujours vérifier que la base de la PR est `main` |
| Corriger une collision en ajoutant un contrôle | L'anti-chute (PR 4) a bloqué l'escalier (PR 5) | Tester montée **et** descente complètes après chaque retouche |
| `plan:check` vert ≠ visite correcte | Il ne vérifie ni les passages ni le sens des portes | Traverser chaque porte dans les deux sens |
| Lire l'angle d'une porte avec `rotation.y` | Au-delà de 90°, l'angle lu est faux : la porte se ferme du mauvais côté | Lire l'angle dans la matrice ou le quaternion |
| Compresser le `.glb` avec flatten, join ou prune | La hiérarchie `level_N` disparaît | Passer par `npm run optimize:glb` |
| Alertes de surface de `plan:check` | L'annonce donne longueur × largeur hors tout, les pièces en L font moins | Ne pas « corriger » le plan pour faire taire l'alerte |
| Décrire comme fait ce qui est seulement prévu | L'audit annonçait des choses pas faites | N'écrire « fait » qu'après l'avoir vu fonctionner |
| `gltf-transform dedup()` | Il a fusionné des matières de même couleur : deux pièces se peignaient ensemble | Garder les noms uniques (`keepUniqueNames`) |
| Un point d'essai dans un mur | Une vue « noire » faisait croire à un bug de lumière | Vérifier que la caméra est dans une pièce |
| Lancer deux fabrications de meubles en même temps | `furniture.json` s'écrasait | Verrou `furniture.json.lock` ; ne jamais l'éditer à la main pendant une fabrication |
| Le soleil sans l'orientation | Façade éclairée du mauvais côté | `setSun` reçoit toujours latitude, longitude et `northDeg` |
| Les éclairages prêts à l'emploi de three.js (LightProbeGrid) | Ils traversent les murs et pèsent lourd | Notre volume calculé par pièce |
| Mettre la nouvelle page d'accueil sans ses images | Page vide | `npm run photos` avant de publier |
| Style d'une page qui reste après l'avoir quittée | L'accueil changeait la visite | Tout préfixer par la page |
| Publier un lien ou une marque « d'exemple » | Des visiteurs auraient cliqué | Champ vide plutôt que faux |
| Mesurer « dedans » avec le rectangle de la maison | La maison a un creux : ce qui y est planté comptait comme à l'intérieur | Toujours le contour des murs |
| Corriger d'après un chiffre sans regarder | Les faces planes des meubles avaient 5° d'erreur de lumière. Corrigées sur 17 meubles : aucune différence visible dans le site | Comparer avant et après au même endroit, puis garder l'ancien si rien ne change |
| Un identifiant inconnu dans `npm run furniture` | Toute la fabrication s'arrête, rien n'est refait | Lire la dernière ligne avant de juger le résultat |
| Regarder seulement 1440 px et 375 px | Entre les deux, des centaines de recouvrements | `npm run smoke:ui` essaie 15 tailles ; ajouter la sienne si besoin |
| Deux écouteurs du clavier | Le même appui faisait deux choses | Le premier appelle `preventDefault()`, le second regarde `defaultPrevented` |
| Changer le nombre de lumières ou d'ombres, ou dessiner la scène dans une texture à part | three.js refait un programme par matière : image figée, ouverture plus longue | Éteindre une lampe sans la retirer (`lamps.ts`) ; dessiner le reflet à l'écran puis le copier (`mirrors.ts`). `__viewer.renderer.info.programs.length` ne doit pas bouger |
| `Inventory.tsx` à côté de `inventory.ts` | macOS ne distingue pas les majuscules, TypeScript mélange les deux | Deux noms vraiment différents |
| Deux `vite preview` en même temps | Vite 8 refuse le second | Lancer `smoke`, `smoke:ui`, `smoke:walk` et `photos` l'un après l'autre |
| Un test d'image avec une seule moyenne | Il restait vert sans les reflets | Comparer zone par zone, et vérifier que le test échoue quand on retire la correction |
| Poser sur une matière une image pas encore arrivée | three.js la dessine en noir | La couleur unie d'abord, l'image une fois là (`render/pictures.ts`, `LibMaterials`, `Surfaces`) |
| Tout demander en même temps au réseau | Les images passaient en dernier, après des meubles qu'on ne voit pas | 16 fichiers à la fois, du plus en vue au moins en vue (`furniture/queue.ts`, `furniture/arrival.ts`) ; `npm run smoke:ui -- --gpu --only lent` |
| Un message qui passe pour une vraie question | Le message suivant l'efface | Ce qui demande une réponse reste à l'écran (`LayoutNotice.tsx`) |
| Vérifier seulement que l'objet tiré serait visible | Il peut s'envoler par-dessus le meuble et passer une porte | Vérifier aussi que le rayon ramené au pied de l'objet arrive au sol sans rien couper (`inSight` dans `drag.ts`) |
| Contourner en rasant le coin sans limiter l'écart | Dans l'angle d'un mur et d'un carton, la touche avant faisait reculer | Limiter l'écart à 100 degrés (`WIDEST` dans `sidestep.ts`) ; au-delà, s'arrêter comme avant |
| Comparer deux marches entières pour prouver qu'on ne bloque pas plus | Elles se séparent au premier écart, l'une finit moins loin par hasard | À chaque arrêt, mettre à la même place celui qui ne contourne pas, et regarder s'il avancerait |
| Choisir de quel côté contourner en simulant toute la marche | Le choix basculait d'une image à l'autre, on tremblait | Sonder un trajet fixe par rapport au meuble, celui que l'on va suivre |
| Accepter une marche de haut en contournant | En haut de l'escalier, on descendait pour éviter un meuble | Contourner seulement à 15 cm près du même niveau |
| Régler une marche au hasard sur un seul tirage | Déplacer un meuble change toute la suite, le test casse sans défaut | Mesurer 20 tirages ou plus, puis garder de la marge |
| Adapter un équipement visible à des meubles masqués (maison vide) | Un lavabo changeait de mur sans raison pour le visiteur | Ce qu'on voit s'adapte à ce qu'on voit ; ce sont les meubles qui s'écartent au retour |
| Lire la place d'un meuble dans `layout.get(uid).item` | C'est sa place d'origine, pas celle d'aujourd'hui | Passer par `layout.presentItems()` |
| Montrer un objet d'en haut avec `viewer.lookAt` | 79 objets sur 417 restaient cachés derrière un mur | Se placer devant l'objet (`reveal`) |
| Chercher une place « pas à travers un mur » avec les portes percées | Une baie vitrée laissait passer du jardin au séjour | Comparer aussi la pièce de départ et celle d'arrivée (`stance.ts`) |
| Un test de vitesse sur un ordinateur occupé | Il échouait une fois sur trois sans que le code ait changé | Garder la limite, refaire la mesure deux fois au plus (`retry`) |
| Régler la recherche sur quelques mots bien choisis | Chaque règle ajoutée en cassait une autre, et des mots courants ne donnaient rien | Rejouer ensemble les 500 recherches de `search.test.ts`, lettre par lettre, et comparer la liste avant et après |
| Lancer les tests quand le Mac s'endort | 13 échecs, tous des délais dépassés, sans défaut dans le code | Les relancer Mac réveillé : 17 secondes, tout passe |

## 5. Questions déjà posées, réponses

| Question | Réponse |
|---|---|
| Salon côté rue ou côté jardin ? | Côté jardin (option A). |
| WC ou rangement près de l'entrée ? | WC. |
| Dans quel sens tourne l'escalier ? | À gauche, deux fois. |
| La cuisine donne-t-elle sur le séjour ? | Non. On passe par la porte du dégagement. |
| Peut-on publier les photos de l'annonce ? | Non, droits de l'agence. Elles restent hors du dépôt. |
| Peut-on utiliser les modèles IKEA ? | Non, seulement leurs cotes. |
| Faut-il retoucher le `.glb` à la main ? | Jamais. Fiche JSON puis `npm run house`. |

## 6. Encore incertain (à confirmer sur place)

- Sens d'ouverture des portes : le plan est lisible, mais pas confirmé par photo pour toutes.
- Hauteurs d'allège des fenêtres de l'étage : non cotées, valeurs par défaut.
- Garage : non dessiné sur le plan, largeur déduite de l'étage.
- Sens de trois portes inversé, parce que le battant tapait un mur : cuisine, placard du vestibule, salle de bains.
- Quelles fenêtres ont des volets, et la couleur de la porte d'entrée.
- Base de la maison à 15 cm au-dessus du terrain ; forme du terrain, terrasse et allées : hypothèses.
- Mur de la cuisine où sont l'évier et la cuisson.
- Placards : portes coulissantes posées dans les trois niches du plan (ch2, ch4, palier) ; placard du vestibule à deux battants.
- Le jardin planté est une **proposition** : rien n'est visible sur les photos de l'annonce.

## 7. Demandes du 21/12/2026 (faites, branche `feat/maison-vivante`)

| Demande de Matt | État |
|---|---|
| Accueil refait : beau, explicite, avec exemples, sans la maison de test | Fait, regardé de 320 à 1920 px, photos refaites avec les derniers objets |
| Portes : passage fluide partout (« l'un des plus gros problèmes ») | Fait, testé (`npm run smoke:walk`) |
| Escalier : collisions correctes | Fait, testé |
| Maison vivante : chambres habillées, salon, cuisine, toilettes, tapis | Fait, 321 objets avec la terrasse et le jardin, un chat et un chien |
| Catalogue de meubles sur le côté, pose libre, partage | Fait, familles rangées en rayons ; les huit défauts trouvés par un visiteur neuf sont corrigés et rejoués par `npm run smoke:ui -- --only visiteur` |
| Ambiances (presets) réussies, avec de vrais meubles, et toutes les couleurs modifiables ensuite | Fait, neuf ambiances, un tableau propre à chacune |
| Beaucoup plus de meubles : plusieurs modèles, tailles et styles par famille, un vrai choix (visé : plus de 200) | 576 au catalogue, tous les lots prévus sont livrés |
| Tenir cette trame | En place |

### Où reprendre (23/12/2026)

Tout ce qui est demandé plus haut est fait. Les huit défauts trouvés par un visiteur neuf le 22/12 sont corrigés (partie 3) et rejoués à
chaque passage de `npm run smoke:ui -- --gpu --only visiteur`. Essayé dans Chrome et dans le moteur de Safari, sur un Mac, aux tailles
d'un ordinateur et d'un téléphone. Les liens et les maisons enregistrés avec la version du 22/12 s'ouvrent dans la nouvelle.

À faire par quelqu'un, pas par le code :

1. Essayer la visite sur un vrai téléphone.
2. Donner une adresse pour « Nous écrire » : `SITE.contactEmail` dans `src/config.ts`. Le bouton n'apparaît qu'alors.
3. Confirmer sur place les points de la partie 6.

Petits défauts connus, laissés tels quels (rares, et le visiteur peut les défaire) :

- Vu d'en haut, un objet tiré peut se poser sur un plateau caché derrière un meuble haut.
- Une maison vidée et enregistrée avant le 22/12 peut laisser un ou deux objets accrochés dans « Meubles retirés ».
- Évier déplacé dans la maison vide : au retour des meubles, l'égouttoir reste à son ancienne place.
- Après un changement d'ambiance, un meuble d'origine plus grand peut toucher un meuble ajouté dans une pièce pleine : sa fiche le dit.
- Dix minutes au plus après une mise en ligne, un navigateur peut garder l'ancien catalogue. Rien n'est perdu, recharger suffit.
- Annuler une mise en ligne casserait les liens de maison vidée partagés depuis : corriger en avant.

## 8. Pistes abandonnées

- Première version dans le dépôt `c-claire.fr` (dossier `visite-3d`, bien VA16668). Abandonnée le 15/12 au profit de ce dépôt.
- Escalier droit, garde-corps en verre, arche séjour/cuisine : faux par rapport au plan.
