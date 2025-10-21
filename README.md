# AI Agent Cloud Platform

Une plateforme d'agent IA intelligente construite avec Pydantic AI qui combine RAG (Retrieval Augmented Generation), mémoire à long terme, recherche web, analyse d'images et capacités d'exécution de code. Cette plateforme est conçue pour fonctionner entièrement dans le cloud avec des services managés.

## Vue d'ensemble

Un agent IA conversationnel avec une interface Streamlit épurée, permettant d'interroger vos documents Google Drive, de rechercher sur le web, d'analyser des images et d'exécuter du code Python de manière sécurisée. L'agent utilise Supabase comme base de données vectorielle et Postgres pour la mémoire à long terme.

## Fonctionnalités

- **RAG Google Drive**: Interrogez vos documents Google Drive avec une recherche sémantique intelligente
- **Mémoire à Long Terme**: L'agent se souvient du contexte des conversations précédentes
- **Recherche Web**: Recherche en temps réel sur internet via l'API Brave
- **Analyse d'Images**: Analysez et décrivez des images avec des modèles de vision
- **Exécution de Code**: Génération et exécution sécurisée de code Python
- **Support Multi-LLM**: Compatible OpenAI et OpenRouter
- **Interface Streamlit**: Interface de chat moderne et épurée

## Structure du Projet

```
AI-AGENT-CLOUD/
├── .env.example                    # Exemple de variables d'environnement
├── .gitignore                      # Fichiers à ignorer par Git
├── requirements.txt                # Dépendances du projet principal
├── README.md                       # Documentation du projet
│
├── agent.py                        # Implémentation principale de l'agent Pydantic AI
├── clients.py                      # Configuration des clients pour LLMs, bases de données et mémoire
├── prompt.py                       # Template du prompt système
├── tools.py                        # Implémentations des outils de l'agent
├── chat_ui.py                      # Interface utilisateur Streamlit
│
├── sql/                            # Scripts SQL pour la base de données
│   ├── documents.sql               # Table des documents avec embeddings vectoriels
│   ├── document_metadata.sql       # Table de métadonnées des documents
│   ├── document_rows.sql           # Table pour les données tabulaires
│   └── execute_sql_rpc.sql         # Fonction RPC pour exécuter des requêtes SQL
│
├── RAG_Pipeline/                   # Pipeline de traitement RAG
│   ├── requirements.txt            # Dépendances du pipeline RAG
│   ├── README.md                   # Documentation du pipeline RAG
│   │
│   ├── common/                     # Fonctionnalités RAG communes
│   │   ├── db_handler.py           # Opérations DB pour RAG
│   │   └── text_processor.py       # Préparation du texte pour la DB vectorielle
│   │
│   └── Google_Drive/               # Intégration Google Drive
│       ├── config.json             # Configuration du pipeline Google Drive
│       ├── credentials.json.template # Template pour les identifiants Google Drive
│       ├── main.py                 # Point d'entrée du pipeline RAG Google Drive
│       ├── drive_watcher.py        # Logique de traitement des fichiers
│       └── tests/                  # Tests unitaires
│           ├── conftest.py
│           └── test_drive_watcher.py
│
└── .streamlit/                     # Configuration Streamlit
    └── config.toml                 # Paramètres de l'interface
```

## Instructions d'Installation

### Prérequis

- Python 3.11+
- Projet Supabase
- Clés API pour le fournisseur LLM (OpenAI ou OpenRouter)
- Clé API Brave
- Identifiants API Google Drive

### Configuration de l'Environnement

1. Clonez le dépôt :

```bash
git clone https://github.com/Authenlink/ai-agent-cloud.git
cd ai-agent-cloud
```

2. Créez et activez un environnement virtuel pour l'agent :

```bash
# Créez un environnement virtuel
python -m venv venv

# Activez l'environnement virtuel
# Sur Windows :
venv\Scripts\activate
# Sur macOS/Linux :
source venv/bin/activate

# Installez les dépendances
pip install -r requirements.txt
```

