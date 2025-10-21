# ========== Imports des bibliothèques nécessaires ==========
# RestrictedPython permet d'exécuter du code Python de manière sécurisée
from RestrictedPython import compile_restricted
from RestrictedPython.Guards import safe_globals, safe_builtins, guarded_unpack_sequence

# Bibliothèques pour Pydantic AI
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai import Agent, BinaryContent

# Bibliothèques standard pour la manipulation de données
from typing import Dict, Any, List, Optional
from openai import AsyncOpenAI  # Client OpenAI pour les embeddings
from httpx import AsyncClient  # Client HTTP pour les requêtes web
from supabase import Client  # Client Supabase pour la base de données
import base64  # Pour encoder/décoder les données binaires
import json  # Pour manipuler les données JSON
import sys  # Pour les opérations système
import os  # Pour accéder aux variables d'environnement
import re  # Pour les expressions régulières
import hashlib  # Pour créer des hash pour le cache

# Récupère le modèle d'embedding depuis les variables d'environnement
embedding_model = os.getenv('EMBEDDING_MODEL_CHOICE') or 'text-embedding-3-small'

# ========== Outils de Recherche Web ==========

async def brave_web_search(query: str, http_client: AsyncClient, brave_api_key: str) -> str:
    """
    Fonction auxiliaire pour web_search_tool - effectue une recherche web avec l'API Brave
    et retourne un résumé des meilleurs résultats de recherche.

    Brave Search est un moteur de recherche privé avec une API payante qui fournit
    des résultats de recherche structurés et propres.

    Args:
        query: La requête de recherche
        http_client: Le client HTTP pour faire les requêtes
        brave_api_key: La clé API Brave pour l'authentification

    Returns:
        Un résumé formaté des 3 meilleurs résultats de recherche
    """
    # Configure les en-têtes HTTP nécessaires pour l'API Brave
    headers = {
        'X-Subscription-Token': brave_api_key,  # Clé d'authentification
        'Accept': 'application/json',  # Demande une réponse JSON
    }

    # Effectue la requête GET vers l'API Brave Search
    response = await http_client.get(
        'https://api.search.brave.com/res/v1/web/search',
        params={
            'q': query,  # La requête de recherche
            'count': 5,  # Nombre de résultats à retourner
            'text_decorations': True,  # Active les décorations de texte (gras, etc.)
            'search_lang': 'en'  # Langue de recherche (anglais)
        },
        headers=headers
    )
    # Lève une exception si la requête a échoué
    response.raise_for_status()
    # Parse la réponse JSON
    data = response.json()

    results = []

    # Extrait et formate les résultats web
    web_results = data.get('web', {}).get('results', [])
    for item in web_results[:3]:  # Prend seulement les 3 premiers résultats
        title = item.get('title', '')
        description = item.get('description', '')
        url = item.get('url', '')
        if title and description:
            # Formate chaque résultat de manière lisible
            results.append(f"Title: {title}\nSummary: {description}\nSource: {url}\n")

    # Retourne tous les résultats formatés ou un message si aucun résultat
    return "\n".join(results) if results else "Aucun résultat trouvé pour la requête."

async def searxng_web_search(query: str, http_client: AsyncClient, searxng_base_url: str) -> str:
    """
    Fonction auxiliaire pour web_search_tool - effectue une recherche web avec SearXNG
    et retourne une liste des meilleurs résultats avec l'extrait le plus pertinent de chaque page.

    SearXNG est un méta-moteur de recherche open-source et auto-hébergeable qui agrège
    les résultats de plusieurs moteurs de recherche tout en préservant la vie privée.

    Args:
        query: La requête de recherche
        http_client: Le client HTTP pour faire les requêtes
        searxng_base_url: L'URL de base de l'instance SearXNG

    Returns:
        Une liste formatée des 10 meilleurs résultats de recherche
    """
    # Prépare les paramètres pour la requête
    params = {'q': query, 'format': 'json'}

    # Effectue la requête vers SearXNG
    response = await http_client.get(f"{searxng_base_url}/search", params=params)
    response.raise_for_status()  # Lève une exception en cas d'erreur HTTP

    # Parse les résultats JSON
    data = response.json()

    results = ""
    # Itère sur les résultats et les formate
    for i, page in enumerate(data.get('results', []), 1):
        if i > 10:  # Limite à 10 résultats (pourrait être un paramètre configurable)
            break

        # Formate chaque résultat avec titre, URL et extrait de contenu
        results += f"{i}. {page.get('title', 'Pas de titre')}"
        results += f"   URL: {page.get('url', 'Pas d\'URL')}"
        # Limite l'extrait de contenu à 300 caractères
        results += f"   Contenu: {page.get('content', 'Pas de contenu')[:300]}...\n\n"

    return results if results else "Aucun résultat trouvé pour la requête."

