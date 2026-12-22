# Passation : démo VM3562 (branche `feat/demo-vm3562`)

> **Historique, 20/12/2026.** Ce document décrit l'état du projet à cette date et n'est plus tenu à jour.
> L'état actuel, les décisions et la suite sont dans [TRAME.md](TRAME.md).

État au 20/12/2026. Le travail s'est arrêté en cours d'étape 2 du brief, la démo jouable. **Aucune PR n'est ouverte et rien n'a été fusionné dans `main`.**

## 1. Le brief d'origine (résumé)

1. **Audit**, écrit dans `docs/AUDIT.md` sans toucher au code. Il couvre :
   - le code ;
   - la cohérence avec les photos de l'annonce (escalier, palier, ouvertures, pièces) ;
   - l'inventaire du mobilier ;
   - un plan d'action trié par impact et par effort.
2. **Démo jouable sur une seule zone témoin**, le séjour :
   - textures PBR réelles ;
   - meubles d'origine, chacun sélectionnable et modifiable : retirer, remplacer par un autre style, glisser au sol, pivoter, sans traverser les murs ;
   - un bouton « Vider / Remeubler » ;
   - ensuite, PR brouillon avec captures, puis attendre la validation.
3. **Seulement après validation** : étendre à toute la maison sur `feat/vm3562-realisme`.

