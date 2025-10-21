# ========== Imports des bibliothèques nécessaires ==========
# Pydantic AI est le framework principal pour créer des agents IA avec des modèles de langage
from pydantic_ai.providers.openai import OpenAIProvider  # Fournisseur pour les modèles compatibles OpenAI
from pydantic_ai.models.openai import OpenAIModel  # Configuration pour les modèles OpenAI
from pydantic_ai import Agent, RunContext  # Classes de base pour créer un agent et gérer le contexte d'exécution
from pydantic_ai.mcp import MCPServerHTTP  # Support pour les serveurs MCP (Model Context Protocol)
from dataclasses import dataclass  # Pour créer des classes de données structurées
from dotenv import load_dotenv  # Pour charger les variables d'environnement depuis un fichier .env
from openai import AsyncOpenAI  # Client OpenAI asynchrone pour les embeddings
from httpx import AsyncClient  # Client HTTP asynchrone pour les requêtes web
from supabase import Client  # Client pour interagir avec la base de données Supabase
from pathlib import Path  # Pour gérer les chemins de fichiers
from typing import List  # Pour les annotations de type
import os  # Pour accéder aux variables d'environnement

# Import du prompt système qui définit le comportement de l'agent
from prompt import AGENT_SYSTEM_PROMPT

# Import de tous les outils que l'agent peut utiliser
from tools import (
    web_search_tool,  # Recherche sur le web
    image_analysis_tool,  # Analyse d'images
    retrieve_relevant_documents_tool,  # Récupération de documents pertinents avec RAG
    list_documents_tool,  # Liste tous les documents disponibles
    get_document_content_tool,  # Récupère le contenu complet d'un document
    execute_sql_query_tool,  # Exécute des requêtes SQL sur les données
    execute_safe_code_tool  # Exécute du code Python de manière sécurisée
)

# ========== Chargement des variables d'environnement ==========
# Détermine le chemin racine du projet et charge les variables depuis le fichier .env
# Ces variables contiennent les clés API, URLs, et autres configurations sensibles
project_root = Path(__file__).resolve().parent
dotenv_path = project_root / '.env'
load_dotenv(dotenv_path, override=True)

# ========== Fonction auxiliaire pour obtenir la configuration du modèle ==========
def get_model():
    """
    Configure et retourne le modèle de langage à utiliser pour l'agent.

    Cette fonction lit les variables d'environnement pour déterminer :
    - Quel modèle utiliser (ex: gpt-4o-mini, claude-3.5-sonnet, etc.)
    - L'URL de base de l'API (OpenAI, OpenRouter, Ollama local, etc.)
    - La clé API pour l'authentification

    Returns:
        OpenAIModel: Un modèle configuré et prêt à être utilisé par l'agent
    """
    # Récupère le nom du modèle depuis les variables d'environnement, avec gpt-4o-mini par défaut
    llm = os.getenv('LLM_CHOICE') or 'gpt-4o-mini'

    # Récupère l'URL de base de l'API (permet d'utiliser OpenAI, OpenRouter, ou Ollama local)
    base_url = os.getenv('LLM_BASE_URL') or 'https://api.openai.com/v1'

    # Récupère la clé API (pour Ollama local, on utilise 'ollama' comme placeholder)
    api_key = os.getenv('LLM_API_KEY') or 'ollama'

    # Retourne le modèle configuré avec le fournisseur OpenAI (ou compatible OpenAI)
    return OpenAIModel(llm, provider=OpenAIProvider(base_url=base_url, api_key=api_key))

# ========== Configuration des dépendances de l'agent Pydantic AI ==========
@dataclass
class AgentDeps:
    """
    Classe qui contient toutes les dépendances nécessaires pour l'agent.

    Ces dépendances sont passées à l'agent lors de son exécution et permettent
    aux outils d'accéder aux services externes dont ils ont besoin.

    Attributes:
        supabase: Client pour interagir avec la base de données Supabase (stockage des documents et embeddings)
        embedding_client: Client OpenAI asynchrone pour générer des embeddings de texte
        http_client: Client HTTP asynchrone pour faire des requêtes web
        brave_api_key: Clé API pour le moteur de recherche Brave (optionnel)
        searxng_base_url: URL de base pour SearXNG (moteur de recherche auto-hébergé, optionnel)
        memories: Chaîne contenant les souvenirs à long terme de l'agent sur l'utilisateur
    """
    supabase: Client
    embedding_client: AsyncOpenAI
    http_client: AsyncClient
    brave_api_key: str | None
    searxng_base_url: str | None
    memories: str

