# Aménagement de la maison vm3562

La maison est vide sur les photos : tout le mobilier est une proposition. Données : `public/data/layouts/vm3562.json`.
Chaque objet y a sa raison (`why`). `"fixed": true` : il reste quand on vide la maison (équipements vus sur les photos,
placards du plan, arbres et haies).

## Toute la maison

| Lieu | Intention | Ce qui a décidé des places |
|---|---|---|
| Séjour | Salon côté jardin, repas côté rue, une chaise haute au bout de la table ; le chat dort près de la porte-fenêtre | Option A, détaillée plus bas |
| Entrée | On pose ses clés et ses chaussures | Meuble à chaussures de 22 cm de profondeur, manteaux dans le placard du vestibule |
| Cuisine | On cuisine à la lumière, on mange un morceau à l'îlot ; les gamelles du chat et du chien près de la porte du jardin | Évier près de la porte vitrée ; 70 à 80 cm autour de l'îlot ; tabourets avancés sous son débord, chemin libre de l'entrée au jardin |
| WC | Cuvette, réserve de papier, deux cadres | Au fond de la pièce : la porte s'ouvre sans rien toucher |
| Garage | Une voiture, un vélo et une draisienne, l'atelier au fond, le linge | 75 cm devant la porte, 77 cm pour longer la voiture |
| Chambre 1 | Les parents | Lit au centre du mur plein, un chevet de chaque côté |
| Chambre 2 | Un ado : bureau sous la fenêtre, guitare, platine, skate | Placard dans la niche du plan |
| Chambre 3 | Les amis, et le télétravail | Lit banquette contre le mur, bureau à la fenêtre |
| Chambre 4 | Deux enfants : lits superposés, tipi, circuit, un poisson rouge sur le bureau, toise près de la porte | Le milieu reste libre pour jouer |
| Chambre 5 | Un bébé, son tapis d'éveil, un coin lecture sous des étagères nuages | Lit loin de la fenêtre et du courant d'air de la porte, table à langer à un pas |
| Salles de bains | Douche, lavabo, sèche-serviettes | Équipements vus sur les photos |
| Terrasse | Repas à la sortie de la cuisine, coin salon à la sortie du séjour, lanterne et guirlande le soir ; le chien assis près du canapé | Un mètre libre devant chaque porte ; plancha loin des murs |
| Jardin | Haies en limite, quatre arbres, potager, jeux, coin sieste, coin du feu, niche ; poulailler, abri, compost et linge au fond | Arbres loin des murs ; le milieu reste une pelouse |
| Devant la maison | Allée bordée de lavande, bornes, banc et lanterne sous l'auvent | Le chemin de la rue à la porte reste libre |

Les places sont vérifiées par `npm test` (`src/layout/house.layout.test.ts`) : aucun meuble dans un mur, dans un autre, ou devant
une porte, dans chaque style et chaque ambiance.

## Le séjour (option A, validée le 20/12/2026)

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

`npm test` pour les places, `npm run build && npm run smoke -- --gpu` pour la visite dans un vrai navigateur, `npm run smoke:walk` pour les passages.
Captures du 20/12/2026, avant la refonte :

![Avant / après](captures/vm3562/avant-apres-visite.jpg)
![Les 3 styles, vue de dessus](captures/vm3562/styles-dessus.jpg)
![Mobile 375 px](captures/vm3562/mobile-375.jpg)