Contraintes :
- jamais sur `main`, jamais de force push, ne pas toucher aux `.env` ;
- uniquement des assets gratuits et sans quota (CC0 ou CC-BY, crédités dans l'app) ;
- la géométrie passe toujours par le plan JSON puis Blender, jamais par une retouche du GLB ;
- respecter `docs/CONVENTIONS.md`.

## 2. Consignes du propriétaire du projet à respecter

- **Coller au plan coté exact et aux dimensions exactes.** Ces plans sont la photo `p23` (Niveau 0) et `p24` (Niveau 1) de l'annonce. Échelle mesurée : RDC ≈ 152,5 px/m, étage ≈ 116 px/m.
- **Ne rien inventer** : pas de porte, de fenêtre ni de cloison absentes du plan. Le but est d'aménager l'intérieur, pas de reconstruire la maison.
- **Un mobilier qui a du sens**, pratique et évident pour un humain :
  - jamais un canapé dos à une double porte ou devant un passage ;
  - laisser les circulations libres ;
  - un salon tourné vers la lumière ou vers un mur porteur pour la TV ;
  - la salle à manger près de la cuisine.
- **S'inspirer de maisons comparables**, ici un pavillon des années 80-90 avec un séjour traversant en L, et de plans d'aménagement réels, pour placer chaque meuble avec une raison.

## 3. Ce qui est fait

### Audit (`docs/AUDIT.md`, commit `fa6d290`)

Constats principaux :

- **Corps du bâtiment** : le modèle mesure 10 × 8 m alors que le plan coté donne 7,97 × 8,27 m au RDC.
- **WC inventé au RDC** : il n'existe pas sur le plan coté.
- **Escalier faux** :
  - le modèle a un escalier droit de 14 marches de 19,3 cm, pour 3,75 m de long ;
  - le réel est en bois, à deux quarts tournants, marches ouvertes, 15 hauteurs de 18 cm, giron d'environ 25 cm, emprise d'environ 2,0 × 1,8 m.
- **B1** : `ceiling_0` est coplanaire avec `floor_slab_1`, ce qui crée du z-fighting.
- **B2** : l'escalier arrive à l'intérieur du mur `int_ch34`.
- **B3** : les garde-corps ferment l'arrivée de l'escalier.
- **Garde-corps** : en verre dans le modèle, en bois en réalité.
- **Sols** : carrelage aussi à l'étage, où il y a du stratifié en réalité.
- **Plafonds** : sombres en mode visite.
- **Mobilier** : la maison est vide sur les photos, donc le « mobilier d'origine » est un home staging plausible, coté d'après des références IKEA (liens dans l'audit).
- **Sketchfab** : non utilisé, car il faut un compte et un jeton OAuth.

> ⚠️ L'audit annonce certaines choses comme « faites dans la démo » ou « amorcées ». À relire et corriger à la fin de la démo :
> - les matériaux par pièce ne sont **pas** faits : un seul matériau de sol pour toute la maison ;
> - la mesure des FPS sur mobile n'est pas faite.

### Démo séjour (non commitée avant ce push, tout est dans le commit de passation)

**Géométrie** : `blender/plans/vm3562.json` et `blender/plan_to_house.py`, régénérés avec `npm run house`.

- Séjour en L, conforme au plan coté :
  - largeur de 3,99 m côté rue ;
  - largeur de 3,09 m sur 2,66 m côté jardin ;
  - cloisons `int_sejour`, `int_sejour_retour` et `int_sejour_cuisine`.
- Ouvertures du séjour :
  - deux portes-fenêtres de 1,50 m, une côté rue et une côté jardin ;
  - la fenêtre de pignon a été retirée (elle n'existe pas) ;
  - une double porte vitrée de 1,60 m vers le vestibule ;
  - une porte simple de 0,73 m vers le dégagement, à la place de l'arche.
- Nouveautés du générateur :
  - `leaves: 2` (porte double) et `glazed: true` (vantail vitré) ;
  - ces deux champs sont ajoutés à `plan.schema.json`.
- WC inventé supprimé : murs `int_wc*`, pièce `wc` et fenêtre `wc` en façade.
- B1 corrigé : le plafond va de `wall_h - 0.02` à `wall_h`.
- Meubles du séjour retirés du GLB : ils sont désormais posés au runtime. Il reste `plant_02` dans l'entrée et les lits de l'étage.
- Résultat : GLB de 146 Ko, 11 638 triangles, `validate:glb` ✔, `plan:check` ✔.

**Viewer** :

- `src/three/FurnitureManager.ts` (nouveau) :
  - charge les meubles hors du GLB, depuis l'aménagement `public/data/layouts/vm3562.json` ;
  - normalise chaque meuble à sa boîte englobante : centré, posé au sol ;
  - gère les styles ;
  - actions : retirer, remettre, remplacer, pivoter, glisser, réinitialiser, vider, remeubler ;
  - **collisions** : l'emprise (rectangle tourné) est testée par rayons contre les murs, fenêtres, garde-corps, escaliers et vantaux de portes du niveau, et doit rester sur le plancher. Un glisser bloqué avance jusqu'au contact puis glisse le long du mur ;
  - **sauvegarde** dans `localStorage` sous la clé `visite3d:layout:vm3562`.
- `src/three/proceduralFurniture.ts` (nouveau) : canapé et tables générés dans le code, pour les emplacements sans modèle CC0 crédible.
- `src/three/HouseViewer.ts` :
  - chargeurs partagés GLTF + Draco + KTX2 ;
  - textures d'architecture en KTX2, chargées de façon asynchrone ;
  - sélection par emplacement (`uid`), avec une empreinte bleue au sol ;
  - glisser à la souris ou au doigt ;
  - éclairage d'appoint en mode visite ;
  - respect de `prefers-reduced-motion` (pas de tween ni d'autorotation) ;
  - profil mobile : DPR plafonné à 1,5 et ombre en 1024.
- `src/pages/Visit.tsx` :
  - fiche meuble : retirer, pivoter de 90° ou de 15°, réinitialiser, couleurs, « Remplacer par » avec vignettes ;
  - lien de référence IKEA présenté comme une référence de cotes, pas comme le produit ;
  - section « Mobilier » : 3 styles, liste des meubles retirés avec « Remettre », Vider / Remeubler ;
  - dialogue « Crédits » ;
  - le lien d'affiliation n'apparaît que si `affiliateUrl` existe.

**Données et assets** :

- `public/data/presets.json` : ajout de `furnitureStyles` (scandinave, industriel, classique), avec un meuble par emplacement.
- `public/data/furniture.json` : 21 entrées, avec `slot`, `style`, `source` (licence et auteur), `refName` et `refUrl` IKEA.
- 17 meubles Poly Haven CC0 dans `public/models/furniture/`, soit 22 Mo au total, entre 0,65 et 2,8 Mo par meuble :
  - compressés en Draco et KTX2 ;
  - triangles réduits si plus de 20 000 ;
  - vignettes en webp.
- Textures en KTX2 :
  - `floor-tiles-vm3562` (Poly Haven `patio_tiles`, carrelage beige à joints décalés, proche des photos) ;
  - `wall-paint-plaster` (relief seul, couleur unie #f3f1ec) ;
  - `floor-laminate-light`, pas encore utilisée.
- `look` de vm3562 dans `properties.json` : sol `floor-tiles-vm3562`, murs `wall-paint-plaster`.

**Scripts** :

- `scripts/optimize-glb.mjs` : réécrit avec l'API gltf-transform. Il passe les textures en KTX2 (ETC1S pour la couleur, UASTC+RDO pour les normales, via le paquet `ktx2-encoder`, MIT), puis applique Draco.
- `scripts/fetch-assets.mjs` :
  - provenance Poly Haven ;
  - options `--only`, `--ids`, `--force` ;
  - `reliefOnly` pour les textures dont on ne garde que le relief.

### Vérifié

- `npm run build` ✔, `validate:glb` ✔, `plan:check` ✔, console du navigateur sans erreur.
- Dans le navigateur, en desktop : sélection, remplacement, glisser avec butée contre la cloison du L, retrait, rechargement de la page (état conservé), « Remettre », changement de style.

## 4. Problèmes connus et reste à faire

1. **L'aménagement du séjour n'a pas de sens, à refaire en priorité.**
   - Le canapé est dos à la double porte vitrée, au milieu du passage vestibule → séjour.
   - Revoir toute l'implantation avec une logique d'usage :
     - salon côté rue (porte-fenêtre) ou côté jardin ;
     - TV sur un mur plein ;
     - circulation libre entre la double porte, la porte du dégagement et les portes-fenêtres ;
     - table à manger près de la cuisine.
   - Fichier concerné : `public/data/layouts/vm3562.json`. Coordonnées en repère du plan : X à droite, Y vers le jardin ; `rot` en degrés ; 0 = face avant tournée vers la rue.
2. **Table basse « classique » trop grande** : `gothic_coffee_table` fait 1,44 × 1,44 m.
   - Candidats CC0 : `CoffeeTable_01`, `coffee_table_round_01`, `side_table_01`.
   - Changer l'entrée `coffee_classique` dans `assets/sources.json`, puis lancer `npm run assets -- --only furniture --ids coffee_classique --force`.
3. **`int_cuisine` (y = 0,25) est faux.** Sur le plan coté, le mur vestibule/dégagement est à y ≈ -0,27. Il est laissé tel quel parce que l'escalier le traverse. À corriger avec l'entrée et l'escalier (étape 3).
4. **Hors démo, toujours faux** :
   - le corps du RDC est trop large (10 m au lieu de 7,97 m) ;
   - la porte d'entrée est mal placée (x ≈ 2 dans le modèle, -0,34 → 0,57 sur le plan) ;
   - escalier, palier, garde-corps (B2, B3) ;
   - sols de l'étage.
5. **Pas encore fait** :
   - captures avant/après en mobile 375 px et en desktop, à côté des photos p03 et p07 ;
   - mesure des FPS sur mobile ;
   - test complet en 375 px (fiche meuble, dock) ;
   - PR brouillon.
6. **UI** : à 1 024 px, le dock passe sur deux lignes. La surbrillance reste un peu bleue sur les meubles sombres.
7. **Poids** : un style complet charge environ 8 à 10 Mo de meubles, et les plantes sont les plus lourdes (environ 2,1 et 2,8 Mo). Pour réduire :
   - `maxTris` plus bas ;
   - textures meubles en 512 px pour mobile.
8. **Mettre à jour `docs/AUDIT.md`** pour qu'il décrive exactement ce qui est fait.

## 5. Pour reprendre

```bash
git fetch origin && git switch feat/demo-vm3562
npm ci
npm run dev                                   # http://localhost:5173/#/bien/vm3562
npm run plan:check -- blender/plans/vm3562.json
npm run house -- blender/plans/vm3562.json    # nécessite Blender (testé avec 5.2.2)
npm run assets -- --only furniture --ids <id> --force   # nécessite Internet
```

- Les photos de l'annonce ne sont pas dans le dépôt (droits de l'agence). Pour les récupérer : `npm run listing -- https://c-claire.fr/biens/maison-6-pieces-romilly-sur-seine-vm3562`. Le script ne récupère que 6 photos : les plans p23 et p24 sont sur la page de l'annonce.
- Pour piloter le viewer dans la console : `window.__viewer`, `__viewer.layout` (gestionnaire de meubles), `__viewer.setMode('walk')`, `__viewer.setFocusLevel(0)`.
- Pour revenir à l'aménagement d'origine : `localStorage.removeItem('visite3d:layout:vm3562')`.