# ========== Configuration optionnelle du serveur MCP pour l'exécution de code ==========
# Pour utiliser le serveur MCP d'exécution de code :
# 1. Décommentez la ligne ci-dessous qui définit 'code_execution_server'
# 2. Décommentez également 'mcp_servers=[code_execution_server]' dans la configuration de l'agent
# 3. Démarrez le serveur dans un terminal séparé après avoir installé Deno :
#    deno run -N -R=node_modules -W=node_modules --node-modules-dir=auto jsr:@pydantic/mcp-run-python sse
# Instructions pour installer Deno : https://github.com/denoland/deno/
# Documentation Pydantic AI pour ce serveur MCP : https://ai.pydantic.dev/mcp/run-python/
# code_execution_server = MCPServerHTTP(url='http://localhost:3001/sse')

# ========== Création de l'agent Pydantic AI ==========
agent = Agent(
    get_model(),  # Le modèle de langage configuré
    system_prompt=AGENT_SYSTEM_PROMPT,  # Le prompt système qui définit le comportement de l'agent
    deps_type=AgentDeps,  # Le type de dépendances que l'agent utilisera
    retries=2,  # Nombre de tentatives en cas d'échec d'un appel d'outil
    # mcp_servers=[code_execution_server]  # Décommentez pour utiliser le serveur MCP
)

# ========== Ajout dynamique des souvenirs au prompt système ==========
@agent.system_prompt
def add_memories(ctx: RunContext[str]) -> str:
    """
    Ajoute les souvenirs à long terme de l'utilisateur au prompt système.

    Cette fonction est appelée automatiquement avant chaque requête pour injecter
    les informations mémorisées sur l'utilisateur dans le contexte de l'agent.

    Args:
        ctx: Le contexte d'exécution contenant les dépendances de l'agent

    Returns:
        Une chaîne formatée contenant les souvenirs de l'utilisateur
    """
    return f"\nSouvenirs de l'utilisateur:\n{ctx.deps.memories}"

# ========== Définition des outils de l'agent ==========

@agent.tool
async def web_search(ctx: RunContext[AgentDeps], query: str) -> str:
    """
    Recherche sur le web avec une requête spécifique et obtient un résumé des meilleurs résultats.

    Cet outil permet à l'agent de rechercher des informations actuelles sur Internet
    en utilisant soit l'API Brave Search, soit une instance SearXNG auto-hébergée.

    Args:
        ctx: Le contexte contenant le client HTTP et la clé API Brave ou l'URL SearXNG
        query: La requête pour la recherche web

    Returns:
        Un résumé de la recherche web.
        Pour Brave : un paragraphe unique résumant les résultats.
        Pour SearXNG : une liste des meilleurs résultats avec les extraits les plus pertinents de chaque page.
    """
    print("Appel de l'outil web_search")
    return await web_search_tool(query, ctx.deps.http_client, ctx.deps.brave_api_key, ctx.deps.searxng_base_url)

@agent.tool
async def retrieve_relevant_documents(ctx: RunContext[AgentDeps], user_query: str) -> str:
    """
    Récupère les morceaux de documents pertinents basés sur la requête avec RAG (Retrieval Augmented Generation).

    Cet outil utilise la recherche sémantique pour trouver les passages les plus pertinents
    dans la base de connaissances en fonction de la question de l'utilisateur.

    Args:
        ctx: Le contexte incluant le client Supabase et le client OpenAI
        user_query: La question ou requête de l'utilisateur

    Returns:
        Une chaîne formatée contenant les 4 morceaux de documents les plus pertinents
    """
    print("Appel de l'outil retrieve_relevant_documents")
    return await retrieve_relevant_documents_tool(ctx.deps.supabase, ctx.deps.embedding_client, user_query)

@agent.tool
async def list_documents(ctx: RunContext[AgentDeps]) -> List[str]:
    """
    Récupère la liste de tous les documents disponibles dans la base de connaissances.

    Cet outil permet à l'agent de voir quels documents sont disponibles avant de
    décider lesquels interroger ou analyser.

    Args:
        ctx: Le contexte incluant le client Supabase

    Returns:
        Liste de documents incluant leurs métadonnées (URL/chemin, schéma si applicable, etc.)
    """
    print("Appel de l'outil list_documents")
    return await list_documents_tool(ctx.deps.supabase)

