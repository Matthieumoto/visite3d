# Reste à faire (priorisé)

État : MVP fonctionnel (viewer, UI, données, pipeline plan→GLB testé avec Blender 5.3 via `bpy`).
Pipeline v2 (déc. 2026) : formes courb## Fait (v2)
- Murs courbes, fenêtres cintrées/rondes, toits croupe/pignon/appentis/plat multi-parties, lucarnes, cheminées, auvents, garage annexe, escalier hélicoïdal, sous-sol.
- `plan:check` (validation + aperçu du plan, superposition d'image), `listing` (annonce → fiche), `assets` (Poly Haven CC0), skill « nouvelle maison ».
- Viewer : façade séparée des murs intérieurs, barre des niveaux (masque toit et étages), paramètres d'URL.

## P0 — Prochaines étapes
1. **Vrai plan de VM3562** : le modèle actuel est approximatif (photos + surfaces). Avec le plan : corriger `blender/plans/vm3562.json`, `npm run house`.
2. **Lancer `npm run assets` sur un poste normal** (hôtes bloqués en sandbox) puis régénérer les maisons : meubles et textures réels.
3. **Escalier quart tournant** (celui de VM3562), balcons, garde-corps de terrasse.
4. **Plan image → JSON semi-automatique** : aujourd'hui Claude lit l'image et écrit la fiche, `plan:check` superpose pour vérifier. Étape suivante : détection des murs (OpenCV).
5. Viewer : charger les meubles .glb à la volée (catalogue) pour changer un meuble sans régénérer la maison.

r `public/textures/README.md`) : parquets, carrelages, crépis, tuiles, granit, métal.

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
