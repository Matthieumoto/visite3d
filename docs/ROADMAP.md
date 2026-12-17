# Reste à faire (priorisé)

État : MVP fonctionnel (viewer, UI, données, pipeline plan→GLB testé avec Blender 5.3 via `bpy`).
Tout ce qui suit n'est **pas fait**.

## P0 — Pour produire vite chaque maison
1. **Plan image → fiche JSON** : script/skill qui prend l'image du plan d'une annonce et produit `blender/plans/<id>.json`
   (détection murs/ouvertures, calage d'échelle sur une cote). Aujourd'hui : écriture manuelle ou assistée par Claude.
2. **Vrai premier bien** : modéliser « Myosotis » (VM3562, Romilly-sur-Seine) — pas de plan image sur la page c-claire.fr, mais un
   tableau pièce par pièce + visite Giraffe360 : demander le plan à l'agent (la mère de Matt), puis `npm run house`.
3. **Formes moins cubiques** : le script utilise Boolean/Bevel/Solidify. À ajouter : murs courbes (`arc`), toits en croupe
   (`"type":"hip"`), lucarnes, garage/annexes à toit plat, balcons, cheminée, escalier tournant (courbe), portes/fenêtres arrondies.
4. **Bibliothèque de meubles réels** : importer des modèles CC0 (Kenney Furniture Kit, Quaternius, Poly Haven models) → `public/models/furniture/*.glb`,
   renseigner `file` dans `furniture.json`, et faire charger/instancier ces .glb par le viewer et par `plan_to_house.py` (aujourd'hui : placeholders arrondis).
   Les hôtes polyhaven.com / ambientcg.com / kenney.nl **n'étaient pas autorisés** dans la sandbox de dev : à télécharger depuis un poste normal.
5. **Textures PBR réelles** (voir `public/textures/README.md`) : parquets, carrelages, crépis, tuiles, granit, métal.

## P1 — Qualité de rendu
- Ombres douces / AO baked ; éclairage jour/soir ; fenêtres avec lumière entrante ; skybox légère.
- Mode « photo » (capture PNG) et partage de lien avec état (style + vue) dans l'URL.
- Instancing des meubles dupliqués, LOD, chargement progressif (barre de progression).
- Mobile : tester la visite à pied (joystick), géré mais non testé sur appareil réel.

## P2 — Produit
- Page agent / lien « autres biens du même secteur » enrichi (filtre par secteur, carte).
- Vignettes des biens générées automatiquement (capture du viewer) pour `Listings`.
- Back-office léger (formulaire → `properties.json`), ou CMS headless.
- Affiliation : redirection traquée (`/go/<id>`), mentions légales, bandeau cookies si analytics.
- Analytics respectueux (Plausible) : meubles cliqués, styles préférés (argument commercial pour les agents).
- Tests : Playwright sur le viewer (le chargement WebGL logiciel via SwiftShader fonctionne en CI).

## Dette connue
- Maison procédurale et `plan_to_house.py` dupliquent la même maison (2 implémentations) — la démo pourrait être supprimée une fois un bien réel en ligne.
- Collisions par rayons axe par axe : correct pour murs orthogonaux, approximatif pour murs obliques.
- Surfaces/volumes `properties.json` : issus de polygones saisis dans la fiche, pas mesurés sur le mesh.
- Le chunk `three` pèse ~680 Ko (170 Ko gzip) ; les décodeurs Draco (≈1,3 Mo non gzip) ne sont chargés qu'à la demande.
