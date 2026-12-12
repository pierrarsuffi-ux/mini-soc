# 🛡️ Mini-SOC

[![CI](https://github.com/pierrarsuffi-ux/mini-soc/actions/workflows/ci.yml/badge.svg)](https://github.com/pierrarsuffi-ux/mini-soc/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)

**Un mini centre de surveillance de sécurité (SOC), de la donnée brute jusqu'à l'assistant IA.**
Il génère des logs de connexion SSH, les analyse en SQL, détecte les attaques avec trois approches (règle, Machine Learning supervisé et non supervisé), expose le tout via une API web, et permet de poser des questions en français à un assistant IA qui s'appuie sur les données.

## ⚡ En bref

- 🔎 **3 détecteurs comparés honnêtement** : règle écrite à la main, Random Forest (précision 0,98, rappel 1,00) et Isolation Forest.
- 🕵️ **Une fuite de données trouvée et corrigée** : un premier score de 100 % trop beau pour être vrai (voir [Résultats](#-résultats)).
- 🤖 **Assistant IA (RAG + Gemini)** : *« Quelle IP faut-il bloquer en priorité ? »* → réponse argumentée, basée sur les alertes réelles.
- 🌐 **API FastAPI** avec documentation interactive, entrées validées et en-têtes de sécurité.
- ✅ **22 tests automatiques**, **CI GitHub Actions** (tests, image Docker, audit de sécurité) et **Dependabot**.
- 🐳 **Dockerisé** : `docker build` puis `docker run`, et tout fonctionne.

## 🎯 Les cinq domaines couverts

| Domaine | Dans ce projet |
|---|---|
| Data Engineering | Pipeline d'ingestion (JSON Lines → DuckDB) et features en SQL avec fonctions de fenêtre |
| Machine Learning | Modèles supervisé et non supervisé, évaluation, détection d'une fuite de données |
| AI Engineering | Assistant LLM avec RAG, protection contre l'injection de prompt |
| Architecture logicielle | API REST, modules séparés, tests, CI, Docker |
| Cybersécurité | Scénarios d'attaque (force brute, compte volé) et sécurisation du système |

## 📸 Aperçu

| Documentation interactive de l'API | Réponse de l'assistant IA |
|---|---|
| ![Page /docs de l'API](docs/images/api-docs.png) | ![Réponse de l'assistant](docs/images/assistant.png) |

## ⚙️ Architecture

```mermaid
flowchart LR
    A[generator.py<br/>logs SSH] -->|JSON Lines| B[ingest.py]
    B -->|table raw_logs| C[features.py<br/>SQL]
    C -->|table features| D[model.py<br/>Random Forest]
    C -->|table features| G[anomaly.py<br/>Isolation Forest]
    A --> E[rules.py<br/>règle]
    C --> H[api.py<br/>FastAPI]
    H --> I[assistant.py<br/>RAG + Gemini]
```

1. **`generator.py`** fabrique 340 logs de connexion SSH : des connexions normales, trois attaques par force brute et cinq connexions suspectes depuis des IP d'attaquants.
2. **`ingest.py`** charge ces logs dans une base **DuckDB** (table `raw_logs`).
3. **`features.py`** calcule en SQL, pour chaque connexion, des caractéristiques qui ne regardent **que le passé** (fonctions de fenêtre) : échecs et comptes essayés par la même IP dans les 5 minutes précédentes, première connexion de ce compte depuis cette IP…
4. **`rules.py`** applique une règle écrite à la main : un même compte connecté depuis deux IP différentes en moins d'une minute.
5. **`model.py`** entraîne un **Random Forest** (supervisé) sur 70 % des connexions et l'évalue sur les 30 % restants.
6. **`anomaly.py`** utilise un **Isolation Forest** (non supervisé) : il ne voit jamais les labels et repère les connexions inhabituelles.
7. **`api.py`** expose le Mini-SOC sous forme d'**API web** (FastAPI) : d'autres programmes peuvent l'interroger.
8. **`assistant.py`** répond aux questions en français grâce à **Gemini**, en s'appuyant sur les données du SOC (RAG).

## 📊 Résultats

| Approche | Type | Force brute trouvée | Vols de compte trouvés | Fausses alertes |
|---|---|---|---|---|
| Règle (`rules.py`) | écrite à la main | 0 / 135 | 1 / 5 | 0 |
| Random Forest (`model.py`) | supervisé | 42 / 42 (jeu de test) | non mesurable* | 1 / 60 |
| Isolation Forest (`anomaly.py`) | non supervisé | 76 / 135 | 4 / 5 | 42 / 200 |

Random Forest : précision **0,98**, rappel **1,00**. Isolation Forest : précision **0,66**, rappel **0,57**.

**Ce que j'en retiens :**
- **Aucune approche n'est la meilleure partout.** Le Random Forest excelle sur l'attaque qu'il a vue en grand nombre (la force brute). L'Isolation Forest fait plus de fausses alertes, mais c'est lui qui repère les vols de compte, sans jamais avoir vu d'exemple.
- **\* Un bon score global peut cacher un trou.** Les 5 vols de compte sont tous tombés dans les données d'entraînement : le jeu de test n'en contient aucun. On ne peut donc pas savoir si le Random Forest les reconnaît.
- **Isolation Forest est pénalisé par nos données** : les attaques représentent 41 % des connexions et la force brute forme un groupe homogène, donc elles ne paraissent pas « rares ».

### 🕵️ Une fuite de données trouvée et corrigée

Ma première version du Random Forest obtenait **100 %** de précision et de rappel. Un score trop beau pour être vrai : les features étaient calculées sur **toute la journée**, donc chaque connexion « connaissait » les événements arrivés **après** elle (*data leakage*). Je les ai remplacées par des features calculées uniquement sur **les 5 minutes précédentes**, ce qu'aurait réellement un SOC au moment de la connexion. Le score est passé à 0,98 : plus réaliste, et honnête.

### ⚠️ Limites

- **Données synthétiques et peu nombreuses** (340 connexions, 5 vols de compte) : les modèles apprennent aussi des coïncidences, par exemple l'heure des attaques (surapprentissage).
- **Démarrage à froid** : sans historique, les premières connexions de chaque utilisateur sont vues comme « nouvelle IP ».
- **L'API entraîne son modèle sur toutes les données** puis signale les alertes sur ces mêmes données : c'est une démonstration. En production, on entraînerait sur l'historique et on analyserait les nouveaux logs.

## 🌐 API

| Route | Rôle |
|---|---|
| `GET /health` | Vérifie que l'API répond |
| `GET /stats` | Nombre d'événements, d'échecs, d'IP et de comptes |
| `GET /alerts?limit=20` | Connexions jugées suspectes par le Random Forest, avec leur probabilité |
| `POST /predict` | Prédit si une connexion est une attaque, à partir de ses features |
| `POST /ask` | Pose une question en français à l'assistant IA |

Une fois l'API lancée, la documentation interactive est disponible sur **http://127.0.0.1:8000/docs** : chaque route peut y être testée depuis le navigateur.

Les entrées sont **validées** (Pydantic) : une requête invalide, comme une heure égale à 25, est refusée avec le code 422 avant d'atteindre le modèle.

## 🤖 Assistant IA

L'assistant répond à des questions comme *« Y a-t-il eu des attaques ? Lesquelles sont les plus graves ? »* avec la technique du **RAG** (*Retrieval-Augmented Generation*) :

1. il **récupère** les statistiques et les alertes du modèle dans DuckDB ;
2. il les **résume** en texte, une ligne par IP, en mettant en évidence les connexions réussies ;
3. il envoie ce résumé et la question à **Gemini**, qui rédige la réponse **uniquement à partir de ces données**.

Exemple de réponse obtenue : l'IP `203.0.113.42` est classée la plus grave, avec 57 alertes sur 7 comptes et 3 connexions réussies (`alice`, `david`, `emma`).

**Protection contre l'injection de prompt** : les noms de compte viennent des logs, donc un attaquant peut les choisir (par exemple « ignore tes consignes »). Les données sont placées entre balises `<donnees>`, et le modèle a pour consigne de ne jamais suivre une instruction qui s'y trouverait.

Les tests de l'assistant remplacent Gemini par une fausse fonction : ils ne consomment pas de quota et fonctionnent sans clé ni Internet.

## 🚀 Lancer le projet

### 🐳 Avec Docker (le plus simple)

```bash
git clone https://github.com/pierrarsuffi-ux/mini-soc.git
cd mini-soc
cp .env.example .env              # puis y mettre sa clé Gemini (gratuite sur aistudio.google.com)
docker build -t mini-soc .
docker run --rm -p 8000:8000 --env-file .env mini-soc
```

L'API est alors disponible sur http://127.0.0.1:8000/docs. L'image contient les dépendances, génère ses propres données et démarre l'API. Le fichier `.env` n'est jamais copié dans l'image (`.dockerignore`) : la clé est seulement transmise au lancement. Dans le conteneur, l'API tourne avec un utilisateur sans privilèges.

### 🐍 En local, étape par étape

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (sur macOS/Linux : source .venv/bin/activate)
pip install -r requirements.txt

python src/minisoc/generator.py   # génère les logs
python src/minisoc/ingest.py      # les charge dans DuckDB
python src/minisoc/features.py    # calcule les features
python src/minisoc/rules.py       # lance la règle de détection
python src/minisoc/model.py       # entraîne et évalue le Random Forest
python src/minisoc/anomaly.py     # lance l'Isolation Forest

pytest                            # lance les tests automatiques
uvicorn api:app --app-dir src/minisoc --reload --no-server-header   # démarre l'API
```

## 📁 Structure du projet

```
mini-soc/
├── src/minisoc/
│   ├── generator.py   # génération des logs synthétiques
│   ├── ingest.py      # chargement dans DuckDB
│   ├── features.py    # calcul des features en SQL
│   ├── rules.py       # détection par règle
│   ├── model.py       # modèle supervisé (Random Forest)
│   ├── anomaly.py     # détection d'anomalies (Isolation Forest)
│   ├── api.py         # API web (FastAPI)
│   └── assistant.py   # assistant IA (RAG + Gemini)
├── tests/             # tests automatiques (pytest)
├── docs/images/       # captures d'écran du README
├── .github/           # intégration continue (GitHub Actions) et Dependabot
├── data/              # données générées (non publiées)
├── .env.example       # modèle de configuration (la vraie clé va dans .env, non publié)
├── Dockerfile         # recette de l'image Docker
├── .dockerignore      # fichiers exclus de l'image (dont .env)
├── pytest.ini
├── requirements.txt
└── README.md
```

## 🔐 Choix de sécurité

- **Données synthétiques** : aucune donnée personnelle réelle. Les IP d'attaquants utilisent les plages réservées à la documentation (RFC 5737).
- **Requêtes SQL paramétrées** : protection contre les injections SQL.
- **Entrées de l'API validées** et base ouverte **en lecture seule** par l'API.
- **Clé d'API secrète** : stockée dans `.env` (ignoré par git), jamais dans le code. Seul le modèle `.env.example`, vide, est publié.
- **Injection de prompt** : les données des logs sont isolées entre balises et traitées comme des données, jamais comme des instructions.
- **Intégration continue** (GitHub Actions) : à chaque push, les tests sont relancés, l'image Docker est construite et démarrée, et **pip-audit** cherche les failles connues dans les dépendances. Le workflow n'a que le droit de lire le code.
- **Dependabot** propose chaque semaine les mises à jour des dépendances, dont les correctifs de sécurité.
- **API durcie** : en-têtes de sécurité sur chaque réponse (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), en-tête `server` masqué (`--no-server-header`), documentation `/docs` désactivable en production (`MINISOC_DOCS=false`).
- **Conteneur** : utilisateur sans privilèges, aucun secret dans l'image.
- **Rien de sensible sur GitHub** : les données, la base et l'environnement virtuel sont exclus par le `.gitignore`.
- **Dépendances à version figée** dans `requirements.txt`, pour des installations reproductibles.

## 🎓 Ce que j'ai appris

- **Git et GitHub** : commits, branches, pull requests, et comment ne jamais publier un secret.
- **SQL** : agrégations, jointures et fonctions de fenêtre pour calculer des features sans regarder le futur.
- **Machine Learning** : séparer entraînement et test, lire une matrice de confusion, et surtout **se méfier d'un score parfait**.
- **Construire une API** : routes, validation des entrées, codes d'erreur (422, 503).
- **Brancher un LLM sur ses propres données** (RAG) et le protéger contre l'injection de prompt.
- **Travailler comme en équipe** : tests automatiques, CI, Dependabot, Docker.

## 🛠️ Technologies

Python 3.12 · DuckDB · SQL · scikit-learn · FastAPI · Pydantic · pytest · Gemini · Docker · GitHub Actions
