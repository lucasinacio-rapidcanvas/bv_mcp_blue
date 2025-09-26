"""
Cliente para integração com a API da Rapid Canvas.
"""
import requests
import json
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import streamlit as st


@dataclass
class ArtifactFile:
    """Representa um arquivo dentro de um artefato."""
    path: str
    type: str
    updated: int
    size_in_bytes: int

    @property
    def updated_datetime(self) -> datetime:
        """Converte timestamp para datetime."""
        return datetime.fromtimestamp(self.updated)

    @property
    def size_formatted(self) -> str:
        """Tamanho formatado em unidades legíveis."""
        if self.size_in_bytes < 1024:
            return f"{self.size_in_bytes} B"
        elif self.size_in_bytes < 1024 * 1024:
            return f"{self.size_in_bytes / 1024:.1f} KB"
        elif self.size_in_bytes < 1024 * 1024 * 1024:
            return f"{self.size_in_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{self.size_in_bytes / (1024 * 1024 * 1024):.1f} GB"


@dataclass
class Artifact:
    """Representa um artefato da Rapid Canvas."""
    name: str
    created: int
    updated: int
    project_ids: List[str]
    files: List[str]
    file_objects: List[ArtifactFile]

    @property
    def created_datetime(self) -> datetime:
        """Converte timestamp para datetime."""
        return datetime.fromtimestamp(self.created / 1000) if self.created else None

    @property
    def updated_datetime(self) -> datetime:
        """Converte timestamp para datetime."""
        return datetime.fromtimestamp(self.updated / 1000) if self.updated else None

    @property
    def has_excel_files(self) -> bool:
        """Verifica se o artefato tem arquivos Excel."""
        return any(file_obj.type.lower() in ['xlsx', 'xls'] for file_obj in self.file_objects)

    @property
    def has_files(self) -> bool:
        """Verifica se o artefato tem arquivos."""
        return len(self.file_objects) > 0


