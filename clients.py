# ========== Imports des bibliothèques nécessaires ==========
from mem0 import Memory, AsyncMemory  # Bibliothèque pour gérer la mémoire à long terme de l'agent
from openai import AsyncOpenAI  # Client OpenAI asynchrone pour les embeddings
from supabase import Client  # Client pour interagir avec la base de données Supabase
import os  # Pour accéder aux variables d'environnement

def get_agent_clients():
    """
    Initialise et retourne les clients nécessaires pour l'agent IA.

    Cette fonction configure deux clients essentiels :
    1. Le client d'embedding (pour convertir le texte en vecteurs numériques)
    2. Le client Supabase (pour accéder à la base de données)

    Ces clients sont utilisés par les outils de l'agent pour accéder aux données
    et effectuer des recherches sémantiques.

    Returns:
        tuple: (embedding_client, supabase)
            - embedding_client: Client AsyncOpenAI configuré pour générer des embeddings
            - supabase: Client Supabase configuré pour accéder à la base de données
    """
    # ========== Configuration du client d'embedding ==========
    # Récupère l'URL de base et la clé API depuis les variables d'environnement
    # L'URL peut pointer vers OpenAI, Ollama local, ou un autre fournisseur compatible
    base_url = os.getenv('EMBEDDING_BASE_URL', 'https://api.openai.com/v1')
    api_key = os.getenv('EMBEDDING_API_KEY', 'no-api-key-provided')

    # Crée le client d'embedding avec la configuration récupérée
    embedding_client = AsyncOpenAI(base_url=base_url, api_key=api_key)

    # ========== Configuration du client Supabase ==========
    # Récupère l'URL et la clé de service Supabase depuis les variables d'environnement
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY")

    # Crée le client Supabase pour accéder à la base de données
    supabase = Client(supabase_url, supabase_key)

    return embedding_client, supabase

def get_mem0_config():
    """
    Construit et retourne la configuration pour mem0 (système de mémoire à long terme).

    mem0 est utilisé pour stocker et récupérer les souvenirs de l'agent sur l'utilisateur.
    Cette fonction configure trois composants principaux :
    1. Le LLM utilisé pour traiter et résumer les souvenirs
    2. Le modèle d'embedding pour vectoriser les souvenirs
    3. Le vector store (Supabase) pour stocker les souvenirs

    La configuration s'adapte automatiquement selon les variables d'environnement
    pour supporter OpenAI ou OpenRouter (fournisseurs cloud uniquement).

    Returns:
        dict: Configuration complète pour initialiser mem0
    """
    # ========== Récupération des configurations LLM ==========
    # Détermine quel fournisseur de LLM utiliser (openai ou openrouter)
    llm_provider = os.getenv('LLM_PROVIDER', 'openai')
    llm_api_key = os.getenv('LLM_API_KEY')
    llm_model = os.getenv('LLM_CHOICE', 'gpt-4o-mini')

    # ========== Récupération des configurations d'embedding ==========
    # Les embeddings utilisent toujours OpenAI
    embedding_api_key = os.getenv('EMBEDDING_API_KEY')
    embedding_model = os.getenv('EMBEDDING_MODEL_CHOICE', 'text-embedding-3-small')

    # ========== Configuration du LLM pour OpenAI ou OpenRouter ==========
    # Les deux fournisseurs utilisent la même structure d'API compatible OpenAI
    config = {
        "llm": {
            "provider": "openai",
            "config": {
                "model": llm_model,  # Le modèle spécifique à utiliser
                "temperature": 0.2,  # Contrôle la créativité (0.2 = assez déterministe)
                "max_tokens": 2000,  # Nombre maximum de tokens dans la réponse
            }
        }
    }

    # Configure la clé API OpenAI dans l'environnement si c'est OpenAI
    if llm_provider == 'openai' and llm_api_key:
        os.environ["OPENAI_API_KEY"] = llm_api_key

    # Configure la clé API OpenRouter dans l'environnement si c'est OpenRouter
    if llm_provider == 'openrouter' and llm_api_key:
        os.environ["OPENROUTER_API_KEY"] = llm_api_key

    # ========== Configuration de l'embedder OpenAI ==========
    config["embedder"] = {
        "provider": "openai",
        "config": {
            "model": embedding_model,  # Modèle d'embedding OpenAI
            "embedding_dims": 1536  # Dimension des vecteurs pour text-embedding-3-small
        }
    }

    # Configure la clé API dans l'environnement si elle n'est pas déjà définie
    if embedding_api_key:
        os.environ["OPENAI_API_KEY"] = embedding_api_key

    # ========== Configuration du vector store Supabase ==========
    # mem0 stocke les souvenirs dans une table Supabase avec recherche vectorielle
    config["vector_store"] = {
        "provider": "supabase",
        "config": {
            # Chaîne de connexion PostgreSQL pour Supabase
            "connection_string": os.environ.get('DATABASE_URL', ''),
            # Nom de la collection où les souvenirs seront stockés
            "collection_name": "mem0_memories",
            # Dimensions des embeddings (toujours 1536 pour OpenAI)
            "embedding_model_dims": 1536
        }
    }

    return config

def get_mem0_client():
    """
    Crée et retourne un client mem0 synchrone pour la gestion de la mémoire.

    Ce client est utilisé pour stocker et récupérer les souvenirs de l'agent
    sur l'utilisateur de manière synchrone.

    Returns:
        Memory: Instance configurée du client mem0
    """
    # Récupère la configuration complète
    config = get_mem0_config()
    # Crée et retourne le client mem0 à partir de cette configuration
    return Memory.from_config(config)

async def get_mem0_client_async():
    """
    Crée et retourne un client mem0 asynchrone pour la gestion de la mémoire.

    Ce client est utilisé pour stocker et récupérer les souvenirs de l'agent
    sur l'utilisateur de manière asynchrone (non-bloquante).

    Cette version asynchrone est préférable dans l'interface Streamlit pour ne pas
    bloquer l'interface utilisateur pendant les opérations de mémoire.

    Returns:
        AsyncMemory: Instance configurée du client mem0 asynchrone
    """
    # Récupère la configuration complète
    config = get_mem0_config()
    # Crée et retourne le client mem0 asynchrone à partir de cette configuration
    return await AsyncMemory.from_config(config)
