# Audit visite3d · bien VM3562 (Romilly-sur-Seine)

> **Historique, 20/12/2026.** Constats faits avant la refonte. Ce qui a été corrigé depuis est dans [TRAME.md](TRAME.md).

Date : 20/12/2026 · Base : `main` @ `8735d4e` · Annonce : <https://c-claire.fr/biens/maison-6-pieces-romilly-sur-seine-vm3562>
· Visite en ligne : <https://matthieumoto.github.io/visite3d/#/bien/vm3562>

## 0. Trois constats qui changent la donne

1. **L'annonce contient 24 photos, dont les deux plans cotés** (photos 23 et 24, « Niveau 0 » et « Niveau 1 », Giraffe360).
   `npm run listing` n'en récupère que **6** : le script lit la galerie de la page, qui n'affiche que 6 vignettes ; les
   24 originaux sont pourtant numérotés `…_VM3562_<n>_original.jpg` (n = 1 à 24). La fiche `vm3562.json` a donc été écrite
   « sans plan coté » alors que le plan existe : c'est la cause première de presque tous les écarts ci-dessous.
2. **La maison est entièrement vide sur les 24 photos.** Il n'y a aucun meuble d'origine à inventorier : seulement des
   équipements fixes (évier sur meuble bas, 2 douches, 2 lavabos sur colonne, placards, convecteurs). Les 11 meubles du modèle
   actuel (canapé, table, 5 lits…) sont une mise en scène inventée. Conséquence : le « mobilier d'origine » de la démo est
   un **home staging plausible**, dimensionné sur des références IKEA, que l'acheteur retire, remplace ou déplace (voir §3).
3. **`plan:check` est vert alors que le plan est faux** : il ne compare que les **surfaces** au tableau de l'annonce. Les
   pièces ont été dessinées pour tomber sur les bons m², mais pas au bon endroit ni aux bonnes cotes (salle d'eau inventée
   au RDC, palier le long de la façade, maison trop large de 2 m).

## 1. Code

### Architecture (bonne base)
- Séparation nette : viewer Three.js sans React (`HouseViewer`), UI React, données JSON éditables, pipeline
  plan JSON → Blender → GLB Draco → validation. Le contrat de noms (`conventions.ts` ⇄ `CONVENTIONS.md` ⇄
  `validate-glb.mjs` ⇄ `plan_to_house.py`) est clair et vérifié.
- Point dur : **les meubles sont cuits dans le GLB de la maison** (`build_furniture` dans Blender). On ne peut ni en ajouter,
  ni en retirer un seul, ni le déplacer, ni le remplacer sans régénérer la maison. C'est incompatible avec l'objectif
  produit (vider / remeubler / changer de style). À sortir du GLB : catalogue de modèles chargés à la volée + plan
  d'aménagement par bien (JSON) + état utilisateur (localStorage).
- **Un seul matériau de sol pour toute la maison** (`mats.floor` partagé) : impossible d'avoir le carrelage du RDC et le
  stratifié de l'étage. Idem murs (faïence cuisine / SdB impossible). Il faut des matériaux par pièce (zones).

### Bugs constatés
| # | Bug | Preuve | Gravité |
|---|---|---|---|
| B1 | **Z-fighting plafond RDC** : la sous-face de `ceiling_0` et celle de `floor_slab_1` sont toutes deux à y = 2,500 m (coplanaires, matériaux différents) | bornes mesurées dans le viewer | moyenne (visible en visite, regard levé) |
| B2 | **Escalier qui finit dans un mur** : `stairs_main` monte jusqu'à y = 0,15 m (repère Blender) alors que la cloison `int_ch34` de l'étage est à y = 0,05 ± 0,05 | `vm3562.json` | haute |
| B3 | **Sortie du palier impossible** : garde-corps ouest sur toute la trémie (3,85 m), garde-corps est de y = -2,9 à 0,15 ; la seule ouverture est au pied de la trémie, au-dessus du vide | `vm3562.json`, capture | haute |
| B4 | `select(id)` sans `entry` sélectionne le **premier** meuble portant cet id (5 × `bed_01`) ; `setFurnitureVariant` recolore **tous** les meubles du même id : pas d'édition à l'unité | `HouseViewer.ts` | haute pour le produit |
| B5 | Liens « Voir le produit » vers `example.com` (affiliation factice) | `furniture.json` | basse (démo) |
| B6 | Paramètres d'URL (`?niveau=0&toit=0`) ignorés si on change seulement le hash sur la même page | test navigateur | basse |
| B7 | `prefers-reduced-motion` respecté en CSS seulement : la rotation automatique et les transitions caméra JS l'ignorent | `HouseViewer.ts`, `styles.css` | basse (accessibilité) |
| B8 | Le script `listing` ne récupère que 6 photos sur 24 et range toutes les pièces au RDC | `blender/listings/vm3562/` | moyenne (outillage) |

