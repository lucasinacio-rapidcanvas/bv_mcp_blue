#!/usr/bin/env python3
"""
Sistema Avançado de Verificação de Fraude em Lojistas de Veículos
Interface Web Aprimorada usando Streamlit com visualizações detalhadas
VERSÃO INTEGRADA COMPLETA - Com todas as funcionalidades das duas versões
"""

import streamlit as st

# Configure page FIRST before any other Streamlit commands
st.set_page_config(
    page_title="BV - Verificação de Fraude | Lojistas de Veículos",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="collapsed"
)

import asyncio
import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any
import plotly.express as px
import plotly.graph_objects as go
import io
import os
from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

# Carregar variáveis de ambiente
load_dotenv()

# Importa nossa classe principal integrada
from enhanced_fraud_checker import EnhancedDealerFraudChecker
from receita_federal_service import ReceitaFederalService
from google_places_service import GooglePlacesService
from social_media_service import SocialMediaService
from reclame_aqui_service import ReclameAquiService
from vehicle_owner_service import VehicleOwnerService
from rapid_canvas_service import RapidCanvasClient, get_rapid_canvas_client
from gpt_search_service import GPTSearchService
import numpy as np


# Funções de sessão adicionais

def save_session():
    """Salva dados da sessão em arquivo JSON"""
    session_data = {
        'artifact_selected': getattr(st.session_state, 'artifact_selected', None),
        'processing_date': getattr(st.session_state, 'processing_date', None),
        'dealers_data': st.session_state.dealers_data.to_dict('records') if hasattr(st.session_state, 'dealers_data') and st.session_state.dealers_data is not None else None
    }
    with open('session_data.json', 'w') as f:
        json.dump(session_data, f, default=str)

def load_session():
    """Carrega dados da sessão do arquivo JSON"""
    try:
        if os.path.exists('session_data.json'):
            with open('session_data.json', 'r') as f:
                session_data = json.load(f)

            # Usar setattr para evitar problemas de inicialização
            if not hasattr(st.session_state, 'artifact_selected'):
                st.session_state.artifact_selected = None
            if not hasattr(st.session_state, 'processing_date'):
                st.session_state.processing_date = None
            if not hasattr(st.session_state, 'dealers_data'):
                st.session_state.dealers_data = None

            st.session_state.artifact_selected = session_data.get('artifact_selected')
            st.session_state.processing_date = session_data.get('processing_date')
            dealers_data = session_data.get('dealers_data')
            if dealers_data:
                st.session_state.dealers_data = pd.DataFrame(dealers_data)
    except Exception as e:
        # Suprimir erro para não quebrar a aplicação
        pass

def generate_sample_dealers_data():
    """Gera dados de exemplo para demonstração"""
    np.random.seed(42)
    dealers = []
    for i in range(50):
        risk_score = np.random.randint(10, 95)
        proposals_count = np.random.randint(5, 200)
        cnpj = f"{np.random.randint(10,99):02d}.{np.random.randint(100,999):03d}.{np.random.randint(100,999):03d}/0001-{np.random.randint(10,99):02d}"
        dealers.append({
            'nome': f"Lojista {i+1:02d}",
            'cnpj': cnpj,
            'score_risco': risk_score,
            'num_propostas': proposals_count,
            'cidade': np.random.choice(['São Paulo', 'Rio de Janeiro', 'Belo Horizonte', 'Brasília', 'Salvador']),
            'valor_total': np.random.randint(100000, 5000000),
            'last_activity': datetime.now() - pd.Timedelta(days=np.random.randint(1, 90))
        })
    return pd.DataFrame(dealers).sort_values('score_risco', ascending=False)

def load_real_artifact_data(artifact_name):
    """Carrega dados reais do artefato JSON"""
    try:
        if artifact_name == "Artefato_mockado.json":
            with open('Artefato_mockado.json', 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Converter para formato esperado
            dealers = []
            for item in data:
                # Formatar CNPJ
                cnpj_raw = item.get('cnpj', '')
                if len(cnpj_raw) == 14:
                    cnpj_formatted = f"{cnpj_raw[:2]}.{cnpj_raw[2:5]}.{cnpj_raw[5:8]}/{cnpj_raw[8:12]}-{cnpj_raw[12:14]}"
                else:
                    cnpj_formatted = cnpj_raw

                # Extrair cidade da string de endereço
                cidade_endereco = item.get('cidade', '')
                if ' - ' in cidade_endereco:
                    partes = cidade_endereco.split(' - ')
                    if len(partes) >= 2:
                        cidade = partes[1].split(' - ')[0]  # Pega a cidade
                    else:
                        cidade = 'N/A'
                else:
                    cidade = 'N/A'

                dealers.append({
                    'nome': item.get('nome_loja', 'N/A'),
                    'cnpj': cnpj_formatted,
                    'score_risco': item.get('score_risco', 0),
                    'num_propostas': item.get('total_propostas', 0),
                    'cidade': cidade,
                    'valor_total': item.get('valor_proposta', 0),
                    'pct_proprietario_diferente': item.get('pct_proprietario_diferente', 0),
                    'razoes_score': item.get('razoes_score', []),
                    'pct_clientes_baixo_credito': item.get('pct_clientes_baixo_credito', 0),
                    'cnae_principal': item.get('cnae_principal', ''),
                    'descricao_cnae': item.get('descricao_cnae', ''),
                    'idade_empresa_anos': item.get('idade_empresa_anos', 0),
                    'nota_reclameaqui': item.get('nota_reclameaqui', 0),
                    'qtd_reclamacoes': item.get('qtd_reclamacoes', 0),
                    'seguidores_instagram': item.get('seguidores_instagram', 0),
                    'engajamento_instagram': item.get('engajamento_instagram', 0),
                    'seguidores_facebook': item.get('seguidores_facebook', 0),
                    'avaliacoes_facebook': item.get('avaliacoes_facebook', 0),
                    'avaliacao_google': item.get('avaliacao_google', 0),
                    'qtd_reviews_google': item.get('qtd_reviews_google', 0),
                    'score_credito_loja': item.get('score_credito_loja', 0),
                    'historico_propostas': item.get('historico_propostas', []),
                    'last_activity': datetime.now() - pd.Timedelta(days=np.random.randint(1, 90))
                })

            return pd.DataFrame(dealers).sort_values('score_risco', ascending=False)
        else:
            # Para outros artefatos, usar dados simulados
            return generate_sample_dealers_data()

    except Exception as e:
        st.error(f"Erro ao carregar artefato: {e}")
        return generate_sample_dealers_data()

# Configuração da página já foi feita no início do arquivo

# Função para carregar CSS customizado
def load_custom_css():
    """Carrega o CSS customizado do arquivo style.css"""
    try:
        with open('style.css', 'r', encoding='utf-8') as f:
            css_content = f.read()

        st.markdown(f"""
        <style>
        {css_content}

        /* Configurações específicas do layout wide */
        .main .block-container {{
            padding-top: 1rem;
            padding-bottom: 1rem;
            padding-left: 1rem;
            padding-right: 1rem;
            max-width: none;
            width: 100%;
        }}

        .stApp > header {{
            background-color: transparent;
        }}

        div[data-testid="stToolbar"] {{
            visibility: hidden;
            height: 0%;
            position: fixed;
        }}

        div[data-testid="stDecoration"] {{
            visibility: hidden;
            height: 0%;
            position: fixed;
        }}

        div[data-testid="stStatusWidget"] {{
            visibility: hidden;
            height: 0%;
            position: fixed;
        }}
        </style>
        """, unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning("Arquivo style.css não encontrado. Usando estilos padrão.")

# Função removida - dark mode desabilitado

# Carregar CSS customizado
load_custom_css()


def safe_format_percentage(value, default=0):
    """Formata valor como porcentagem de forma segura"""
    try:
        if value is None or value == 'null' or value == '':
            return f"{default:.1f}%"

        # Se é string, tenta extrair número
        if isinstance(value, str):
            # Remove caracteres não numéricos exceto ponto e vírgula
            clean_value = value.replace('%', '').replace(',', '.')
            value = float(clean_value)

        return f"{float(value):.1f}%"
    except (ValueError, TypeError):
        return f"{default:.1f}%"

def safe_format_number(value, default=0):
    """Formata número de forma segura"""
    try:
        if value is None or value == 'null' or value == '':
            return default

        if isinstance(value, str):
            # Remove caracteres não numéricos
            clean_value = ''.join(filter(str.isdigit, value))
            return int(clean_value) if clean_value else default

        return int(value)
    except (ValueError, TypeError):
        return default

def create_clean_gauge(value, title, reference=50, max_value=100, height=300):
    """Cria um gráfico de velocímetro com design limpo e responsivo"""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=value,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title, 'font': {'size': 16, 'family': 'Inter, Roboto, sans-serif', 'color': '#1e293b'}},
        delta={'reference': reference, 'valueformat': '.0f'},
        number={'font': {'size': 32, 'family': 'Inter, Roboto, sans-serif', 'color': '#1e293b'}},
        gauge={
            'axis': {
                'range': [None, max_value],
                'tickwidth': 1,
                'tickcolor': '#64748b',
                'tickfont': {'size': 12, 'family': 'Inter, Roboto, sans-serif', 'color': '#64748b'}
            },
            'bar': {'color': '#4f46e5', 'thickness': 0.3},
            'bgcolor': '#f8fafc',
            'borderwidth': 1,
            'bordercolor': '#e2e8f0',
            'steps': [
                {'range': [0, 30], 'color': '#22c55e'},
                {'range': [30, 70], 'color': '#f59e0b'},
                {'range': [70, max_value], 'color': '#ef4444'}
            ],
            'threshold': {
                'line': {'color': '#dc2626', 'width': 2},
                'thickness': 0.8,
                'value': 80
            }
        }
    ))

    fig.update_layout(
        height=height,
        margin=dict(l=40, r=40, t=60, b=40),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_family='Inter, Roboto, sans-serif'
    )

    return fig

def create_clean_line_chart(x_data, y_data, title, x_title, y_title, height=400):
    """Cria um gráfico de linha com design limpo e responsivo"""
    fig = px.line(
        x=x_data,
        y=y_data,
        title=title,
        markers=True
    )

    fig.update_traces(
        line_color='#4f46e5',
        line_width=3,
        marker_color='#4f46e5',
        marker_size=6
    )

    fig.update_layout(
        title_font_family='Inter, Roboto, sans-serif',
        title_font_size=16,
        title_font_color='#1e293b',
        xaxis_title=x_title,
        yaxis_title=y_title,
        height=height,
        margin=dict(l=40, r=40, t=60, b=40),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_family='Inter, Roboto, sans-serif',
        xaxis=dict(
            gridcolor='#e2e8f0',
            gridwidth=1,
            zeroline=False,
            title_font_color='#64748b',
            tickfont_color='#64748b'
        ),
        yaxis=dict(
            gridcolor='#e2e8f0',
            gridwidth=1,
            zeroline=False,
            title_font_color='#64748b',
            tickfont_color='#64748b'
        ),
        hoverlabel=dict(
            bgcolor='#1e293b',
            font_color='#f1f5f9',
            font_family='Inter, Roboto, sans-serif'
        )
    )

    return fig

# Função de dark mode removida

def init_session_state():
    """Inicializa o session state do Streamlit"""
    if 'fraud_checker' not in st.session_state:
        st.session_state.fraud_checker = EnhancedDealerFraudChecker()

    if 'analysis_results' not in st.session_state:
        st.session_state.analysis_results = {}

    # Inicialização dos serviços individuais
    if 'receita_federal_service' not in st.session_state:
        st.session_state.receita_federal_service = ReceitaFederalService()

    if 'google_places_service' not in st.session_state:
        st.session_state.google_places_service = GooglePlacesService()

    if 'social_media_service' not in st.session_state:
        st.session_state.social_media_service = SocialMediaService()

    if 'reclame_aqui_service' not in st.session_state:
        st.session_state.reclame_aqui_service = ReclameAquiService()

    if 'vehicle_owner_service' not in st.session_state:
        st.session_state.vehicle_owner_service = VehicleOwnerService()

    # Variáveis para sistema de lojistas
    if 'artifact_selected' not in st.session_state:
        st.session_state.artifact_selected = None
    if 'processing_date' not in st.session_state:
        st.session_state.processing_date = None
    if 'dealers_data' not in st.session_state:
        st.session_state.dealers_data = None
    if 'selected_dealer' not in st.session_state:
        st.session_state.selected_dealer = None
    if 'active_tab' not in st.session_state:
        st.session_state.active_tab = "priority_list"

