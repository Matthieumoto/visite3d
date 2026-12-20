# Recalage de la maison VM3562 sur les plans cotés

Branche `feat/vm3562-realisme`, 20/12/2026. Source : plans de l'annonce, photo 23 « Niveau 0 » (≈ 152,5 px/m)
et photo 24 « Niveau 1 » (≈ 116 px/m). Les photos ne sont pas dans le dépôt (droits de l'agence).

## Repère et conversion

Repère du plan : X vers l'est, Y vers le jardin, façade rue = -Y, origine inchangée (le séjour validé garde ses cotes).

| Plan | X (m) | Y (m) |
|---|---|---|
| p23 (RDC) | -5,15 + (px - 206) / 152,5 | 4,10 - (py - 23) / 152,5 |
| p24 (étage) | -5,15 + (px - 24) / 116 | 4,10 - (py - 97) / 116 |

Les murs ont été relevés comme rectangles sombres (canvas, au pixel), puis convertis. Écart de lecture : ± 3 cm.

## Ce qui a changé

| Élément | Avant | Après (plan coté) |
|---|---|---|
| Corps habitable RDC | 10,0 × 8,0 m | 7,76 × 8,25 m + mur mitoyen garage 0,40 m (7,97 m hors tout) |
| Garage | « double », 4,6 m, aile x = 5 → 9,6 | 1 place, aile x = 2,60 → 6,38, avancée côté rue jusqu'à y = -5,52 |
| Murs extérieurs | 0,25 m | 0,40 m (61 px au RDC, 47 px à l'étage) |
| Cloisons | 0,10 m | 0,14 m (21 px / 16 px) |
| Entrée | x ≈ 2 | x = -0,33 → 0,59 |
| Cuisine | rectangle 4,35 × 3,45 | L de 3,89 × 3,88 (hors tout), porte vitrée jardin, porte garage, porte vestibule |
| Vestibule | 3,9 × 2,15 | 2,42 × 3,45, escalier, placard, rangement près de l'entrée |
| Porte séjour → dégagement | décalée de 40 cm | y = -0,12 → 0,80 (comme le plan) |
| Escalier | droit, 14 × 19,3 cm, 3,75 m | deux quarts tournants à gauche, 15 × 18 cm, giron ≈ 28 cm, marches ouvertes, limons et garde-corps bois, placard dessous ouvert sur la cuisine |
| Trémie | 1,0 × 3,85 m le long de la façade | 2,02 × 1,87 m au centre de l'étage |
| Étage | palier côté rue, 1 SdB | palier central 4,14 × 2,65, 5 chambres, 2 salles de bains, 2 rangements |
| Garde-corps | verre | bois (lisses + balustres) |
| Sol de l'étage | carrelage | stratifié clair (`look.floorByLevel`) |
| Conduit de cheminée | x = -4,45, y = 0,7 | x = -4,51, y = -0,93 (bloc plein du plan p24, chambre 4) |

## Lectures incertaines (à confirmer sur place ou avec d'autres photos)

- **Sens de l'escalier** (corrigé avec Matt, d'après la photo 2) : première volée vers l'est le long du vestibule,
  deux quarts tournants à gauche, volée haute vers l'ouest au fond, arrivée vers l'ouest sur le palier (flèche du plan p24).
- **Pièce grise près de l'entrée** (0,82 → 2,41 × -3,75 → -2,78) : porte sur le vestibule, sans nom sur le plan.
  Les photos parlent de « placard / WC » : marquée « WC » (avis de Matt), sans sanitaire modélisé.
- **Placards fermés** de l'étage (à côté de la SdB est) : murs du plan, sans porte dessinée, donc sans porte.
- **Fenêtres** : seulement celles du plan. Hauteurs d'allège non cotées : valeurs par défaut, sauf la petite
  fenêtre de la SdB rue (allège 1,20 m).
- **Garage** : le plan ne le dessine pas. Largeur déduite de l'étage (11,53 m - 7,97 m), porte de 2,40 m centrée.
- Les surfaces de l'annonce sont des **longueur × largeur hors tout** (ex. cuisine 3,89 × 3,88 = 15,09 m²) : les
  polygones en L donnent moins, d'où les avertissements de `plan:check` sur la cuisine, le vestibule et le palier.