async def web_search_tool(query: str, http_client: AsyncClient, brave_api_key: str, searxng_base_url: str) -> str:
    """
    Recherche sur le web avec une requête spécifique et obtient un résumé des meilleurs résultats.

    Cet outil choisit automatiquement entre Brave Search (si une clé API est fournie)
    ou SearXNG (si une URL de base est fournie). Brave est préféré si les deux sont disponibles.

    Args:
        query: La requête pour la recherche web
        http_client: Le client pour effectuer les requêtes HTTP vers Brave ou SearXNG
        brave_api_key: La clé optionnelle pour Brave (utilise SearXNG si non définie)
        searxng_base_url: L'URL de base optionnelle pour SearXNG (utilise Brave si non définie)

    Returns:
        Un résumé de la recherche web.
        Pour Brave : un paragraphe formaté avec les meilleurs résultats.
        Pour SearXNG : une liste des meilleurs résultats avec les extraits les plus pertinents.
    """
    try:
        # Choisit le moteur de recherche en fonction des paramètres disponibles
        if brave_api_key:
            return await brave_web_search(query, http_client, brave_api_key)
        else:
            return await searxng_web_search(query, http_client, searxng_base_url)
    except Exception as e:
        print(f"Exception lors de la recherche web : {e}")
        return str(e)

# ========== Outils RAG (Retrieval Augmented Generation) ==========

async def get_embedding(text: str, embedding_client: AsyncOpenAI) -> List[float]:
    """
    Obtient le vecteur d'embedding depuis OpenAI (ou un fournisseur compatible).

    Un embedding est une représentation numérique d'un texte sous forme de vecteur.
    Les textes similaires ont des vecteurs proches, ce qui permet la recherche sémantique.

    Args:
        text: Le texte à convertir en vecteur
        embedding_client: Le client configuré pour générer les embeddings

    Returns:
        Liste de nombres flottants représentant le vecteur d'embedding
    """
    try:
        # Appelle l'API pour générer l'embedding
        response = await embedding_client.embeddings.create(
            model=embedding_model,
            input=text
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"Erreur lors de l'obtention de l'embedding : {e}")
        # Retourne un vecteur de zéros en cas d'erreur (1536 dimensions pour OpenAI)
        return [0] * 1536