### Performances (mesurées sur la version en ligne)
- GLB : **0,16 Mo**, 10 268 triangles (14 900 avec meubles et terrain), 128 meshes, 40 matériaux,
  **112 draw calls** (×2 avec la passe d'ombre), 0 image dans le GLB, 7 textures canvas procédurales.
- Ombres PCF 2048² sur tous les meshes, `pixelRatio` jusqu'à 2 : coûteux sur mobile d'entrée de gamme. Prévoir un profil
  mobile (ombre 1024², DPR 1,5, ombres coupées en visite).
- Bundle : chunk `three` 682 Ko (172 Ko gzip) ; décodeurs Draco chargés à la demande (deux variantes copiées dans `dist`).
- Pas d'éclairage intérieur : en visite, plafonds et murs gris foncé (soleil + hémisphère seulement). Les photos sont très
  lumineuses : écart de rendu le plus visible après la géométrie.
- Aucun budget texture aujourd'hui (pas de PBR). Le passage aux textures réelles impose KTX2 (mémoire GPU ÷ 4–6 par rapport
  au JPEG décompressé) : `optimize-glb.mjs` ne fait que WebP, et `toktx` n'est pas installé. Solution retenue :
  `ktx2-encoder` (MIT, encodeur Basis en WASM) intégré à gltf-transform, sans binaire système.

### Mobile
- Joystick et regard tactile présents, non testés sur appareil réel (ROADMAP). Le panneau « Personnaliser » recouvre
  ~45 % de l'écran à 375 px ; la fiche meuble aussi. Les cibles tactiles des pastilles de variantes font < 44 px.

### Dette technique
- Deux implémentations de la même maison témoin (`demoHouse.ts` et `plan_to_house.py`).
- Collisions par rayons axe par axe : correct pour ce bien (murs orthogonaux).
- `furniture.json` : `file: null` partout, `npm run assets` jamais lancé ; `assets/sources.json` liste 8 meubles et
  13 textures Poly Haven non téléchargés.
- Garde-corps générés en **verre** (`M["glass"]`) quel que soit le bien ; pas de limon, de main courante ni de balustre.
- Pas de test automatisé du viewer.

## 2. Cohérence de la maison (plans cotés + photos ⇄ modèle)

> **Mise à jour du 20/12 (soir)** : la colonne « Modèle » ci-dessous décrit l'ancien modèle. Emprise, pièces, escalier, trémie,
> garde-corps et sol de l'étage sont recalés sur la branche `feat/vm3562-realisme` (détail : `docs/RECALAGE_vm3562.md`). B2 et B3 n'existent plus.

Échelle relevée sur les plans : RDC ≈ 152,5 px/m, étage ≈ 116 px/m (cotes des pièces recoupées à ±3 %).

