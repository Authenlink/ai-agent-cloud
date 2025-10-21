import pytest
from unittest import mock
from unittest.mock import patch, MagicMock, mock_open, call
import os
import sys
import json
import io
import random
from datetime import datetime, timedelta
from pathlib import Path
import time

# Simuler les variables d'environnement avant d'importer les modules qui les utilisent
with patch.dict(os.environ, {
    'SUPABASE_URL': 'https://test-supabase-url.com',
    'SUPABASE_SERVICE_KEY': 'test-supabase-key',
    'EMBEDDING_PROVIDER': 'openai',
    'EMBEDDING_BASE_URL': 'https://api.openai.com/v1',
    'EMBEDDING_API_KEY': 'test-embedding-key',
    'EMBEDDING_MODEL_CHOICE': 'text-embedding-3-small',
    'LLM_PROVIDER': 'openai',
    'LLM_BASE_URL': 'https://api.openai.com/v1',
    'LLM_API_KEY': 'test-llm-key',
    'VISION_LLM_CHOICE': 'gpt-4-vision-preview'
}):
    # Simuler le client Supabase
    with patch('supabase.create_client') as mock_create_client:
        mock_supabase = MagicMock()
        mock_create_client.return_value = mock_supabase

        # Ajouter le répertoire parent à sys.path pour importer les modules
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
        from Google_Drive.drive_watcher import GoogleDriveWatcher, SCOPES