async def retrieve_relevant_documents_tool(supabase: Client, embedding_client: AsyncOpenAI, user_query: str) -> str:
    """
    Fonction pour récupérer les morceaux de documents pertinents avec RAG.

    Cette fonction implémente la partie "Retrieval" du RAG (Retrieval Augmented Generation).
    Elle convertit la question de l'utilisateur en vecteur, puis cherche les documents
    les plus similaires dans la base de données vectorielle.

    Args:
        supabase: Le client Supabase pour accéder à la base de données
        embedding_client: Le client pour générer l'embedding de la requête
        user_query: La question ou requête de l'utilisateur

    Returns:
        Une chaîne formatée contenant les 4 morceaux de documents les plus pertinents
    """
    try:
        # Étape 1 : Convertit la requête de l'utilisateur en vecteur d'embedding
        query_embedding = await get_embedding(user_query, embedding_client)

        # Étape 2 : Interroge Supabase pour trouver les documents les plus similaires
        # La fonction RPC 'match_documents' utilise la similarité cosinus pour comparer les vecteurs
        result = supabase.rpc(
            'match_documents',
            {
                'query_embedding': query_embedding,  # Le vecteur de la requête
                'match_count': 4  # Nombre de documents à retourner
            }
        ).execute()

        # Vérifie si des résultats ont été trouvés
        if not result.data:
            return "Aucun document pertinent trouvé."

        # Étape 3 : Formate les résultats de manière lisible
        formatted_chunks = []
        for doc in result.data:
            # Crée un bloc formaté pour chaque document avec ses métadonnées
            chunk_text = f"""
# ID du Document : {doc['metadata'].get('file_id', 'inconnu')}
# Titre du Document : {doc['metadata'].get('file_title', 'inconnu')}
# URL du Document : {doc['metadata'].get('file_url', 'inconnu')}

{doc['content']}
"""
            formatted_chunks.append(chunk_text)

        # Étape 4 : Combine tous les morceaux avec un séparateur
        return "\n\n---\n\n".join(formatted_chunks)

    except Exception as e:
        print(f"Erreur lors de la récupération des documents : {e}")
        return f"Erreur lors de la récupération des documents : {str(e)}"

async def list_documents_tool(supabase: Client) -> List[str]:
    """
    Fonction pour récupérer la liste de tous les documents disponibles.

    Cet outil permet à l'agent de voir quels documents sont dans sa base de connaissances
    avant de décider lesquels interroger ou analyser.

    Args:
        supabase: Le client Supabase pour accéder à la base de données

    Returns:
        Liste de documents incluant leurs métadonnées (URL/chemin, schéma si applicable, etc.)
    """
    try:
        # Interroge la table document_metadata pour obtenir la liste de tous les documents uniques
        result = supabase.from_('document_metadata') \
            .select('id, title, schema, url') \
            .execute()

        # Retourne les données sous forme de chaîne
        return str(result.data)

    except Exception as e:
        print(f"Erreur lors de la récupération des documents : {e}")
        return str([])

async def get_document_content_tool(supabase: Client, document_id: str) -> str:
    """
    Récupère le contenu complet d'un document spécifique en combinant tous ses morceaux.

    Lorsqu'un document est trop grand, il est divisé en morceaux (chunks) lors de l'ingestion.
    Cette fonction rassemble tous ces morceaux pour reconstituer le document complet.

    Args:
        supabase: Le client Supabase pour accéder à la base de données
        document_id: L'ID (ou chemin de fichier) du document à récupérer

    Returns:
        Le contenu complet du document avec tous les morceaux combinés dans l'ordre
    """
    try:
        # Interroge la table documents pour obtenir tous les morceaux de ce document
        # Les morceaux sont triés par ID pour maintenir l'ordre correct
        result = supabase.from_('documents') \
            .select('id, content, metadata') \
            .eq('metadata->>file_id', document_id) \
            .order('id') \
            .execute()

        # Vérifie si le document existe
        if not result.data:
            return f"Aucun contenu trouvé pour le document : {document_id}"

        # Formate le document avec son titre et tous ses morceaux
        # Extrait le titre principal (avant le premier ' - ')
        document_title = result.data[0]['metadata']['file_title'].split(' - ')[0]
        formatted_content = [f"# {document_title}\n"]

        # Ajoute le contenu de chaque morceau
        for chunk in result.data:
            formatted_content.append(chunk['content'])

        # Combine tout ensemble mais limite à 20 000 caractères au cas où le document serait massif
        # Cette limite évite de surcharger le contexte du LLM
        return "\n\n".join(formatted_content)[:20000]

    except Exception as e:
        print(f"Erreur lors de la récupération du contenu du document : {e}")
        return f"Erreur lors de la récupération du contenu du document : {str(e)}"

# ========== Outils pour les Données Tabulaires ==========

