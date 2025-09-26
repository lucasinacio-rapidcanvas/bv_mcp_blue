#!/usr/bin/env python3
"""
Enhanced Dealer Fraud Checker - Versão com APIs Reais Integradas
Integra serviços da Receita Federal, Google Places e redes sociais
"""

import asyncio
import json
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
import warnings
warnings.filterwarnings('ignore')

# Importa os serviços reais
from receita_federal_service import ReceitaFederalService
from google_places_service import GooglePlacesService
from social_media_service import SocialMediaService
from reclame_aqui_service import ReclameAquiService
from gpt_search_service import GPTSearchService


class EnhancedDealerFraudChecker:
    """
    Sistema integrado de verificação de fraude usando APIs reais
    """
    
    def __init__(self):
        """Inicializa todos os serviços"""
        self.rf_service = ReceitaFederalService()
        self.gplaces_service = GooglePlacesService()
        self.social_service = SocialMediaService()
        self.reclame_aqui_service = ReclameAquiService()
        self.gpt_service = GPTSearchService()
        
        # Configurações
        self.system_name = "Enhanced Dealer Fraud Checker v2.1"
        self.last_check = datetime.now().isoformat()
    
    def _validate_cnpj(self, cnpj: str) -> bool:
        """Valida CNPJ usando algoritmo brasileiro"""
        if not cnpj:
            return False
        
        # Remove caracteres especiais
        cnpj = re.sub(r'[^0-9]', '', str(cnpj))
        
        # Verifica se tem 14 dígitos
        if len(cnpj) != 14:
            return False
        
        # Verifica se todos os dígitos são iguais (CNPJ inválido)
        if cnpj == cnpj[0] * 14:
            return False
        
        # Algoritmo de validação do CNPJ
        def calculate_digit(cnpj_digits, weights):
            total = sum(int(digit) * weight for digit, weight in zip(cnpj_digits, weights))
            remainder = total % 11
            return 0 if remainder < 2 else 11 - remainder
        
        # Pesos para cálculo dos dígitos verificadores
        weights_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        weights_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        
        # Calcula primeiro dígito verificador
        first_digit = calculate_digit(cnpj[:12], weights_1)
        
        # Calcula segundo dígito verificador
        second_digit = calculate_digit(cnpj[:12] + str(first_digit), weights_2)
        
        # Verifica se os dígitos calculados conferem
        return cnpj[12:14] == f"{first_digit}{second_digit}"
    
    def _format_cnpj(self, cnpj: str) -> str:
        """Formata CNPJ com máscara"""
        cleaned = re.sub(r'[^0-9]', '', str(cnpj))
        if len(cleaned) == 14:
            return f"{cleaned[:2]}.{cleaned[2:5]}.{cleaned[5:8]}/{cleaned[8:12]}-{cleaned[12:]}"
        return cnpj
    
    async def verify_cnpj_status(self, cnpj: str) -> Dict[str, Any]:
        """
        Verifica status oficial do CNPJ na Receita Federal
        """
        try:
            if not self._validate_cnpj(cnpj):
                return {
                    'status': 'error',
                    'error': 'CNPJ inválido',
                    'cnpj': cnpj,
                    'query_date': datetime.now().isoformat()
                }
            
            # Busca dados na Receita Federal
            rf_data = self.rf_service.fetch_cnpj_data(cnpj)
            
            if 'error' in rf_data:
                return {
                    'status': 'error',
                    'error': rf_data['error'],
                    'cnpj': self._format_cnpj(cnpj),
                    'query_date': datetime.now().isoformat()
                }
            
            # Processa e retorna dados estruturados
            processed_data = {
                'status': 'success',
                'cnpj': self._format_cnpj(cnpj),
                'razao_social': rf_data.get('razao_social', 'N/A'),
                'nome_fantasia': rf_data.get('nome_fantasia', 'N/A'),
                'situacao_cadastral': rf_data.get('situacao_cadastral', 'N/A'),
                'data_abertura': rf_data.get('data_abertura', 'N/A'),
                'anos_funcionamento': rf_data.get('years_since_opening', 0),
                'capital_social': rf_data.get('capital_social', 'N/A'),
                'porte_empresa': rf_data.get('porte', 'N/A'),
                'atividade_principal': rf_data.get('cnae_principal_desc', 'N/A'),
                'adequacao_cnae': 'SIM' if rf_data.get('allowed_cnae', False) else 'NÃO',
                'endereco': rf_data.get('endereco_completo', 'N/A'),
                'socios': [socio.get('nome', 'N/A') for socio in rf_data.get('socios', [])],
                'status_summary': f"Empresa {rf_data.get('situacao_cadastral', 'N/A')} com {rf_data.get('years_since_opening', 0)} anos de funcionamento.",
                'red_flags': rf_data.get('risk_indicators', []),
                'query_date': datetime.now().isoformat(),
                'data_source': 'Receita Federal - minhareceita.org'
            }
            
            return processed_data
            
        except Exception as e:
            return {
                'status': 'error',
                'error': f'Erro na consulta à Receita Federal: {str(e)}',
                'cnpj': self._format_cnpj(cnpj),
                'query_date': datetime.now().isoformat()
            }
    
    async def check_dealer_reputation(self, cnpj: str, company_name: str = None) -> Dict[str, Any]:
        """Verifica a reputação geral do lojista em sites como Reclame Aqui."""

        if not self._validate_cnpj(cnpj):
            return {
                "error": "CNPJ inválido",
                "cnpj_provided": cnpj,
                "status": "error"
            }

        formatted_cnpj = self._format_cnpj(cnpj)
        search_terms = f'CNPJ {formatted_cnpj}'
        if company_name:
            search_terms += f' "{company_name}"'

        prompt = f"""
Analise a reputação da empresa CNPJ {formatted_cnpj} como lojista/concessionária de veículos.

BUSCAR INFORMAÇÕES SOBRE:
• Reclamações de clientes (Reclame Aqui, Facebook, Instagram e Google Reviews)
• Problemas específicos com veículos (documentação, garantias, fraudes)
• Perfil da empresa (porte, segmento, estrutura)
• Indicadores de risco ou confiabilidade
• Utilize apenas dados obtidos, evite suposições

RETORNE JSON:
{{
  "cnpj": "{formatted_cnpj}",
  "company_name": "nome da empresa",
  "reputation_summary": "resumo da reputação",
  "reclame_aqui_score": "nota ou N/A",
  "google_rating": "avaliação ou N/A",
  "complaint_count": "número de reclamações ou N/A",
  "main_issues": ["problema1", "problema2"],
  "business_size": "pequena/média/grande ou N/A",
  "red_flags": ["alerta1", "alerta2"],
  "reputation_score": "0-100",
  "sources_checked": ["fonte1", "fonte2"]
}}
"""

        try:
            result = await self._make_search_request(prompt)

            # Tenta parsear como JSON, se não conseguir retorna texto
            try:
                json_content = self._extract_json_from_response(result)
                json_result = json.loads(json_content)
                # Valida resposta JSON
                validated_result = self._validate_json_response(json_result, "reputation")
                return validated_result
            except (json.JSONDecodeError, ValueError):
                return {
                    "cnpj": formatted_cnpj,
                    "company_name": company_name,
                    "raw_response": result,
                    "status": "success_text",
                    "query_date": datetime.now().isoformat()
                }

        except Exception as e:
            return {
                "cnpj": formatted_cnpj,
                "error": str(e),
                "status": "error",
                "query_date": datetime.now().isoformat()
            }
    
    async def check_social_media(self, cnpj: str, company_name: str = None) -> Dict[str, Any]:
        """
        Verifica presença nas redes sociais (Facebook, Instagram, etc.)
        """
        try:
            if not self._validate_cnpj(cnpj):
                return {
                    'status': 'error',
                    'error': 'CNPJ inválido',
                    'cnpj': cnpj,
                    'query_date': datetime.now().isoformat()
                }
            
            # Se não tem nome da empresa, busca na RF primeiro
            if not company_name:
                rf_data = self.rf_service.fetch_cnpj_data(cnpj)
                if 'error' not in rf_data:
                    company_name = rf_data.get('razao_social') or rf_data.get('nome_fantasia')
                    company_address = rf_data.get('endereco_completo')
                else:
                    company_address = None
            else:
                company_address = None
            
            # Análise de redes sociais
            social_data = self.social_service.analyze_social_presence(
                cnpj, company_name, company_address
            )
            
            # Adiciona campos padronizados se necessário
            if social_data.get('status') == 'success':
                social_data['cnpj'] = self._format_cnpj(cnpj)
                social_data['query_date'] = datetime.now().isoformat()
            
            return social_data

        except Exception as e:
            return {
                'status': 'error',
                'error': f'Erro na verificação de redes sociais: {str(e)}',
                'cnpj': self._format_cnpj(cnpj),
                'query_date': datetime.now().isoformat()
            }

    async def check_reclame_aqui(self, cnpj: str, company_name: str = None) -> Dict[str, Any]:
        """
        Verifica reputação no Reclame Aqui
        """
        try:
            if not self._validate_cnpj(cnpj):
                return {
                    'status': 'error',
                    'error': 'CNPJ inválido',
                    'cnpj': cnpj,
                    'query_date': datetime.now().isoformat()
                }

            # Se não tem nome da empresa, busca na RF primeiro
            if not company_name:
                rf_data = self.rf_service.fetch_cnpj_data(cnpj)
                if 'error' not in rf_data:
                    company_name = rf_data.get('razao_social') or rf_data.get('nome_fantasia')

            # Análise no Reclame Aqui
            reclame_data = self.reclame_aqui_service.analyze_company_reputation(
                cnpj, company_name
            )

            # Adiciona campos padronizados se necessário
            if reclame_data.get('status') == 'success':
                reclame_data['cnpj'] = self._format_cnpj(cnpj)
                reclame_data['query_date'] = datetime.now().isoformat()

            return reclame_data

        except Exception as e:
            return {
                'status': 'error',
                'error': f'Erro na verificação do Reclame Aqui: {str(e)}',
                'cnpj': self._format_cnpj(cnpj),
                'query_date': datetime.now().isoformat()
            }

    async def comprehensive_check(self, cnpj: str, company_name: str = None) -> Dict[str, Any]:
        """
        Análise completa integrando todos os serviços
        """
        try:
            if not self._validate_cnpj(cnpj):
                return {
                    'status': 'error',
                    'error': 'CNPJ inválido',
                    'cnpj': cnpj,
                    'query_date': datetime.now().isoformat()
                }
            
            # Executa todas as verificações em paralelo
            rf_task = self.verify_cnpj_status(cnpj)
            reputation_task = self.check_dealer_reputation(cnpj, company_name)
            social_task = self.check_social_media(cnpj, company_name)
            reclame_task = self.check_reclame_aqui(cnpj, company_name)

            # Aguarda todas as verificações
            rf_data, reputation_data, social_data, reclame_data = await asyncio.gather(
                rf_task, reputation_task, social_task, reclame_task
            )

            # Análise consolidada de risco
            risk_analysis = self._calculate_consolidated_risk(
                rf_data, reputation_data, social_data, reclame_data
            )
            
            # Monta resposta completa
            comprehensive_data = {
                'status': 'success',
                'cnpj': self._format_cnpj(cnpj),
                'company_info': {
                    'razao_social': rf_data.get('razao_social', 'N/A'),
                    'nome_fantasia': rf_data.get('nome_fantasia', 'N/A'),
                    'situacao_cadastral': rf_data.get('situacao_cadastral', 'N/A'),
                    'anos_funcionamento': rf_data.get('anos_funcionamento', 0)
                },
                'receita_federal': rf_data,
                'reputation_analysis': reputation_data,
                'social_media_analysis': social_data,
                'reclame_aqui_analysis': reclame_data,
                'risk_analysis': risk_analysis,
                'query_date': datetime.now().isoformat(),
                'system_version': self.system_name
            }
            
            return comprehensive_data
            
        except Exception as e:
            return {
                'status': 'error',
                'error': f'Erro na análise completa: {str(e)}',
                'cnpj': self._format_cnpj(cnpj),
                'query_date': datetime.now().isoformat()
            }
    
    def _calculate_reputation_score(self, places_data: Dict[str, Any]) -> int:
        """Calcula score de reputação baseado nos dados do Google Places"""
        if 'error' in places_data:
            return 60  # Score neutro se não encontrar dados
        
        base_score = 50  # Score neutro
        
        # Ajuste baseado no rating do Google
        rating = places_data.get('g_rating')
        if rating is not None:
            if rating >= 4.5:
                base_score -= 30
            elif rating >= 4.0:
                base_score -= 20
            elif rating >= 3.5:
                base_score -= 10
            elif rating >= 3.0:
                base_score += 0
            elif rating >= 2.0:
                base_score += 20
            else:
                base_score += 40
        
        # Ajuste baseado no número de reviews
        reviews_count = places_data.get('g_user_ratings_total', 0)
        if reviews_count < 5:
            base_score += 15
        elif reviews_count > 50:
            base_score -= 10
        
        # Ajuste baseado em reclamações
        complaints = places_data.get('g_common_complaints', [])
        base_score += len(complaints) * 5
        
        # Status do negócio
        business_status = places_data.get('business_status', 'UNKNOWN')
        if business_status not in ['OPERATIONAL', 'OPEN']:
            base_score += 20
        
        return max(0, min(100, base_score))
    
    def _generate_reputation_summary(self, places_data: Dict[str, Any], score: int) -> str:
        """Gera resumo da reputação"""
        rating = places_data.get('g_rating', 0)
        reviews_count = places_data.get('g_user_ratings_total', 0)
        
        if score <= 25:
            return f"Excelente reputação online com rating {rating}/5 baseado em {reviews_count} avaliações."
        elif score <= 50:
            return f"Boa reputação online com rating {rating}/5 e {reviews_count} avaliações."
        elif score <= 75:
            return f"Reputação moderada com rating {rating}/5. Algumas preocupações identificadas."
        else:
            return f"Reputação preocupante com rating baixo ou ausência de presença online significativa."
    
    def _calculate_consolidated_risk(self, rf_data: Dict, reputation_data: Dict, social_data: Dict, reclame_data: Dict = None) -> Dict[str, Any]:
        """Calcula risco consolidado baseado em todas as análises"""
        total_score = 0
        risk_factors = []

        # Score da Receita Federal (peso 30%)
        if rf_data.get('status') == 'success':
            rf_risk_indicators = rf_data.get('red_flags', [])
            rf_score = min(len(rf_risk_indicators) * 15, 100)
            total_score += rf_score * 0.30

            if rf_risk_indicators:
                risk_factors.extend(rf_risk_indicators[:3])  # Top 3
        else:
            total_score += 50 * 0.30  # Score neutro se erro
            risk_factors.append("Dados da Receita Federal indisponíveis")

        # Score de reputação Google Places (peso 25%)
        if reputation_data.get('status') in ['success', 'warning']:
            rep_score = reputation_data.get('reputation_score', 50)
            if rep_score == 'N/A':
                rep_score = 60
            total_score += rep_score * 0.25

            rep_red_flags = reputation_data.get('red_flags', [])
            if rep_red_flags:
                risk_factors.extend(rep_red_flags[:2])  # Top 2
        else:
            total_score += 60 * 0.25  # Score neutro se erro
            risk_factors.append("Dados de reputação indisponíveis")

        # Score de redes sociais (peso 20%)
        if social_data.get('status') in ['success', 'warning']:
            social_score = social_data.get('social_presence_score', 50)
            total_score += social_score * 0.20

            social_red_flags = social_data.get('red_flags', [])
            if social_red_flags:
                risk_factors.extend(social_red_flags[:2])  # Top 2
        else:
            total_score += 60 * 0.20  # Score neutro se erro
            risk_factors.append("Dados de redes sociais indisponíveis")

        # Score do Reclame Aqui (peso 25%)
        if reclame_data and reclame_data.get('status') in ['success', 'warning']:
            if reclame_data.get('profile_exists'):
                reclame_risk_score = reclame_data.get('risk_analysis', {}).get('risk_score', 50)
                total_score += reclame_risk_score * 0.25

                reclame_red_flags = reclame_data.get('risk_analysis', {}).get('risk_factors', [])
                if reclame_red_flags:
                    risk_factors.extend(reclame_red_flags[:2])  # Top 2
            else:
                # Sem perfil no Reclame Aqui - score neutro
                total_score += 50 * 0.25
                risk_factors.append("Empresa não encontrada no Reclame Aqui")
        else:
            total_score += 60 * 0.25  # Score neutro se erro
            risk_factors.append("Dados do Reclame Aqui indisponíveis")
        
        # Arredonda score final
        final_score = round(total_score)
        
        # Categoriza risco
        if final_score <= 25:
            risk_level = 'BAIXO'
            recommendation = 'CNPJ aprovado para operações normais'
        elif final_score <= 50:
            risk_level = 'MÉDIO'
            recommendation = 'CNPJ aprovado com monitoramento recomendado'
        elif final_score <= 75:
            risk_level = 'ALTO'
            recommendation = '🚨 CUIDADO - Investigar mais profundamente antes de negociar'
        else:
            risk_level = 'CRÍTICO'
            recommendation = '❌ NÃO RECOMENDADO - Alto risco identificado'
        
        # Próximos passos
        next_steps = []
        if risk_level in ['ALTO', 'CRÍTICO']:
            next_steps.append("Solicitar documentação adicional")
            next_steps.append("Verificar referências comerciais")
            next_steps.append("Consultar advogado se necessário")
        elif risk_level == 'MÉDIO':
            next_steps.append("Monitorar transações iniciais")
            next_steps.append("Verificar referências básicas")
        else:
            next_steps.append("Prosseguir com processo normal")
        
        return {
            'risk_score': final_score,
            'risk_level': risk_level,
            'recommendation': recommendation,
            'risk_factors': list(set(risk_factors))[:5],  # Remove duplicatas, máximo 5
            'next_steps': next_steps,
            'analysis_date': datetime.now().isoformat()
        }

    async def _make_search_request(self, prompt: str) -> str:
        """Faz uma requisição de busca usando GPT"""
        try:
            response = self.gpt_service.client.chat.completions.create(
                model=self.gpt_service.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Você é um especialista em análise de reputação de empresas brasileiras que fornece informações precisas baseadas em pesquisa real."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=1500
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            raise Exception(f"Erro na requisição GPT: {str(e)}")

    def _extract_json_from_response(self, response: str) -> str:
        """Extrai JSON da resposta do GPT"""
        # Remove markdown se presente
        response = response.strip()
        if response.startswith('```json'):
            response = response.replace('```json', '').replace('```', '').strip()
        elif response.startswith('```'):
            response = response.replace('```', '').strip()

        # Tenta encontrar o JSON na resposta
        start_idx = response.find('{')
        end_idx = response.rfind('}') + 1

        if start_idx != -1 and end_idx > start_idx:
            return response[start_idx:end_idx]

        return response

    def _validate_json_response(self, json_data: Dict[str, Any], response_type: str) -> Dict[str, Any]:
        """Valida e sanitiza a resposta JSON"""
        if response_type == "reputation":
            # Garante campos obrigatórios
            required_fields = {
                'cnpj': json_data.get('cnpj', 'N/A'),
                'company_name': json_data.get('company_name', 'N/A'),
                'reputation_summary': json_data.get('reputation_summary', 'Análise não disponível'),
                'reclame_aqui_score': json_data.get('reclame_aqui_score', 'N/A'),
                'google_rating': json_data.get('google_rating', 'N/A'),
                'complaint_count': json_data.get('complaint_count', 'N/A'),
                'main_issues': json_data.get('main_issues', []),
                'business_size': json_data.get('business_size', 'N/A'),
                'red_flags': json_data.get('red_flags', []),
                'reputation_score': json_data.get('reputation_score', 0),
                'sources_checked': json_data.get('sources_checked', ['GPT Search']),
                'status': 'success',
                'query_date': datetime.now().isoformat()
            }

            # Valida o score de reputação
            try:
                score = int(required_fields['reputation_score'])
                if score < 0 or score > 100:
                    required_fields['reputation_score'] = 50  # Valor padrão
            except (ValueError, TypeError):
                required_fields['reputation_score'] = 50

            return required_fields

        return json_data


# Funções assíncronas para compatibilidade
async def main():
    """Função de teste"""
    checker = EnhancedDealerFraudChecker()
    
    # Teste com CNPJ válido
    test_cnpj = "11.222.333/0001-81"
    
    print("🔍 Testando Enhanced Dealer Fraud Checker...")
    result = await checker.comprehensive_check(test_cnpj)
    
    print(f"Status: {result.get('status')}")
    print(f"Risco: {result.get('risk_analysis', {}).get('risk_level')}")
    print(f"Score: {result.get('risk_analysis', {}).get('risk_score')}")


if __name__ == "__main__":
    asyncio.run(main())