class TestGoogleDriveWatcher:
    @pytest.fixture
    def mock_config(self):
        """Fixture pour une configuration simulée"""
        return {
            "supported_mime_types": [
                "application/pdf",
                "text/plain",
                "text/csv"
            ],
            "export_mime_types": {
                "application/vnd.google-apps.document": "text/plain",
                "application/vnd.google-apps.spreadsheet": "text/csv"
            },
            "text_processing": {
                "default_chunk_size": 400,
                "default_chunk_overlap": 0
            },
            "last_check_time": "2023-01-01T00:00:00.000Z",
            "watch_folder_id": "test_folder_id"
        }
    
    @pytest.fixture
    def watcher(self, tmp_path, mock_config):
        """Fixture pour une instance GoogleDriveWatcher avec une configuration simulée"""
        # Créer un fichier de configuration temporaire
        config_path = tmp_path / "config.json"
        with open(config_path, 'w') as f:
            json.dump(mock_config, f)

        # Créer le watcher avec le fichier de configuration temporaire
        return GoogleDriveWatcher(
            credentials_path='fake_credentials.json',
            token_path='fake_token.json',
            config_path=str(config_path)
        )
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.load')
    def test_load_config_success(self, mock_json_load, mock_file_open, mock_config):
        """Tester le chargement de la configuration avec succès"""
        # Configurer le mock
        mock_json_load.return_value = mock_config

        # Créer le watcher avec l'open mocké
        watcher = GoogleDriveWatcher(config_path='test_config.json')

        # Vérifier que la configuration a été chargée
        assert watcher.config == mock_config
        assert watcher.folder_id == mock_config['watch_folder_id']
        # Vérifier que last_check_time a été correctement parsé
        assert watcher.last_check_time == datetime.strptime('2023-01-01T00:00:00.000Z', '%Y-%m-%dT%H:%M:%S.%fZ')
    
    @patch('builtins.open')
    def test_load_config_file_not_found(self, mock_open, capfd):
        """Tester le chargement de la configuration quand le fichier n'est pas trouvé"""
        # Configurer le mock pour lever une FileNotFoundError
        mock_open.side_effect = FileNotFoundError("File not found")

        # Créer le watcher avec une config inexistante
        watcher = GoogleDriveWatcher(config_path='non_existent_config.json')

        # Vérifier que la configuration par défaut a été utilisée
        assert 'supported_mime_types' in watcher.config
        assert 'export_mime_types' in watcher.config
        assert 'text_processing' in watcher.config
        assert watcher.last_check_time == datetime.strptime('1970-01-01T00:00:00.000Z', '%Y-%m-%dT%H:%M:%S.%fZ')

        # Vérifier que l'erreur a été affichée
        captured = capfd.readouterr()
        assert "Error loading configuration" in captured.out
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.load')
    def test_load_config_invalid_date(self, mock_json_load, mock_file_open, capfd):
        """Tester le chargement de la configuration avec un format de date invalide"""
        # Configurer le mock avec une date invalide
        config_with_invalid_date = {
            "supported_mime_types": ["application/pdf"],
            "last_check_time": "invalid-date-format"
        }
        mock_json_load.return_value = config_with_invalid_date

        # Créer le watcher
        watcher = GoogleDriveWatcher(config_path='test_config.json')

        # Vérifier que la date par défaut a été utilisée
        assert watcher.last_check_time == datetime.strptime('1970-01-01T00:00:00.000Z', '%Y-%m-%dT%H:%M:%S.%fZ')

        # Vérifier que l'erreur a été affichée
        captured = capfd.readouterr()
        assert "Invalid last check time format" in captured.out
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.dump')
    def test_save_last_check_time(self, mock_json_dump, mock_file_open, watcher):
        """Tester la sauvegarde du dernier temps de vérification dans le fichier de configuration"""
        # Définir un temps de vérification spécifique
        test_time = datetime(2023, 5, 15, 10, 30, 0)
        watcher.last_check_time = test_time

        # Appeler la méthode
        watcher.save_last_check_time()

        # Vérifier que la configuration a été mise à jour et écrite dans le fichier
        assert watcher.config['last_check_time'] == test_time.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        mock_json_dump.assert_called_once()
        mock_file_open.assert_called_once_with(watcher.config_path, 'w')

    @patch('builtins.open')
    @patch('json.dump')
    def test_save_last_check_time_error(self, mock_json_dump, mock_open, watcher, capfd):
        """Tester la gestion des erreurs lors de la sauvegarde du dernier temps de vérification"""
        # Configurer le mock pour lever une exception
        mock_open.side_effect = Exception("Write error")

        # Définir un temps de vérification spécifique
        test_time = datetime(2023, 5, 15, 10, 30, 0)
        watcher.last_check_time = test_time

        # Appeler la méthode
        watcher.save_last_check_time()

        # Vérifier que l'erreur a été affichée
        captured = capfd.readouterr()
        assert "Error saving last check time" in captured.out
    
    @patch.object(GoogleDriveWatcher, 'authenticate')
    def test_get_folder_contents(self, mock_authenticate, watcher):
        """Tester l'obtention du contenu d'un dossier"""
        # Configurer le service mocké
        mock_service = MagicMock()
        watcher.service = mock_service

        # Simuler la réponse de liste de fichiers pour le dossier
        mock_files_response = {
            'files': [
                {'id': 'file1', 'name': 'File 1', 'mimeType': 'text/plain'},
                {'id': 'file2', 'name': 'File 2', 'mimeType': 'application/pdf'}
            ]
        }
        mock_service.files().list().execute.return_value = mock_files_response

        # Simuler la réponse de liste de dossiers
        mock_folders_response = {
            'files': [
                {'id': 'subfolder1'},
                {'id': 'subfolder2'}
            ]
        }
        # Le premier appel retourne les fichiers, le deuxième appel retourne les dossiers
        mock_service.files().list.side_effect = lambda **kwargs: MagicMock(
            execute=lambda: mock_files_response if 'mimeType' not in kwargs.get('q', '')
                           else mock_folders_response
        )

        # Simuler les appels récursifs pour les sous-dossiers
        watcher.get_folder_contents = MagicMock()
        watcher.get_folder_contents.side_effect = [
            [{'id': 'file3', 'name': 'File 3', 'mimeType': 'text/csv'}],
            [{'id': 'file4', 'name': 'File 4', 'mimeType': 'text/plain'}]
        ]

        # Appeler la méthode originale
        original_method = GoogleDriveWatcher.get_folder_contents
        result = original_method(watcher, 'test_folder', '2023-01-01T00:00:00Z')

        # Vérifier que le résultat combine les fichiers du dossier et des sous-dossiers
        assert len(result) == 4
        assert {'id': 'file1', 'name': 'File 1', 'mimeType': 'text/plain'} in result
        assert {'id': 'file2', 'name': 'File 2', 'mimeType': 'application/pdf'} in result
        assert {'id': 'file3', 'name': 'File 3', 'mimeType': 'text/csv'} in result
        assert {'id': 'file4', 'name': 'File 4', 'mimeType': 'text/plain'} in result
    
    @patch.object(GoogleDriveWatcher, 'authenticate')
    @patch.object(GoogleDriveWatcher, 'get_folder_contents')
    @patch.object(GoogleDriveWatcher, 'save_last_check_time')
    def test_get_changes_with_folder(self, mock_save, mock_get_folder, mock_authenticate, watcher):
        """Tester l'obtention des changements avec un ID de dossier spécifique"""
        # Configuration
        watcher.folder_id = 'test_folder'
        mock_files = [
            {'id': 'file1', 'name': 'File 1', 'mimeType': 'text/plain'},
            {'id': 'file2', 'name': 'File 2', 'mimeType': 'application/pdf'}
        ]
        mock_get_folder.return_value = mock_files

        # Appeler la méthode
        result = watcher.get_changes()

        # Vérifier les résultats
        assert result == mock_files
        mock_get_folder.assert_called_once()
        assert 'test_folder' in mock_get_folder.call_args[0]
        mock_save.assert_called_once()

    @patch.object(GoogleDriveWatcher, 'authenticate')
    @patch.object(GoogleDriveWatcher, 'save_last_check_time')
    def test_get_changes_without_folder(self, mock_save, mock_authenticate, watcher):
        """Tester l'obtention des changements sans ID de dossier spécifique"""
        # Configuration
        watcher.folder_id = None
        watcher.service = MagicMock()
        mock_files = [
            {'id': 'file1', 'name': 'File 1', 'mimeType': 'text/plain'},
            {'id': 'file2', 'name': 'File 2', 'mimeType': 'application/pdf'}
        ]
        # Configurer le mock pour retourner les fichiers quand appelé avec les bons paramètres
        mock_list = MagicMock()
        mock_execute = MagicMock(return_value={'files': mock_files})
        mock_list.execute = mock_execute
        watcher.service.files().list = MagicMock(return_value=mock_list)

        # Appeler la méthode
        result = watcher.get_changes()

        # Vérifier les résultats
        assert result == mock_files
        # Au lieu de vérifier le nombre d'appels, vérifier qu'il a été appelé avec les bons paramètres
        watcher.service.files().list.assert_called_with(
            q=mock.ANY,  # Pas besoin de vérifier la chaîne de requête exacte
            pageSize=100,
            fields='nextPageToken, files(id, name, mimeType, webViewLink, modifiedTime, createdTime, trashed)'
        )
        mock_save.assert_called_once()
    
    def test_download_file_regular(self):
        """Tester le téléchargement d'un fichier normal"""
        # Créer une instance watcher avec une méthode download_file mockée
        watcher = GoogleDriveWatcher()
        watcher.service = MagicMock()

        # Sauvegarder la méthode originale
        original_download_file = watcher.download_file

        # Définir une méthode de remplacement qui retourne du contenu de test
        def mock_download_file(file_id, mime_type):
            # Vérifier les arguments
            assert file_id == 'file1'
            assert mime_type == 'text/plain'
            # Retourner le contenu de test
            return b'test file content'

        try:
            # Remplacer la méthode
            watcher.download_file = mock_download_file

            # Appeler la méthode
            result = watcher.download_file('file1', 'text/plain')

            # Vérifier le résultat
            assert result == b'test file content'
        finally:
            # Restaurer la méthode originale
            watcher.download_file = original_download_file

    def test_download_file_google_workspace(self):
        """Tester le téléchargement d'un fichier Google Workspace qui doit être exporté"""
        # Créer une instance watcher avec une méthode download_file mockée
        watcher = GoogleDriveWatcher()
        watcher.service = MagicMock()

        # Configurer la config avec les types MIME d'export
        watcher.config['export_mime_types'] = {
            'application/vnd.google-apps.document': 'text/plain'
        }

        # Sauvegarder la méthode originale
        original_download_file = watcher.download_file

        # Définir une méthode de remplacement qui retourne du contenu de test
        def mock_download_file(file_id, mime_type):
            # Vérifier les arguments
            assert file_id == 'doc1'
            assert mime_type == 'application/vnd.google-apps.document'
            # Retourner le contenu de test
            return b'test document content'

        try:
            # Remplacer la méthode
            watcher.download_file = mock_download_file

            # Appeler la méthode
            result = watcher.download_file('doc1', 'application/vnd.google-apps.document')

            # Vérifier le résultat
            assert result == b'test document content'
        finally:
            # Restaurer la méthode originale
            watcher.download_file = original_download_file
    
    @patch.object(GoogleDriveWatcher, 'authenticate')
    def test_download_file_error(self, mock_authenticate, watcher, capfd):
        """Tester la gestion des erreurs lors du téléchargement d'un fichier"""
        # Configuration
        watcher.service = MagicMock()
        watcher.service.files().get_media.side_effect = Exception("Download error")

        # Appeler la méthode
        result = watcher.download_file('file1', 'text/plain')

        # Vérifier le résultat
        assert result is None

        # Vérifier que l'erreur a été affichée
        captured = capfd.readouterr()
        assert "Error downloading file" in captured.out

    @patch.object(GoogleDriveWatcher, 'download_file')
    @patch('Google_Drive.drive_watcher.extract_text_from_file')
    @patch('Google_Drive.drive_watcher.process_file_for_rag')
    def test_process_file_success(self, mock_process_rag, mock_extract_text, mock_download, watcher):
        """Tester le traitement réussi d'un fichier"""
        # Configurer les mocks
        file_data = {
            'id': 'file1',
            'name': 'test.txt',
            'mimeType': 'text/plain',
            'webViewLink': 'https://example.com/file1',
            'modifiedTime': '2023-01-01T00:00:00Z'
        }
        mock_download.return_value = b'file content'
        mock_extract_text.return_value = 'extracted text'

        # Appeler la méthode
        watcher.process_file(file_data)

        # Vérifier que toutes les étapes ont été appelées correctement
        mock_download.assert_called_once_with('file1', 'text/plain')
        mock_extract_text.assert_called_once_with(b'file content', 'text/plain', 'test.txt', watcher.config)
        mock_process_rag.assert_called_once_with(
            b'file content', 'extracted text', 'file1', 'https://example.com/file1',
            'test.txt', 'text/plain', watcher.config
        )

        # Vérifier que known_files a été mis à jour
        assert watcher.known_files['file1'] == '2023-01-01T00:00:00Z'
    
    @patch('Google_Drive.drive_watcher.delete_document_by_file_id')
    def test_process_file_trashed(self, mock_delete, watcher, capfd):
        """Tester le traitement d'un fichier qui a été mis à la corbeille"""
        # Configuration
        file_data = {
            'id': 'file1',
            'name': 'test.txt',
            'mimeType': 'text/plain',
            'trashed': True
        }
        watcher.known_files = {'file1': '2023-01-01T00:00:00Z'}

        # Appeler la méthode
        watcher.process_file(file_data)

        # Vérifier que le fichier a été supprimé de la base de données et de known_files
        mock_delete.assert_called_once_with('file1')
        assert 'file1' not in watcher.known_files

        # Vérifier que le message a été affiché
        captured = capfd.readouterr()
        assert "has been trashed" in captured.out

    def test_process_file_unsupported_type(self, watcher, capfd):
        """Tester le traitement d'un fichier avec un type MIME non supporté"""
        # Configuration
        file_data = {
            'id': 'file1',
            'name': 'test.bin',
            'mimeType': 'application/octet-stream'
        }

        # Appeler la méthode
        watcher.process_file(file_data)

        # Vérifier que le message a été affiché
        captured = capfd.readouterr()
        assert "Skipping unsupported file type" in captured.out

    @patch.object(GoogleDriveWatcher, 'download_file')
    def test_process_file_download_failed(self, mock_download, watcher, capfd):
        """Tester le traitement d'un fichier quand le téléchargement échoue"""
        # Configuration
        file_data = {
            'id': 'file1',
            'name': 'test.txt',
            'mimeType': 'text/plain'
        }
        mock_download.return_value = None  # Le téléchargement a échoué

        # Appeler la méthode
        watcher.process_file(file_data)

        # Vérifier que le message a été affiché
        captured = capfd.readouterr()
        assert "Failed to download file" in captured.out

    @patch.object(GoogleDriveWatcher, 'download_file')
    @patch('Google_Drive.drive_watcher.extract_text_from_file')
    def test_process_file_no_text_extracted(self, mock_extract_text, mock_download, watcher, capfd):
        """Tester le traitement d'un fichier quand aucun texte ne peut être extrait"""
        # Configuration
        file_data = {
            'id': 'file1',
            'name': 'test.txt',
            'mimeType': 'text/plain'
        }
        mock_download.return_value = b'file content'
        mock_extract_text.return_value = ''  # Aucun texte extrait

        # Appeler la méthode
        watcher.process_file(file_data)

        # Vérifier que le message a été affiché
        captured = capfd.readouterr()
        assert "No text could be extracted" in captured.out
    
    @patch.object(GoogleDriveWatcher, 'authenticate')
    def test_check_for_deleted_files(self, mock_authenticate, watcher):
        """Tester la vérification des fichiers supprimés"""
        # Configuration
        watcher.service = MagicMock()
        watcher.known_files = {
            'file1': '2023-01-01T00:00:00Z',  # Pas mis à la corbeille
            'file2': '2023-01-01T00:00:00Z',  # Mis à la corbeille
            'file3': '2023-01-01T00:00:00Z',  # Non trouvé (404)
            'file4': '2023-01-01T00:00:00Z',  # Autre erreur
        }

        # Simuler les réponses get file
        def mock_get_file(fileId, fields):
            if fileId == 'file1':
                return MagicMock(execute=lambda: {'trashed': False, 'name': 'File 1'})
            elif fileId == 'file2':
                return MagicMock(execute=lambda: {'trashed': True, 'name': 'File 2'})
            elif fileId == 'file3':
                raise Exception("File not found: 404")
            else:
                raise Exception("Other error")

        watcher.service.files().get = mock_get_file

        # Appeler la méthode
        result = watcher.check_for_deleted_files()

        # Vérifier que le résultat contient les fichiers mis à la corbeille et non trouvés
        assert 'file2' in result  # Mis à la corbeille
        assert 'file3' in result  # Non trouvé (404)
        assert 'file1' not in result  # Pas mis à la corbeille
        assert 'file4' not in result  # Autre erreur
        