async def execute_sql_query_tool(supabase: Client, sql_query: str) -> str:
    """
    Exécute une requête SQL - utilisez ceci pour interroger la table document_rows une fois
    que vous connaissez l'ID du fichier que vous interrogez.

    Cet outil permet à l'agent d'exécuter des requêtes SQL en lecture seule sur les données
    tabulaires (CSV, Excel) qui ont été importées dans la base de connaissances.

    Notes importantes :
    - dataset_id correspond au file_id du document
    - row_data est un champ JSONB contenant toutes les colonnes du fichier
    - Seules les requêtes en lecture seule (SELECT) sont autorisées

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
        supabase: Le client Supabase
        sql_query: La requête SQL à exécuter (doit être en lecture seule)

    Returns:
        Les résultats de la requête SQL au format JSON
    """
    try:
        # Étape 1 : Valide que la requête est en lecture seule en vérifiant les opérations d'écriture
        sql_query = sql_query.strip()
        # Liste des opérations SQL qui modifient les données (interdites)
        write_operations = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER', 'TRUNCATE', 'GRANT', 'REVOKE']

        # Convertit la requête en majuscules pour une comparaison insensible à la casse
        upper_query = sql_query.upper()

        # Vérifie si une opération d'écriture est présente dans la requête
        for op in write_operations:
            # Utilise une regex pour détecter le mot complet (pas une sous-chaîne)
            pattern = r'\b' + op + r'\b'
            if re.search(pattern, upper_query):
                return f"Erreur : Opération d'écriture '{op}' détectée. Seules les requêtes en lecture seule sont autorisées."

        # Étape 2 : Exécute la requête en utilisant la fonction RPC
        # Cette fonction RPC a été créée dans Supabase pour exécuter des requêtes SQL de manière sécurisée
        result = supabase.rpc(
            'execute_custom_sql',
            {"sql_query": sql_query}
        ).execute()

        # Vérifie les erreurs dans la réponse
        if result.data and 'error' in result.data:
            return f"Erreur SQL : {result.data['error']}"

        # Formate les résultats de manière lisible avec indentation
        return json.dumps(result.data, indent=2)

    except Exception as e:
        return f"Erreur lors de l'exécution de la requête SQL : {str(e)}"

# ========== Outil d'Analyse d'Images ==========

async def image_analysis_tool(supabase: Client, document_id: str, query: str) -> str:
    """
    Analyse une image basée sur l'ID du document de l'image fourni.

    Cet outil récupère le binaire de l'image depuis la base de connaissances
    et le passe à un sous-agent avec un modèle de vision (LLM capable d'analyser des images).

    Args:
        supabase: Le client Supabase pour accéder à la base de données
        document_id: L'ID (ou chemin de fichier) de l'image à analyser
        query: Ce qu'il faut extraire de l'analyse de l'image

    Returns:
        Une analyse de l'image basée sur la requête
    """
    try:
        # Étape 1 : Récupère les variables d'environnement pour le modèle de vision
        llm = os.getenv('VISION_LLM_CHOICE', 'gpt-4o-mini')
        base_url = os.getenv('LLM_BASE_URL', 'https://api.openai.com/v1')
        api_key = os.getenv('LLM_API_KEY', 'no-api-key-provided')

        # Étape 2 : Définit l'agent de vision basé sur les variables d'environnement
        model = OpenAIModel(llm, provider=OpenAIProvider(base_url=base_url, api_key=api_key))
        vision_agent = Agent(
            model,
            system_prompt="Vous êtes un analyseur d'images qui examine les images fournies et répond à la requête qui l'accompagne en détail."
        )

        # Étape 3 : Récupère le binaire du fichier depuis la base de données
        result = supabase.from_('documents') \
            .select('metadata') \
            .eq('metadata->>file_id', document_id) \
            .limit(1) \
            .execute()

        # Vérifie si l'image existe
        if not result.data:
            return f"Aucun contenu trouvé pour le document : {document_id}"

        # Étape 4 : Extrait le binaire et le type MIME depuis les métadonnées
        metadata = result.data[0]['metadata']
        binary_str = metadata['file_contents']  # Image encodée en base64
        mime_type = metadata['mime_type']  # Type de fichier (ex: image/png)

        if not binary_str:
            return f"Aucun contenu de fichier trouvé pour le document : {document_id}"

        # Étape 5 : Convertit la chaîne binaire en binaire réel et l'envoie au modèle de vision
        binary = base64.b64decode(binary_str.encode('utf-8'))
        # Exécute l'agent de vision avec la requête et l'image
        result = await vision_agent.run([query, BinaryContent(data=binary, media_type=mime_type)])

        return result.data

    except Exception as e:
        print(f"Erreur lors de l'analyse de l'image : {e}")
        return f"Erreur lors de l'analyse de l'image : {str(e)}"