3. Créez un environnement virtuel séparé pour le pipeline RAG :

```bash
# Naviguez vers le répertoire RAG Pipeline
cd RAG_Pipeline

# Créez un environnement virtuel
python -m venv venv

# Activez l'environnement virtuel
# Sur Windows :
venv\Scripts\activate
# Sur macOS/Linux :
source venv/bin/activate

# Installez les dépendances
pip install -r requirements.txt
```

4. Créez un fichier `.env` en copiant le fichier `.env.example` :

```bash
# Depuis le répertoire principal du projet
cp .env.example .env
```

5. Configurez votre fichier `.env` avec les valeurs appropriées :

### Configuration de l'Environnement

#### Configuration du LLM

```env
# Le fournisseur pour votre LLM (openai ou openrouter)
LLM_PROVIDER=openai

# URL de base pour l'instance compatible OpenAI
# OpenAI : https://api.openai.com/v1
# OpenRouter : https://openrouter.ai/api/v1
LLM_BASE_URL=https://api.openai.com/v1

# Clé API pour votre fournisseur LLM
LLM_API_KEY=your_api_key_here

# Le modèle LLM à utiliser (doit supporter les outils/appels de fonction)
# Exemple OpenAI : gpt-4o-mini
# Exemple OpenRouter : anthropic/claude-3.7-sonnet
LLM_CHOICE=gpt-4o-mini

# LLM Vision pour l'analyse d'images
VISION_LLM_CHOICE=gpt-4o-mini
```

#### Configuration des Embeddings

```env
# Le fournisseur pour votre modèle d'embedding
EMBEDDING_PROVIDER=openai

# URL de base pour le modèle d'embedding
EMBEDDING_BASE_URL=https://api.openai.com/v1

# Clé API pour votre fournisseur de modèle d'embedding
EMBEDDING_API_KEY=your_api_key_here

# Le modèle d'embedding à utiliser
# Exemple OpenAI : text-embedding-3-small
EMBEDDING_MODEL_CHOICE=text-embedding-3-small
```

#### Configuration de la Base de Données

```env
# URL de la DB Postgres pour mem0 (mémoire à long terme)
# Format : postgresql://[user]:[password]@[host]:[port]/[database_name]
DATABASE_URL=postgresql://postgres:password@host:5432/database

# Configuration Supabase pour RAG
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_KEY=your_supabase_service_key
```

#### Configuration de la Recherche Web

```env
# Clé API Brave pour la recherche web
BRAVE_API_KEY=your_brave_api_key
```

## Configuration de la Base de Données

