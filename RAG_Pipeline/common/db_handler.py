from typing import List, Dict, Any, Optional
import os
import io
import json
import traceback
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client, Client
import base64
import sys
from pathlib import Path

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from text_processor import chunk_text, create_embeddings, is_tabular_file, extract_schema_from_csv, extract_rows_from_csv

# Charger les variables d'environnement depuis le fichier .env à la racine du projet
# Obtenir le chemin vers la racine du projet (répertoire 4_Pydantic_AI_Agent)
project_root = Path(__file__).resolve().parent.parent.parent
dotenv_path = project_root / '.env'

# Forcer l'écrasement des variables d'environnement existantes
load_dotenv(dotenv_path, override=True)

# Initialiser le client Supabase
supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
supabase: Client = create_client(supabase_url, supabase_key)

def delete_document_by_file_id(file_id: str) -> None:
    """
    Supprimer tous les enregistrements liés à un ID de fichier spécifique (documents, document_rows, et document_metadata).

    Args:
        file_id: L'ID du fichier Google Drive
    """
    try:
        # Supprimer tous les documents avec le file_id spécifié dans les métadonnées
        response = supabase.table("documents").delete().eq("metadata->>file_id", file_id).execute()
        print(f"Deleted {len(response.data)} document chunks for file ID: {file_id}")

        # Supprimer tous les document_rows avec le dataset_id spécifié
        try:
            rows_response = supabase.table("document_rows").delete().eq("dataset_id", file_id).execute()
            print(f"Deleted {len(rows_response.data)} document rows for file ID: {file_id}")
        except Exception as e:
            print(f"Error deleting document rows: {e}")

        # Supprimer l'enregistrement document_metadata
        try:
            metadata_response = supabase.table("document_metadata").delete().eq("id", file_id).execute()
            print(f"Deleted metadata for file ID: {file_id}")
        except Exception as e:
            print(f"Error deleting document metadata: {e}")
            
    except Exception as e:
        print(f"Error deleting documents: {e}")

def insert_document_chunks(chunks: List[str], embeddings: List[List[float]], file_id: str,
                        file_url: str, file_title: str, mime_type: str, file_contents: bytes | None = None) -> None:
    """
    Insérer les fragments de document avec leurs embeddings dans la base de données Supabase.

    Args:
        chunks: Liste de fragments de texte
        embeddings: Liste de vecteurs d'embedding pour chaque fragment
        file_id: L'ID du fichier Google Drive
        file_url: L'URL pour accéder au fichier
        file_title: Le titre du fichier
        mime_type: Le type MIME du fichier
        file_contents: Binaire optionnel du fichier à stocker comme métadonnées
    """
    try:
        # S'assurer que nous avons le même nombre de fragments et d'embeddings
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks and embeddings must match")

        # Préparer les données pour l'insertion
        data = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            file_bytes_str = base64.b64encode(file_contents).decode('utf-8') if file_contents else None
            data.append({
                "content": chunk,
                "metadata": {
                    "file_id": file_id,
                    "file_url": file_url,
                    "file_title": file_title,
                    "mime_type": mime_type,
                    "chunk_index": i,
                    **({"file_contents": file_bytes_str} if file_bytes_str else {})
                },
                "embedding": embedding
            })

        # Insérer les données dans la table documents
        for item in data:
            supabase.table("documents").insert(item).execute()
    except Exception as e:
        print(f"Error inserting/updating document chunks: {e}")

def insert_or_update_document_metadata(file_id: str, file_title: str, file_url: str, schema: Optional[List[str]] = None) -> None:
    """
    Insérer ou mettre à jour un enregistrement dans la table document_metadata.

    Args:
        file_id: L'ID du fichier Google Drive (utilisé comme clé primaire)
        file_title: Le titre du fichier
        file_url: L'URL pour accéder au fichier
        schema: Schéma optionnel pour les fichiers tabulaires (noms de colonnes)
    """
    try:
        # Vérifier si l'enregistrement existe déjà
        response = supabase.table("document_metadata").select("*").eq("id", file_id).execute()

        # Préparer les données
        data = {
            "id": file_id,
            "title": file_title,
            "url": file_url
        }

        # Ajouter le schéma s'il est fourni
        if schema:
            data["schema"] = json.dumps(schema)

        if response.data and len(response.data) > 0:
            # Mettre à jour l'enregistrement existant
            supabase.table("document_metadata").update(data).eq("id", file_id).execute()
            print(f"Updated metadata for file '{file_title}' (ID: {file_id})")
        else:
            # Insérer un nouvel enregistrement
            supabase.table("document_metadata").insert(data).execute()
            print(f"Inserted metadata for file '{file_title}' (ID: {file_id})")
    except Exception as e:
        print(f"Error inserting/updating document metadata: {e}")