# ========== Outil d'Exécution de Code Sécurisée ==========

def execute_safe_code_tool(code: str) -> str:
    """
    Exécute une chaîne de code Python donnée dans un environnement protégé.

    Cet outil permet à l'agent de générer et d'exécuter du code Python tout en limitant
    l'accès à certaines fonctionnalités dangereuses (système de fichiers, réseau, etc.).

    IMPORTANT : Seule la sortie de la fonction print() sera retournée.

    Args:
        code: Code Python à exécuter

    Returns:
        Tout ce qui a été affiché sur la sortie standard avec la commande print
    """
    # Étape 1 : Configure les modules autorisés
    # Ces modules sont considérés comme sûrs et utiles pour les calculs et manipulations de données
    allowed_modules = {
        # Utilitaires de base
        'datetime': __import__('datetime'),  # Manipulation de dates et heures
        'math': __import__('math'),  # Fonctions mathématiques
        'random': __import__('random'),  # Génération de nombres aléatoires
        'time': __import__('time'),  # Fonctions liées au temps
        'collections': __import__('collections'),  # Structures de données avancées
        'itertools': __import__('itertools'),  # Outils pour les itérations
        'functools': __import__('functools'),  # Outils pour les fonctions
        'copy': __import__('copy'),  # Copie d'objets
        're': __import__('re'),  # Expressions régulières
        'json': __import__('json'),  # Manipulation JSON
        'csv': __import__('csv'),  # Lecture/écriture CSV
        'uuid': __import__('uuid'),  # Génération d'identifiants uniques
        'string': __import__('string'),  # Opérations sur les chaînes
        'statistics': __import__('statistics'),  # Fonctions statistiques

        # Structures de données et algorithmes
        'heapq': __import__('heapq'),  # Files de priorité
        'bisect': __import__('bisect'),  # Recherche binaire
        'array': __import__('array'),  # Tableaux efficaces
        'enum': __import__('enum'),  # Énumérations
        'dataclasses': __import__('dataclasses'),  # Classes de données

        # Entrées/sorties de fichiers (avec restrictions)
        'io': __import__('io'),  # Opérations d'E/S
        'base64': __import__('base64'),  # Encodage/décodage base64
        'hashlib': __import__('hashlib'),  # Fonctions de hachage
        'tempfile': __import__('tempfile')  # Fichiers temporaires
    }

    # Étape 2 : Tente d'importer les modules optionnels (scientifiques/numériques)
    # Ces modules peuvent ne pas être installés, donc on les ajoute seulement s'ils existent
    try:
        allowed_modules['numpy'] = __import__('numpy')
    except ImportError:
        pass  # NumPy n'est pas installé, on continue sans

    try:
        allowed_modules['pandas'] = __import__('pandas')
    except ImportError:
        pass  # Pandas n'est pas installé, on continue sans

    try:
        allowed_modules['scipy'] = __import__('scipy')
    except ImportError:
        pass  # SciPy n'est pas installé, on continue sans

    # Étape 3 : Fonction d'import personnalisée qui n'autorise que les modules de la liste blanche
    def safe_import(name, *args, **kwargs):
        """N'autorise l'import que des modules pré-approuvés."""
        if name in allowed_modules:
            return allowed_modules[name]
        # Bloque l'import de modules non autorisés
        raise ImportError(f"Le module {name} n'est pas autorisé")

    # Étape 4 : Crée un environnement sûr avec des built-ins minimaux
    # Ces fonctions intégrées sont considérées comme sûres pour l'exécution de code
    safe_builtins = {
        # Opérations de base
        'abs': abs, 'all': all, 'any': any, 'bin': bin, 'bool': bool,
        'chr': chr, 'complex': complex, 'divmod': divmod, 'float': float,
        'format': format, 'hex': hex, 'int': int, 'len': len, 'max': max,
        'min': min, 'oct': oct, 'ord': ord, 'pow': pow, 'round': round,
        'sorted': sorted, 'sum': sum,

        # Types et conversions
        'bytes': bytes, 'dict': dict, 'frozenset': frozenset, 'list': list,
        'repr': repr, 'set': set, 'slice': slice, 'str': str, 'tuple': tuple,
        'type': type, 'zip': zip,

        # Itération et génération
        'enumerate': enumerate, 'filter': filter, 'iter': iter, 'map': map,
        'next': next, 'range': range, 'reversed': reversed,

        # Autres opérations sûres
        'getattr': getattr, 'hasattr': hasattr, 'hash': hash,
        'isinstance': isinstance, 'issubclass': issubclass,

        # Gestionnaire d'import personnalisé
        '__import__': safe_import
    }

    # Étape 5 : Configure la capture de la sortie
    output = []
    def safe_print(*args, **kwargs):
        """Fonction print personnalisée qui capture la sortie au lieu de l'afficher."""
        end = kwargs.get('end', '\n')
        sep = kwargs.get('sep', ' ')
        output.append(sep.join(str(arg) for arg in args) + end)

    # Étape 6 : Crée les globales restreintes pour l'exécution du code
    restricted_globals = {
        '__builtins__': safe_builtins,  # Built-ins sûrs uniquement
        'print': safe_print  # Fonction print qui capture la sortie
    }

    try:
        # Étape 7 : Exécute le code dans l'environnement restreint
        exec(code, restricted_globals)
        # Retourne tout ce qui a été "imprimé"
        return ''.join(output)
    except Exception as e:
        # En cas d'erreur, retourne le message d'erreur
        return f"Erreur lors de l'exécution du code : {str(e)}"


