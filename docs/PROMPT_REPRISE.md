# Prompt de reprise (à coller dans Claude Code)

> **Historique, 20/12/2026.** Le travail demandé ci-dessous est terminé. Pour reprendre aujourd'hui, il suffit d'écrire :
> « Lis `docs/TRAME.md`, puis continue à la partie *Où reprendre*. »

```text
Tu reprends le projet visite3d (Vite + React + TS + Three.js, pipeline Blender) : https://github.com/Matthieumoto/visite3d
Travaille sur la branche feat/demo-vm3562 (jamais sur main, pas de force push, ne touche pas aux .env).

Lis d'abord, dans cet ordre :
CLAUDE.md, docs/PASSATION_vm3562.md (état exact et reste à faire), docs/AUDIT.md, docs/CONVENTIONS.md, docs/ARCHITECTURE.md.

Objectif : terminer la démo jouable du séjour de la maison vm3562
(https://c-claire.fr/biens/maison-6-pieces-romilly-sur-seine-vm3562), puis ouvrir une PR brouillon et t'arrêter pour validation.

Règles non négociables :
1. Le plan coté de l'annonce (photo « Niveau 0 », échelle ≈ 152,5 px/m) fait foi.
   - Dimensions exactes. N'invente aucune porte, fenêtre ou cloison.
   - On aménage l'intérieur, on ne reconstruit pas la maison.
   - Toute géométrie passe par blender/plans/vm3562.json puis `npm run house`, jamais par une retouche du GLB.
2. L'aménagement doit avoir un sens pour un humain. Avant de placer un meuble, écris en une ligne pourquoi il est là.
   - Inspire-toi d'aménagements réels de pavillons comparables (séjour traversant en L, années 80-90).
   - Jamais de meuble devant une porte, une porte-fenêtre ou dans un passage ; garde environ 80 à 90 cm de circulation.
   - Canapé face à la TV ou à la vue, TV sur un mur plein, table à manger près de la cuisine, fauteuil près de la lumière.
   - Le layout actuel (public/data/layouts/vm3562.json) est à refaire : le canapé est dos à la double porte vitrée, en plein passage.
3. Assets gratuits seulement (CC0 Poly Haven/ambientCG, CC-BY crédité). Ajoute chaque asset dans assets/sources.json. Signale toute licence floue et ne l'utilise pas.
4. Respecte docs/CONVENTIONS.md (noms d'objets = contrat entre conventions.ts, CONVENTIONS.md, validate-glb.mjs et plan_to_house.py).

À faire, dans l'ordre :
a. Refais l'aménagement du séjour avec des cotes réelles.
   - Propose d'abord un schéma (vue de dessus avec cotes et circulations) et fais-le valider avant de coder.
   - Vérifie que chaque style (scandinave, industriel, classique) tient dans les mêmes emplacements sans collision.
b. Remplace la table basse « classique » (1,44 × 1,44 m, trop grande) par un modèle CC0 de 1,0 à 1,2 m.
c. Vérifie dans le navigateur, en desktop et en mobile 375 px :
   - retirer, remplacer, glisser (butée au mur), pivoter, vider/remeubler, changer de style, recharger la page ;
   - aucune erreur en console ;
   - mesure les FPS en mobile (émulation, à préciser).
d. Captures avant/après du séjour à côté des photos de l'annonce, poids final (GLB maison, meubles par style, textures).
e. Mets docs/AUDIT.md à jour (supprime ce qui n'est pas réellement fait).
f. `npm run build`, `npm run plan:check -- blender/plans/vm3562.json` et `npm run validate:glb -- public/models/vm3562.glb` doivent être verts.
g. Petits commits conventionnels, push, PR brouillon avec captures et résultats. Puis arrête-toi et attends le feu vert.
   Après validation seulement : étendre à toute la maison (entrée, escalier réel à deux quarts tournants, palier, étage) sur feat/vm3562-realisme.

Pose des questions si un choix d'aménagement n'est pas évident. Réponds en français, court et concret.
```
