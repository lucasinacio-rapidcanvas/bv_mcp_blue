"""
Google News Service - Serviço para buscar notícias sobre fraudes em financiamento de veículos
Focado em notícias recentes relacionadas a fraudes de lojistas no Brasil
"""

from GoogleNews import GoogleNews
import pandas as pd
from datetime import datetime, timedelta
import streamlit as st
import re
from urllib.parse import urlparse, parse_qs, unquote

class GoogleNewsService:
    def __init__(self):
        self.googlenews = GoogleNews()
        self.googlenews.setlang('pt')

    def clean_news_url(self, url):
        """
        Limpa URLs do Google News removendo parâmetros de tracking e redirecionamentos

        Args:
            url: URL original do Google News

        Returns:
            URL limpa ou URL original se não conseguir limpar
        """
        if not url:
            return url

        try:
            # Remover parâmetros de tracking comuns do Google
            # Padrões como &ved=... &usg=... etc.
            if '&ved=' in url:
                url = url.split('&ved=')[0]

            if '&usg=' in url:
                url = url.split('&usg=')[0]

            # Remover outros parâmetros de tracking
            tracking_params = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term']

            parsed = urlparse(url)
            if parsed.query:
                query_params = parse_qs(parsed.query)
                # Remover parâmetros de tracking
                for param in tracking_params:
                    query_params.pop(param, None)

                # Reconstruir URL sem parâmetros de tracking
                if query_params:
                    from urllib.parse import urlencode
                    new_query = urlencode(query_params, doseq=True)
                    url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}?{new_query}"
                else:
                    url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

            # Se a URL ainda contém redirecionamentos do Google, tentar extrair a URL real
            if 'google.com' in url and '/url?' in url:
                try:
                    parsed = urlparse(url)
                    query_params = parse_qs(parsed.query)
                    if 'q' in query_params:
                        real_url = query_params['q'][0]
                        return self.clean_news_url(real_url)  # Limpar recursivamente
                except:
                    pass

            return url

        except Exception as e:
            # Em caso de erro, retornar URL original
            st.warning(f"Erro ao limpar URL: {str(e)}")
            return url

    def search_fraud_news(self, search_terms=None, days_back=30, max_results=10):
        """
        Busca notícias sobre fraudes em financiamento de veículos nos últimos dias/meses

        Args:
            search_terms: Termos de busca específicos (opcional)
            days_back: Número de dias para buscar notícias (padrão: 30 dias)
            max_results: Número máximo de resultados (padrão: 10)

        Returns:
            List of news articles with title, description, link, date, and media
        """

        try:
            # Configurar período de busca para notícias recentes
            if days_back <= 1:
                self.googlenews = GoogleNews(period='d')  # Hoje
            elif days_back <= 7:
                self.googlenews = GoogleNews(period='7d')  # 7 dias
            else:
                # Para períodos maiores, usar datas específicas
                end_date = datetime.now()
                start_date = end_date - timedelta(days=days_back)

                self.googlenews = GoogleNews(
                    start=start_date.strftime('%m/%d/%Y'),
                    end=end_date.strftime('%m/%d/%Y')
                )

            self.googlenews.setlang('pt')

            # Definir termos de busca específicos para fraudes de veículos se não fornecidos
            if not search_terms:
                search_terms = [
                    "fraude financiamento veículos Brasil",
                    "golpe loja carros financiamento",
                    "estelionato concessionária automóveis",
                    "fraude lojista veículos CNPJ",
                    "golpe financiamento automóvel Brasil",
                    "fraude documentação veículos"
                ]
            elif isinstance(search_terms, str):
                search_terms = [search_terms]

            all_news = []

            # Buscar para cada termo
            for term in search_terms:
                try:
                    # Limpar resultados anteriores
                    self.googlenews.clear()

                    # Buscar notícias
                    self.googlenews.search(term)
                    results = self.googlenews.result()

                    # Processar resultados
                    for result in results[:max_results//len(search_terms)]:
                        if result not in all_news:  # Evitar duplicatas
                            # Limpar URL antes de adicionar
                            cleaned_link = self.clean_news_url(result.get('link', ''))
                            all_news.append({
                                'title': result.get('title', ''),
                                'description': result.get('desc', ''),
                                'link': cleaned_link,
                                'date': result.get('date', ''),
                                'media': result.get('media', ''),
                                'search_term': term
                            })

                except Exception as e:
                    st.warning(f"Erro ao buscar termo '{term}': {str(e)}")
                    continue

            # Remover duplicatas baseado no título
            unique_news = []
            seen_titles = set()

            for news in all_news:
                if news['title'] not in seen_titles:
                    unique_news.append(news)
                    seen_titles.add(news['title'])

            # Limitar ao número máximo de resultados
            return unique_news[:max_results]

        except Exception as e:
            st.error(f"Erro na busca de notícias: {str(e)}")
            return []

    def search_custom_term(self, term, days_back=30, max_results=10):
        """
        Busca notícias para um termo específico
        """
        return self.search_fraud_news([term], days_back, max_results)

    def get_recent_fraud_alerts(self, days_back=7):
        """
        Busca alertas recentes sobre fraudes (últimos 7 dias por padrão)
        """
        alert_terms = [
            "alerta fraude veículos",
            "polícia prende fraude carros",
            "operação fraude financiamento",
            "CPF falso financiamento carro"
        ]

        return self.search_fraud_news(alert_terms, days_back, 15)

    def fix_date_encoding(self, date_string):
        """
        Corrige problemas de encoding nas datas do Google News
        """
        if not date_string:
            return 'Data não informada'

        # Corrigir "á X" para "Há X"
        if date_string.startswith('á '):
            date_string = 'Há ' + date_string[2:]

        # Outras correções comuns de encoding
        corrections = {
            'ás': 'Há',
            'Ã¡': 'Há',
            'Ã ': 'Há ',
            'minutos': 'minutos',
            'horas': 'horas',
            'dias': 'dias',
            'semanas': 'semanas',
            'meses': 'meses'
        }

        for wrong, correct in corrections.items():
            date_string = date_string.replace(wrong, correct)

        return date_string

    def format_news_for_display(self, news_list):
        """
        Formata as notícias para exibição no Streamlit
        """
        if not news_list:
            return []

        formatted_news = []
        for news in news_list:
            # Limitar tamanho da descrição
            description = news.get('description', '')
            if len(description) > 200:
                description = description[:200] + "..."

            # Garantir que o link esteja limpo
            link = self.clean_news_url(news.get('link', ''))

            # Validar se o link é válido
            if not link or not link.startswith(('http://', 'https://')):
                link = '#'  # Link placeholder se inválido

            # Corrigir encoding da data
            date_fixed = self.fix_date_encoding(news.get('date', ''))

            formatted_news.append({
                'title': news.get('title', 'Sem título'),
                'summary': description,
                'link': link,
                'date': date_fixed,
                'source': news.get('media', 'Fonte não informada'),
                'search_term': news.get('search_term', ''),
                'is_valid_link': link != '#'
            })

        return formatted_news

# Função utilitária para usar no Streamlit
def get_fraud_news(search_term=None, days_back=30, max_results=10):
    """
    Função de conveniência para obter notícias sobre fraudes
    """
    service = GoogleNewsService()

    if search_term:
        return service.search_custom_term(search_term, days_back, max_results)
    else:
        return service.search_fraud_news(days_back=days_back, max_results=max_results)