1. Créez un projet Supabase sur [https://supabase.com](https://supabase.com)

2. Créez les tables nécessaires en exécutant les scripts SQL dans le répertoire `sql` :

   - Naviguez vers l'Éditeur SQL dans Supabase
   - Exécutez chacun des scripts SQL suivants :
     - `sql/documents.sql` : Crée la table documents avec les embeddings vectoriels
     - `sql/document_metadata.sql` : Crée la table de métadonnées des documents
     - `sql/document_rows.sql` : Crée la table pour les données tabulaires
     - `sql/execute_sql_rpc.sql` : Crée la fonction RPC pour exécuter des requêtes SQL

   **Note :** Le script `execute_sql_rpc.sql` crée une fonction RPC sécurisée qui permet à l'agent d'exécuter des requêtes SQL en lecture seule sur vos données de documents.

## Exécution du Pipeline RAG

Le Pipeline RAG traite les documents de Google Drive et les stocke dans la base de données vectorielle pour récupération par l'agent.

### Pipeline Google Drive

1. Configurez les identifiants de l'API Google Drive :

   - Allez sur la [Console Google Cloud](https://console.cloud.google.com/)
   - Créez un nouveau projet
   - Activez l'API Google Drive (recherchez Google Drive en haut et cliquez sur "Activer")
   - Créez des identifiants OAuth 2.0 (choisissez "Application de bureau" lorsque le type d'application vous est demandé)
   - Téléchargez le fichier JSON des identifiants
   - Copiez le contenu dans `RAG_Pipeline/Google_Drive/credentials.json` (utilisez `credentials.json.template` comme référence)

2. [Optionnel] Configurez le pipeline Google Drive :

   - Vous pouvez modifier `RAG_Pipeline/Google_Drive/config.json` pour spécifier un dossier par défaut à surveiller
   - Ou utilisez l'argument `--folder-id` lors de l'exécution pour spécifier un dossier spécifique

3. Activez l'environnement virtuel du Pipeline RAG :

   ```bash
   # Naviguez vers le répertoire RAG Pipeline
   cd RAG_Pipeline

   # Activez l'environnement virtuel
   # Sur Windows :
   venv\Scripts\activate
   # Sur macOS/Linux :
   source venv/bin/activate
   ```

4. Exécutez le pipeline Google Drive :
   ```bash
   python Google_Drive/main.py
   ```
   - À la première exécution, vous serez invité à vous authentifier avec Google

Ce script s'exécutera maintenant en continu et vérifiera chaque minute (configurable avec `--interval [secondes]`) s'il y a de nouveaux fichiers, des fichiers mis à jour ou supprimés et les synchronisera avec la base de connaissances Supabase. Il recherchera également récursivement dans tous les sous-dossiers !

## Exécution de l'Agent

### Exécution de l'Interface Streamlit

1. Activez l'environnement virtuel de l'agent :

   ```bash
   # Activez l'environnement virtuel
   # Sur Windows :
   venv\Scripts\activate
   # Sur macOS/Linux :
   source venv/bin/activate
   ```

2. Exécutez l'interface Streamlit :

   ```bash
   streamlit run chat_ui.py
   ```

3. Ouvrez votre navigateur et naviguez vers l'URL affichée dans le terminal (typiquement http://localhost:8501)

## Points d'attention

Voici les 5 problèmes les plus courants lors de la configuration :

1. **Dimensions des embeddings incompatibles**
   - Les modèles OpenAI utilisent 1536 dimensions pour `text-embedding-3-small`
   - Si vous changez de modèle d'embedding, vous devez recréer vos tables Supabase avec les bonnes dimensions
   - Vérifiez la dimension dans le script `sql/documents.sql` avant de l'exécuter

2. **Modèle LLM sans support des appels de fonction**
   - Tous les modèles ne supportent pas les function calling (requis par Pydantic AI)
   - Pour OpenAI : utilisez `gpt-4o-mini`, `gpt-4o`, ou `gpt-4-turbo`
   - Pour OpenRouter : vérifiez que le modèle supporte les "tools" dans sa documentation

3. **Erreurs de connexion à Supabase**
   - Vérifiez que vous utilisez bien le `SUPABASE_SERVICE_KEY` et non la clé publique
   - Le format de `DATABASE_URL` doit être exact : `postgresql://user:password@host:5432/database`
   - Consultez les logs Supabase (section "Logs" -> Postgres) pour les détails d'erreur

4. **Credentials Google Drive exposés**
   - Ne committez JAMAIS le fichier `credentials.json` dans Git
   - Utilisez toujours `credentials.json.template` comme référence
   - Ajoutez `credentials.json` et `token.json` au `.gitignore`

5. **Pipeline RAG qui ne trouve pas les documents**
   - Assurez-vous que l'ID du dossier Google Drive est correct
   - Vérifiez que les permissions OAuth incluent l'accès en lecture à Google Drive
   - Le premier scan peut prendre du temps si vous avez beaucoup de documents
   - Consultez les logs du pipeline pour voir les fichiers traités

## Sécurité

- Toutes les clés API et secrets doivent être stockés dans le fichier `.env`
- Le fichier `credentials.json` contient des secrets sensibles et ne doit jamais être commité
- Utilisez toujours les templates fournis (`.env.example`, `credentials.json.template`) comme référence

## Contribution

Les contributions sont les bienvenues ! N'hésitez pas à ouvrir une issue ou une pull request.

## Licence

Ce projet est fourni à des fins éducatives.
