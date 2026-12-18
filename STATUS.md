# Suivi de livraison

## Lot 1 — socle testé sur données synthétiques

- engine.py et test_engine.py couvrent T01 à T05. La valorisation Black-Scholes, son inversion et le contrat inverse sont accessibles en Python uniquement.
- web/registry.json contient les 114 identifiants et descriptions consultables via HELP. Le test vérifie l’inventaire et la reproductibilité du jeu, sans valider les 114 algorithmes.
- app.py et web/desk.js fournissent les trois paniers, scénario, sauvegarde SQLite, réouverture et export. Séance fixe, graphique de prix, devise EUR et heure de Paris. À construire pour l’interface étendue : personnalisation des espaces, indicateurs, palette complète et flux.

## Lot 2 — partiel

- Testé dans replay.py et test_engine.py : prix bid/ask, qualité, neutralité d’une modification future sur le préfixe, exécution suivante et clôtures seules (partie de T08).
- Prochaine tâche : modéliser publication, réception et révision et valider T06. Poursuivre T07 à T10 avec séquences, OHLC, calendriers et comptabilité. Le rejeu actuel est limité au spot USD sans persistance des imports.
- T11 testé sur les parcours du socle. smoke.py bloque les requêtes navigateur externes, teste filtre, aide, quantité invalide, ajout des trois lots, sauvegarde, redémarrage du serveur, réouverture, export chiffré et fin du rejeu exemple. Le test contrôle le débordement horizontal de page, sans comparaison visuelle pixel par pixel.

## Validation de cette version

9 tests unittest réussis. Parcours Chromium réussis en 1366 × 768, 1920 × 1080 et 390 × 844. Aucun flux observé testé.

## Lots 3 à 8 — à construire

Chaînes et surfaces, courbes FX, comparaison de places, microstructure, recherche, prévisions, allocation, journal et connecteurs. Les 114 moteurs avancés, la matrice de compatibilité et T12 à T27 restent à construire. Aucun accès fournisseur configuré.
