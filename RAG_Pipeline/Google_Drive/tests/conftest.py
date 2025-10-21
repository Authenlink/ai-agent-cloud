"""
FICHIER DE CONFIGURATION DES TESTS (conftest.py)
==================================================

Ce fichier contient les fixtures pytest pour les tests du module Google Drive.
Les fixtures sont des fonctions réutilisables qui fournissent des objets mockés
(simulés) pour tester le code sans appeler les vraies API Google Drive ou la base
de données Supabase.

Fixtures disponibles:
- mock_google_service: Simule le service Google Drive API
- mock_credentials: Simule les credentials Google
- default_config: Fournit une configuration par défaut pour les tests
- mock_file_data: Données de fichier simulées
- mock_text_processor: Simule les fonctions de traitement de texte
- mock_db_handler: Simule les fonctions de gestion de base de données
"""

import pytest
import os
import sys
import json
from unittest.mock import MagicMock, patch
from datetime import datetime

# Ajouter le répertoire parent à sys.path pour importer les modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

@pytest.fixture
def mock_google_service():
    """Fixture pour simuler le service Google Drive"""
    mock_service = MagicMock()

    # Simuler la méthode files().list()
    mock_files_list = MagicMock()
    mock_files_list.execute.return_value = {
        'files': [
            {'id': 'file1', 'name': 'File 1', 'mimeType': 'text/plain', 'modifiedTime': '2023-01-01T00:00:00Z'},
            {'id': 'file2', 'name': 'File 2', 'mimeType': 'application/pdf', 'modifiedTime': '2023-01-02T00:00:00Z'}
        ]
    }
    mock_service.files().list.return_value = mock_files_list

    # Simuler la méthode files().get()
    mock_get = MagicMock()
    mock_get.execute.return_value = {'id': 'file1', 'name': 'File 1', 'trashed': False}
    mock_service.files().get.return_value = mock_get

    # Simuler la méthode files().get_media()
    mock_service.files().get_media.return_value = MagicMock()

    # Simuler la méthode files().export_media()
    mock_service.files().export_media.return_value = MagicMock()

    return mock_service

@pytest.fixture
def mock_credentials():
    """Fixture pour simuler les credentials Google"""
    mock_creds = MagicMock()
    mock_creds.valid = True
    return mock_creds

@pytest.fixture
def default_config():
    """Fixture pour la configuration par défaut"""
    return {
        "supported_mime_types": [
            "application/pdf",
            "text/plain",
            "text/html",
            "text/csv",
            "application/vnd.google-apps.document",
            "application/vnd.google-apps.spreadsheet",
            "application/vnd.google-apps.presentation"
        ],
        "export_mime_types": {
            "application/vnd.google-apps.document": "text/plain",
            "application/vnd.google-apps.spreadsheet": "text/csv",
            "application/vnd.google-apps.presentation": "text/plain"
        },
        "text_processing": {
            "default_chunk_size": 400,
            "default_chunk_overlap": 0
        },
        "last_check_time": "2023-01-01T00:00:00.000Z",
        "watch_folder_id": "test_folder_id"
    }

@pytest.fixture
def mock_file_data():
    """Fixture pour les données de fichier simulées"""
    return {
        'id': 'file1',
        'name': 'test.txt',
        'mimeType': 'text/plain',
        'webViewLink': 'https://example.com/file1',
        'modifiedTime': '2023-01-01T00:00:00Z',
        'createdTime': '2023-01-01T00:00:00Z',
        'trashed': False
    }

@pytest.fixture
def mock_text_processor():
    """Fixture pour simuler les fonctions de traitement de texte"""
    with patch('Google_Drive.drive_watcher.extract_text_from_file') as mock_extract, \
         patch('Google_Drive.drive_watcher.chunk_text') as mock_chunk, \
         patch('Google_Drive.drive_watcher.create_embeddings') as mock_embeddings:

        mock_extract.return_value = "Extracted text content"
        mock_chunk.return_value = ["Chunk 1", "Chunk 2"]
        mock_embeddings.return_value = [[0.1, 0.2], [0.3, 0.4]]

        yield {
            'extract_text_from_file': mock_extract,
            'chunk_text': mock_chunk,
            'create_embeddings': mock_embeddings
        }

@pytest.fixture
def mock_db_handler():
    """Fixture pour simuler les fonctions de gestion de base de données"""
    with patch('Google_Drive.drive_watcher.process_file_for_rag') as mock_process, \
         patch('Google_Drive.drive_watcher.delete_document_by_file_id') as mock_delete:

        yield {
            'process_file_for_rag': mock_process,
            'delete_document_by_file_id': mock_delete
        }
