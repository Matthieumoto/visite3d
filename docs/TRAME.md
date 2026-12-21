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

## 7. Demandes du 21/12/2026 (en cours, branche `feat/maison-vivante`)

| Demande de Matt | État |
|---|---|
| Accueil refait : beau, explicite, avec exemples, sans la maison de test | À faire |
| Portes : passage fluide partout (« l'un des plus gros problèmes ») | À faire |
| Escalier : collisions correctes | À faire |
| Maison vivante : chambres habillées, salon, cuisine, toilettes, tapis | À faire |
| Catalogue de meubles sur le côté, pose libre, partage | À faire |
| Ambiances (presets) réussies, avec de vrais meubles, et toutes les couleurs modifiables ensuite | À faire |
| Beaucoup plus de meubles : plusieurs modèles, tailles et styles par famille, un vrai choix (visé : plus de 200) | À faire |
| Tenir cette trame | En place |

## 8. Pistes abandonnées

- Première version dans le dépôt `c-claire.fr` (dossier `visite-3d`, bien VA16668). Abandonnée le 15/12 au profit de ce dépôt.
- Escalier droit, garde-corps en verre, arche séjour/cuisine : faux par rapport au plan.
