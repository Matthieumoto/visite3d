# Aménagement du séjour vm3562 (option A, validée le 20/12/2026)

Maison vide sur les photos : l'aménagement est un home staging plausible. Données : `public/data/layouts/vm3562.json`.

![Schéma coté](captures/vm3562/schema-option-A.png)

## Ce que dit le plan coté (photo p23, mesuré au pixel, 152,5 px/m)

| Élément | Plan coté | Modèle |
|---|---|---|
| Largeur côté rue | 4,03 m (cote 3,99) | 4,00 |
| Largeur côté jardin (partie étroite) | 3,13 m (cote 3,09) | 3,14 |
| Profondeur | 7,45 m (cote 7,43) | 7,50 |
| Longueur de la partie étroite | 2,70 m (cote 2,66) | 2,71 |
| Portes-fenêtres rue et jardin | 1,51 m, x -3,73 → -2,23 | 1,50, x -3,72 → -2,22 |
| Double porte vitrée → vestibule | 1,67 m, y -2,91 → -1,24 | 1,60, y -2,87 → -1,27 |
| Porte → dégagement (vers la cuisine) | y -0,12 → 0,80 | y 0,32 → 1,05 (décalée, voir AUDIT §7) |
| Mur ouest (pignon) | aveugle sur toute la longueur | idem |
| Mur séjour / cuisine (partie étroite) | plein, sans porte | idem |

La cuisine n'a pas d'accès direct au séjour : on passe par la porte du dégagement, au milieu de la pièce.
Les deux bouts du séjour sont donc à la même distance de la cuisine.

## Pourquoi l'option A

À 3,1 m de large, la partie jardin ne peut pas recevoir la salle à manger **et** laisser le salon côté rue sans mettre le
canapé dos à la double porte (option B, refusée). En A :

| Meuble | Place | Raison |
|---|---|---|
| Meuble TV + TV | pignon ouest, partie jardin | seul grand mur plein ; baies sur les côtés, pas de reflet |
| Canapé | dos au mur de la cuisine, face à la TV (≈ 2,3 m) | aucune porte derrière lui, baie jardin sur le côté |
| Table basse | à 30 cm du canapé | laisse 0,75 à 0,95 m vers la porte-fenêtre jardin selon le style |
| Table à manger + 4 chaises | côté rue, longueur parallèle au mur ouest | à 1,5 m de la porte vers la cuisine, éclairée par la baie rue, 1,3 m de passage côté portes |
| Fauteuil | angle rue / ouest | coin lecture à la lumière, hors du débattement des vantaux |
| Plante | angle rue / est | angle libre entre la baie et la double porte |

Circulations gardées libres : double porte ↔ porte du dégagement (1,3 à 1,6 m), double porte ↔ porte-fenêtre rue (≈ 1 m),
dégagement ↔ salon et porte-fenêtre jardin (0,75 à 0,95 m). Aucun meuble dans le débattement d'une porte.

Les photos de l'annonce confirment : deux points lumineux au plafond (un par zone), prises sur le mur ouest, convecteur sous
la porte-fenêtre rue côté est.

## Vérification

`npm run build && npm run smoke` : collisions murs et meubles dans les 3 styles, actions de la fiche, rechargement,
captures dans `blender/exports/smoke/`.

![Avant / après](captures/vm3562/avant-apres-visite.jpg)
![Les 3 styles, vue de dessus](captures/vm3562/styles-dessus.jpg)
![Mobile 375 px](captures/vm3562/mobile-375.jpg)
