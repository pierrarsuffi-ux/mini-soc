# 🛡️ Mini-SOC

Un mini centre de surveillance de sécurité : il analyse des logs de connexion, détecte les comportements suspects grâce au Machine Learning et permet de poser des questions en langage naturel à un assistant IA.

> 🚧 Projet en cours de construction.

## 🎯 Objectifs

Ce projet démontre cinq domaines de l'informatique :

| Domaine | Dans ce projet |
|---|---|
| Data Engineering | Pipeline d'ingestion et de stockage des logs |
| Machine Learning | Détection d'anomalies et évaluation des modèles |
| AI Engineering | Assistant LLM avec RAG |
| Architecture logicielle | API, services séparés, Docker |
| Cybersécurité | Thème du projet et sécurisation du système |

## 🗺️ Avancement

- [x] Mise en place du dépôt
- [x] Générateur de logs (connexions normales, force brute, compte volé)
- [x] Pipeline de données : chargement dans DuckDB et calcul des features en SQL
- [x] Première détection par règle
- [x] Modèles de détection : supervisé (Random Forest) et non supervisé (Isolation Forest)
- [ ] API et assistant IA
- [ ] Sécurisation et intégration continue

## ⚙️ Fonctionnement actuel

```mermaid
flowchart LR
    A[generator.py] -->|logs JSON Lines| B[ingest.py]
    B -->|table raw_logs| C[features.py]
    C -->|table features| D[model.py<br/>Random Forest]
    C -->|table features| G[anomaly.py<br/>Isolation Forest]
    A -->|logs JSON Lines| E[rules.py]
    D --> F[Alertes]
    G --> F
    E --> F
```

1. **`generator.py`** fabrique 340 logs de connexion SSH : des connexions normales, trois attaques par force brute et cinq connexions suspectes depuis des IP d'attaquants.
2. **`ingest.py`** charge ces logs dans une base **DuckDB** (table `raw_logs`).
3. **`features.py`** calcule en SQL, pour chaque connexion, des caractéristiques qui ne regardent **que le passé** (fonctions de fenêtre) : échecs et comptes essayés par la même IP dans les 5 minutes précédentes, première connexion de ce compte depuis cette IP…
4. **`rules.py`** applique une règle écrite à la main : un même compte connecté depuis deux IP différentes en moins d'une minute.
5. **`model.py`** entraîne un **Random Forest** (supervisé) sur 70 % des connexions et l'évalue sur les 30 % restants.
6. **`anomaly.py`** utilise un **Isolation Forest** (non supervisé) : il ne voit jamais les labels et repère les connexions inhabituelles.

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

## 🚀 Lancer le projet

```bash
git clone https://github.com/pierrarsuffi-ux/mini-soc.git
cd mini-soc
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (sur macOS/Linux : source .venv/bin/activate)
pip install -r requirements.txt

python src/minisoc/generator.py   # génère les logs
python src/minisoc/ingest.py      # les charge dans DuckDB
python src/minisoc/features.py    # calcule les features
python src/minisoc/rules.py       # lance la règle de détection
python src/minisoc/model.py       # entraîne et évalue le Random Forest
python src/minisoc/anomaly.py     # lance l'Isolation Forest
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
│   └── anomaly.py     # détection d'anomalies (Isolation Forest)
├── data/              # données générées (non publiées)
├── requirements.txt
└── README.md
```

## 🔐 Choix de sécurité

- **Données synthétiques** : aucune donnée personnelle réelle. Les IP d'attaquants utilisent les plages réservées à la documentation (RFC 5737).
- **Requêtes SQL paramétrées** : protection contre les injections SQL.
- **Rien de sensible sur GitHub** : les données, la base et l'environnement virtuel sont exclus par le `.gitignore`.
- **Dépendances à version figée** dans `requirements.txt`, pour des installations reproductibles.

## 🛠️ Technologies

Python 3.12 · DuckDB · SQL · scikit-learn