@agent.tool
async def get_document_content(ctx: RunContext[AgentDeps], document_id: str) -> str:
    """
    Récupère le contenu complet d'un document spécifique en combinant tous ses morceaux.

    Lorsque l'agent a besoin du contenu complet d'un document plutôt que de simples extraits,
    cet outil rassemble tous les morceaux du document dans l'ordre.

    Args:
        ctx: Le contexte incluant le client Supabase
        document_id: L'ID (ou chemin de fichier) du document à récupérer

    Returns:
        Le contenu complet du document avec tous les morceaux combinés dans l'ordre
    """
    print("Appel de l'outil get_document_content")
    return await get_document_content_tool(ctx.deps.supabase, document_id)

@agent.tool
async def execute_sql_query(ctx: RunContext[AgentDeps], sql_query: str) -> str:
    """
    Exécute une requête SQL - utilisez ceci pour interroger la table document_rows une fois
    que vous connaissez l'ID du fichier que vous interrogez.

    Cet outil permet à l'agent d'exécuter des requêtes SQL en lecture seule sur les données
    tabulaires (CSV, Excel) qui ont été importées dans la base de connaissances.

    Notes importantes :
    - dataset_id correspond au file_id du document
    - row_data est un champ JSONB contenant toutes les colonnes du fichier
    - Utilisez TOUJOURS l'outil list_documents d'abord pour obtenir le file_id réel
    - Ne jamais utiliser un ID de fichier de substitution (placeholder)

    Exemple de requête 1 (calculer une moyenne) :
    SELECT AVG((row_data->>'revenue')::numeric)
    FROM document_rows
    WHERE dataset_id = '123';

    Exemple de requête 2 (grouper et sommer) :
    SELECT
        row_data->>'category' as category,
        SUM((row_data->>'sales')::numeric) as total_sales
    FROM document_rows
    WHERE dataset_id = '123'
    GROUP BY row_data->>'category';

    Args:
        ctx: Le contexte incluant le client Supabase
        sql_query: La requête SQL à exécuter (doit être en lecture seule)

    Returns:
        Les résultats de la requête SQL au format JSON
    """
    print(f"Appel de l'outil execute_sql_query avec SQL : {sql_query }")
    return await execute_sql_query_tool(ctx.deps.supabase, sql_query)

@agent.tool
async def image_analysis(ctx: RunContext[AgentDeps], document_id: str, query: str) -> str:
    """
    Analyse une image basée sur l'ID du document de l'image fourni.

    Cet outil récupère le binaire de l'image depuis la base de connaissances
    et le passe à un sous-agent avec un modèle de vision (LLM avec capacités visuelles).

    IMPORTANT : Avant d'appeler cet outil, appelez d'abord list_documents pour voir
    les images disponibles et obtenir l'ID exact du document pour l'image.

    Args:
        ctx: Le contexte incluant le client Supabase
        document_id: L'ID (ou chemin de fichier) de l'image à analyser
        query: Ce qu'il faut extraire de l'analyse de l'image

    Returns:
        Une analyse de l'image basée sur la requête
    """
    print("Appel de l'outil image_analysis")
    return await image_analysis_tool(ctx.deps.supabase, document_id, query)

# ========== Outil d'exécution de code simple (alternative au serveur MCP) ==========
# Utilisez le serveur MCP pour l'exécution de code si possible, mais vous pouvez utiliser
# cette version simple si vous ne voulez pas utiliser MCP pour une raison quelconque !
@agent.tool
async def execute_code(ctx: RunContext[AgentDeps], code: str) -> str:
    """
    Exécute une chaîne de code Python donnée dans un environnement protégé.

    Cet outil permet à l'agent de générer et d'exécuter du code Python pour effectuer
    des calculs, manipulations de données, ou autres tâches programmatiques.

    IMPORTANT : Utilisez la fonction print() pour afficher tout ce dont vous avez besoin
    comme résultat de l'exécution du code. Seule la sortie standard sera retournée.

    Args:
        ctx: Le contexte incluant les dépendances de l'agent
        code: Code Python à exécuter

    Returns:
        Tout ce qui a été affiché sur la sortie standard avec la commande print
    """
    print(f"Exécution du code : {code}")
    print(f"Le résultat est : {execute_safe_code_tool(code)}")
    return execute_safe_code_tool(code)