# ========== Outil de Feedback Utilisateur ==========

async def store_user_feedback(
    supabase: Client,
    user_id: str,
    session_id: str,
    rating: Optional[int],
    feedback_details: Optional[str],
    user_message: str,
    agent_response: str,
    conversation_history: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Stocke le feedback utilisateur dans Supabase.

    Cette fonction permet de sauvegarder les retours des utilisateurs sur les réponses
    de l'agent, incluant une note (étoiles) et des commentaires optionnels.

    Args:
        supabase: Le client Supabase pour accéder à la base de données
        user_id: Identifiant de l'utilisateur (ex: "streamlit_user")
        session_id: Identifiant de la session
        rating: Note de 0 à 4 étoiles (None si pas de note)
        feedback_details: Commentaires additionnels de l'utilisateur
        user_message: La question/message de l'utilisateur
        agent_response: La réponse de l'agent
        conversation_history: Historique complet de la conversation (optionnel)

    Returns:
        Dict contenant le résultat de l'insertion (success, feedback_id, error)
    """
    try:
        # Prépare les données pour l'insertion
        feedback_data = {
            "user_id": user_id,
            "session_id": session_id,
            "rating": rating,
            "feedback_details": feedback_details,
            "user_message": user_message,
            "agent_response": agent_response,
            "conversation_history": conversation_history
        }

        # Insère le feedback dans la table
        result = supabase.table("user_feedback").insert(feedback_data).execute()

        if result.data and len(result.data) > 0:
            feedback_id = result.data[0].get("id")
            print(f"✅ Feedback enregistré avec succès (ID: {feedback_id})")
            return {
                "success": True,
                "feedback_id": feedback_id,
                "message": "Merci pour votre feedback !"
            }
        else:
            return {
                "success": False,
                "error": "Aucune donnée retournée après l'insertion"
            }

    except Exception as e:
        print(f"❌ Erreur lors de l'enregistrement du feedback : {e}")
        return {
            "success": False,
            "error": str(e)
        }