### Emprise
| | Réel (plans) | Modèle | Écart |
|---|---|---|---|
| Corps habitable RDC (largeur × profondeur, extérieur) | **7,97 × 8,27 m** | 10,0 × 8,0 m | **+2,0 m de large (+25 %)** |
| Étage (au-dessus du garage) | 11,53 × 8,31 m + avancée 1,31 m (aile pignon) | 14,6 × 8,0 m + avancée 1,2 m | +3,1 m |
| Garage (hors plan, sous l'étage) | ≈ 3,5 m de large, 1 place (« 1 place intérieure ») | « Garage double », 4,6 m, 37 m² | faux |
| Hauteur d'étage | 2,50 m sous plafond + 0,20 m de plancher = 2,70 m | idem | ok |

### Pièces
| Pièce | Réel | Modèle | Verdict |
|---|---|---|---|
| Séjour | 3,99 × 7,43 m (cote hors tout), **en L** : 3,09 m de large côté jardin sur 2,66 m (retour de la cuisine) ; porte-fenêtre 2 vantaux **sur chaque pignon court** (rue et jardin) ; double porte vitrée vers le vestibule + porte simple vers le dégagement | 4,0 × 7,5 m rectangle ; côté rue **fenêtre** 1,40 m (allège 0,9) ; fenêtre sur le pignon ouest (absente en réalité) ; porte 0,9 m + **arche** vers la cuisine | géométrie proche, ouvertures fausses |
| Cuisine | 3,89 × 3,88 m, côté jardin, porte vitrée sur jardin, porte vers le garage, retombée de poutre | 4,35 × 3,45 m au centre | décalée |
| Vestibule | 2,42 × 3,45 m, porte d'entrée, escalier, placard, WC | 3,9 × 2,15 m | forme fausse |
| Salle d'eau RDC | **n'existe pas** (les 2 SdB sont à l'étage) | 3,8 m² inventée | à supprimer |
| Palier | 4,14 × 2,65 m **au centre** de l'étage, trémie au milieu, 6 portes autour | 4,55 × 2,5 m le long de la façade rue | faux |
| Chambres | NO 2,82 × 4,19 (fenêtre pignon) · N 3,66 × 2,98 · NE 3,41 × 2,98 · SO 4,06 × 3,10 · aile SE 3,22 × 3,34 | 5 chambres aux bonnes surfaces mais autres formes/positions | à recaler |
| Salles de bains | rue 2,56 × 1,59 · est 2,27 × 1,69 | une seule à l'étage (4,5 m²) + une au RDC | faux |

### Escalier (photo 2, plans)
- **Réel** : escalier bois à **deux quarts tournants**, marches ouvertes sur limons, balustres carrés, poteaux tournés.
  Départ dans le vestibule (premières marches balancées), volée vers le jardin, quart tournant haut, arrivée vers l'ouest
  sur le palier. Emprise au sol ≈ **2,0 × 1,8 m** (même rectangle que la trémie de l'étage, 2,07 × 1,87 m).
  Avec 2,70 m à franchir : **15 hauteurs de 18 cm**, 14 girons ≈ 25 cm sur la ligne de foulée → 2h + g = 61 cm (Blondel 60–64 : confortable).
- **Modèle** : escalier **droit** de 14 marches, h = 19,3 cm, giron = 26,8 cm (2h + g = 65,4, au-dessus de la plage), longueur
  au sol **3,75 m** soit **1,9 fois trop long**, bloc plein sans limon, couleur unie. Trémie 1,0 × 3,85 m au lieu de
  2,07 × 1,87 m : c'est elle qui déforme tout le palier.
- Le pipeline ne sait faire que droit ou hélicoïdal : il faut un type `winder` (marches générées le long d'une ligne de
  foulée avec virages balancés) dans `plan_to_house.py` + `plan.schema.json`.

### Portes, ouvertures, jointures
- Cloisons : extrémités bien collées aux murs (contrôle des coordonnées de `vm3562.json`), pas d'interstice trouvé au RDC.
- Z-fighting B1 (plafond RDC). Dalle du RDC à 1 cm du terrain (`terrain_pad` haut à -0,01) : scintillement possible de loin.
- Ouvertures inventées : fenêtre sur le pignon ouest du séjour, arche séjour/cuisine. Ouvertures manquantes : 2e porte-fenêtre
  du séjour, double porte vitrée du vestibule, porte cuisine → garage, retombées de poutre (cuisine, palier).
- Volets battants blancs (photos 13, 21, 22) absents ; porte de garage basculante bordeaux présente.

## 3. Mobilier

### Inventaire des photos (24/24)
Aucun meuble. Équipements fixes visibles, absents du modèle :

| Pièce | Équipement | Photo |
|---|---|---|
| Cuisine | évier inox 2 bacs sur meuble bas blanc 3 portes (≈ 1,40 m), crédence en faïence beige 15 × 15, placard 2 portes, convecteur, réglette | 4, 5 |
| Vestibule | placard sous escalier / WC (porte), interphone | 2 |
| SdB rue / SdB est | cabine de douche porte dépolie, lavabo sur colonne, faïence beige à frise | 8, 9 |
| Chambres | placards coulissants 2 ou 3 vantaux (3 chambres), convecteurs | 14, 17, 18, 20 |
| Palier | placard coulissant, trappe de comble, garde-corps bois | 6, 10, 15 |

### Ce que contient le modèle
`sofa_01`, `coffee_table_01`, `tv_unit_01`, `dining_table_01`, `plant_01`, `plant_02` au RDC, 5 × `bed_01` à l'étage :
blocs procéduraux (aucun `file`), non éditables un par un. La table est là sans chaises (`chair_01` existe au catalogue
mais n'est placé nulle part). Le canapé est présent mais c'est un bloc anthracite de 2,6 m, plus grand qu'un 3 places.

### Mise en scène proposée pour le séjour (démo) et références de dimensions
IKEA sert uniquement de référence de cotes et de style (ses modèles 3D ne sont pas réutilisables).

| Emplacement | Réf. de dimensions | Scandinave | Industriel | Classique |
|---|---|---|---|---|
| Canapé 3 places | [KIVIK](https://www.ikea.com/fr/fr/p/kivik-canape-3-places-kelinge-rouille-s79634966/), [SÖDERHAMN](https://www.ikea.com/fr/fr/p/soederhamn-canape-3-places-fridtuna-beige-clair-s89449690/) | modèle maison (procédural) | `sofa_02` | `Sofa_01` |
| Fauteuil | [STRANDMON](https://www.ikea.com/fr/fr/p/strandmon-fauteuil-a-oreilles-tibbleby-beige-fonce-60646592/), [POÄNG](https://www.ikea.com/fr/fr/p/poaeng-fauteuil-plaque-bouleau-gunnared-beige-clair-s29641592/) | `modern_arm_chair_01` | `mid_century_lounge_chair` | `ArmChair_01` |
| Table basse | [LACK 90 × 55](https://www.ikea.com/fr/fr/p/lack-table-basse-effet-chene-blanchi-50319029/), [VITTSJÖ](https://www.ikea.com/fr/fr/p/vittsjoe-table-basse-beige-clair-verre-30604348/) | `modern_coffee_table_01` | `industrial_coffee_table` | modèle maison (noyer, 1,10 × 0,60) |
| Meuble bas / TV | [BESTÅ 180](https://www.ikea.com/fr/fr/p/besta-banc-tv-avec-portes-blanc-lappviken-blanc-s89330691/), [HEMNES](https://www.ikea.com/fr/fr/p/hemnes-banc-tv-teinte-blanc-brun-clair-50413526/) | `modern_wooden_cabinet` | modèle maison (banc chêne et acier ; `drawer_cabinet`, commode de 1,88 m, reste en alternative) | `ClassicConsole_01` |
| Table à manger 4 pers. | [LISABO 140 × 78](https://www.ikea.com/fr/fr/p/lisabo-table-plaque-frene-70294339/) | `wooden_table_02` | modèle maison (acier + chêne) | modèle maison (noyer) |
| Chaises × 4 | [LISABO](https://www.ikea.com/fr/fr/p/lisabo-chaise-frene-00457235/), [ODGER](https://www.ikea.com/fr/fr/p/odger-chaise-anthracite-50457313/) | `painted_wooden_chair_01` | `dining_chair_02` | `gallinera_chair` |
| Plante | [FEJKA](https://www.ikea.com/fr/fr/p/fejka-plante-artificielle-interieur-exterieur-monstera-60615232/) | `potted_plant_02` | `potted_plant_01` | `potted_plant_02` |

Les identifiants `xxx_01` sont des modèles **Poly Haven (CC0)**. « Modèle maison » = généré dans le code (pas de licence
tierce), utilisé là où Poly Haven n'a rien de crédible (pas de canapé scandinave, pas de table à manger industrielle).

## 4. Assets et licences
- **Poly Haven** : CC0, usage commercial libre, attribution non obligatoire (créditée quand même dans l'app). OK.
- **ambientCG** : CC0. OK (pas nécessaire pour la démo).
- **Sketchfab CC-BY** : le téléchargement passe par l'API Sketchfab, qui exige un compte et un jeton OAuth. Je ne crée pas
  de compte à ta place. Pour l'utiliser : crée un compte, génère un jeton API, et on ajoute un script qui vérifie la
  licence CC-BY de chaque modèle au téléchargement. Les crédits CC-BY sont déjà affichés dans l'app (écran « Crédits »).
- **IKEA** : références de dimensions et de style seulement (liens ci-dessus).
- Licence floue rencontrée : aucune pour l'instant.
- Textures utilisées dans la démo (Poly Haven, CC0, voir `assets/sources.json`) : `floor-tiles-vm3562` (carrelage beige en
  pose décalée) et `wall-paint-plaster` (relief seul, couleur unie). Le carreau du modèle reste plus grand et plus orangé que
  sur les photos 3 et 7 (petit format beige clair) : à reprendre. `floor-laminate-light` est téléchargée mais pas encore utilisée.

## 5. Plan priorisé

Impact : effet sur la fidélité perçue et sur la démo client. Effort : S < 0,5 j · M ≈ 1 j · L > 2 j.

| Prio | Action | Impact | Effort |
|---|---|---|---|
| P0 | Corriger `listing` : récupérer les 24 originaux (dont les plans) | fort (toutes les maisons) | S |
| P0 | Meubles hors du GLB : catalogue chargé à la volée, aménagement par bien, édition à l'unité (retirer, remplacer, déplacer, tourner), état sauvegardé | fort (cœur produit) | L → **fait pour le séjour** (testé, voir §7) |
| P0 | Textures PBR réelles + compression KTX2 (`optimize-glb.mjs`, `ktx2-encoder`) | fort | M → **fait pour le séjour** |
| P0 | Recaler `vm3562.json` sur les plans cotés (emprise 7,97 m, garage 1 place, pièces, palier central, 2 SdB à l'étage) | fort | M → **fait** (branche `feat/vm3562-realisme`, voir `docs/RECALAGE_vm3562.md`) |
| P0 | Escalier `winder` (deux quarts tournants, 15 × 18 cm) + garde-corps bois à balustres + trémie 2,07 × 1,87 m | fort (défaut le plus visible) | M → **fait** : type `winder` dans le générateur, trémie 2,02 × 1,87 m |
| P1 | Matériaux par pièce (carrelage RDC, stratifié étage, faïence cuisine/SdB) | fort | M → **en partie** : sol par niveau (carrelage RDC, stratifié étage) ; pas encore par pièce ni faïence |
| P1 | Éclairage intérieur (lumière d'appoint en visite, exposition) | fort | S → **en partie** : appoint en mode visite seulement, aucune lampe modélisée |
| P1 | Corriger B1 (plafond décalé de 2 mm) et la dalle à 1 cm du terrain | moyen | S → **B1 fait**, dalle non |
| P1 | Équipements fixes (évier, douches, lavabos, placards, convecteurs, volets) | moyen | M |
| P2 | `plan:check` : comparer aussi les cotes (largeur × profondeur) et la position des pièces, pas seulement les m² | moyen | S |
| P2 | Profil mobile (ombres, DPR), `prefers-reduced-motion` côté JS, cibles tactiles 44 px | moyen | S → **en partie** : DPR 1,5, ombre 1024, reduced-motion JS faits ; cibles 44 px non vérifiées |
| P2 | Sketchfab CC-BY (après création d'un compte et d'un jeton par toi) | moyen | S |

## 6. Zone témoin retenue pour la démo : le séjour

Le séjour est la seule zone où « meubles d'origine éditables » a un sens (l'entrée et le palier n'ont aucun meuble),
c'est la pièce la mieux documentée (photos 3 et 7) et sa géométrie se corrige sans déplacer le reste de la maison.
L'escalier et le palier demandent de recaler toute la fiche (trémie, palier central, cuisine, vestibule) : c'est le
premier chantier de l'étape 3, détaillé ci-dessus.

## 7. État réel de la démo séjour (reprise du 20/12/2026, soir)

**Aménagement refait** (`public/data/layouts/vm3562.json`, une raison par meuble dans le champ `why`), validé par Matt :
salon côté jardin, repas côté rue. Schéma coté et justification : [AMENAGEMENT_vm3562.md](AMENAGEMENT_vm3562.md).

**Vérifié dans le navigateur** par `npm run smoke` (Chrome headless SwiftShader, desktop 1440 × 900 et mobile 375 × 812 DPR 3
avec CPU ralenti ×4) : dans les 3 styles, aucun meuble dans un mur ni sur un autre ; retirer / remettre, remplacer, glisser
(butée au mur), pivoter (15° accepté, 90° du meuble TV contre le mur refusé), recharger (état conservé), vider / remeubler,
ouvrir la fiche au doigt ; aucune erreur en console. Pour comparaison, l'ancien aménagement échouait : fauteuil dans le mur
en industriel et fauteuil sur le meuble TV dans deux styles.

**Images/s** : 2,2 (desktop) et 5,5 (mobile émulé) **en rendu logiciel SwiftShader**, donc sans valeur pour un vrai
téléphone. Mesure réelle à faire : ouvrir `#/bien/vm3562?fps` sur le téléphone (compteur en haut à droite).
Scène séjour meublé : ≈ 250 appels de dessin et 129 000 triangles en desktop, 198 appels et 102 000 triangles en mobile.

**Poids** (fichiers téléchargés pour une visite du séjour) :

| Élément | Poids |
|---|---|
| Maison `vm3562.glb` (Draco) | 0,15 Mo |
| Textures sol + murs (KTX2) | 2,3 Mo |
| Meubles style scandinave | 7,1 Mo (plante 2,1 Mo) |
| Meubles style industriel | 7,3 Mo (plante 2,8 Mo) |
| Meubles style classique | 8,2 Mo (plante 2,8 Mo) |
| JS (three + app) | ≈ 1 Mo (≈ 0,3 Mo gzip) |

**Corrigé pendant la reprise** : barre des niveaux et fiche meuble recouvertes par le dock à 375 px ; table basse classique
(1,44 m → 1,10 × 0,60 m, modèle maison, aucune table CC0 « classique » de 1,0 à 1,2 m sur Poly Haven) ; meuble TV industriel
(commode haute de 1,88 m → banc bas) ; téléviseur 55" ajouté sur les meubles TV bas.

**Toujours faux ou pas fait** :
- Porte séjour → dégagement décalée de ≈ 40 cm vers le jardin (modèle y 0,32 → 1,05, plan coté y -0,12 → 0,80), parce que
  `int_cuisine` (y = 0,25) coupe le dégagement en deux. À corriger avec l'entrée et l'escalier (étape 3).
- Glisser un meuble ne bute que sur les murs : il peut passer sur un autre meuble.
- Plantes lourdes (2,1 et 2,8 Mo) : `maxTris` plus bas ou textures 512 px pour mobile.
- Badge « Modèle approximatif » toujours affiché : juste pour la maison, plus pour le séjour.
- Matériaux par pièce, éclairage réel, équipements fixes (convecteur sous la porte-fenêtre rue visible photo 3).
