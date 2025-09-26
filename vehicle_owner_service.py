#!/usr/bin/env python3
"""
Serviço de Consulta de Proprietários de Veículos
Sistema com cache de 6 meses para otimizar consultas
"""

import requests
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

class VehicleOwnerService:
    def __init__(self):
        self.api_url = "https://api.credify.com.br/veiculoproprietarioplaca"
        self.headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "Authorization": "eyJhbGciOiAiSFMyNTYiLCJ0eXAiOiAiSldUIn0.eyAicm9sZSIgOiAidXNlciIsImxvZ2luIiA6ICIzOTgzNyIsIm5iZiI6MTc1ODgyNzkyNiwiZXhwIjoxNzU4OTE0MzI2LCJpYXQiOjE3NTg4Mjc5MjYgfQ.O4D8BmVykBGh_qJezlJ1AHJtpEeOtvNqPBdMoqfxFxM"
        }
        self.cache_file = "vehicle_owner_cache.json"
        self.cache_duration_months = 6
        self.logger = self._setup_logger()
        self.session = self._setup_session()

    def _setup_logger(self) -> logging.Logger:
        """Configura o logger para o serviço"""
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def _setup_session(self) -> requests.Session:
        """Configura uma sessão HTTP otimizada com retry e timeout"""
        session = requests.Session()

        # Configuração de retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "POST"]
        )

        # Adaptador HTTP com retry
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        # Headers padrão
        session.headers.update(self.headers)

        return session

    def _check_api_error(self, api_data: Dict[str, Any]) -> Optional[str]:
        """Verifica se a API retornou erro no conteúdo da resposta"""
        try:
            # Verifica resposta da API na estrutura CONSULTA/RESPOSTA
            if isinstance(api_data, dict):
                # Verifica campo CONSULTA
                if "CONSULTA" in api_data:
                    consulta = api_data["CONSULTA"]
                    if "CODIGORESPOSTA" in consulta:
                        codigo_resposta = consulta["CODIGORESPOSTA"]
                        # Verificar se é realmente um erro ou apenas um ID de consulta
                        if codigo_resposta and codigo_resposta.upper() != "SUCESSO":
                            if "LOGON NAO POSSUI PERMISSAO NA CONSULTA" in codigo_resposta:
                                return "PERMISSÃO NEGADA: O usuário atual não possui permissão para realizar consultas de proprietário de veículos (IdConsulta 514). Entre em contato com o administrador da API para solicitar acesso a esta funcionalidade."
                            # Se for apenas números, provavelmente é ID da consulta (sucesso)
                            elif codigo_resposta.isdigit():
                                # Este é um ID de consulta, não um erro
                                pass
                            else:
                                return f"API Error: {codigo_resposta}"

                # Verifica campo RESPOSTA
                if "RESPOSTA" in api_data:
                    resposta = api_data["RESPOSTA"]
                    if isinstance(resposta, dict):
                        codigo = resposta.get("CODIGO", "")
                        msg = resposta.get("MSG", "")

                        # Códigos de erro conhecidos - mas código "1" com dados significa sucesso
                        if codigo and codigo not in ["0", "1"]:  # 0 e 1 são códigos de sucesso
                            return f"Código {codigo}: {msg}" if msg else f"Código de erro: {codigo}"

            return None  # Sem erro detectado

        except Exception as e:
            self.logger.warning(f"Erro ao verificar resposta da API: {e}")
            return None

    def _load_cache(self) -> Dict[str, Any]:
        """Carrega o cache do arquivo JSON"""
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            self.logger.error(f"Erro ao carregar cache: {e}")
        return {}

    def _save_cache(self, cache_data: Dict[str, Any]) -> None:
        """Salva o cache no arquivo JSON"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Erro ao salvar cache: {e}")

    def _is_cache_valid(self, cache_timestamp: str) -> bool:
        """Verifica se o cache ainda é válido (menos de 6 meses)"""
        try:
            cache_date = datetime.fromisoformat(cache_timestamp)
            expiry_date = cache_date + timedelta(days=30 * self.cache_duration_months)
            return datetime.now() < expiry_date
        except Exception:
            return False

    def _normalize_plate(self, plate: str) -> str:
        """Normaliza a placa removendo espaços e convertendo para maiúscula"""
        return plate.replace(" ", "").replace("-", "").upper().strip()

    def _validate_plate(self, plate: str) -> bool:
        """Valida o formato da placa brasileira (AAA0000 ou AAA0A00)"""
        plate = self._normalize_plate(plate)

        # Formato antigo: 3 letras + 4 números (AAA0000)
        old_format = len(plate) == 7 and plate[:3].isalpha() and plate[3:].isdigit()

        # Formato Mercosul: 3 letras + 1 número + 1 letra + 2 números (AAA0A00)
        mercosul_format = (len(plate) == 7 and
                          plate[:3].isalpha() and
                          plate[3].isdigit() and
                          plate[4].isalpha() and
                          plate[5:].isdigit())

        return old_format or mercosul_format

    def lookup_vehicle_owner(self, plate: str) -> Dict[str, Any]:
        """
        Consulta dados do proprietário do veículo pela placa
        Utiliza cache com validade de 6 meses
        """
        # Normaliza e valida a placa
        normalized_plate = self._normalize_plate(plate)

        if not self._validate_plate(normalized_plate):
            return {
                "success": False,
                "error": "Formato de placa inválido",
                "data": None,
                "source": "validation"
            }

        # Verifica cache primeiro
        cache_data = self._load_cache()
        cache_key = f"plate_{normalized_plate}"

        if cache_key in cache_data:
            cache_entry = cache_data[cache_key]
            if self._is_cache_valid(cache_entry.get("timestamp", "")):
                # Verifica se o cache contém erro da API
                cached_data = cache_entry["data"]
                if cached_data and cached_data.get("raw_data"):
                    api_error = self._check_api_error(cached_data["raw_data"])
                    if api_error:
                        self.logger.warning(f"Cache contém erro da API para placa {normalized_plate}: {api_error}")
                        # Remove da cache e consulta novamente
                        del cache_data[cache_key]
                        self._save_cache(cache_data)
                    else:
                        self.logger.info(f"Dados encontrados no cache para placa: {normalized_plate}")
                        return {
                            "success": True,
                            "data": cached_data,
                            "source": "cache",
                            "cached_at": cache_entry["timestamp"]
                        }

        # Cache inválido ou inexistente, consulta API
        return self._call_api_with_fallback(normalized_plate)

    def _call_api_with_fallback(self, normalized_plate: str) -> Dict[str, Any]:
        """Chama a API com estratégia de fallback para diferentes timeouts"""
        self.logger.info(f"Consultando API para placa: {normalized_plate}")

        payload = {
            "Consulta": {
                "IdConsulta": "514",
                "Placa": normalized_plate
            }
        }

        # Lista de timeouts para tentar em ordem
        timeouts = [60, 90, 120]  # Aumentei os timeouts baseado no teste
        last_error = None

        for timeout_val in timeouts:
            try:
                self.logger.info(f"Tentativa com timeout de {timeout_val}s")

                # Usar sessão otimizada
                response = self.session.post(
                    self.api_url,
                    json=payload,
                    timeout=(30, timeout_val)  # (connection_timeout, read_timeout)
                )
                response.raise_for_status()

                api_data = response.json()

                # Verifica se a API retornou um erro no conteúdo
                api_error = self._check_api_error(api_data)
                if api_error:
                    self.logger.error(f"Erro da API: {api_error}")
                    return {
                        "success": False,
                        "error": api_error,
                        "data": None,
                        "source": "api_business_error"
                    }

                self.logger.info(f"Sucesso com timeout de {timeout_val}s")

                # Organiza os dados da resposta
                organized_data = self._organize_api_response(api_data)

                # Salva no cache
                cache_data = self._load_cache()
                cache_key = f"plate_{normalized_plate}"
                cache_data[cache_key] = {
                    "data": organized_data,
                    "timestamp": datetime.now().isoformat(),
                    "plate": normalized_plate
                }
                self._save_cache(cache_data)

                return {
                    "success": True,
                    "data": organized_data,
                    "source": "api",
                    "consulted_at": datetime.now().isoformat(),
                    "timeout_used": timeout_val
                }

            except requests.exceptions.Timeout as e:
                last_error = f"Timeout após {timeout_val}s: {str(e)}"
                self.logger.warning(f"Timeout com {timeout_val}s, tentando próximo...")
                continue

            except requests.exceptions.RequestException as e:
                last_error = f"Erro de requisição: {str(e)}"
                self.logger.error(f"Erro de requisição com timeout {timeout_val}s: {e}")
                # Para erros não-timeout, não tenta outros timeouts
                break

            except Exception as e:
                last_error = f"Erro inesperado: {str(e)}"
                self.logger.error(f"Erro inesperado com timeout {timeout_val}s: {e}")
                break

        # Se chegou aqui, todas as tentativas falharam
        self.logger.error(f"Todas as tentativas falharam. Último erro: {last_error}")
        return {
            "success": False,
            "error": last_error,
            "data": None,
            "source": "api_error"
        }

    def _organize_api_response(self, api_data: Dict[str, Any]) -> Dict[str, Any]:
        """Organiza a resposta da API em categorias lógicas"""
        try:
            # Estrutura organizada dos dados
            organized = {
                "vehicle_info": {},
                "owner_info": {},
                "registration_info": {},
                "restrictions": {},
                "technical_data": {},
                "raw_data": api_data  # Mantém dados originais para debug
            }

            # Navega pela estrutura real da API: RESPOSTA -> VEICULOPROPRIETARIOPLACA -> REGISTRO_1
            if "RESPOSTA" in api_data and isinstance(api_data["RESPOSTA"], dict):
                resposta = api_data["RESPOSTA"]
                if "VEICULOPROPRIETARIOPLACA" in resposta:
                    veiculo_data = resposta["VEICULOPROPRIETARIOPLACA"]
                    if "REGISTRO_1" in veiculo_data:
                        registro = veiculo_data["REGISTRO_1"]

                        # Extrai informações do veículo
                        organized["vehicle_info"] = {
                            "plate": registro.get("PLACA", ""),
                            "brand": self._extract_brand_from_model(registro.get("MODELO_MARCA", "")),
                            "model": registro.get("MODELO_MARCA", ""),
                            "year_manufacture": registro.get("ANO_FABRICACAO", ""),
                            "year_model": registro.get("ANO_MODELO", ""),
                            "color": registro.get("COR", ""),
                            "fuel_type": registro.get("COMBUSTIVEL", ""),
                            "category": registro.get("CATEGORIA", ""),
                            "chassis": registro.get("CHASSI", ""),
                            "renavam": registro.get("RENAVAM", ""),
                            "engine_number": registro.get("NUMERO_MOTOR", ""),
                            "vehicle_type": registro.get("TIPO_VEICULO", ""),
                            "origin": registro.get("ORIGEM", ""),
                            "power": registro.get("POTENCIA", ""),
                            "capacity": registro.get("CAPACIDADE", "")
                        }

                        # Extrai informações do proprietário
                        organized["owner_info"] = {
                            "name": registro.get("NOME_PROPRIETARIO", ""),
                            "document": registro.get("NUMERO_DOCUMENTO_PROPRIETARIO", ""),
                            "document_type": registro.get("TIPO_DOCUMENTO_PROPRIETARIO", "")
                        }

                        # Extrai dados do cliente se disponível
                        if "CLIENTE" in registro and "REGISTRO_1" in registro["CLIENTE"]:
                            cliente = registro["CLIENTE"]["REGISTRO_1"]
                            organized["owner_info"].update({
                                "full_name": cliente.get("NOME", ""),
                                "mother_name": cliente.get("NOME_MAE", ""),
                                "father_name": cliente.get("NOME_PAI", ""),
                                "birth_date": cliente.get("DATA_NASCIMENTO", ""),
                                "company_name": cliente.get("RAZAO_SOCIAL", "")
                            })

                        # Extrai endereço se disponível
                        if "ENDERECOS" in registro and "REGISTRO_1" in registro["ENDERECOS"]:
                            endereco = registro["ENDERECOS"]["REGISTRO_1"]
                            organized["owner_info"]["address"] = {
                                "street": endereco.get("RUA", ""),
                                "number": endereco.get("NUMERO", ""),
                                "neighborhood": endereco.get("BAIRRO", ""),
                                "city": endereco.get("CIDADE", ""),
                                "state": endereco.get("ESTADO", ""),
                                "zip_code": endereco.get("CEP", "")
                            }

                        # Extrai telefone se disponível
                        if "TELEFONES" in registro:
                            telefone = registro["TELEFONES"]
                            if isinstance(telefone, dict) and "REGISTRO_1" in telefone:
                                organized["owner_info"]["phone"] = telefone["REGISTRO_1"]
                            elif isinstance(telefone, str):
                                organized["owner_info"]["phone"] = telefone

                        # Extrai informações de registro
                        organized["registration_info"] = {
                            "plate_state": registro.get("ESTADO_PLACA", ""),
                            "plate_city": registro.get("CIDADE_PLACA", ""),
                            "faturado_type": registro.get("TIPO_DOCUMENTO_FATURADO", ""),
                            "faturado_number": registro.get("NUMERO_IDENTIFICACAO_FATURADO", "")
                        }

            return organized

        except Exception as e:
            self.logger.error(f"Erro ao organizar resposta da API: {e}")
            return {
                "vehicle_info": {},
                "owner_info": {},
                "registration_info": {},
                "restrictions": {},
                "technical_data": {},
                "raw_data": api_data,
                "organization_error": str(e)
            }

    def _extract_brand_from_model(self, model_string: str) -> str:
        """Extrai a marca do campo MODELO_MARCA"""
        if not model_string:
            return ""

        # O formato geralmente é "MARCA/MODELO" ou "MARCA MODELO"
        if "/" in model_string:
            return model_string.split("/")[0].strip()
        elif " " in model_string:
            # Para casos como "TOYOTA YARIS"
            return model_string.split(" ")[0].strip()
        else:
            return model_string.strip()

    def get_cache_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas do cache"""
        cache_data = self._load_cache()

        total_entries = len(cache_data)
        valid_entries = 0
        expired_entries = 0

        for key, entry in cache_data.items():
            if self._is_cache_valid(entry.get("timestamp", "")):
                valid_entries += 1
            else:
                expired_entries += 1

        return {
            "total_entries": total_entries,
            "valid_entries": valid_entries,
            "expired_entries": expired_entries,
            "cache_file": self.cache_file
        }

    def clear_expired_cache(self) -> int:
        """Remove entradas expiradas do cache"""
        cache_data = self._load_cache()
        original_count = len(cache_data)

        # Filtra apenas entradas válidas
        valid_cache = {
            key: entry for key, entry in cache_data.items()
            if self._is_cache_valid(entry.get("timestamp", ""))
        }

        self._save_cache(valid_cache)
        removed_count = original_count - len(valid_cache)

        self.logger.info(f"Removidas {removed_count} entradas expiradas do cache")
        return removed_count

    def close(self):
        """Fecha a sessão HTTP adequadamente"""
        if hasattr(self, 'session'):
            self.session.close()

    def __del__(self):
        """Destrutor para garantir que a sessão seja fechada"""
        self.close()


# Função de teste
if __name__ == "__main__":
    service = VehicleOwnerService()

    # Exemplo de uso
    test_plate = "ABC1234"
    result = service.lookup_vehicle_owner(test_plate)

    print(f"Resultado da consulta para placa {test_plate}:")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # Estatísticas do cache
    stats = service.get_cache_stats()
    print(f"\nEstatísticas do cache:")
    print(json.dumps(stats, indent=2, ensure_ascii=False))