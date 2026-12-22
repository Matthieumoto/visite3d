# Visite 3D de maisons

Un site pour **visiter une maison à vendre avant de se déplacer**. On part de l'annonce (plan coté et photos), on construit
la maison en 3D aux vraies dimensions, on la meuble, et chacun s'y promène dans son navigateur, sans rien installer.

- En ligne : <https://matthieumoto.github.io/visite3d/>
- Première maison : vm3562, à Romilly-sur-Seine.
- **À lire avant toute question : [docs/TRAME.md](docs/TRAME.md)** (décisions, corrections, erreurs retenues).

## Ce qu'on peut faire sur le site

| Page | Contenu |
|---|---|
| Accueil `#/` | Ce que c'est, une maison à ouvrir étage par étage, le tour des pièces, avant et après meubles, les ambiances |
| Les maisons `#/biens` | Les biens, rangés par agent |
| Visite `#/bien/vm3562` | La maison, vue d'en haut ou à pied |

Dans la visite :

1. **Se promener** : flèches ou ZQSD et souris ; manette tactile sur téléphone. Les portes s'ouvrent seules.
2. **Meubler** : catalogue de meubles à la vraie taille, à poser, glisser, tourner, dupliquer, retirer. Tout se fait aussi au clavier.
3. **Choisir une ambiance** (neuf), puis changer chaque couleur : pièce par pièce, meuble par meuble.
4. **Changer l'heure et la saison** : le soleil suit la position réelle de la maison.
5. **Partager** : un lien contient tout l'aménagement, et l'heure choisie. Rien n'est envoyé à un serveur.

## Installer

```bash
git clone https://github.com/Matthieumoto/visite3d.git && cd visite3d
npm install
npm run dev          # http://localhost:5173
```

Node 22 ou plus. Blender 4.2 ou plus, seulement pour fabriquer une maison ou un meuble (voir [blender/README.md](blender/README.md)).

## Commandes

| Commande | Effet |
|---|---|
| `npm run dev` · `npm run build` | Site en local · version à publier dans `dist/` |
| `npm test` | Tests automatiques : pose des meubles, collisions, partage, aménagement de la maison |
| `npm run smoke -- --gpu` · `npm run smoke:walk` | Visite dans un vrai navigateur · toutes les portes et l'escalier à pied (après `npm run build`) |
| `npm run smoke:ui -- --gpu` | Petits écrans, clavier, liens reçus, gestes d'un visiteur neuf et pannes, dans un vrai navigateur (après `npm run build`) |
| `npm run house -- blender/plans/<id>.json` | Fiche plan → maison 3D, plan léger et lumière intérieure |
| `npm run plan:check -- blender/plans/<id>.json` | Vérifie la fiche plan et la dessine |
| `npm run light -- <id>` | Recalcule la lumière intérieure seule |
| `npm run layout -- "<lien partagé>"` | L'aménagement d'un lien devient celui de la maison |
| `npm run furniture -- <id>` · `npm run shades` | Fabrique un meuble · ses ombres au sol |
| `npm run photos` | Refait les images de l'accueil et les vignettes des ambiances (après `npm run build`) |
| `npm run listing -- <url>` | Récupère les informations d'une annonce |
| `npm run assets` | Télécharge les matières et modèles libres de `assets/sources.json` |

## Organisation

```
src/layout/     règles de pose, historique, partage : aucun affichage, tout est testé
src/three/      la maison en 3D : marche, portes, lumière, meubles
src/ui/ pages/  l'interface (React)
public/data/    ce qui change souvent : biens, meubles, matières, ambiances, aménagements (layouts/)
public/models/  maisons et meubles (.glb)      public/textures/  matières
blender/        fiches plan → maison ; furniture/ fabrique les meubles ; surface_textures.py les matières
scripts/        les commandes ci-dessus
docs/           trame, architecture, conventions, nouvelle maison
```

Ajouter une maison : [docs/NOUVELLE_MAISON.md](docs/NOUVELLE_MAISON.md). Fabriquer un meuble :
[blender/furniture/README.md](blender/furniture/README.md). Comprendre le code : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Publier

Chaque fusion dans `main` publie le site sur GitHub Pages (`.github/workflows/pages.yml`). Pour un autre hébergeur :
`npm run build`, puis copier `dist/` où l'on veut. Les adresses passent par `#`, aucun réglage de serveur n'est nécessaire.

## Travailler à deux

Une branche par sujet (`feat/…`, `fix/…`), une pull request, l'autre relit. Jamais directement sur `main`.
Ne pas versionner : `node_modules/`, `dist/`, `*.blend`, `blender/exports/`, les photos des annonces.

## Droits

- Meubles et matières fabriqués par le projet. Le reste vient de Poly Haven (CC0). Sources : `assets/sources.json`, reprises
  dans la visite, onglet « Le bien », bouton « Crédits ».
- Les photos des annonces appartiennent aux agences : elles restent hors du dépôt.
