# Agent IA Pydantic - Dynamous AI Agent Mastery

Un agent IA puissant construit avec Pydantic AI pour le cours Dynamous AI Agent Mastery qui combine RAG Agentique (Retrieval Augmented Generation), mémoire à long terme, recherche web, analyse d'images et capacités d'exécution de code. Cet agent peut être configuré pour fonctionner avec des LLMs basés sur le cloud ou locaux. L'implémentation du pipeline RAG a également été créée de manière à ce que vous puissiez très facilement intégrer votre propre source de données comme un autre pipeline.

### L'objectif de cet agent est double :

1. Vous montrer comment construire un agent IA en Python pour passer des outils no-code à la création d'une fondation pour un agent IA véritablement prêt pour la production.

2. Démontrer un agent IA puissant (une version Python du prototype n8n) avec un large ensemble d'outils. Quel que soit l'agent IA que vous souhaitez construire pour votre propre cas d'usage, il y aura certainement des composants de cet agent (RAG, mémoire à long terme, etc.) que vous pourrez récupérer et incorporer dans votre code, même s'il n'est pas construit avec le même framework d'agent !

## Capacités de l'Agent

- **RAG Agentique**: Interrogez vos documents avec une intelligence contextuelle (Google Drive)
- **Mémoire à Long Terme**: L'agent se souvient des informations importantes des conversations précédentes
- **Recherche Web**: Recherchez sur internet en utilisant l'API Brave ou SearXNG
- **Analyse d'Images**: Analysez des images avec des LLMs capables de vision
- **Exécution de Code**: Générez et exécutez du code Python en toute sécurité
- **Support Multi-LLM**: Fonctionne avec OpenAI, OpenRouter ou des modèles Ollama locaux
- **Interface Streamlit**: Interface de chat simple pour interagir avec l'agent (interface complète dans un module ultérieur)

## Structure du Projet

```
4_Pydantic_AI_Agent/
├── .env.example               # Exemple de variables d'environnement
├── requirements.txt           # Dépendances du projet
├── agent.py                   # Implémentation principale de l'agent Pydantic AI
├── clients.py                 # Configuration des clients pour LLMs, bases de données et mémoire long terme
├── prompt.py                  # Template du prompt système
├── tools.py                   # Implémentations des outils de l'agent
├── streamlit_ui.py            # Interface utilisateur Streamlit basique
├── RAG_Pipeline/              # Composants du pipeline RAG
│   ├── common/                # Fonctionnalités RAG communes
│   │   ├── db_handler.py      # Opérations DB pour RAG
│   │   ├── text_processor.py  # Fonctions pour préparer le texte pour la DB vectorielle
│   ├── Google_Drive/          # Intégration Google Drive
│   │   ├── main.py            # Point d'entrée pour le pipeline RAG Google Drive
│   │   ├── drive_watcher.py   # Logique de traitement des fichiers Google Drive
```

## Instructions d'Installation

### Prérequis

- Python 3.11+

#### Si vous exécutez l'agent localement :

