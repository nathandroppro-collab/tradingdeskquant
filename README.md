# TradingDeskQuant 0.1

Terminal de recherche local en français. Démo synthétique, sans compte, sans facturation et sans connexion à un courtier. Aucune transmission d’ordre. Usage mono-utilisateur sur interface locale uniquement.

## Démarrage

Depuis le dépôt avec Python 3.12 et uv, installer les dépendances une fois avec accès à PyPI. L’interface HTML, CSS, JavaScript et Canvas est servie par FastAPI sans compilation ni CDN.

```sh
uv sync --frozen
.venv/bin/uvicorn app:app --port 8000
```

Ouvrir http://127.0.0.1:8000 dans un navigateur local. Dans le cloud, utiliser le navigateur de la machine. Pour tester dans un second terminal avec Chromium système et le port 18761 libre :

```sh
.venv/bin/python -m unittest -v
.venv/bin/python smoke.py
```

## Première étude

1. Choisir EUR/USD, DEMO100 ou BTC/USD. Le curseur lit le graphique. La fenêtre change les statistiques, la valorisation reste au dernier point.
2. Examiner « Pourquoi ce résultat ? ». Régler les frais et ajouter un lot de chaque ligne. Les frais modifiés s’appliquent aussi aux lots existants.
3. Avec les paramètres initiaux, le panier passe de +322 à −5 678 USD après un choc de −5 %. Ouvrir le contrat BTC pour modifier sa base de sortie indépendamment.
4. Sauvegarder puis retrouver l’identifiant dans le menu des études. Réinitialiser conserve les sauvegardes. Exporter le panier courant en JSON. Le ticket en attente et la disposition ne font pas partie du panier.
5. Ctrl+K ou Cmd+K filtre les symboles. Saisir HELP OF03 puis Entrée pour consulter une exigence. Échap efface le filtre.
6. Historique ouvre le rejeu indépendant. Charger l’exemple ou un CSV UTF-8 séparé par virgules (point décimal, fuseau obligatoire). Lecture ou pas à pas. Les imports restent en mémoire.

## Données, calculs et API

- GET /api/session fournit la version 1, les graines Python et 181 couples [instant ISO UTC, prix USD] par marché, du 14 mars 2025 à 13 h au même jour à 16 h UTC. Marche aléatoire générée à rebours depuis les scénarios finaux. Les séries sont illustratives et impropres à une validation prédictive.
- POST /api/run accepte le champ study de l’export. FX, OPT et BTC contiennent lots entiers et fee en USD par lot aller-retour. shock est un pourcentage appliqué aux sorties. funding est le financement reçu par BTC et basis le prix perp moins spot en USD après choc. result contient le scénario initial puis le scénario choqué. unit détaille un lot. usd et eur sont les P&L de ligne arrondis au centime le plus proche, égalités au pair, puis additionnés. Conversion fixe de 1,10 USD par EUR.
- FX vaut (bid final − 1,1002) × 100 000 USD par lot. OPT vaut 100 × (max(S−100,0) − max(S−110,0) − 2,50) USD à échéance. BTC vaut spot final − 60 000 + 60 120 − perp final + funding. Retirer les frais une fois. Hors marge, défaut, fiscalité et glissement. engine.py expose aussi bs, implied et inverse en Python. Black-Scholes européen sans dividendes, maturité en années, taux continus et volatilité en fractions annuelles. Contrat inverse en BTC égal au nominal USD signé multiplié par la différence des inverses des prix d’entrée et sortie.
- POST /api/studies prend le même corps et conserve les entrées, résultats et manifeste dans studies.sqlite. GET /api/studies liste les identifiants. GET /api/studies/{id} relit un instantané. Le navigateur recalcule les études de même manifeste.
- POST /api/replay reçoit csv (texte) et fee (USD par transaction). Voir web/example.csv. Le temps UTC désigne la disponibilité. Une hausse du milieu cible une unité longue au prochain cliché, sinon retour à zéro. Exécution à l’ask ou au bid, solde initial nul sans contrainte de financement, position ouverte marquée au bid. Les clôtures seules désactivent le calcul. Empreinte SHA-256 du texte UTF-8. Aucune profondeur ni hypothèse de volumes. Les dates dupliquées et prix croisés sont refusés.

Voir STATUS.md pour la couverture réelle.
