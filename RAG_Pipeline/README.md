# Pipeline RAG (Google Drive)

Ce pipeline RAG (Retrieval Augmented Generation) traite les fichiers depuis Google Drive. Il extrait automatiquement le contenu textuel, génère des embeddings, et stocke ces informations dans une base de données Supabase avec support PGVector, permettant la recherche sémantique et la récupération pour vos applications.

## Fonctionnalités

- **Surveillance Google Drive:** Surveille Google Drive pour les changements de fichiers (création, mises à jour, suppression) dans un dossier spécifié ou sur l'ensemble du Drive.
- **Traitement de Fichiers Polyvalent:** Traite divers types de documents incluant les PDFs, documents texte, HTML, CSVs, Google Docs, Sheets, et plus (voir Types de Fichiers Supportés).
- **Extraction de Texte et Découpage Automatisés:** Extrait le contenu textuel et le divise intelligemment en morceaux gérables (par défaut : 400 caractères, configurable).
- **Génération d'Embeddings:** Crée des embeddings en utilisant le modèle d'embedding d'OpenAI (configurable via `EMBEDDING_API_KEY`).
- **Stockage Vectoriel:** Stocke les morceaux de contenu et leurs embeddings dans une base de données Supabase avec PGVector pour une recherche de similarité efficace.
- **Synchronisation Automatique:** Assure que la base de données reflète les suppressions de fichiers depuis Google Drive.

## Prérequis

- Python 3.11+
- Compte Supabase avec une base de données PGVector activée.
- Tables créées depuis les fichiers `sql/` (à côté du dossier `RAG_Pipeline`)
- Clé API OpenAI ou autre fournisseur d'embeddings.
- Identifiants API Google Drive.

## Installation