# Função para executar operações async
def run_async_operation(coro):
    """Helper para executar operações assíncronas no Streamlit"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

# Função para humanizar status do negócio
def generate_vehicle_report(plate_input: str, result: dict) -> dict:
    """Gera um relatório estruturado para consulta de veículo"""
    report = {
        "metadata": {
            "report_type": "vehicle_owner_consultation",
            "version": "2.2",
            "generated_at": datetime.now().isoformat(),
            "generated_by": "BV - Sistema de Verificação de Fraude",
            "plate": plate_input.upper(),
            "consultation_status": "success" if result["success"] else "error"
        },
        "consultation_info": {
            "data_source": result.get("source", "unknown"),
            "cached_at": result.get("cached_at", None),
            "consulted_at": result.get("consulted_at", None),
            "timeout_used": result.get("timeout_used", None),
            "error_message": result.get("error", None)
        },
        "vehicle_data": {},
        "owner_data": {},
        "restrictions_data": {},
        "registration_data": {},
        "raw_api_response": {}
    }

    if result["success"] and result.get("data"):
        data = result["data"]

        # Dados do veículo
        if data.get("vehicle_info"):
            vehicle = data["vehicle_info"]
            report["vehicle_data"] = {
                "identification": {
                    "plate": vehicle.get("plate", ""),
                    "renavam": vehicle.get("renavam", ""),
                    "chassis": vehicle.get("chassis", "")
                },
                "specifications": {
                    "brand": vehicle.get("brand", ""),
                    "model": vehicle.get("model", ""),
                    "year_manufacture": vehicle.get("year_manufacture", ""),
                    "year_model": vehicle.get("year_model", ""),
                    "color": vehicle.get("color", ""),
                    "fuel_type": vehicle.get("fuel_type", ""),
                    "category": vehicle.get("category", "")
                }
            }

        # Dados do proprietário
        if data.get("owner_info"):
            owner = data["owner_info"]
            report["owner_data"] = {
                "personal_info": {
                    "name": owner.get("name", ""),
                    "document": owner.get("document", ""),
                    "document_type": owner.get("document_type", "")
                },
                "address": owner.get("address", {})
            }

        # Restrições
        if data.get("restrictions"):
            restrictions = data["restrictions"]
            report["restrictions_data"] = {
                "has_restrictions": restrictions.get("has_restrictions", False),
                "general_restrictions": restrictions.get("restriction_list", []),
                "judicial_restrictions": restrictions.get("judicial_restrictions", []),
                "administrative_restrictions": restrictions.get("administrative_restrictions", [])
            }

        # Dados de registro
        if data.get("registration_info"):
            registration = data["registration_info"]
            report["registration_data"] = {
                "registration_date": registration.get("registration_date", ""),
                "last_transfer": registration.get("last_transfer", ""),
                "municipal_registration": registration.get("municipal_registration", ""),
                "origin_state": registration.get("origin_state", "")
            }

        # Resposta bruta da API
        if data.get("raw_data"):
            report["raw_api_response"] = data["raw_data"]

    return report


def generate_pdf_report(data: dict, report_type: str) -> bytes:
    """Gera um relatório em PDF usando ReportLab"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)

    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#3B4FFF')
    )

    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=12,
        textColor=colors.HexColor('#2E3A8C')
    )

    content = []

    # Cabeçalho
    content.append(Paragraph("BV - Sistema de Verificação de Fraude", title_style))
    content.append(Paragraph(f"Relatório: {report_type}", heading_style))
    content.append(Paragraph(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", styles['Normal']))
    content.append(Spacer(1, 20))

    if report_type == "Análise de CNPJ":
        content.extend(_generate_cnpj_pdf_content(data, styles, heading_style))
    elif report_type == "Consulta de Veículo":
        content.extend(_generate_vehicle_pdf_content(data, styles, heading_style))
    elif report_type == "Histórico de Propostas":
        content.extend(_generate_history_pdf_content(data, styles, heading_style))

    # Rodapé
    content.append(Spacer(1, 30))
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, alignment=TA_CENTER)
    content.append(Paragraph("© 2025 Banco BV - Desenvolvido para máxima segurança em transações automotivas", footer_style))

    doc.build(content)
    buffer.seek(0)
    return buffer.getvalue()


def _generate_cnpj_pdf_content(data: dict, styles, heading_style) -> list:
    """Gera conteúdo PDF para análise de CNPJ"""
    content = []

    # CNPJ e dados básicos
    if 'cnpj' in data:
        content.append(Paragraph(f"CNPJ Analisado: {data['cnpj']}", heading_style))
        if 'company_name' in data:
            content.append(Paragraph(f"Empresa: {data['company_name']}", styles['Normal']))
        content.append(Spacer(1, 12))

    # Análise consolidada de risco
    results = data.get('results', {})
    for key, result in results.items():
        if 'complete' in key and 'risk_analysis' in result:
            risk = result['risk_analysis']
            content.append(Paragraph("Análise de Confiança Consolidada", heading_style))

            # Tabela de métricas
            risk_data = [
                ['Métrica', 'Valor'],
                ['Score de Confiança', f"{100 - risk.get('risk_score', 0)}/100"],
                ['Nível de Confiança', _convert_risk_to_confidence(risk.get('risk_level', 'N/A'))],
                ['Recomendação', risk.get('recommendation', 'N/A')]
            ]

            table = Table(risk_data, colWidths=[2*inch, 3*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B4FFF')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            content.append(table)
            content.append(Spacer(1, 12))

            # Fatores de risco
            if risk.get('risk_factors'):
                content.append(Paragraph("Fatores de Risco Identificados:", styles['Heading3']))
                for factor in risk['risk_factors']:
                    content.append(Paragraph(f"• {factor}", styles['Normal']))
                content.append(Spacer(1, 12))

    # Detalhes por fonte
    content.append(Paragraph("Detalhamento por Fonte", heading_style))

    # Receita Federal
    for key, result in results.items():
        if 'receita_federal' in key:
            content.append(Paragraph("Dados da Receita Federal", styles['Heading3']))
            if result.get('razao_social'):
                rf_data = [
                    ['Campo', 'Valor'],
                    ['Razão Social', result.get('razao_social', 'N/A')],
                    ['CNPJ', result.get('cnpj', 'N/A')],
                    ['Situação Cadastral', result.get('situacao_cadastral', 'N/A')],
                    ['Capital Social', result.get('capital_social', 'N/A')],
                    ['Porte', result.get('porte_empresa', 'N/A')]
                ]
                table = Table(rf_data, colWidths=[2*inch, 3*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E3A8C')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                content.append(table)
                content.append(Spacer(1, 12))

    return content


def _generate_vehicle_pdf_content(data: dict, styles, heading_style) -> list:
    """Gera conteúdo PDF para consulta de veículo"""
    content = []

    # Metadados
    metadata = data.get('metadata', {})
    content.append(Paragraph(f"Placa Consultada: {metadata.get('plate', 'N/A')}", heading_style))
    content.append(Paragraph(f"Status da Consulta: {metadata.get('consultation_status', 'N/A')}", styles['Normal']))
    content.append(Spacer(1, 12))

    # Dados do proprietário
    owner_data = data.get('owner_data', {})
    if owner_data.get('personal_info'):
        content.append(Paragraph("Dados do Proprietário", heading_style))
        owner_info = owner_data['personal_info']
        owner_table_data = [
            ['Campo', 'Valor'],
            ['Nome', owner_info.get('name', 'N/A')],
            ['Documento', owner_info.get('document', 'N/A')],
            ['Tipo Documento', owner_info.get('document_type', 'N/A')]
        ]

        # Adicionar endereço se disponível
        if owner_data.get('address'):
            address = owner_data['address']
            owner_table_data.extend([
                ['Cidade', address.get('city', 'N/A')],
                ['Estado', address.get('state', 'N/A')]
            ])

        table = Table(owner_table_data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B4FFF')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
        content.append(Spacer(1, 12))

    # Dados do veículo
    vehicle_data = data.get('vehicle_data', {})
    if vehicle_data.get('identification') or vehicle_data.get('specifications'):
        content.append(Paragraph("Dados do Veículo", heading_style))
        vehicle_table_data = [['Campo', 'Valor']]

        if vehicle_data.get('identification'):
            ident = vehicle_data['identification']
            vehicle_table_data.extend([
                ['Placa', ident.get('plate', 'N/A')],
                ['RENAVAM', ident.get('renavam', 'N/A')],
                ['Chassi', ident.get('chassis', 'N/A')]
            ])

        if vehicle_data.get('specifications'):
            specs = vehicle_data['specifications']
            vehicle_table_data.extend([
                ['Marca', specs.get('brand', 'N/A')],
                ['Modelo', specs.get('model', 'N/A')],
                ['Ano', f"{specs.get('year_manufacture', 'N/A')}/{specs.get('year_model', 'N/A')}"],
                ['Cor', specs.get('color', 'N/A')],
                ['Combustível', specs.get('fuel_type', 'N/A')]
            ])

        table = Table(vehicle_table_data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B4FFF')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
        content.append(Spacer(1, 12))

    # Restrições
    restrictions_data = data.get('restrictions_data', {})
    if restrictions_data:
        content.append(Paragraph("Restrições e Impedimentos", heading_style))
        has_restrictions = restrictions_data.get('has_restrictions', False)
        content.append(Paragraph(f"Possui Restrições: {'Sim' if has_restrictions else 'Não'}", styles['Normal']))

        if has_restrictions and restrictions_data.get('general_restrictions'):
            content.append(Paragraph("Lista de Restrições:", styles['Normal']))
            for restriction in restrictions_data['general_restrictions']:
                content.append(Paragraph(f"• {restriction}", styles['Normal']))
        content.append(Spacer(1, 12))

    return content


def _generate_history_pdf_content(data: dict, styles, heading_style) -> list:
    """Gera conteúdo PDF para histórico de propostas"""
    content = []

    content.append(Paragraph(f"CNPJ: {data.get('cnpj', 'N/A')}", heading_style))
    content.append(Paragraph(f"Data da Consulta: {data.get('data_consulta', 'N/A')}", styles['Normal']))
    content.append(Spacer(1, 12))

    # Arquivos analisados
    files_analyzed = data.get('arquivos_analisados', {})
    if files_analyzed:
        content.append(Paragraph("Arquivos Analisados", heading_style))
        files_data = [['Tipo', 'Arquivo']]
        if files_analyzed.get('propostas'):
            files_data.append(['Propostas', files_analyzed['propostas']])
        if files_analyzed.get('cadastro'):
            files_data.append(['Cadastro', files_analyzed['cadastro']])

        table = Table(files_data, colWidths=[2*inch, 3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3B4FFF')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        content.append(table)
        content.append(Spacer(1, 12))

    # Status
    status = data.get('status', 'N/A')
    content.append(Paragraph("Status da Análise", heading_style))
    content.append(Paragraph(status, styles['Normal']))

    return content


def _convert_risk_to_confidence(risk_level: str) -> str:
    """Converte nível de risco para nível de confiança"""
    mapping = {
        'BAIXO': 'ALTA CONFIANÇA',
        'MÉDIO': 'MÉDIA CONFIANÇA',
        'ALTO': 'BAIXA CONFIANÇA',
        'CRÍTICO': 'CONFIANÇA CRÍTICA'
    }
    return mapping.get(risk_level, risk_level)


def humanize_business_status(status):
    """Converte status do Google Places para linguagem amigável"""
    status_map = {
        'OPERATIONAL': 'Funcionando',
        'CLOSED_TEMPORARILY': 'Fechado Temporariamente',
        'CLOSED_PERMANENTLY': 'Fechado Definitivamente',
        'UNKNOWN': 'Status Desconhecido',
        'OPEN': 'Aberto',
        'CLOSED': 'Fechado',
        'N/A': 'Não Informado'
    }
    return status_map.get(status, f'❓ {status}')

# Função para criar gráfico de gauge para score de confiança
def create_gauge_chart(value, title="Score de Confiança"):
    """Cria um gráfico de gauge para mostrar score de confiança"""
    fig = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = value,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': title, 'font': {'size': 20}},
        gauge = {
            'axis': {'range': [None, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
            'bar': {'color': "darkblue"},
            'bgcolor': "white",
            'borderwidth': 2,
            'bordercolor': "gray",
            'steps': [
                {'range': [0, 25], 'color': '#721c24'},
                {'range': [25, 50], 'color': '#f8d7da'},
                {'range': [50, 75], 'color': '#fff3cd'},
                {'range': [75, 100], 'color': '#d4edda'}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 90
            }
        }
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20))
    return fig

# Função para exibir dados detalhados de forma estruturada
def display_detailed_data(data: Dict[str, Any], data_type: str):
    """Exibe dados de forma muito mais detalhada e organizada"""
    
    if data_type == "Status Oficial":
        st.markdown("### Informações Oficiais da Empresa")
        
        # Criar colunas para informações básicas
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("#### Dados Cadastrais")
            st.write(f"**Razão Social:** {data.get('razao_social', 'N/A')}")
            st.write(f"**Nome Fantasia:** {data.get('nome_fantasia', 'N/A')}")
            st.write(f"**CNPJ:** {data.get('cnpj', 'N/A')}")
            st.write(f"**Data Abertura:** {data.get('data_abertura', 'N/A')}")
            st.write(f"**Anos em Funcionamento:** {data.get('anos_funcionamento', 'N/A')}")
        
        with col2:
            st.markdown("#### Informações Empresariais")
            st.write(f"**Situação Cadastral:** {data.get('situacao_cadastral', 'N/A')}")
            st.write(f"**Capital Social:** {data.get('capital_social', 'N/A')}")
            st.write(f"**Porte:** {data.get('porte_empresa', 'N/A')}")
            st.write(f"**CNAE Principal:** {data.get('atividade_principal', 'N/A')}")
            st.write(f"**CNAE Adequado:** {data.get('adequacao_cnae', 'N/A')}")
        
        with col3:
            st.markdown("#### Localização")
            st.write(f"**Endereço:** {data.get('endereco', 'N/A')}")
            
            # Sócios
            if data.get('socios'):
                st.markdown("#### Quadro Societário")
                for socio in data['socios']:
                    st.write(f"• {socio}")
        
        # Status Summary
        if data.get('status_summary'):
            st.markdown("#### Resumo da Situação")
            st.info(data['status_summary'])
        
        # Red Flags
        if data.get('red_flags') and len(data['red_flags']) > 0:
            st.markdown("#### Alertas Identificados")
            for flag in data['red_flags']:
                st.error(f"ALERTA: {flag}")
    
    elif data_type == "Reputação Online":
        st.markdown("### Análise Detalhada de Reputação")
        
        # Score de confiança com gauge
        if data.get('reputation_score', 'N/A') != 'N/A':
            try:
                score = int(data['reputation_score'])
                col1, col2 = st.columns([1, 2])
                with col1:
                    fig = create_gauge_chart(score, "Score de Confiança")
                    st.plotly_chart(fig, use_container_width=True)
                with col2:
                    st.markdown("#### Resumo da Reputação")
                    st.write(data.get('reputation_summary', 'N/A'))
            except:
                st.info(f"Score de Reputação: {data.get('reputation_score', 'N/A')}")
        
        # Métricas detalhadas
        st.markdown("#### Métricas de Avaliação")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            google_rating = data.get('google_rating', 'N/A')
            if google_rating != 'N/A':
                st.metric("Google Rating", f"{google_rating}/5")
            else:
                st.metric("Google Rating", "N/A")
        
        with col2:
            reviews_count = data.get('google_reviews_count', 'N/A')
            st.metric("Total Reviews", reviews_count)
        
        with col3:
            business_status = data.get('business_status', 'N/A')
            friendly_status = humanize_business_status(business_status)
            st.metric("Status", friendly_status)
        
        with col4:
            complaints = data.get('complaint_count', 'N/A')
            st.metric("Reclamações", complaints)
        
        # Problemas principais
        if data.get('main_issues') and len(data['main_issues']) > 0:
            st.markdown("#### Principais Problemas Reportados")
            cols = st.columns(2)
            for i, issue in enumerate(data['main_issues']):
                with cols[i % 2]:
                    st.warning(f"• {issue}")
        
        # Red flags
        if data.get('red_flags') and len(data['red_flags']) > 0:
            st.markdown("#### Alertas Críticos")
            for flag in data['red_flags']:
                st.error(f"ALERTA: {flag}")
        
        # Fontes consultadas
        if data.get('sources_checked'):
            st.markdown("#### Fontes Consultadas")
            sources_str = " | ".join(data['sources_checked'])
            st.success(f"VERIFICADO: {sources_str}")
    
    elif data_type == "Questões Legais":
        st.markdown("### Análise Legal Detalhada")
        
        # Risk Level com visual destacado
        risk_level = data.get('risk_level', 'N/A')
        if risk_level != 'N/A':
            col1, col2 = st.columns([1, 3])
            with col1:
                if risk_level == "BAIXO":
                    st.markdown('<div class="risk-badge risk-low">RISCO BAIXO</div>', unsafe_allow_html=True)
                elif risk_level == "MÉDIO":
                    st.markdown('<div class="risk-badge risk-medium">RISCO MÉDIO</div>', unsafe_allow_html=True)
                elif risk_level == "ALTO":
                    st.markdown('<div class="risk-badge risk-high">RISCO ALTO</div>', unsafe_allow_html=True)
                elif risk_level == "CRÍTICO":
                    st.markdown('<div class="risk-badge risk-critical">RISCO CRÍTICO</div>', unsafe_allow_html=True)
            with col2:
                st.write(data.get('legal_summary', 'N/A'))
        
        # Processos detalhados
        st.markdown("#### Processos e Investigações")
        
        process_data = {
            'Tipo': [],
            'Quantidade': [],
            'Detalhes': []
        }
        
        # Processos criminais
        criminal = data.get('criminal_cases', [])
        if criminal:
            for case in criminal:
                process_data['Tipo'].append('Criminal')
                process_data['Quantidade'].append(1)
                process_data['Detalhes'].append(case)
        
        # Processos cíveis
        civil = data.get('civil_cases', [])
        if civil:
            for case in civil:
                process_data['Tipo'].append('Cível')
                process_data['Quantidade'].append(1)
                process_data['Detalhes'].append(case)
        
        if process_data['Tipo']:
            df = pd.DataFrame(process_data)
            
            # Gráfico de processos
            fig = px.bar(df.groupby('Tipo').size().reset_index(name='Quantidade'), 
                        x='Tipo', y='Quantidade',
                        color='Tipo',
                        title='Distribuição de Processos e Sanções')
            st.plotly_chart(fig, use_container_width=True)
            
            # Tabela detalhada
            st.markdown("##### Detalhamento Completo")
            for _, row in df.iterrows():
                tipo_label = {
                    'Criminal': 'Criminal',
                    'Cível': 'Cível',
                    'Investigação': 'Investigação',
                    'Sanção/Multa': 'Sanção/Multa'
                }.get(row['Tipo'], row['Tipo'])

                st.markdown(f"**{tipo_label}:**")
                st.write(row['Detalhes'])
                st.markdown("---")
        
        # Indicadores de fraude
        if data.get('fraud_indicators') and len(data['fraud_indicators']) > 0:
            st.markdown("#### Indicadores de Fraude")
            for indicator in data['fraud_indicators']:
                st.error(f"ALERTA: {indicator}")
        
        # Fontes consultadas
        if data.get('sources_found'):
            st.markdown("#### Fontes Legais Consultadas")
            cols = st.columns(3)
            for i, source in enumerate(data['sources_found']):
                with cols[i % 3]:
                    st.info(f"{source}")
    
    elif data_type == "Redes Sociais":
        st.markdown("### Análise de Redes Sociais")
        
        # Score de confiança digital com gauge
        if data.get('social_presence_score', 'N/A') != 'N/A':
            try:
                score = int(data['social_presence_score'])
                col1, col2 = st.columns([1, 2])
                with col1:
                    fig = create_gauge_chart(score, "Score de Confiança Digital")
                    st.plotly_chart(fig, use_container_width=True)
                with col2:
                    st.markdown("#### Resumo da Análise")
                    st.write(data.get('analysis_summary', 'N/A'))
            except:
                st.info(f"Score de Presença Digital: {data.get('social_presence_score', 'N/A')}")
        
        # Métricas gerais
        st.markdown("#### Métricas Gerais")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_followers = data.get('total_followers', 0)
            st.metric("Total de Seguidores", f"{total_followers:,}")
        
        with col2:
            platforms_active = data.get('platforms_active', 0)
            st.metric("Plataformas Ativas", platforms_active)
        
        with col3:
            activity = data.get('activity_analysis', {}).get('overall_activity', 'N/A')
            st.metric("Nível de Atividade", activity)
        
        with col4:
            last_activity = data.get('activity_analysis', {}).get('last_activity', 'N/A')
            st.metric("Última Atividade", last_activity)
        
        # Detalhes das plataformas
        social_profiles = data.get('social_profiles', {})
        if social_profiles:
            st.markdown("#### Perfis por Plataforma")
            
            # Criar tabs para cada plataforma
            platform_names = list(social_profiles.keys())
            if len(platform_names) == 1:
                platform_tabs = [st.container()]
                platform_tabs[0].markdown(f"**{platform_names[0].title()}**")
            else:
                platform_tabs = st.tabs([platform.title() for platform in platform_names])
            
            for i, (platform, profile_data) in enumerate(social_profiles.items()):
                with platform_tabs[i]:
                    if platform == 'facebook':
                        st.markdown("#### Facebook")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**URL:** {profile_data.get('url', 'N/A')}")
                            st.write(f"**Seguidores:** {profile_data.get('followers', 0):,}")
                            st.write(f"**Rating:** {profile_data.get('rating', 'N/A')}/5")
                        with col2:
                            st.write(f"**Reviews:** {profile_data.get('reviews_count', 0)}")
                            st.write(f"**Última Postagem:** {profile_data.get('last_post', 'N/A')}")
                            if profile_data.get('verified', False):
                                st.success("VERIFICADO")
                    
                    elif platform == 'instagram':
                        st.markdown("#### Instagram")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**URL:** {profile_data.get('url', 'N/A')}")
                            st.write(f"**Seguidores:** {profile_data.get('followers', 0):,}")
                            st.write(f"**Seguindo:** {profile_data.get('following', 0):,}")
                        with col2:
                            st.write(f"**Posts:** {profile_data.get('posts_count', 0):,}")
                            st.write(f"**Taxa de Engajamento:** {profile_data.get('engagement_rate', 'N/A')}%")
                            st.write(f"**Última Postagem:** {profile_data.get('last_post', 'N/A')}")
                    
                    elif platform == 'linkedin':
                        st.markdown("#### LinkedIn")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**URL:** {profile_data.get('url', 'N/A')}")
                            st.write(f"**Seguidores:** {profile_data.get('followers', 0):,}")
                        with col2:
                            st.write(f"**Funcionários na Plataforma:** {profile_data.get('employees_on_platform', 0)}")
                            st.write(f"**Tamanho da Empresa:** {profile_data.get('company_size', 'N/A')}")
                    
                    # Nível de atividade para todas as plataformas
                    activity_level = profile_data.get('activity_level', 'N/A')
                    if activity_level == 'MUITO_ALTO':
                        st.success(f"Atividade: {activity_level}")
                    elif activity_level == 'ALTO':
                        st.info(f"Atividade: {activity_level}")
                    elif activity_level == 'MÉDIO':
                        st.warning(f"Atividade: {activity_level}")
                    else:
                        st.error(f"Atividade: {activity_level}")
        
        # Red flags
        if data.get('red_flags') and len(data['red_flags']) > 0:
            st.markdown("#### Alertas Identificados")
            for flag in data['red_flags']:
                st.error(f"ALERTA: {flag}")
        
        # Recomendações
        if data.get('recommendations') and len(data['recommendations']) > 0:
            st.markdown("#### Recomendações")
            for recommendation in data['recommendations']:
                st.info(f"• {recommendation}")

        # URLs de busca manual para investigação
        if data.get('search_urls'):
            st.markdown("#### URLs para Busca Manual")
            st.markdown("Use os links abaixo para buscar manualmente a empresa:")

            search_urls = data['search_urls']

            # URLs diretas das plataformas
            st.markdown("**Busca Direta nas Plataformas:**")
            col1, col2 = st.columns(2)
            with col1:
                if 'facebook_direct' in search_urls:
                    st.markdown(f"[🔵 Facebook]({search_urls['facebook_direct']})")
                if 'instagram_direct' in search_urls:
                    st.markdown(f"[📷 Instagram]({search_urls['instagram_direct']})")
            with col2:
                if 'linkedin_direct' in search_urls:
                    st.markdown(f"[💼 LinkedIn]({search_urls['linkedin_direct']})")
                if 'twitter_direct' in search_urls:
                    st.markdown(f"[🐦 Twitter/X]({search_urls['twitter_direct']})")

            # URLs via Google Search
            st.markdown("**Busca via Google (recomendado):**")
            col1, col2 = st.columns(2)
            with col1:
                if 'facebook_google' in search_urls:
                    st.markdown(f"[Facebook via Google]({search_urls['facebook_google']})")
                if 'instagram_google' in search_urls:
                    st.markdown(f"[Instagram via Google]({search_urls['instagram_google']})")
            with col2:
                if 'linkedin_google' in search_urls:
                    st.markdown(f"[LinkedIn via Google]({search_urls['linkedin_google']})")
                if 'twitter_google' in search_urls:
                    st.markdown(f"[Twitter via Google]({search_urls['twitter_google']})")

    elif data_type == "Reclame Aqui":
        st.markdown("### 📋 Análise do Reclame Aqui")

        if not data.get('profile_exists', False):
            # Verifica se tem alta probabilidade de existir
            if data.get('profile_likely_exists', False):
                st.info("⚠️ Empresa com alta probabilidade de ter perfil no Reclame Aqui, mas não encontrada automaticamente")

                # URLs para busca manual
                st.markdown("#### Links para Busca Manual")
                if data.get('search_url'):
                    st.markdown(f"🔗 [Buscar por nome da empresa]({data.get('search_url')})")
                if data.get('search_url_cnpj'):
                    st.markdown(f"🔗 [Buscar por CNPJ]({data.get('search_url_cnpj')})")

                if data.get('manual_search_tip'):
                    st.info(f"💡 **Dica de busca:** {data.get('manual_search_tip')}")
            else:
                st.warning("❌ Empresa não encontrada no Reclame Aqui")
                if data.get('search_url'):
                    st.markdown(f"🔗 [Verificar manualmente no Reclame Aqui]({data.get('search_url')})")

        else:
            # Score de reputação com gauge
            if data.get('reputation_score') is not None:
                try:
                    score = float(data['reputation_score'])
                    # Convertendo para escala 0-100 (score Reclame Aqui é 0-10)
                    gauge_score = (score / 10.0) * 100
                    col1, col2 = st.columns([1, 2])
                    with col1:
                        fig = create_gauge_chart(100 - gauge_score, "Score de Risco Reclame Aqui")
                        st.plotly_chart(fig, use_container_width=True)
                    with col2:
                        st.markdown("#### Resumo da Análise")
                        st.write(data.get('analysis_summary', 'N/A'))
                        st.write(f"**URL Reclame Aqui:** [Acessar Perfil](https://{data.get('reclame_aqui_url', '#')})")
                except:
                    st.info(f"Score de Reputação: {data.get('reputation_score', 'N/A')}/10")

            # Métricas principais
            st.markdown("#### Métricas Principais")
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Total de Reclamações", safe_format_number(data.get('total_complaints', 0)))
            with col2:
                st.metric("Reclamações Resolvidas", safe_format_number(data.get('resolved_complaints', 0)))
            with col3:
                st.metric("Taxa de Resolução", safe_format_percentage(data.get('resolution_rate', 0)))
            with col4:
                st.metric("Taxa de Resposta", safe_format_percentage(data.get('response_rate', 0)))

            # Outras métricas
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Satisfação dos Clientes", safe_format_percentage(data.get('satisfaction_rate', 0)))
            with col2:
                st.metric("Taxa de Recomendação", safe_format_percentage(data.get('recommend_rate', 0)))
            with col3:
                st.metric("Tempo Médio de Resposta", data.get('avg_response_time', 'N/A'))

            # Informações temporais
            st.markdown("#### Informações Temporais")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.write(f"**Registrado desde:** {data.get('registered_since', 'N/A')}")
            with col2:
                st.write(f"**Última reclamação:** {data.get('last_complaint', 'N/A')}")
            with col3:
                st.write(f"**Tendência:** {data.get('complaints_trend', 'N/A')}")

            # Análise de risco
            if data.get('risk_analysis'):
                risk_data = data['risk_analysis']
                st.markdown("#### Análise de Risco")

                risk_level = risk_data.get('risk_level', 'MÉDIO')
                if risk_level == 'BAIXO':
                    st.success(f"Nível de Risco: {risk_level}")
                elif risk_level == 'MÉDIO':
                    st.warning(f"Nível de Risco: {risk_level}")
                else:
                    st.error(f"Nível de Risco: {risk_level}")

                # Fatores de risco
                risk_factors = risk_data.get('risk_factors', [])
                if risk_factors:
                    st.markdown("**Fatores de Risco Identificados:**")
                    for factor in risk_factors:
                        st.error(f"⚠️ {factor}")


    elif data_type == "Proprietário Veículo":
        st.markdown("### Informações do Proprietário")

        # Dados pessoais
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("#### Dados Pessoais")
            st.write(f"**Nome:** {data.get('name', 'N/A')}")
            st.write(f"**Nome Completo:** {data.get('full_name', 'N/A')}")
            st.write(f"**Documento:** {data.get('document', 'N/A')}")
            st.write(f"**Tipo Documento:** {data.get('document_type', 'N/A')}")
            st.write(f"**Data Nascimento:** {data.get('birth_date', 'N/A')}")

        with col2:
            st.markdown("#### Dados Familiares")
            st.write(f"**Nome da Mãe:** {data.get('mother_name', 'N/A')}")
            st.write(f"**Nome do Pai:** {data.get('father_name', 'N/A')}")
            if data.get('phone'):
                st.write(f"**Telefone:** {data.get('phone', 'N/A')}")

        with col3:
            st.markdown("#### Endereço")
            address = data.get('address', {})
            if address and any(address.values()):
                st.write(f"**Rua:** {address.get('street', 'N/A')} {address.get('number', '')}")
                st.write(f"**Bairro:** {address.get('neighborhood', 'N/A')}")
                st.write(f"**Cidade:** {address.get('city', 'N/A')}")
                st.write(f"**Estado:** {address.get('state', 'N/A')}")
                st.write(f"**CEP:** {address.get('zip_code', 'N/A')}")
            else:
                st.write("Endereço não disponível")

    elif data_type == "Veículo":
        st.markdown("### Informações do Veículo")

        # Dados do veículo
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("#### Identificação")
            st.write(f"**Placa:** {data.get('plate', 'N/A')}")
            st.write(f"**RENAVAM:** {data.get('renavam', 'N/A')}")
            st.write(f"**Chassi:** {data.get('chassis', 'N/A')}")
            st.write(f"**Número Motor:** {data.get('engine_number', 'N/A')}")

        with col2:
            st.markdown("#### Especificações")
            st.write(f"**Marca:** {data.get('brand', 'N/A')}")
            st.write(f"**Modelo:** {data.get('model', 'N/A')}")
            st.write(f"**Ano Fabricação:** {data.get('year_manufacture', 'N/A')}")
            st.write(f"**Ano Modelo:** {data.get('year_model', 'N/A')}")
            st.write(f"**Cor:** {data.get('color', 'N/A')}")

        with col3:
            st.markdown("#### Características")
            st.write(f"**Combustível:** {data.get('fuel_type', 'N/A')}")
            st.write(f"**Categoria:** {data.get('category', 'N/A')}")
            st.write(f"**Tipo:** {data.get('vehicle_type', 'N/A')}")
            st.write(f"**Origem:** {data.get('origin', 'N/A')}")
            st.write(f"**Potência:** {data.get('power', 'N/A')}")
            st.write(f"**Capacidade:** {data.get('capacity', 'N/A')}")

    elif data_type == "Registro":
        st.markdown("### Informações de Registro")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### Dados da Placa")
            st.write(f"**Estado da Placa:** {data.get('plate_state', 'N/A')}")
            st.write(f"**Cidade da Placa:** {data.get('plate_city', 'N/A')}")

        with col2:
            st.markdown("#### Dados do Faturamento")
            st.write(f"**Tipo Documento Faturado:** {data.get('faturado_type', 'N/A')}")
            st.write(f"**Número Faturado:** {data.get('faturado_number', 'N/A')}")

    elif data_type == "Restrições":
        st.markdown("### Restrições e Impedimentos")

        # Verificar se há restrições
        if data.get("has_restrictions"):
            st.error("VEÍCULO POSSUI RESTRIÇÕES")

            if data.get("restriction_list"):
                st.markdown("#### Lista de Restrições")
                for restriction in data["restriction_list"]:
                    st.warning(f"• {restriction}")
        else:
            st.success("Nenhuma restrição encontrada")

    elif data_type == "Debug":
        st.markdown("### Dados Técnicos da API")
        st.json(data)


def main():
    """
    Função principal do aplicativo Streamlit
    """
    # Inicializar sessão
    init_session_state()
    load_session()

    # CSS customizado com paleta BV
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        
        :root {
            --bv-blue-primary: #3B4FFF;
            --bv-blue-secondary: #2E3A8C;
            --bv-cyan: #00D4FF;
            --bv-black: #000000;
            --bv-white: #FFFFFF;
            --bv-gray-light: #F8F9FA;
            --bv-gray-medium: #E9ECEF;
        }
        
        * {
            font-family: 'Inter', sans-serif;
        }
        
        /* Streamlit sidebar customização */
        .css-1d391kg {
            background: var(--bv-gray-light);
        }
        
        /* Main content area */
        .main .block-container {
            background: var(--bv-white);
            padding-top: 2rem;
        }
        
        .main-header {
            background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-blue-secondary) 100%);
            padding: 2rem;
            border-radius: 15px;
            color: var(--bv-white);
            margin-bottom: 2rem;
            box-shadow: 0 10px 30px rgba(59, 79, 255, 0.2);
            position: relative;
            overflow: hidden;
        }
        
        .main-header::before {
            content: '';
            position: absolute;
            top: 0;
            right: 0;
            width: 200px;
            height: 200px;
            background: var(--bv-cyan);
            opacity: 0.1;
            border-radius: 50%;
            transform: translate(50px, -50px);
        }

        .main-header h1 {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            color: var(--bv-white);
            position: relative;
            z-index: 1;
        }

        .main-header p {
            color: var(--bv-white);
        }
        
        /* BV Logo Style */
        .bv-logo {
            display: inline-block;
            font-weight: 900;
            font-size: 2rem;
            background: var(--bv-cyan);
            color: var(--bv-white);
            padding: 0.5rem 1rem;
            border-radius: 8px;
            margin-right: 1rem;
        }
        
        .metric-card {
            background: var(--bv-white);
            padding: 1.5rem;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(59, 79, 255, 0.1);
            border-left: 4px solid var(--bv-blue-primary);
            margin: 1rem 0;
            transition: transform 0.2s;
            border: 1px solid var(--bv-gray-medium);
        }
        
        .metric-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 16px rgba(59, 79, 255, 0.15);
            border-left-color: var(--bv-cyan);
        }
        
        .info-card {
            background: linear-gradient(135deg, var(--bv-gray-light) 0%, var(--bv-gray-medium) 100%);
            padding: 1.5rem;
            border-radius: 12px;
            margin: 1rem 0;
            border: 1px solid var(--bv-blue-primary);
        }
        
        .warning-card {
            background: linear-gradient(135deg, #FFF3E0 0%, #FFE0B2 100%);
            border: 2px solid #FF9800;
            padding: 1.5rem;
            border-radius: 12px;
            margin: 1rem 0;
            box-shadow: 0 4px 6px rgba(255, 152, 0, 0.2);
        }
        
        .danger-card {
            background: linear-gradient(135deg, #FFEBEE 0%, #FFCDD2 100%);
            border: 2px solid #F44336;
            padding: 1.5rem;
            border-radius: 12px;
            margin: 1rem 0;
            box-shadow: 0 4px 6px rgba(244, 67, 54, 0.2);
        }
        
        .success-card {
            background: linear-gradient(135deg, #E8F5E8 0%, #C8E6C9 100%);
            border: 2px solid #4CAF50;
            padding: 1.5rem;
            border-radius: 12px;
            margin: 1rem 0;
            box-shadow: 0 4px 6px rgba(76, 175, 80, 0.2);
        }

        .success-card h2, .warning-card h2, .danger-card h2 {
            margin: 0;
            padding: 0;
            font-size: 1.2rem;
            font-weight: 700;
            white-space: nowrap;
            text-align: center;
        }
        
        .detail-section {
            background: var(--bv-white);
            padding: 2rem;
            border-radius: 12px;
            margin: 1.5rem 0;
            box-shadow: 0 4px 6px rgba(59, 79, 255, 0.08);
            border: 1px solid var(--bv-gray-medium);
        }
        
        .detail-section h3 {
            color: var(--bv-blue-secondary);
            margin-bottom: 1.5rem;
            padding-bottom: 0.5rem;
            border-bottom: 3px solid var(--bv-cyan);
            font-weight: 600;
        }
        
        /* Buttons customização */
        .stButton > button {
            background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-cyan) 100%);
            border: none;
            color: var(--bv-white);
            font-weight: 600;
            border-radius: 25px;
            padding: 0.75rem 2rem;
            box-shadow: 0 4px 12px rgba(59, 79, 255, 0.3);
            transition: all 0.3s ease;
        }
        
        .stButton > button:hover {
            background: linear-gradient(135deg, var(--bv-cyan) 0%, var(--bv-blue-primary) 100%);
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(59, 79, 255, 0.4);
        }
        
        /* Sidebar buttons */
        .css-1q1n0ol > button {
            background: var(--bv-blue-primary);
            color: var(--bv-white);
            border: none;
            border-radius: 20px;
        }
        
        .risk-badge {
            display: inline-block;
            padding: 0.5rem 1rem;
            border-radius: 25px;
            font-weight: 700;
            text-align: center;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .risk-low { 
            background: linear-gradient(135deg, #4CAF50 0%, #81C784 100%);
            color: var(--bv-white);
            box-shadow: 0 2px 8px rgba(76, 175, 80, 0.3);
        }
        
        .risk-medium { 
            background: linear-gradient(135deg, #FF9800 0%, #FFB74D 100%);
            color: var(--bv-white);
            box-shadow: 0 2px 8px rgba(255, 152, 0, 0.3);
        }
        
        .risk-high { 
            background: linear-gradient(135deg, #FF5722 0%, #FF8A65 100%);
            color: var(--bv-white);
            box-shadow: 0 2px 8px rgba(255, 87, 34, 0.3);
        }
        
        .risk-critical { 
            background: linear-gradient(135deg, #F44336 0%, var(--bv-black) 100%);
            color: var(--bv-white);
            box-shadow: 0 2px 8px rgba(244, 67, 54, 0.4);
        }
        
        .stat-number {
            font-size: 2.2rem;
            font-weight: 700;
            color: var(--bv-blue-primary);
            text-shadow: 0 2px 4px rgba(59, 79, 255, 0.1);
        }
        
        .stat-label {
            color: var(--bv-blue-secondary);
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            font-weight: 600;
        }
        
        /* Tabs customização */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background: var(--bv-gray-light);
            border-radius: 25px;
            padding: 0.5rem;
        }
        
        .stTabs [data-baseweb="tab"] {
            background: transparent;
            border-radius: 20px;
            color: var(--bv-blue-secondary);
            font-weight: 600;
            border: 2px solid transparent;
        }
        
        .stTabs [aria-selected="true"] {
            background: var(--bv-blue-primary);
            color: var(--bv-white);
            border-color: var(--bv-cyan);
        }
        
        /* Progress bars */
        .stProgress .st-bo {
            background: var(--bv-cyan);
        }
        
        /* Metrics */
        [data-testid="metric-container"] {
            background: var(--bv-white);
            border: 2px solid var(--bv-gray-medium);
            padding: 1rem;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(59, 79, 255, 0.05);
        }
        
        [data-testid="metric-container"]:hover {
            border-color: var(--bv-cyan);
            box-shadow: 0 4px 12px rgba(0, 212, 255, 0.15);
        }
        
        /* Expander customização */
        .streamlit-expanderHeader {
            background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-cyan) 100%);
            color: var(--bv-white);
            border-radius: 12px;
            font-weight: 600;
        }
        
        /* Footer BV Style */
        .bv-footer {
            background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-blue-secondary) 100%);
            color: #ffffff !important;
            padding: 2rem;
            border-radius: 15px;
            margin-top: 3rem;
            position: relative;
            overflow: hidden;
        }

        .bv-footer h3 {
            color: #ffffff !important;
            font-weight: 600;
        }

        .bv-footer p {
            color: #ffffff !important;
        }
        
        .bv-footer::before {
            content: '';
            position: absolute;
            bottom: 0;
            left: 0;
            width: 100%;
            height: 4px;
            background: linear-gradient(90deg, var(--bv-cyan) 0%, var(--bv-blue-primary) 100%);
        }
        
        /* Custom scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: var(--bv-gray-light);
        }
        
        ::-webkit-scrollbar-thumb {
            background: linear-gradient(180deg, var(--bv-blue-primary) 0%, var(--bv-cyan) 100%);
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: linear-gradient(180deg, var(--bv-cyan) 0%, var(--bv-blue-primary) 100%);
        }

        /* Aumentar tamanho do botão principal */
        .stButton > button[kind="primary"] {
            height: 60px !important;
            font-size: 18px !important;
            font-weight: 600 !important;
            border-radius: 12px !important;
            background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-blue-secondary) 100%) !important;
            border: none !important;
            box-shadow: 0 4px 15px rgba(59, 79, 255, 0.3) !important;
        }

        .stButton > button[kind="primary"]:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(59, 79, 255, 0.4) !important;
        }
    </style>
    """, unsafe_allow_html=True)

    # Header principal com identidade BV
    st.markdown("""
    <div class="main-header">
        <span></span>
        <h1>Sistema de Verificação de Fraude</h1>
        <p style="font-size: 1.2rem; margin-bottom: 1rem; position: relative; z-index: 1;">Análise completa e detalhada de confiabilidade para lojistas de veículos no Brasil</p>
    </div>
    """, unsafe_allow_html=True)

    # Inicialização do session state
    init_session_state()

    # Page config já foi configurado no topo do arquivo

    # Sidebar aprimorado
    with st.sidebar:
        # Logo BV oficial no topo
        try:
            # Centralizando a logo no sidebar
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                st.image("logo_bv.png", width=120)

        except:
            # Fallback caso não encontre a imagem
            st.markdown("""
            <div style='text-align: center; padding: 1rem; background: linear-gradient(135deg, #3B4FFF 0%, #00D4FF 100%); border-radius: 10px; margin-bottom: 1rem; box-shadow: 0 4px 12px rgba(59, 79, 255, 0.3);'>
                <span style='font-size: 2.5rem; font-weight: 900; color: white; text-shadow: 0 2px 4px rgba(0,0,0,0.3);'>BV</span>
                <div style='font-size: 0.8rem; color: white; margin-top: 0.5rem; opacity: 0.9; font-weight: 500;'>Sistema de Verificação</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # Estatísticas da sessão
        st.markdown("### Estatísticas da Sessão")

        # Contadores de uso
        if st.session_state.analysis_results:
            st.metric("Análises Realizadas", len(st.session_state.analysis_results))

            # Estatísticas por tipo de análise
            receita_count = sum(1 for result in st.session_state.analysis_results if 'receita_federal' in result)
            reputation_count = sum(1 for result in st.session_state.analysis_results if 'reputation' in result)
            social_count = sum(1 for result in st.session_state.analysis_results if 'social_media' in result)

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Receita Federal", receita_count)
                st.metric("Reputação", reputation_count)
            with col2:
                st.metric("Redes Sociais", social_count)

        else:
            st.metric("Análises Realizadas", 0)
            st.info("Nenhuma análise realizada ainda")

        # Informações adicionais da sessão
        st.markdown("#### Informações da Sessão")
        from datetime import datetime
        st.text(f"Sessão iniciada: {datetime.now().strftime('%H:%M:%S')}")

        # Seção de Consulta de Veículos no Sidebar
        st.markdown("---")
        st.markdown("### 🚗 Consulta de Veículos")
        st.markdown("Digite a placa para consultar dados do proprietário")

        # Input da placa no sidebar
        plate_input = st.text_input(
            "Placa do Veículo:",
            placeholder="ABC1234 ou ABC1A23",
            help="Digite a placa no formato antigo (ABC1234) ou Mercosul (ABC1A23)",
            key="sidebar_plate"
        )

        perform_search = st.button("Consultar Veículo", use_container_width=True, type="primary", key="sidebar_search")

        # Processamento da consulta no sidebar
        if perform_search and plate_input:
            with st.spinner("Consultando dados do veículo..."):
                from vehicle_owner_service import VehicleOwnerService
                vehicle_service = VehicleOwnerService()
                result = vehicle_service.get_vehicle_owner(plate_input)

                if result.get("success"):
                    st.success("✅ Consulta realizada com sucesso!")
                    vehicle_data = result.get("data", {})

                    # Mostrar dados do proprietário de forma compacta
                    if vehicle_data:
                        with st.expander("📋 Dados do Proprietário", expanded=True):
                            st.write(f"**Nome:** {vehicle_data.get('nome_proprietario', 'N/A')}")
                            st.write(f"**CPF:** {vehicle_data.get('cpf_proprietario', 'N/A')}")
                            st.write(f"**Cidade:** {vehicle_data.get('cidade', 'N/A')}")
                            if vehicle_data.get('veiculo'):
                                st.write(f"**Veículo:** {vehicle_data['veiculo'].get('marca', '')} {vehicle_data['veiculo'].get('modelo', '')}")
                else:
                    st.error(f"❌ Erro: {result.get('message', 'Erro desconhecido')}")
                    if "PERMISSAO" in result.get('message', '').upper():
                        st.info("🔒 **Permissão necessária** - Entre em contato com o administrador para habilitar consultas de veículos.")

        elif perform_search and not plate_input:
            st.warning("⚠️ Por favor, digite uma placa válida")



    # Interface principal

    # Interface principal - Análise de Lojistas (padrão)
    # ESTRUTURA SEMPRE VISÍVEL: ARTEFATOS DISPONÍVEIS NO TOPO

    st.markdown("### Artefatos Disponíveis")

        # Obter API Key do .env
        import os
        api_key = os.getenv('RAPID_CANVAS_API_KEY')

        if api_key:
            # Inicializar cliente
            try:
                client = get_rapid_canvas_client(api_key)

                # Gerar token se necessário
                if not client.token:
                    token_success = client.generate_token()
                    if not token_success:
                        st.error("Erro na autenticação. Verifique a configuração.")
                        st.stop()

                # Listar artefatos - SEMPRE VISÍVEL NO TOPO
                with st.spinner("Carregando artefatos..."):
                    artifacts = client.list_artifacts()

                if not artifacts:
                    st.warning("Nenhum artefato encontrado ou erro ao carregar.")
                else:
                    # Artefatos carregados - prosseguir com seleção

                    # Apenas dropdown e botão processar
                    st.markdown("#### Processar Artefato")

                    # Garantir que as opções são strings válidas
                    artifact_options = ["Selecione um artefato..."] + [str(artifact.name) for artifact in artifacts if hasattr(artifact, 'name')]

                    selected_artifact_name = st.selectbox(
                        "Selecione um artefato para processar:",
                        options=artifact_options,
                        help="Escolha um artefato para processar os dados dos lojistas",
                        key="artifact_selector"
                    )

                    # Tratar seleção padrão
                    if selected_artifact_name == "Selecione um artefato...":
                        selected_artifact_name = None

                    # Botão processar (sempre visível quando há artefato selecionado)
                    if selected_artifact_name and st.button("Processar",
                                   type="primary",
                                   use_container_width=True,
                                   help="Processar artefato selecionado"):

                        with st.spinner("Carregando detalhes do artefato..."):
                            selected_artifact = client.get_artifact_details(selected_artifact_name)

                        if selected_artifact and len(selected_artifact.file_objects) > 0:
                            with st.spinner(f"Processando artefato: {selected_artifact_name}..."):
                                    try:
                                        # Processar os arquivos do artefato
                                        dealers_data_raw = []

                                        progress_bar = st.progress(0)
                                        progress_text = st.empty()

                                        total_files = len(selected_artifact.file_objects)
                                        processed_files = 0

                                        for i, file_obj in enumerate(selected_artifact.file_objects):
                                            progress_text.text(f"Processando: {file_obj.path}")

                                            # Processar arquivos de dados (CSV, Excel, JSON)
                                            if file_obj.path.endswith(('.csv', '.xlsx', '.xls', '.json')):
                                                # Obter URL de download
                                                download_url = client.get_download_url(selected_artifact_name, file_obj.path)

                                                if download_url:
                                                    # Download do arquivo
                                                    file_content = client.download_file(download_url)

                                                    if file_content:
                                                        import io
                                                        # Processar conforme tipo
                                                        if file_obj.path.endswith('.csv'):
                                                            try:
                                                                df_temp = pd.read_csv(io.BytesIO(file_content))
                                                                dealers_data_raw.extend(df_temp.to_dict('records'))
                                                                processed_files += 1
                                                                st.success(f"✅ {file_obj.path}: {len(df_temp)} registros")
                                                            except Exception as e:
                                                                st.warning(f"⚠️ Erro ao processar {file_obj.path}: {str(e)}")

                                                        elif file_obj.path.endswith(('.xlsx', '.xls')):
                                                            try:
                                                                df_temp = pd.read_excel(io.BytesIO(file_content))
                                                                dealers_data_raw.extend(df_temp.to_dict('records'))
                                                                processed_files += 1
                                                                st.success(f"✅ {file_obj.path}: {len(df_temp)} registros")
                                                            except Exception as e:
                                                                st.warning(f"⚠️ Erro ao processar {file_obj.path}: {str(e)}")

                                                        elif file_obj.path.endswith('.json'):
                                                            try:
                                                                json_data = json.loads(file_content.decode('utf-8'))

                                                                # Se é uma lista de objetos
                                                                if isinstance(json_data, list):
                                                                    dealers_data_raw.extend(json_data)
                                                                    processed_files += 1
                                                                    st.success(f"✅ {file_obj.path}: {len(json_data)} registros")
                                                                # Se é um objeto único
                                                                elif isinstance(json_data, dict):
                                                                    dealers_data_raw.append(json_data)
                                                                    processed_files += 1
                                                                    st.success(f"✅ {file_obj.path}: 1 registro")
                                                                else:
                                                                    st.warning(f"⚠️ Formato JSON não suportado em {file_obj.path}")
                                                            except Exception as e:
                                                                st.warning(f"⚠️ Erro ao processar {file_obj.path}: {str(e)}")

                                            # Update progress
                                            progress_bar.progress((i + 1) / total_files)

                                        # Limpar progress indicators
                                        progress_bar.empty()
                                        progress_text.empty()

                                        # Processar dados combinados se houver
                                        if dealers_data_raw:
                                            # Consolidar dados
                                            df_consolidated = pd.DataFrame(dealers_data_raw)

                                            # Mapear campos do JSON mockado para estrutura esperada
                                            if 'nome_loja' in df_consolidated.columns:
                                                df_consolidated['nome'] = df_consolidated['nome_loja']
                                            if 'total_propostas' in df_consolidated.columns:
                                                df_consolidated['num_propostas'] = df_consolidated['total_propostas']
                                            if 'valor_proposta' in df_consolidated.columns:
                                                df_consolidated['valor_total'] = df_consolidated['valor_proposta']

                                            # Adicionar colunas padrão se não existirem
                                            required_columns = {
                                                'score_risco': 50,  # Score padrão médio
                                                'num_propostas': 0,
                                                'nome': 'Nome não informado',
                                                'cnpj': 'CNPJ não informado',
                                                'cidade': 'Cidade não informada',
                                                'valor_total': 0,
                                                'pct_proprietario_diferente': 0,
                                                'pct_clientes_baixo_credito': 0,
                                                'idade_empresa_anos': 'N/A'
                                            }

                                            for col, default_value in required_columns.items():
                                                if col not in df_consolidated.columns:
                                                    df_consolidated[col] = default_value
                                                else:
                                                    # Preencher valores nulos com o padrão
                                                    df_consolidated[col] = df_consolidated[col].fillna(default_value)

                                            # Salvar nos session state
                                            st.session_state.dealers_data = df_consolidated
                                            st.session_state.artifact_selected = selected_artifact_name
                                            st.session_state.processing_date = datetime.now().strftime("%d/%m/%Y às %H:%M:%S")
                                            save_session()

                                            st.success(f"🎉 Processamento concluído!")
                                            st.info(f"**{len(df_consolidated):,} lojistas** processados de **{processed_files} arquivo(s)**")
                                            st.info("**A página será recarregada automaticamente para mostrar a Lista Priorizada**")

                                            # Aguardar 2 segundos e recarregar
                                            import time
                                            time.sleep(2)
                                            st.rerun()

                                        else:
                                            st.warning("❌ Nenhum dado válido encontrado nos arquivos de dados do artefato")

                                    except Exception as e:
                                        st.error(f"❌ Erro ao processar artefato: {str(e)}")

                        else:
                            st.info("Este artefato não possui arquivos para processar")

            except Exception as e:
                st.error(f"Erro ao conectar: {str(e)}")
        else:
            st.warning("API Key do RapidCanvas não encontrada no arquivo .env")
            st.info("Configure RAPID_CANVAS_API_KEY no arquivo .env para usar esta funcionalidade")

        # SEÇÃO 2: LISTA PRIORIZADA (sempre abaixo dos artefatos, só aparece se há dados)
        if st.session_state.artifact_selected and st.session_state.dealers_data is not None:
            # Se não há dealer selecionado, mostrar a lista
            if not ('selected_dealer' in st.session_state and st.session_state.selected_dealer):
                # MOSTRAR LISTA PRIORIZADA
                st.success(f"📄 Artefato selecionado: {st.session_state.artifact_selected}")

                # SEÇÃO 1: PESQUISA LIVRE POR CNPJ (APIs externas)
                st.markdown("---")
                st.markdown("### Pesquisa livre por CNPJ")
                st.markdown("Consulte informações detalhadas de qualquer CNPJ através de APIs externas")

                # Input principal
                cnpj_input = st.text_input(
                    "CNPJ do Lojista:",
                    placeholder="00.000.000/0000-00",
                    help="Digite o CNPJ com ou sem formatação",
                    key="cnpj_free_search"
                )

                # Nome da empresa será vazio por padrão
                company_name = ""

                # Todas as verificações habilitadas por padrão
                checks_to_perform = {
                    'validate': True,
                    'receita_federal': True,
                    'google_places': True,
                    'social_media': True,
                    'reclame_aqui': True
                }
                analyze_all = True

                # Botão principal de execução
                if st.button("EXECUTAR ANÁLISE", use_container_width=True, type="primary", key="execute_free_search"):
                    if cnpj_input:
                        checker = st.session_state.fraud_checker

                        # Container para resultados
                        results_container = st.container()

                        with results_container:
                            st.markdown("## Resultados da Análise")

                            # Validação
                            if checks_to_perform['validate']:
                                with st.spinner("Validando CNPJ..."):
                                    is_valid = checker._validate_cnpj(cnpj_input)
                                    formatted = checker._format_cnpj(cnpj_input)

                                    if is_valid:
                                        st.success(f"CNPJ Válido: {formatted}")
                                    else:
                                        st.error(f"CNPJ Inválido: {cnpj_input}")
                                        st.stop()

                            # ANÁLISE CONSOLIDADA PRIMEIRO
                            if analyze_all:
                                with st.spinner("Executando análise completa integrada..."):
                                    result = run_async_operation(
                                        checker.comprehensive_check(cnpj_input, company_name)
                                    )
                                    st.session_state.analysis_results[f"{cnpj_input}_complete"] = result

                                    # Análise de confiança consolidada
                                    if "risk_analysis" in result:
                                        with st.expander("ANÁLISE DE CONFIANÇA CONSOLIDADA", expanded=True):
                                            risk = result["risk_analysis"]

                                            col1, col2, col3 = st.columns(3)

                                            with col1:
                                                score = risk.get("risk_score", 0)
                                                # Inverter score para confiança (100 - risk_score)
                                                confidence_score = 100 - score
                                                fig = create_gauge_chart(confidence_score, "Score de Confiança Final")
                                                st.plotly_chart(fig, use_container_width=True)

                                            with col2:
                                                st.markdown("#### Nível de Confiança")
                                                level = risk.get("risk_level", "N/A")
                                                if level == "BAIXO":  # Baixo risco = Alta confiança
                                                    st.markdown('<div class="success-card"><h2 style="white-space: nowrap; text-align: center;">ALTA CONFIANÇA</h2></div>', unsafe_allow_html=True)
                                                elif level == "MÉDIO":
                                                    st.markdown('<div class="warning-card"><h2 style="white-space: nowrap; text-align: center;">MÉDIA CONFIANÇA</h2></div>', unsafe_allow_html=True)
                                                elif level == "ALTO":
                                                    st.markdown('<div class="warning-card"><h2 style="white-space: nowrap; text-align: center;">BAIXA CONFIANÇA</h2></div>', unsafe_allow_html=True)
                                                else:
                                                    st.markdown('<div class="danger-card"><h2 style="white-space: nowrap; text-align: center;">CONFIANÇA CRÍTICA</h2></div>', unsafe_allow_html=True)

                                            with col3:
                                                st.markdown("#### Recomendação")
                                                st.info(risk.get("recommendation", "N/A"))

                                                # Mostrar legenda apenas aqui
                                                st.markdown("**Legenda de Confiança:**")
                                                st.markdown("""
                                                <div style='font-size: 0.8rem; margin-top: 1rem;'>
                                                <div style='padding: 0.3rem; background: #d4edda; border-radius: 3px; margin: 0.1rem 0;'>Alta Confiança (76-100)</div>
                                                <div style='padding: 0.3rem; background: #fff3cd; border-radius: 3px; margin: 0.1rem 0;'>Média Confiança (51-75)</div>
                                                <div style='padding: 0.3rem; background: #f8d7da; border-radius: 3px; margin: 0.1rem 0;'>Baixa Confiança (26-50)</div>
                                                <div style='padding: 0.3rem; background: #721c24; color: white; border-radius: 3px; margin: 0.1rem 0;'>Confiança Crítica (0-25)</div>
                                                </div>
                                                """, unsafe_allow_html=True)

                                            # Fatores de risco
                                            if risk.get("risk_factors"):
                                                st.markdown("#### Fatores de Risco Identificados")
                                                for factor in risk["risk_factors"]:
                                                    st.warning(f"• {factor}")

                            st.markdown("---")
                            st.markdown("### Detalhamento por Fonte")

                            # Receita Federal
                            if checks_to_perform['receita_federal']:
                                with st.spinner("Consultando Receita Federal..."):
                                    result = run_async_operation(
                                        checker.verify_cnpj_status(cnpj_input)
                                    )
                                    st.session_state.analysis_results[f"{cnpj_input}_receita_federal"] = result

                                    with st.expander("Dados da Receita Federal", expanded=True):
                                        display_detailed_data(result, "Status Oficial")

                            # Google Places
                            if checks_to_perform['google_places']:
                                with st.spinner("Consultando Google Places..."):
                                    result = run_async_operation(
                                        checker.check_dealer_reputation(cnpj_input, company_name)
                                    )
                                    st.session_state.analysis_results[f"{cnpj_input}_google_places"] = result

                                    with st.expander("Análise de Reputação", expanded=True):
                                        display_detailed_data(result, "Reputação Online")

                            # Análise do Reclame Aqui (PRIORITÁRIO - aparece antes)
                            if checks_to_perform['reclame_aqui']:
                                with st.spinner("Consultando Reclame Aqui..."):
                                    result = run_async_operation(
                                        checker.check_reclame_aqui(cnpj_input, company_name)
                                    )
                                    st.session_state.analysis_results[f"{cnpj_input}_reclame_aqui"] = result

                                    with st.expander("📋 Análise do Reclame Aqui", expanded=True):
                                        display_detailed_data(result, "Reclame Aqui")

                            # Análise de Redes Sociais
                            if checks_to_perform['social_media']:
                                with st.spinner("Analisando presença em redes sociais..."):
                                    result = run_async_operation(
                                        checker.check_social_media(cnpj_input, company_name)
                                    )
                                    st.session_state.analysis_results[f"{cnpj_input}_social_media"] = result

                                    with st.expander("📱 Análise de Redes Sociais", expanded=True):
                                        display_detailed_data(result, "Redes Sociais")

                            # Análise consolidada já foi movida para o topo
                            # Botão para baixar relatório
                            st.markdown("---")
                            col1, col2 = st.columns(2)
                            with col1:
                                # Consolidar todos os resultados
                                full_report = {
                                    "cnpj": cnpj_input,
                                    "company_name": company_name,
                                    "analysis_date": datetime.now().isoformat(),
                                    "results": st.session_state.analysis_results
                                }
                                pdf_data = generate_pdf_report(full_report, "Análise de CNPJ")
                                st.download_button(
                                    label="Baixar Relatório PDF",
                                    data=pdf_data,
                                    file_name=f"analise_{cnpj_input}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                                    mime="application/pdf",
                                    use_container_width=True
                                )

                            with col2:
                                if st.button("Nova Análise", use_container_width=True):
                                    st.rerun()

                    else:
                        st.error("Por favor, digite um CNPJ válido")

                # SEÇÃO 2: PESQUISA NA LISTA PRIORIZADA
                st.markdown("---")
                st.markdown("### 📋 Lista Priorizada de Lojistas")
                st.markdown("Filtre os lojistas processados pelo artefato selecionado")

                # Campo de busca na lista priorizada
                search_cnpj = st.text_input("Buscar por CNPJ na lista:", placeholder="Digite o CNPJ para filtrar a lista priorizada", key="cnpj_list_search")

                # Dados dos lojistas
                df_dealers = st.session_state.dealers_data.copy()

                # Filtrar por busca se especificado
                if search_cnpj:
                    clean_search = ''.join(filter(str.isdigit, search_cnpj))
                    if clean_search:
                        df_dealers['cnpj_clean'] = df_dealers['cnpj'].astype(str).apply(lambda x: ''.join(filter(str.isdigit, str(x))))
                        df_dealers = df_dealers[df_dealers['cnpj_clean'].str.contains(clean_search, na=False)]

                if not df_dealers.empty:
                    # Métricas resumo
                    st.markdown("#### 📈 Resumo Executivo")
                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        st.metric("Total de Lojistas", len(df_dealers))

                    with col2:
                        if 'score_risco' in df_dealers.columns:
                            high_risk = len(df_dealers[df_dealers['score_risco'] >= 70])
                            st.metric("Alto Risco", high_risk, delta=f"{high_risk/len(df_dealers)*100:.1f}%")
                        else:
                            st.metric("Alto Risco", "N/A", help="Coluna score_risco não encontrada nos dados")

                    with col3:
                        if 'num_propostas' in df_dealers.columns:
                            total_proposals = df_dealers['num_propostas'].sum()
                            st.metric("Total Propostas", f"{total_proposals:,}")
                        else:
                            st.metric("Total Propostas", "N/A", help="Coluna num_propostas não encontrada nos dados")

                    with col4:
                        if 'score_risco' in df_dealers.columns:
                            avg_score = df_dealers['score_risco'].mean()
                            st.metric("Score Médio", f"{avg_score:.1f}")
                        else:
                            st.metric("Score Médio", "N/A", help="Coluna score_risco não encontrada nos dados")

                    # Lista de lojistas
                    st.markdown("#### 🏢 Lojistas Ordenados por Risco")

                    # CSS personalizado para cards
                    st.markdown("""
                        <style>
                        .dealer-card {
                            background-color: #f8f9fa;
                            border: 1px solid #e9ecef;
                            border-radius: 8px;
                            padding: 16px;
                            margin: 8px 0;
                            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                            transition: all 0.2s ease;
                        }
                        .dealer-card:hover {
                            box-shadow: 0 4px 8px rgba(0,0,0,0.15);
                            transform: translateY(-1px);
                        }
                        .dealer-name {
                            font-weight: 600;
                            font-size: 16px;
                            color: #2c3e50;
                            margin-bottom: 4px;
                        }
                        .dealer-cnpj {
                            color: #6c757d;
                            font-size: 14px;
                            margin-bottom: 8px;
                        }
                        .dealer-metrics {
                            display: flex;
                            justify-content: space-between;
                            align-items: center;
                            margin-top: 8px;
                        }
                        .score-high { color: #dc3545; font-weight: 600; font-size: 16px; }
                        .score-medium { color: #fd7e14; font-weight: 600; font-size: 16px; }
                        .score-low { color: #28a745; font-weight: 600; font-size: 16px; }
                        .proposals-count { color: #495057; font-weight: 500; }
                        </style>
                    """, unsafe_allow_html=True)

                    # Debug: Mostrar colunas disponíveis
                    if len(df_dealers.columns) > 0:
                        st.expander("Debug: Colunas Disponíveis").write(f"Colunas: {list(df_dealers.columns)}")

                    # Criar cards para cada lojista
                    for idx, row in df_dealers.iterrows():
                        # Obter dados com fallbacks mais robustos (incluindo campos do JSON mockado)
                        nome = str(row.get('nome', row.get('nome_loja', row.get('name', row.get('Nome', 'Nome não informado')))))
                        cnpj = str(row.get('cnpj', row.get('CNPJ', 'CNPJ não informado')))
                        score = row.get('score_risco', row.get('score', 50))
                        propostas = row.get('num_propostas', row.get('total_propostas', row.get('propostas', 0)))

                        # Definir classe CSS do score
                        if score >= 70:
                            score_class = "score-high"
                        elif score >= 40:
                            score_class = "score-medium"
                        else:
                            score_class = "score-low"

                        # Container do card
                        with st.container():
                            col1, col2 = st.columns([4, 1])

                            with col1:
                                st.markdown(f"""
                                    <div class="dealer-card">
                                        <div class="dealer-name">{nome}</div>
                                        <div class="dealer-cnpj">CNPJ: {cnpj}</div>
                                        <div class="dealer-metrics">
                                            <span class="proposals-count">{propostas:,} propostas</span>
                                            <span class="{score_class}">Score: {score}</span>
                                        </div>
                                    </div>
                                """, unsafe_allow_html=True)

                            with col2:
                                st.markdown("<div style='margin-top: 20px;'>", unsafe_allow_html=True)
                                if st.button("Ver Dossiê", key=f"view_{idx}", use_container_width=True):
                                    st.session_state.selected_dealer = row.to_dict()
                                    st.rerun()
                                st.markdown("</div>", unsafe_allow_html=True)
                else:
                    st.warning("Nenhum lojista encontrado com os critérios de busca.")

        # SEÇÃO 3: DOSSIÊ DO LOJISTA (aparece quando lojista é selecionado)
        if 'selected_dealer' in st.session_state and st.session_state.selected_dealer:
            dealer = st.session_state.selected_dealer

            st.markdown("---")
            st.markdown("---")

            # IDENTIFICAÇÃO
            st.markdown("### 📋 Dossiê do Lojista")

            col_id1, col_id2 = st.columns([4, 1])
            with col_id1:
                nome = str(dealer.get('nome', dealer.get('nome_loja', dealer.get('name', dealer.get('Nome', 'Nome não informado')))))
                cnpj = str(dealer.get('cnpj', dealer.get('CNPJ', 'CNPJ não informado')))
                cidade = str(dealer.get('cidade', dealer.get('Cidade', 'Cidade não informada')))

                st.markdown(f"**Nome:** {nome}")
                st.markdown(f"**CNPJ:** {cnpj}")
                st.markdown(f"**Cidade/Estado:** {cidade}")

            with col_id2:
                if st.button("← Voltar para Lista Priorizada", key="back_to_list", use_container_width=True):
                    st.session_state.selected_dealer = None
                    st.rerun()

            st.divider()

            # 1. SCORE DE RISCO (Prioridade 1)
            st.markdown("#### 1. 🎯 Score de Risco")
            score = float(dealer.get('score_risco', dealer.get('Score', dealer.get('score', 50))))

            # Velocímetro com design limpo
            try:
                fig = create_clean_gauge(score, "Score de Risco", reference=50, max_value=100, height=300)
                st.plotly_chart(fig, use_container_width=True)
            except:
                # Fallback se a função não existir
                col_score1, col_score2, col_score3 = st.columns(3)
                with col_score2:
                    st.metric("Score de Risco", f"{score:.0f}")

            # Status visual
            if score >= 70:
                st.error(f"🚨 **ALTO RISCO** ({score:.0f})")
            elif score >= 40:
                st.warning(f"⚠️ **MÉDIO RISCO** ({score:.0f})")
            else:
                st.success(f"✅ **BAIXO RISCO** ({score:.0f})")

            st.divider()

            # 2. RAZÕES DO SCORE (Prioridade 2)
            st.markdown("#### 2. 📝 Razões do Score de Risco")

            if 'razoes_score' in dealer and dealer['razoes_score']:
                for reason in dealer['razoes_score']:
                    st.markdown(f"• {reason}")
            else:
                # Inferir razões baseadas nos dados disponíveis
                reasons = []
                if score >= 70:
                    if dealer.get('pct_proprietario_diferente', 0) > 30:
                        reasons.append(f"Alto percentual de propostas com proprietário diferente ({dealer.get('pct_proprietario_diferente', 0):.1f}%)")
                    if dealer.get('pct_clientes_baixo_credito', 0) > 40:
                        reasons.append(f"Alto percentual de clientes com baixo score de crédito ({dealer.get('pct_clientes_baixo_credito', 0):.1f}%)")
                    if dealer.get('num_propostas', 0) > 1000:
                        reasons.append(f"Alto volume de propostas ({dealer.get('num_propostas', 0):,})")
                elif score >= 40:
                    if dealer.get('pct_proprietario_diferente', 0) > 15:
                        reasons.append(f"Percentual moderado de propostas com proprietário diferente ({dealer.get('pct_proprietario_diferente', 0):.1f}%)")
                    if dealer.get('pct_clientes_baixo_credito', 0) > 20:
                        reasons.append(f"Percentual moderado de clientes com baixo score de crédito ({dealer.get('pct_clientes_baixo_credito', 0):.1f}%)")
                else:
                    reasons.append("Perfil de transações dentro dos parâmetros normais")
                    reasons.append("Baixo percentual de irregularidades identificadas")

                for reason in reasons:
                    st.markdown(f"• {reason}")

            st.divider()

            # 3. HISTÓRICO TEMPORAL (Prioridade 3)
            st.markdown("#### 3. 📈 Histórico Temporal de Propostas")

            if 'historico_propostas' in dealer and dealer['historico_propostas']:
                hist_data = dealer['historico_propostas']
                dates = [item['data'] for item in hist_data]
                quantities = [item['qtd'] for item in hist_data]

                try:
                    fig_hist = create_clean_line_chart(dates, quantities, "Propostas por Data", "Data", "Quantidade de Propostas", height=400)
                    st.plotly_chart(fig_hist, use_container_width=True)
                except:
                    # Fallback simples
                    st.line_chart({date: qty for date, qty in zip(dates, quantities)})
            else:
                st.info("Dados de histórico temporal não disponíveis no artefato atual")

            st.divider()

            # 4. PROPOSTAS (Prioridade 4)
            st.markdown("#### 4. 💰 Análise de Propostas")

            col_prop1, col_prop2 = st.columns(2)

            with col_prop1:
                st.markdown("**4a. Volumes e Valores**")
                num_propostas = int(dealer.get('num_propostas', dealer.get('total_propostas', 0)))
                valor_total = float(dealer.get('valor_total', dealer.get('valor_proposta', 0)))

                st.metric("Total de Propostas", f"{num_propostas:,}")
                st.metric("Valor Total", f"R$ {valor_total:,.2f}")

                pct_proprietario = float(dealer.get('pct_proprietario_diferente', 0))
                st.metric("% Propostas Proprietário ≠ Lojista", f"{pct_proprietario:.1f}%")

            with col_prop2:
                st.markdown("**4b. Dados Adicionais das Propostas**")
                if 'cidade_carro' in dealer:
                    st.markdown(f"**Cidade do Carro:** {dealer.get('cidade_carro', 'N/A')}")
                if 'cidade_favorecido' in dealer:
                    st.markdown(f"**Cidade do Favorecido:** {dealer.get('cidade_favorecido', 'N/A')}")
                if 'proprietario_e_loja' in dealer:
                    prop_loja = "Sim" if dealer.get('proprietario_e_loja') else "Não"
                    st.markdown(f"**Proprietário é a Loja:** {prop_loja}")
                else:
                    st.markdown("**Valor Médio por Proposta:** " + f"R$ {(valor_total/num_propostas if num_propostas > 0 else 0):,.2f}")

            st.divider()

            # 5. CLIENTES (Prioridade 5)
            st.markdown("#### 5. 👥 Análise de Clientes")
            pct_baixo_credito = float(dealer.get('pct_clientes_baixo_credito', 0))
            st.metric("% Clientes com Baixo Score de Crédito", f"{pct_baixo_credito:.1f}%")

            # Indicador visual
            if pct_baixo_credito > 40:
                st.error("🚨 Alto percentual de clientes com baixo score - atenção redobrada")
            elif pct_baixo_credito > 20:
                st.warning("⚠️ Percentual moderado de clientes com baixo score")
            else:
                st.success("✅ Baixo percentual de clientes com problemas creditícios")

            st.divider()

            # 6. DADOS CADASTRAIS (Prioridade 6)
            st.markdown("#### 6. 🏢 Dados Cadastrais")
            col_cad1, col_cad2 = st.columns(2)

            with col_cad1:
                cnae_desc = str(dealer.get('descricao_cnae', 'N/A'))
                idade_empresa = dealer.get('idade_empresa_anos', 'N/A')
                cnae_auto = "Sim" if dealer.get('cnae_venda_carros', False) else "Não"

                st.markdown(f"**CNAE Principal:** {cnae_desc}")
                st.markdown(f"**Idade da Empresa:** {idade_empresa} anos")
                st.markdown(f"**Setor Automotivo:** {cnae_auto}")

            with col_cad2:
                if 'cnae_principal' in dealer:
                    st.markdown(f"**Código CNAE:** {dealer['cnae_principal']}")
                st.markdown(f"**Cidade:** {cidade}")

            st.divider()

            # 7. PRESENÇA DIGITAL (Prioridade 7) - Buscar com GPT
            st.markdown("#### 7. 🌐 Presença Digital")

            with st.expander("Buscar Presença Digital (GPT)", expanded=False):
                if st.button("Buscar Dados Digitais", key="search_digital"):
                    with st.spinner("Buscando presença digital com GPT..."):
                        try:
                            # Inicializa serviço GPT
                            gpt_service = GPTSearchService()

                            nome = str(dealer.get('nome', dealer.get('nome_loja', dealer.get('name', dealer.get('Nome', 'Nome não informado')))))
                            cnpj = str(dealer.get('cnpj', dealer.get('CNPJ', 'CNPJ não informado')))

                            # Busca redes sociais
                            st.markdown("**Buscando Redes Sociais...**")
                            social_result = gpt_service.search_social_media(nome, cnpj)

                            if social_result.get('status') == 'success':
                                st.success("✅ Busca em redes sociais concluída!")

                                platforms = social_result.get('platforms', {})

                                col_social1, col_social2 = st.columns(2)

                                with col_social1:
                                    st.markdown("**Facebook**")
                                    if platforms.get('facebook', {}).get('exists'):
                                        fb = platforms['facebook']
                                        st.write(f"🔗 [Perfil]({fb.get('url')})")
                                        if fb.get('followers'):
                                            st.metric("Seguidores", fb.get('followers'))
                                        if fb.get('verified'):
                                            st.success("✅ Verificado")
                                    else:
                                        st.info("Não encontrado")

                                    st.markdown("**LinkedIn**")
                                    if platforms.get('linkedin', {}).get('exists'):
                                        li = platforms['linkedin']
                                        st.write(f"🔗 [Perfil]({li.get('url')})")
                                        if li.get('followers'):
                                            st.metric("Seguidores", li.get('followers'))
                                    else:
                                        st.info("Não encontrado")

                                with col_social2:
                                    st.markdown("**Instagram**")
                                    if platforms.get('instagram', {}).get('exists'):
                                        ig = platforms['instagram']
                                        st.write(f"🔗 [Perfil]({ig.get('url')})")
                                        if ig.get('followers'):
                                            st.metric("Seguidores", ig.get('followers'))
                                        if ig.get('verified'):
                                            st.success("✅ Verificado")
                                    else:
                                        st.info("Não encontrado")

                                    st.markdown("**Twitter/X**")
                                    if platforms.get('twitter', {}).get('exists'):
                                        tw = platforms['twitter']
                                        st.write(f"🔗 [Perfil]({tw.get('url')})")
                                        if tw.get('followers'):
                                            st.metric("Seguidores", tw.get('followers'))
                                    else:
                                        st.info("Não encontrado")

                                st.markdown(f"**Resumo:** {social_result.get('search_summary', 'N/A')}")
                                st.caption(f"Confiança: {social_result.get('confidence_level', 'N/A')} | Custo: {social_result.get('api_cost_estimate', 'N/A')}")

                            else:
                                st.error(f"❌ Erro na busca: {social_result.get('error', 'Erro desconhecido')}")

                            st.markdown("---")

                            # Busca Reclame Aqui
                            st.markdown("**Buscando no Reclame Aqui...**")
                            reclame_result = gpt_service.search_reclame_aqui(nome, cnpj)

                            if reclame_result.get('status') == 'success':
                                st.success("✅ Busca no Reclame Aqui concluída!")

                                if reclame_result.get('profile_exists'):
                                    profile = reclame_result.get('profile_data', {})

                                    st.write(f"🔗 [Perfil no Reclame Aqui]({profile.get('url', '#')})")

                                    col_ra1, col_ra2, col_ra3 = st.columns(3)

                                    with col_ra1:
                                        if profile.get('reputation_score'):
                                            st.metric("Nota Reputação", f"{profile.get('reputation_score')}/10")
                                        if profile.get('total_complaints'):
                                            st.metric("Reclamações", profile.get('total_complaints'))

                                    with col_ra2:
                                        if profile.get('response_rate'):
                                            st.metric("Taxa Resposta", f"{profile.get('response_rate')}%")
                                        if profile.get('avg_response_time'):
                                            st.metric("Tempo Médio", profile.get('avg_response_time'))

                                    with col_ra3:
                                        if profile.get('satisfaction_index'):
                                            st.metric("Satisfação", f"{profile.get('satisfaction_index')}%")
                                        if profile.get('would_recommend'):
                                            st.metric("Recomendaria", f"{profile.get('would_recommend')}%")

                                    if profile.get('main_complaint_types'):
                                        st.markdown(f"**Principais Reclamações:** {', '.join(profile.get('main_complaint_types'))}")

                                    if profile.get('cnpj_verified'):
                                        st.success("✅ CNPJ verificado no perfil")

                                else:
                                    st.info("❌ Empresa não encontrada no Reclame Aqui")

                                st.caption(f"Custo: {reclame_result.get('api_cost_estimate', 'N/A')}")

                            else:
                                st.error(f"❌ Erro na busca Reclame Aqui: {reclame_result.get('error', 'Erro desconhecido')}")

                        except Exception as e:
                            st.error(f"❌ Erro na integração GPT: {str(e)}")
                            st.info("Verifique se a API Key do OpenAI está configurada corretamente")

            col_dig1, col_dig2, col_dig3 = st.columns(3)

            with col_dig1:
                st.markdown("**Reclame Aqui**")
                if 'nota_reclameaqui' in dealer and dealer['nota_reclameaqui']:
                    st.metric("Nota", f"{dealer['nota_reclameaqui']}/10")
                else:
                    st.info("Dados não disponíveis")
                if 'qtd_reclamacoes' in dealer:
                    st.metric("Reclamações", dealer['qtd_reclamacoes'])

            with col_dig2:
                st.markdown("**Instagram**")
                if 'seguidores_instagram' in dealer:
                    st.metric("Seguidores", f"{dealer['seguidores_instagram']:,}")
                else:
                    st.info("Dados não disponíveis")
                if 'engajamento_instagram' in dealer:
                    st.metric("Engajamento", f"{dealer['engajamento_instagram']:.1f}%")

            with col_dig3:
                st.markdown("**Facebook/Google**")
                if 'seguidores_facebook' in dealer:
                    st.metric("Seguidores FB", f"{dealer['seguidores_facebook']:,}")
                else:
                    st.info("Dados não disponíveis")
                if 'avaliacao_google' in dealer:
                    st.metric("Avaliação Google", f"{dealer['avaliacao_google']:.1f}/5")

            st.divider()

            # 8. INDICADORES DE CRÉDITO (Prioridade 8)
            st.markdown("#### 8. 💳 Indicadores de Crédito")
            if 'score_credito_loja' in dealer and dealer['score_credito_loja']:
                score_credito = dealer['score_credito_loja']
                st.metric("Score de Crédito da Loja", score_credito)

                if score_credito >= 700:
                    st.success("✅ Excelente situação creditícia")
                elif score_credito >= 500:
                    st.warning("⚠️ Situação creditícia regular")
                else:
                    st.error("🚨 Situação creditícia preocupante")
            else:
                st.info("Dados de crédito não disponíveis")

            st.divider()

            # 9. MAPA (Prioridade 9)
            st.markdown("#### 9. 🗺️ Localização")

            with st.expander("Visualização Geográfica", expanded=False):
                st.info("🚧 Funcionalidade de mapa será implementada em versão futura")
                st.markdown("**Funcionalidades planejadas:**")
                st.markdown("• Localização do lojista")
                st.markdown("• Agregados de carros negociados")
                st.markdown("• Distribuição geográfica de clientes")

            # Placeholder para mapa
            st.markdown(f"**📍 Endereço:** {cidade}")

            st.divider()

            # 10. IMAGENS (Prioridade 10)
            st.markdown("#### 10. 📸 Imagens da Loja")

            with st.expander("Análise de Imagens com IA", expanded=False):
                st.info("🚧 Funcionalidade de imagens + IA será implementada em versão futura")
                st.markdown("**Funcionalidades planejadas:**")
                st.markdown("• Upload de imagens da loja")
                st.markdown("• Análise automática com IA")
                st.markdown("• Descrição e insights visuais")
                st.markdown("• Detecção de características relevantes")

            st.divider()

            # Botão final para voltar
            col_final1, col_final2, col_final3 = st.columns([1, 2, 1])
            with col_final2:
                if st.button("🔙 Voltar para Lista Priorizada", key="back_to_list_final", type="primary", use_container_width=True):
                    st.session_state.selected_dealer = None
                    st.rerun()

    with tab2:
        st.markdown("### Consulta de Proprietário de Veículo")
        st.markdown("Digite a placa do veículo para consultar dados do proprietário")

        # Input da placa
        col1, col2 = st.columns([3, 1])
        with col1:
            plate_input = st.text_input(
                "Placa do Veículo:",
                placeholder="ABC1234 ou ABC1A23",
                help="Digite a placa no formato antigo (ABC1234) ou Mercosul (ABC1A23)"
            )

        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            perform_search = st.button("Consultar Veículo", use_container_width=True, type="primary")

        # Área de resultados fora do botão para ocupar toda a largura
        if perform_search and plate_input:
            # Placeholder para status da consulta
            status_placeholder = st.empty()
            progress_bar = st.progress(0)

            status_placeholder.info("Iniciando consulta...")
            progress_bar.progress(10)

            vehicle_service = st.session_state.vehicle_owner_service

            # Verifica cache primeiro
            status_placeholder.info("Verificando cache...")
            progress_bar.progress(30)

            result = vehicle_service.lookup_vehicle_owner(plate_input)

            if result["source"] == "cache":
                status_placeholder.success("Dados encontrados no cache!")
                progress_bar.progress(100)
            elif result["success"]:
                status_placeholder.success("Consulta API concluída!")
                progress_bar.progress(100)
            else:
                status_placeholder.error("Erro na consulta")
                progress_bar.progress(100)

            # Remover indicators após 2 segundos
            import time
            time.sleep(1)
            status_placeholder.empty()
            progress_bar.empty()

            if result["success"]:
                st.success("Consulta realizada com sucesso!")

                # Fonte dos dados
                if result["source"] == "cache":
                    st.info(f"Dados obtidos do cache (atualizados em: {result.get('cached_at', '')[:10] if result.get('cached_at') else 'N/A'})")
                else:
                    st.info("Dados obtidos da API em tempo real")

                data = result["data"]

                # Container para resultados ocupando toda a largura
                st.markdown("## Resultados da Consulta")

                # PRIMEIRO: Informações do Proprietário (como solicitado)
                if data.get("owner_info"):
                    with st.expander("DADOS DO PROPRIETÁRIO", expanded=True):
                        display_detailed_data(data["owner_info"], "Proprietário Veículo")

                # SEGUNDO: Informações do Veículo
                if data.get("vehicle_info"):
                    with st.expander("DADOS DO VEÍCULO", expanded=True):
                        display_detailed_data(data["vehicle_info"], "Veículo")

                # TERCEIRO: Informações de Registro
                if data.get("registration_info"):
                    with st.expander("INFORMAÇÕES DE REGISTRO", expanded=False):
                        display_detailed_data(data["registration_info"], "Registro")

                # QUARTO: Restrições (se houver)
                if data.get("restrictions"):
                    with st.expander("RESTRIÇÕES E IMPEDIMENTOS", expanded=False):
                        display_detailed_data(data["restrictions"], "Restrições")

                # QUINTO: Dados técnicos (para debug)
                with st.expander("DADOS TÉCNICOS", expanded=False):
                    display_detailed_data(data.get("raw_data", {}), "Debug")

                # Botões de ação
                st.markdown("---")
                col1, col2, col3 = st.columns(3)

                with col1:
                    # Gerar relatório estruturado
                    vehicle_report = generate_vehicle_report(plate_input, result)
                    pdf_data = generate_pdf_report(vehicle_report, "Consulta de Veículo")
                    st.download_button(
                        label="Relatório PDF Completo",
                        data=pdf_data,
                        file_name=f"relatorio_veiculo_{plate_input}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        help="Baixa um relatório PDF estruturado com todos os dados da consulta"
                    )

                with col2:
                    # Dados brutos da API
                    if result.get("data", {}).get("raw_data"):
                        raw_data = result["data"]["raw_data"]
                        st.download_button(
                            label="Dados Brutos (API)",
                            data=json.dumps(raw_data, indent=2, ensure_ascii=False),
                            file_name=f"dados_brutos_{plate_input}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json",
                            use_container_width=True,
                            help="Baixa apenas a resposta bruta da API"
                        )

                with col3:
                    if st.button("Nova Consulta", use_container_width=True):
                        st.rerun()

            else:
                error_msg = result.get('error', 'Erro desconhecido')
                st.error(f"Erro na consulta: {error_msg}")

                # Diferentes tipos de erro com dicas específicas
                if result.get("source") == "validation":
                    st.info("**Dica:** Verifique se a placa está no formato correto (ABC1234 ou ABC1A23)")
                elif result.get("source") == "api_business_error":
                    if "QUANTIDADE DE CONSULTAS" in error_msg.upper():
                        st.warning("**Limite de consultas excedido** - O token da API atingiu o limite diário de consultas.")
                        st.info("**Solução:** Entre em contato com o administrador para renovar o token ou aguarde a renovação automática.")
                elif "timeout" in error_msg.lower():
                    st.info("**Timeout:** A API demorou mais que o esperado. Tente novamente em alguns minutos.")
                elif "connection" in error_msg.lower():
                    st.info("**Conexão:** Verifique sua conexão com a internet e tente novamente.")

                # Botão para baixar relatório de erro (para auditoria)
                st.markdown("---")
                col1, col2 = st.columns(2)
                with col1:
                    error_report = generate_vehicle_report(plate_input, result)
                    pdf_data = generate_pdf_report(error_report, "Consulta de Veículo")
                    st.download_button(
                        label="Relatório de Erro (PDF)",
                        data=pdf_data,
                        file_name=f"erro_veiculo_{plate_input}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        help="Baixa relatório com detalhes do erro para análise"
                    )
                with col2:
                    if st.button("Tentar Novamente", use_container_width=True):
                        st.rerun()

        elif perform_search:
            st.warning("Por favor, digite uma placa válida")

        # Estatísticas do cache
        st.markdown("---")
        with st.expander("Estatísticas do Cache de Veículos", expanded=False):
            vehicle_service = st.session_state.vehicle_owner_service
            cache_stats = vehicle_service.get_cache_stats()

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total de Entradas", cache_stats["total_entries"])
            with col2:
                st.metric("Entradas Válidas", cache_stats["valid_entries"])
            with col3:
                st.metric("Entradas Expiradas", cache_stats["expired_entries"])

            if cache_stats["expired_entries"] > 0:
                if st.button("Limpar Cache Expirado"):
                    removed = vehicle_service.clear_expired_cache()
                    st.success(f"{removed} entradas expiradas removidas do cache")
                    st.rerun()


if __name__ == "__main__":
    main()