- [Package Local AI installé](https://github.com/coleam00/local-ai-packaged) (recommandé)

OU

Hébergé localement :

- Supabase
- Ollama
- SearXNG

#### Si vous n'exécutez pas l'agent localement :

- Projet Supabase
- Clés API pour le fournisseur LLM (OpenAI ou OpenRouter)
- Clé API Brave
- Identifiants API Google Drive

### Configuration de l'Environnement

1. Clonez le dépôt (si ce n'est pas déjà fait)

2. Créez et activez un environnement virtuel pour l'agent :

```bash
# Naviguez vers le répertoire du projet
cd AI_Agents_Mastery/4_Pydantic_AI_Agent

# Créez un environnement virtuel
python -m venv venv

# Activez l'environnement virtuel
# Sur Windows :
venv\Scripts\activate
# Sur macOS/Linux :
# source venv/bin/activate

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
# source venv/bin/activate

# Installez les dépendances
pip install -r requirements.txt
```

4. Créez un fichier `.env` en copiant le fichier `.env.example` :

```bash
# Depuis le répertoire principal du projet
copy .env.example .env
# Sur macOS/Linux :
# cp .env.example .env
```

5. Configurez votre fichier `.env` avec les valeurs appropriées :

### Configuration de l'Environnement

#### Configuration du LLM

```
# Le fournisseur pour votre LLM (openai, openrouter, ou ollama)
LLM_PROVIDER=openai

# URL de base pour l'instance compatible OpenAI
# OpenAI : https://api.openai.com/v1
# Ollama : http://localhost:11434/v1
# OpenRouter : https://openrouter.ai/api/v1
LLM_BASE_URL=https://api.openai.com/v1

# Clé API pour votre fournisseur LLM
LLM_API_KEY=your_api_key_here

# Le modèle LLM à utiliser (doit supporter les outils/appels de fonction)
# Exemple OpenAI : gpt-4o-mini
# Exemple OpenRouter : anthropic/claude-3.7-sonnet
# Exemple Ollama : qwen2.5:14b-instruct-8k
LLM_CHOICE=gpt-4o-mini

# LLM Vision pour l'analyse d'images
VISION_LLM_CHOICE=gpt-4o-mini
```

#### Configuration des Embeddings

```
# Le fournisseur pour votre modèle d'embedding (openai ou ollama)
EMBEDDING_PROVIDER=openai

# URL de base pour le modèle d'embedding
EMBEDDING_BASE_URL=https://api.openai.com/v1

# Clé API pour votre fournisseur de modèle d'embedding
EMBEDDING_API_KEY=your_api_key_here

# Le modèle d'embedding à utiliser
# Exemple OpenAI : text-embedding-3-small
# Exemple Ollama : nomic-embed-text
EMBEDDING_MODEL_CHOICE=text-embedding-3-small
```

#### Configuration de la Base de Données

```
# URL de la DB Postgres pour mem0 (mémoire à long terme)
# Format : postgresql://[user]:[password]@[host]:[port]/[database_name]
DATABASE_URL=postgresql://postgres:password@localhost:5432/mydb

# Configuration Supabase pour RAG
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_KEY=your_supabase_service_key
```

#### Configuration de la Recherche Web

```
# Clé API Brave (laisser vide si vous utilisez SearXNG)
BRAVE_API_KEY=your_brave_api_key

# Point de terminaison SearXNG (laisser vide si vous utilisez Brave)
# Configuration Local AI : http://localhost:8080 ou http://searxng:8080 si dans Docker
SEARXNG_BASE_URL=
```

## Configuration de la Base de Données

### Implémentation Cloud

1. Créez un projet Supabase sur [https://supabase.com](https://supabase.com) si vous ne l'avez pas déjà fait pour le prototype n8n.

2. Créez les tables nécessaires en exécutant les scripts SQL dans le répertoire `sql` :

   - Naviguez vers l'Éditeur SQL dans Supabase
   - Exécutez chacun des scripts SQL suivants :
     - `sql/documents.sql` : Crée la table documents avec les embeddings vectoriels
     - `sql/document_metadata.sql` : Crée la table de métadonnées des documents
     - `sql/document_rows.sql` : Crée la table pour les données tabulaires
     - `sql/execute_sql_rpc.sql` : Crée la fonction RPC pour exécuter des requêtes SQL

   **Note :** Vous devez exécuter le script `execute_sql_rpc.sql` même si vous avez suivi le prototype. Cela crée une fonction RPC sécurisée qui permet à l'agent d'exécuter des requêtes SQL en lecture seule sur vos données de documents.

   > **Note :** Si vous avez déjà créé ces tables pour le prototype n8n, vous pouvez ignorer cette étape. Les tables sont exactement les mêmes !

### Implémentation Locale

Si vous utilisez le package Local AI ou une instance Supabase auto-hébergée :

1. Naviguez vers l'onglet Éditeur SQL dans Supabase (http://localhost:8000 pour votre tableau de bord Supabase par défaut)

2. Exécutez les mêmes scripts SQL mentionnés ci-dessus :

   - `sql/documents.sql`
   - `sql/document_metadata.sql`
   - `sql/document_rows.sql`

   > **Important :** Pour les implémentations Ollama locales utilisant des modèles comme nomic-embed-text, vous devrez modifier les dimensions vectorielles dans les scripts SQL de 1536 à 768 (ou quelles que soient les dimensions de votre modèle d'embedding) avant de les exécuter.

   > **Note :** Vous avez peut-être déjà créé ces tables pour le prototype n8n, mais comme ce projet est unifié avec l'implémentation cloud contrairement à n8n, vous devrez supprimer et recréer les tables documents (précédemment 'documents_pg') et document_metadata !

## Exécution du Pipeline RAG

Le Pipeline RAG traite les documents de Google Drive et les stocke dans la base de données vectorielle pour récupération par l'agent.

### Pipeline Google Drive

1. Configurez les identifiants de l'API Google Drive :

   - Allez sur la [Console Google Cloud](https://console.cloud.google.com/)
   - Créez un nouveau projet
   - Activez l'API Google Drive (recherchez Google Drive en haut et cliquez sur "Activer")
   - Créez des identifiants OAuth 2.0 (choisissez "Application de bureau" lorsque le type d'application vous est demandé)
   - Téléchargez le fichier JSON des identifiants et sauvegardez-le comme `RAG_Pipeline/Google_Drive/credentials.json`

2. [Optionnel] Configurez le pipeline Google Drive :

   - Vous pouvez modifier `RAG_Pipeline/Google_Drive/config.json` pour spécifier un dossier par défaut à surveiller - Recommandé.
   - Ou utilisez l'argument `--folder-id` lors de l'exécution pour spécifier un dossier spécifique

3. Activez l'environnement virtuel du Pipeline RAG :

   ```bash
   # Naviguez vers le répertoire RAG Pipeline
   cd RAG_Pipeline

   # Activez l'environnement virtuel
   # Sur Windows :
   venv\Scripts\activate
   # Sur macOS/Linux :
   # source venv/bin/activate
   ```

4. Exécutez le pipeline Google Drive :
   ```bash
   python Google_Drive/main.py
   ```
   - À la première exécution, vous serez invité à vous authentifier avec Google

Ce script s'exécutera maintenant en continu et vérifiera chaque minute (cette valeur est configurable avec le paramètre --interval [secondes]) s'il y a de nouveaux fichiers, des fichiers mis à jour ou supprimés et les synchronisera avec la base de connaissances Supabase. Cela recherchera également récursivement dans tous les sous-dossiers de l'ID du dossier parent que vous fournissez !

## Exécution de l'Agent

### Exécution de l'Interface Streamlit

1. Activez l'environnement virtuel de l'agent :

   ```bash
   # Naviguez vers le répertoire du projet
   cd AI_Agents_Mastery/4_Pydantic_AI_Agent

   # Activez l'environnement virtuel
   # Sur Windows :
   venv\Scripts\activate
   # Sur macOS/Linux :
   # source venv/bin/activate
   ```

2. Exécutez l'interface Streamlit :

   ```bash
   streamlit run chat_ui.py
   ```

3. Ouvrez votre navigateur et naviguez vers l'URL affichée dans le terminal (typiquement http://localhost:8501)

## Dépannage

- **Incompatibilité des Dimensions Vectorielles** : Assurez-vous que les dimensions d'embedding dans votre base de données correspondent au modèle que vous utilisez. Les modèles OpenAI utilisent généralement 1536 dimensions, tandis que nomic-embed-text d'Ollama utilise 768.

- **Support des Appels de Fonction** : Tous les modèles ne supportent pas les appels de fonction. Si vous utilisez Ollama, assurez-vous d'utiliser un modèle qui supporte cette fonctionnalité (comme Qwen).

- **Connexion à la Base de Données** : Pour toute erreur de connexion à la base de données, vous pouvez vérifier les logs directement dans Supabase. Pour Supabase cloud, allez dans "Logs" -> Postgres. Pour Supabase local, vérifiez les logs du conteneur supabase-kong ainsi que du conteneur supabase-db.
