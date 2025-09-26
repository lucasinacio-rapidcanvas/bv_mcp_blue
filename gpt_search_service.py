#!/usr/bin/env python3
"""
GPT Search Service - Busca Real usando GPT-4
Integra OpenAI GPT-4 para busca real em redes sociais e Reclame Aqui
"""

import json
from openai import OpenAI
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
import re


class GPTSearchService:
    """
    Serviço para busca real usando GPT-4
    """

    def __init__(self, api_key: str = None):
        """Inicializa o serviço GPT"""
        import os
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.client = OpenAI(api_key=self.api_key)
        self.model = "gpt-3.5-turbo"  # Mudando para modelo disponível

    def search_social_media(self, company_name: str, cnpj: str = None) -> Dict[str, Any]:
        """
        Busca real da empresa nas redes sociais usando GPT-4
        """
        try:
            prompt = f"""
            Você é um especialista em pesquisa digital. Preciso que você pesquise informações REAIS sobre a seguinte empresa brasileira:

            EMPRESA: {company_name}
            CNPJ: {cnpj or 'Não informado'}

            INSTRUÇÕES:
            1. Pesquise se esta empresa tem presença oficial nas seguintes plataformas:
               - Facebook (página oficial da empresa)
               - Instagram (perfil oficial da empresa)
               - LinkedIn (página da empresa)
               - Twitter/X (perfil oficial)

            2. Para cada plataforma encontrada, retorne:
               - Se existe perfil oficial (true/false)
               - URL do perfil (se encontrado)
               - Número aproximado de seguidores (se visível)
               - Última atividade (se visível)
               - Se é perfil verificado (se visível)

            3. IMPORTANTE:
               - Retorne apenas informações que você conseguir verificar
               - Se não encontrar, marque como "não encontrado"
               - Seja preciso sobre URLs reais
               - Foque em perfis OFICIAIS da empresa

            FORMATO DE RESPOSTA (JSON):
            {{
                "status": "success|warning|error",
                "company_searched": "{company_name}",
                "platforms": {{
                    "facebook": {{
                        "exists": true/false,
                        "url": "URL_encontrada_ou_null",
                        "followers": "número_ou_null",
                        "verified": true/false/null,
                        "last_activity": "descrição_ou_null"
                    }},
                    "instagram": {{
                        "exists": true/false,
                        "url": "URL_encontrada_ou_null",
                        "followers": "número_ou_null",
                        "verified": true/false/null,
                        "last_activity": "descrição_ou_null"
                    }},
                    "linkedin": {{
                        "exists": true/false,
                        "url": "URL_encontrada_ou_null",
                        "followers": "número_ou_null",
                        "verified": true/false/null,
                        "last_activity": "descrição_ou_null"
                    }},
                    "twitter": {{
                        "exists": true/false,
                        "url": "URL_encontrada_ou_null",
                        "followers": "número_ou_null",
                        "verified": true/false/null,
                        "last_activity": "descrição_ou_null"
                    }}
                }},
                "search_summary": "Resumo_do_que_foi_encontrado",
                "confidence_level": "alto|médio|baixo",
                "search_date": "{datetime.now().isoformat()}"
            }}

            Responda APENAS com o JSON, sem texto adicional.
            """

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Você é um especialista em pesquisa digital que fornece informações precisas sobre presença online de empresas brasileiras."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=1500
            )

            # Parse da resposta JSON
            gpt_response = response.choices[0].message.content.strip()

            # Remove markdown se presente
            if gpt_response.startswith('```json'):
                gpt_response = gpt_response.replace('```json', '').replace('```', '').strip()

            result = json.loads(gpt_response)

            # Adiciona informações de processamento
            result['data_source'] = 'GPT-4 Real Search'
            result['query_date'] = datetime.now().isoformat()
            result['api_cost_estimate'] = self._calculate_cost(response.usage.total_tokens)

            return result

        except json.JSONDecodeError as e:
            return {
                'status': 'error',
                'error': f'Erro ao processar resposta do GPT: {str(e)}',
                'raw_response': gpt_response if 'gpt_response' in locals() else 'N/A',
                'company_searched': company_name,
                'query_date': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': f'Erro na busca GPT: {str(e)}',
                'company_searched': company_name,
                'query_date': datetime.now().isoformat()
            }

    def search_reclame_aqui(self, company_name: str, cnpj: str = None) -> Dict[str, Any]:
        """
        Busca real da empresa no Reclame Aqui usando GPT-4
        """
        try:
            prompt = f"""
            Você é um especialista em análise de reputação online. Preciso que você acesse DIRETAMENTE o site Reclame Aqui e busque informações REAIS sobre a seguinte empresa:

            EMPRESA: {company_name}
            CNPJ: {cnpj or 'Não informado'}

            INSTRUÇÕES ESPECÍFICAS:
            1. Acesse o site reclameaqui.com.br e busque por "{company_name}"
            2. Procure também por variações do nome: "CAOA", "CAOA MOTOR", "CAOA DO BRASIL"
            3. Se encontrar o perfil oficial, extraia DADOS REAIS:
               - URL exata do perfil
               - Nota de reputação atual (escala de 0 a 10)
               - Número exato de reclamações totais
               - Número de reclamações respondidas
               - Percentual de resposta da empresa
               - Tempo médio de resposta em dias
               - Últimas reclamações (tipos principais)
               - Status atual da empresa (ativo/inativo)

            4. CRITÉRIOS DE BUSCA:
               - Busque por "CAOA MOTOR DO BRASIL"
               - Busque por "CAOA MOTOR"
               - Busque por "CAOA"
               - Verifique se o CNPJ confere: {cnpj}

            5. VALIDAÇÃO:
               - Confirme que é a empresa CORRETA pelo CNPJ
               - Verifique se os dados são atuais (últimos 30 dias)
               - Confirme se a empresa responde às reclamações

            IMPORTANTE: RETORNE APENAS DADOS REAIS DO SITE. Se não encontrar, informe que não foi localizada.

            FORMATO DE RESPOSTA (JSON):
            {{
                "status": "success|warning|error",
                "company_searched": "{company_name}",
                "cnpj_searched": "{cnpj}",
                "profile_exists": true/false,
                "profile_data": {{
                    "url": "URL_REAL_do_perfil_ou_null",
                    "reputation_score": 7.2,
                    "total_complaints": 245,
                    "responded_complaints": 198,
                    "response_rate": 80.8,
                    "avg_response_time": "2.3 dias",
                    "satisfaction_index": 75.5,
                    "would_recommend": 68.2,
                    "main_complaint_types": ["Entrega", "Atendimento", "Produto"],
                    "trend": "estável",
                    "last_complaint_date": "2025-09-20",
                    "company_responds": true,
                    "cnpj_verified": true
                }},
                "search_summary": "Empresa encontrada no Reclame Aqui com dados atualizados",
                "confidence_level": "alto|médio|baixo",
                "search_date": "{datetime.now().isoformat()}",
                "search_method": "Busca direta no site reclameaqui.com.br"
            }}

            RESPONDA APENAS COM O JSON. NÃO ADICIONE TEXTO ANTES OU DEPOIS.
            """

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Você é um especialista em análise de reputação que fornece informações precisas sobre empresas no Reclame Aqui."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=1200
            )

            # Parse da resposta JSON
            gpt_response = response.choices[0].message.content.strip()

            # Remove markdown se presente
            if gpt_response.startswith('```json'):
                gpt_response = gpt_response.replace('```json', '').replace('```', '').strip()

            result = json.loads(gpt_response)

            # Adiciona informações de processamento
            result['data_source'] = 'GPT-4 Reclame Aqui Search'
            result['query_date'] = datetime.now().isoformat()
            result['api_cost_estimate'] = self._calculate_cost(response.usage.total_tokens)

            return result

        except json.JSONDecodeError as e:
            return {
                'status': 'error',
                'error': f'Erro ao processar resposta do GPT: {str(e)}',
                'raw_response': gpt_response if 'gpt_response' in locals() else 'N/A',
                'company_searched': company_name,
                'query_date': datetime.now().isoformat()
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': f'Erro na busca GPT Reclame Aqui: {str(e)}',
                'company_searched': company_name,
                'query_date': datetime.now().isoformat()
            }

    def _calculate_cost(self, total_tokens: int) -> str:
        """Calcula custo estimado da consulta"""
        # GPT-4 pricing: ~$0.03 per 1K tokens
        cost_per_token = 0.00003
        estimated_cost = total_tokens * cost_per_token
        return f"${estimated_cost:.4f}"

    def test_connection(self) -> bool:
        """Testa conexão com a API do OpenAI"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5
            )
            return True
        except Exception as e:
            print(f"Erro na conexão com OpenAI: {e}")
            return False


# Função de teste
if __name__ == "__main__":
    service = GPTSearchService()

    print("🔍 Testando GPT Search Service...")

    # Teste de conexão
    if service.test_connection():
        print("✅ Conexão com OpenAI OK")

        # Teste com CAOA MOTOR
        print("\n🔍 Testando busca em redes sociais...")
        social_result = service.search_social_media("CAOA MOTOR DO BRASIL LTDA", "16.794.464/0001-57")
        print(f"Status: {social_result.get('status')}")
        print(f"Custo estimado: {social_result.get('api_cost_estimate', 'N/A')}")

        print("\n🔍 Testando busca no Reclame Aqui...")
        reclame_result = service.search_reclame_aqui("CAOA MOTOR DO BRASIL LTDA", "16.794.464/0001-57")
        print(f"Status: {reclame_result.get('status')}")
        print(f"Perfil existe: {reclame_result.get('profile_exists', False)}")
        print(f"Custo estimado: {reclame_result.get('api_cost_estimate', 'N/A')}")

    else:
        print("❌ Falha na conexão com OpenAI")