class RapidCanvasClient:
    """Cliente para interagir com a API da Rapid Canvas."""

    def __init__(self, api_key: str):
        """
        Inicializa o cliente da Rapid Canvas.

        Args:
            api_key: Chave da API da Rapid Canvas
        """
        self.api_key = api_key
        self.base_url = "https://app.rapidcanvas.ai"
        self.token = None
        self.session = requests.Session()

        # Configurar logging
        self.logger = logging.getLogger(__name__)

    def _get_headers(self) -> Dict[str, str]:
        """Retorna headers padrão para requisições."""
        headers = {
            'accept': 'application/json',
            'cache-control': 'no-cache',
            'pragma': 'no-cache',
        }

        if self.token:
            headers['authorization'] = f'Bearer {self.token}'

        return headers

    def generate_token(self) -> bool:
        """
        Gera token de acesso usando a API key.

        Returns:
            True se o token foi gerado com sucesso, False caso contrário
        """
        try:
            url = f"{self.base_url}/api/access_key/token"
            headers = {
                'accept': 'application/json',
                'X-API-KEY': self.api_key
            }

            # Mudança: usar GET ao invés de POST
            response = self.session.get(url, headers=headers)
            response.raise_for_status()

            token_data = response.json()
            self.token = token_data.get('token')

            if self.token:
                self.logger.info("Token gerado com sucesso")
                return True
            else:
                self.logger.error("Token não encontrado na resposta")
                return False

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro ao gerar token: {e}")
            return False

    def list_artifacts(self) -> List[Artifact]:
        """
        Lista todos os artefatos disponíveis.

        Returns:
            Lista de artefatos
        """
        try:
            if not self.token:
                if not self.generate_token():
                    return []

            url = f"{self.base_url}/api/v2/artifacts/list"
            headers = self._get_headers()

            response = self.session.get(url, headers=headers)
            response.raise_for_status()

            data = response.json()
            artifacts = []

            for artifact_data in data.get('content', []):
                # Converter fileObjects para ArtifactFile
                file_objects = []
                for file_obj in artifact_data.get('fileObjects', []):
                    file_objects.append(ArtifactFile(
                        path=file_obj['path'],
                        type=file_obj['type'],
                        updated=file_obj['updated'],
                        size_in_bytes=file_obj['sizeInBytes']
                    ))

                artifact = Artifact(
                    name=artifact_data['name'],
                    created=artifact_data['created'],
                    updated=artifact_data['updated'],
                    project_ids=artifact_data['projectIds'],
                    files=artifact_data['files'],
                    file_objects=file_objects
                )
                artifacts.append(artifact)

            self.logger.info(f"Encontrados {len(artifacts)} artefatos")
            return artifacts

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro ao listar artefatos: {e}")
            return []

    def get_artifact_details(self, artifact_name: str) -> Optional[Artifact]:
        """
        Obtém detalhes de um artefato específico.

        Args:
            artifact_name: Nome do artefato

        Returns:
            Detalhes do artefato ou None se não encontrado
        """
        try:
            if not self.token:
                if not self.generate_token():
                    return None

            url = f"{self.base_url}/api/v2/artifacts"
            headers = self._get_headers()
            params = {'name': artifact_name}

            response = self.session.get(url, headers=headers, params=params)
            response.raise_for_status()

            data = response.json()

            if data.get('status') == 'SUCCESS' and data.get('artifacts'):
                artifact_data = data['artifacts'][0]

                # Converter fileObjects para ArtifactFile
                file_objects = []
                for file_obj in artifact_data.get('fileObjects', []):
                    file_objects.append(ArtifactFile(
                        path=file_obj['path'],
                        type=file_obj['type'],
                        updated=file_obj['updated'],
                        size_in_bytes=file_obj['sizeInBytes']
                    ))

                artifact = Artifact(
                    name=artifact_data['name'],
                    created=artifact_data['created'],
                    updated=artifact_data['updated'],
                    project_ids=artifact_data['projectIds'],
                    files=artifact_data['files'],
                    file_objects=file_objects
                )

                return artifact

            return None

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro ao obter detalhes do artefato {artifact_name}: {e}")
            return None

    def get_download_url(self, artifact_name: str, file_path: str) -> Optional[str]:
        """
        Obtém URL de download para um arquivo específico.

        Args:
            artifact_name: Nome do artefato
            file_path: Caminho do arquivo dentro do artefato

        Returns:
            URL de download ou None se não encontrado
        """
        try:
            if not self.token:
                if not self.generate_token():
                    return None

            url = f"{self.base_url}/api/v2/artifacts/download-signed-url"
            headers = self._get_headers()
            params = {'path': f"{artifact_name}/{file_path}"}

            response = self.session.get(url, headers=headers, params=params)
            response.raise_for_status()

            data = response.json()

            if data.get('status') == 'SUCCESS':
                return data.get('signedUrl')

            return None

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro ao obter URL de download: {e}")
            return None

    def download_file(self, download_url: str) -> Optional[bytes]:
        """
        Baixa um arquivo usando a URL assinada.

        Args:
            download_url: URL assinada para download

        Returns:
            Conteúdo do arquivo em bytes ou None se erro
        """
        try:
            headers = {
                'accept': 'application/json, text/plain, */*',
                'access-control-allow-origin': '*',
                'origin': 'https://app.rapidcanvas.ai',
                'referer': 'https://app.rapidcanvas.ai/',
            }

            response = self.session.get(download_url, headers=headers)
            response.raise_for_status()

            return response.content

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Erro ao baixar arquivo: {e}")
            return None



@st.cache_resource
def get_rapid_canvas_client(api_key: str) -> RapidCanvasClient:
    """
    Cria e retorna um cliente da Rapid Canvas com cache.

    Args:
        api_key: Chave da API

    Returns:
        Cliente da Rapid Canvas
    """
    return RapidCanvasClient(api_key)