1.  **Clonez le dépôt** (si ce n'est pas déjà fait).

2.  **Naviguez vers le répertoire RAG Pipeline:**
    ```bash
    cd RAG_Pipeline
    ```

3.  **Créez et activez un environnement virtuel:**
    Il est fortement recommandé d'utiliser un environnement virtuel pour gérer les dépendances.
    ```bash
    # Créez l'environnement virtuel (ex: nommé 'venv')
    python -m venv venv

    # Activez l'environnement virtuel
    # Sur Windows (PowerShell/CMD):
    # venv\Scripts\activate
    # Sur macOS/Linux (bash/zsh):
    # source venv/bin/activate
    ```

4.  **Installez les dépendances:**
    Avec l'environnement virtuel activé, installez les packages requis:
    ```bash
    pip install -r requirements.txt
    ```

5.  **Configurez les variables d'environnement:**
    Créez un fichier `.env` dans le **répertoire racine du projet** (c'est-à-dire un niveau au-dessus du répertoire `RAG_Pipeline`, donc `../.env` depuis votre emplacement actuel si vous êtes dans `RAG_Pipeline`). Les scripts sont configurés pour le chercher là.
    ```env
    # ../.env
    EMBEDDING_MODEL_NAME=votre_choix_de_modele_embedding
    EMBEDDING_BASE_URL=url_base_de_votre_fournisseur
    EMBEDDING_API_KEY=cle_api_de_votre_fournisseur
    SUPABASE_URL=votre_url_supabase
    SUPABASE_SERVICE_KEY=votre_cle_de_service_supabase
    ```

6.  **Configuration de l'API Google Drive:**
    - Allez sur la [Console Google Cloud](https://console.cloud.google.com/).
    - Créez un nouveau projet ou sélectionnez-en un existant.
    - Activez l'API Google Drive.
    - Créez des identifiants OAuth 2.0 (Application de bureau).
    - Téléchargez le fichier JSON des identifiants. Par défaut, le pipeline s'attend à ce que ce fichier soit nommé `credentials.json` et situé dans le répertoire `Google_Drive/` (relatif à `RAG_Pipeline`, c'est-à-dire `RAG_Pipeline/Google_Drive/credentials.json`). Vous pouvez spécifier un chemin différent en utilisant l'argument `--credentials`.
    - La première fois que vous exécutez le pipeline Google Drive, il vous demandera d'autoriser l'accès via un navigateur web. Un fichier `token.json` sera créé dans le répertoire `Google_Drive/` (ou le chemin spécifié par `--token`) pour stocker votre autorisation.

## Utilisation

Assurez-vous que votre environnement virtuel est activé et que vous êtes dans le répertoire `RAG_Pipeline`.

Le pipeline surveille un dossier Google Drive (ou votre Drive entier) pour les changements.

**Commande (exécutée depuis le répertoire `RAG_Pipeline`):**
```bash
python Google_Drive/main.py [OPTIONS]
```

**Arguments:**
-   `--credentials CHEMIN_FICHIER`: Chemin vers le fichier d'identifiants de l'API Google Drive.
    (Par défaut: `Google_Drive/credentials.json`)
-   `--token CHEMIN_FICHIER`: Chemin vers le fichier token de l'API Google Drive.
    (Par défaut: `Google_Drive/token.json`)
-   `--config CHEMIN_FICHIER`: Chemin vers le fichier JSON de configuration pour le pipeline Google Drive.
    (Par défaut: `Google_Drive/config.json`)
-   `--interval SECONDES`: Intervalle en secondes entre les vérifications de changements.
    (Par défaut: 60)
-   `--folder-id ID_DOSSIER`: ID du dossier Google Drive spécifique à surveiller (et ses sous-dossiers). Si non fourni, surveille l'ensemble du Drive.
    (Par défaut: None)

**Exemples (exécutés depuis le répertoire `RAG_Pipeline`):**
```bash
# Surveiller tout Google Drive avec des intervalles de 30 secondes, en utilisant les chemins par défaut
python Google_Drive/main.py --interval 30

# Surveiller un dossier Google Drive spécifique
python Google_Drive/main.py --folder-id "votre_id_dossier_google_drive"

# Utiliser des chemins personnalisés pour les identifiants et la config (chemins relatifs à RAG_Pipeline)
python Google_Drive/main.py --credentials "./custom_creds/gdrive_creds.json" --config "./configs/drive_settings.json"
```

## Fichier de Configuration (`config.json`)

Le pipeline a son propre fichier `config.json` situé dans `RAG_Pipeline/Google_Drive/config.json`. Ce fichier vous permet de personnaliser:
-   `supported_mime_types`: Une liste de types MIME que le pipeline tentera de traiter.
-   `text_processing`:
    -   `default_chunk_size`: La taille cible pour les morceaux de texte.
    -   `default_chunk_overlap`: Le chevauchement entre les morceaux de texte.
-   Paramètres spécifiques à Google Drive:
    -   `export_mime_types`: Comment les fichiers Google Workspace sont convertis (ex: Google Docs en texte brut).
    -   `watch_folder_id`: L'ID du dossier Google Drive par défaut à surveiller (peut être surchargé par CLI).
    -   `last_check_time`: Horodatage de la dernière synchronisation (géré automatiquement par le script).

## Schéma de Base de Données

Le pipeline utilise une table `documents` dans votre base de données Supabase avec les colonnes suivantes:
-   `id` (UUID PRIMARY KEY ou SERIAL PRIMARY KEY): Identifiant unique pour le morceau.
-   `content` (TEXT): Le contenu textuel du morceau traité.
-   `metadata` (JSONB): Contient des informations sur le fichier source, telles que `file_id`, `file_name`, `source_type` ('google_drive'), etc.
-   `embedding` (VECTOR): Le vecteur d'embedding pour le morceau de contenu.

## Comment Ça Fonctionne

1.  **Initialisation & Authentification:**
    -   S'authentifie avec l'API Google Drive en utilisant les identifiants/token fournis/stockés.
    -   Se connecte à la base de données Supabase en utilisant les variables d'environnement (`SUPABASE_URL`, `SUPABASE_SERVICE_KEY`).
2.  **Surveillance Périodique:** Le pipeline vérifie périodiquement Google Drive pour les fichiers nouveaux, mis à jour ou supprimés selon le paramètre `interval`.
3.  **Traitement des Fichiers (pour les fichiers nouveaux/mis à jour):**
    -   Le fichier est téléchargé depuis Google Drive.
    -   Le contenu textuel est extrait. Pour les fichiers Google Workspace (Docs, Sheets, Slides), ils sont exportés en texte brut ou format CSV d'abord, comme défini dans `Google_Drive/config.json`.
    -   Le texte extrait est divisé en morceaux plus petits et gérables selon les paramètres `text_processing` dans `config.json`.
    -   Les embeddings sont générés pour chaque morceau de texte en utilisant le modèle spécifié par `EMBEDDING_API_KEY` et `EMBEDDING_MODEL_NAME`.
    -   Tous les enregistrements existants pour le fichier (s'il a été mis à jour) sont supprimés de la table Supabase `documents` pour éviter les doublons.
    -   Les nouveaux morceaux de texte, leurs métadonnées, et embeddings sont insérés dans la table `documents`.
4.  **Gestion des Suppressions (pour les fichiers supprimés):**
    -   Lorsqu'un fichier est détecté comme supprimé de Google Drive, tous les enregistrements correspondants (morceaux et embeddings) pour ce fichier sont supprimés de la table Supabase `documents`.

## Types de Fichiers Supportés

Le pipeline supporte une variété de types de fichiers. La liste exacte peut être trouvée et configurée dans la section `supported_mime_types` de `Google_Drive/config.json`.

Les types couramment supportés incluent:
-   PDF (`application/pdf`)
-   Texte Brut (`text/plain`)
-   HTML (`text/html`)
-   CSV (`text/csv`)
-   Microsoft Excel (`application/vnd.ms-excel`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`)
-   Microsoft Word (`application/msword`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`)
-   Google Docs, Sheets, Presentations (convertis selon `export_mime_types`)
-   Images (`image/png`, `image/jpg`, `image/jpeg`, `image/svg`)
    *Note: L'extraction de texte depuis les images (OCR) dépend des capacités du fichier sous-jacent `common/text_processor.py`.*