def insert_document_rows(file_id: str, rows: List[Dict[str, Any]]) -> None:
    """
    Insérer des lignes d'un fichier tabulaire dans la table document_rows.

    Args:
        file_id: L'ID du fichier Google Drive (référence document_metadata.id)
        rows: Liste de données de lignes sous forme de dictionnaires
    """
    try:
        # D'abord, supprimer toutes les lignes existantes pour ce fichier
        supabase.table("document_rows").delete().eq("dataset_id", file_id).execute()
        print(f"Deleted existing rows for file ID: {file_id}")

        # Insérer les nouvelles lignes
        for row in rows:
            supabase.table("document_rows").insert({
                "dataset_id": file_id,
                "row_data": row
            }).execute()
        print(f"Inserted {len(rows)} rows for file ID: {file_id}")
    except Exception as e:
        print(f"Error inserting document rows: {e}")

def process_file_for_rag(file_content: bytes, text: str, file_id: str, file_url: str,
                        file_title: str, mime_type: str = None, config: Dict[str, Any] = None) -> None:
    """
    Traiter un fichier pour le pipeline RAG - supprimer les enregistrements existants et insérer les nouveaux.

    Args:
        file_content: Le contenu binaire du fichier
        text: Le contenu texte extrait du fichier
        file_id: L'ID du fichier Google Drive
        file_url: L'URL pour accéder au fichier
        file_title: Le titre du fichier
        mime_type: Type MIME du fichier
        config: Configuration pour des éléments comme la taille des fragments et le chevauchement
    """
    try:
        # D'abord, supprimer tous les enregistrements existants pour ce fichier
        delete_document_by_file_id(file_id)

        # Vérifier si c'est un fichier tabulaire
        is_tabular = False
        schema = None

        if mime_type:
            is_tabular = is_tabular_file(mime_type, config)

        if is_tabular:
            # Extraire le schéma (noms de colonnes) du CSV
            schema = extract_schema_from_csv(file_content)

        # D'abord, insérer ou mettre à jour les métadonnées du document (nécessaire pour la contrainte de clé étrangère)
        insert_or_update_document_metadata(file_id, file_title, file_url, schema)

        # Ensuite, si c'est un fichier tabulaire, insérer les lignes
        if is_tabular:
            # Extraire et insérer les lignes pour les fichiers tabulaires
            rows = extract_rows_from_csv(file_content)
            if rows:
                insert_document_rows(file_id, rows)

        # Obtenir les paramètres de traitement de texte depuis la configuration
        text_processing = config.get('text_processing', {})
        chunk_size = text_processing.get('default_chunk_size', 400)
        chunk_overlap = text_processing.get('default_chunk_overlap', 0)

        # Fragmenter le texte
        chunks = chunk_text(text, chunk_size=chunk_size, overlap=chunk_overlap)
        if not chunks:
            print(f"No chunks were created for file '{file_name}' (Path: {file_path})")
            return

        # Créer les embeddings pour les fragments
        embeddings = create_embeddings(chunks)

        # Pour les images, ne pas fragmenter l'image, juste stocker le titre pour RAG et inclure le binaire dans les métadonnées
        if mime_type.startswith("image"):
            insert_document_chunks(chunks, embeddings, file_id, file_url, file_title, mime_type, file_content)
            return True

        # Insérer les fragments avec leurs embeddings
        insert_document_chunks(chunks, embeddings, file_id, file_url, file_title, mime_type)

        return True
    except Exception as e:
        traceback.print_exc()
        print(f"Error processing file for RAG: {e}")
        return False
