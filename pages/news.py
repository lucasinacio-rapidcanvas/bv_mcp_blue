import streamlit as st
import sys
import os

# Adicionar o diretório pai ao path para importar o serviço
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_news_service import GoogleNewsService

st.set_page_config(
    page_title="Notícias de Fraudes - BV",
    layout="wide"
)

# CSS customizado
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    :root {
        --bv-blue-primary: #3B4FFF;
        --bv-blue-secondary: #2E3A8C;
        --bv-cyan: #00D4FF;
        --bv-black: #000000;
        --bv-white: #FFFFFF;
        --bv-gray-light: #F8F9FA;
        --bv-gray-medium: #E9ECEF;
    }

    /* Reset e configuração global */
    .main > div {
        padding-top: 0rem !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
        background-color: #f8f9fa !important;
    }

    /* Streamlit main container */
    .stApp {
        background-color: #f8f9fa;
    }

    .main .block-container {
        background-color: #f8f9fa;
        padding-top: 1rem;
    }

    /* Header */
    .bv-header {
        background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-blue-secondary) 100%);
        color: var(--bv-white);
        padding: 2rem 0;
        margin: -1rem -1rem 2rem -1rem;
        text-align: center;
        box-shadow: 0 4px 20px rgba(59, 79, 255, 0.3);
        position: relative;
        overflow: hidden;
    }

    .bv-header::after {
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

    .bv-header h1 {
        font-family: 'Inter', sans-serif;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        color: var(--bv-white);
        letter-spacing: -0.5px;
        position: relative;
        z-index: 1;
    }

    .bv-header .subtitle {
        font-size: 1.1rem;
        font-weight: 400;
        margin-top: 0.5rem;
        opacity: 0.9;
        color: var(--bv-white);
        position: relative;
        z-index: 1;
    }

    .bv-header .badge {
        display: inline-block;
        background: var(--bv-cyan);
        color: var(--bv-white);
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-top: 1rem;
        position: relative;
        z-index: 1;
    }

    /* Search Section */
    .search-section {
        background: linear-gradient(135deg, var(--bv-gray-light) 0%, var(--bv-gray-medium) 100%);
        padding: 2rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        border: 1px solid var(--bv-blue-primary);
        box-shadow: 0 2px 10px rgba(59, 79, 255, 0.05);
    }

    .search-section h3 {
        color: var(--bv-blue-secondary);
        font-weight: 600;
        margin-bottom: 0.5rem;
        font-family: 'Inter', sans-serif;
    }

    /* News Cards */
    .news-card {
        background: var(--bv-white);
        border: 1px solid var(--bv-gray-medium);
        border-radius: 16px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 2px 12px rgba(59, 79, 255, 0.08);
        transition: all 0.3s ease;
        font-family: 'Inter', sans-serif;
        border-left: 4px solid var(--bv-blue-primary);
    }

    .news-card:hover {
        box-shadow: 0 8px 25px rgba(59, 79, 255, 0.15);
        transform: translateY(-2px);
        border-left-color: var(--bv-cyan);
    }

    .news-title {
        font-size: 1.2rem;
        font-weight: 600;
        color: var(--bv-blue-primary);
        margin-bottom: 0.8rem;
        line-height: 1.4;
        font-family: 'Inter', sans-serif;
    }

    .news-summary {
        color: #4a5568;
        font-size: 0.95rem;
        margin-bottom: 1rem;
        line-height: 1.6;
    }

    .news-meta {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.85rem;
        color: #718096;
        margin-bottom: 1rem;
        font-weight: 500;
    }

    .news-link {
        display: inline-block;
        background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-cyan) 100%);
        color: var(--bv-white) !important;
        padding: 0.6rem 1.2rem;
        border-radius: 8px;
        text-decoration: none;
        font-size: 0.9rem;
        font-weight: 500;
        transition: all 0.3s ease;
        font-family: 'Inter', sans-serif;
        box-shadow: 0 2px 8px rgba(59, 79, 255, 0.3);
    }

    .news-link:hover {
        background: linear-gradient(135deg, var(--bv-cyan) 0%, var(--bv-blue-primary) 100%);
        text-decoration: none;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(0, 212, 255, 0.4);
    }

    /* Alert Box */
    .alert-box {
        background: linear-gradient(135deg, #fff3cd 0%, #fef7e0 100%);
        border: 1px solid #FF8D00;
        border-radius: 12px;
        padding: 1.2rem;
        margin: 1rem 0;
    }

    .alert-text {
        color: #b45309;
        font-size: 0.9rem;
        margin: 0;
        line-height: 1.5;
    }

    /* Footer */
    .bv-footer {
        background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-blue-secondary) 100%);
        color: var(--bv-white);
        padding: 2rem 0;
        margin: 3rem -1rem -1rem -1rem;
        text-align: center;
        box-shadow: 0 -4px 20px rgba(59, 79, 255, 0.3);
        position: relative;
    }

    .bv-footer::after {
        content: '';
        position: absolute;
        bottom: 0;
        left: 0;
        width: 100%;
        height: 4px;
        background: linear-gradient(90deg, var(--bv-cyan) 0%, var(--bv-blue-primary) 100%);
    }

    .bv-footer .footer-content {
        max-width: 800px;
        margin: 0 auto;
        padding: 0 1rem;
    }

    .bv-footer h3 {
        color: var(--bv-white);
        font-weight: 600;
        margin-bottom: 1rem;
        font-family: 'Inter', sans-serif;
    }

    .bv-footer p {
        color: rgba(255, 255, 255, 0.9);
        font-size: 0.95rem;
        line-height: 1.6;
        margin-bottom: 0.5rem;
    }

    .bv-footer .highlight {
        color: var(--bv-cyan);
        font-weight: 600;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-cyan) 100%) !important;
        color: var(--bv-white) !important;
        border: none !important;
        border-radius: 25px !important;
        font-weight: 600 !important;
        font-family: 'Inter', sans-serif !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 12px rgba(59, 79, 255, 0.3) !important;
        padding: 0.75rem 2rem !important;
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, var(--bv-cyan) 0%, var(--bv-blue-primary) 100%) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 16px rgba(59, 79, 255, 0.4) !important;
    }

    /* Success Messages */
    .success-badge {
        background: #015413;
        color: white;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }

    /* Responsive */
    @media (max-width: 768px) {
        .bv-header h1 {
            font-size: 2rem;
        }

        .bv-header .subtitle {
            font-size: 1rem;
        }

        .news-card {
            padding: 1rem;
        }

        .search-section {
            padding: 1.5rem;
        }
    }
    </style>
""", unsafe_allow_html=True)

# Sidebar com logo e navegação
with st.sidebar:
 
    # Tentar carregar logo, com fallback
    try:
        st.image("logo_bv.png", width=120)
    except:
        # Fallback caso não encontre a imagem
        st.markdown("""
        <div style='text-align: center; padding: 1rem; background: linear-gradient(135deg, var(--bv-blue-primary) 0%, var(--bv-cyan) 100%); border-radius: 10px; margin-bottom: 1rem; box-shadow: 0 4px 12px rgba(59, 79, 255, 0.3);'>
            <span style='font-size: 2.5rem; font-weight: 900; color: white; text-shadow: 0 2px 4px rgba(0,0,0,0.3);'>BV</span>
            <div style='font-size: 0.8rem; color: white; margin-top: 0.5rem; opacity: 0.9; font-weight: 500;'>Sistema de Verificação</div>
        </div>
        """, unsafe_allow_html=True)

    
# Header
st.markdown("""
    <div class="bv-header">
        <h1>Central de Notícias</h1>
        <div class="subtitle">Monitoramento de informações sobre Fraudes em Financiamento de Veículos</div>
    </div>
""", unsafe_allow_html=True)

# Seção de busca


col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    search_term = st.text_input(
        "Termo de busca específico (opcional):",
        placeholder="Ex: fraudes financiamento São Paulo",
        help="Deixe vazio para usar termos padrão sobre fraudes em veículos"
    )

with col2:
    period_option = st.selectbox(
        "Período:",
        ["Últimos 7 dias", "Último mês", "Últimos 2 meses", "Últimos 3 meses"],
        index=1
    )

with col3:
    max_results = st.number_input(
        "Máximo de notícias:",
        min_value=5,
        max_value=50,
        value=15,
        step=5
    )

# Mapear opções para dias
period_mapping = {
    "Últimos 7 dias": 7,
    "Último mês": 30,
    "Últimos 2 meses": 60,
    "Últimos 3 meses": 90
}

days_back = period_mapping[period_option]

# Botões de ação
col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])

search_clicked = col_btn1.button("Buscar Notícias", type="primary", use_container_width=True)
alert_clicked = col_btn2.button("Alertas Recentes", type="secondary", use_container_width=True)


# Inicializar o serviço
news_service = GoogleNewsService()

# Sempre carregar notícias frescas quando acessar a página
# Força atualização a cada acesso da página
st.session_state.auto_load_news = True


# Processamento das buscas (automático ou manual)
if search_clicked or alert_clicked or st.session_state.auto_load_news:
    # Mensagem diferente para carregamento automático
    if st.session_state.auto_load_news and not search_clicked and not alert_clicked:
        spinner_message = "Carregando notícias atualizadas sobre fraudes em financiamento..."
    else:
        spinner_message = "Buscando notícias... Isso pode levar alguns segundos."

    with st.spinner(spinner_message):
        try:
            if alert_clicked:
                st.markdown("### Alertas Recentes sobre Fraudes")
                news_list = news_service.get_recent_fraud_alerts(days_back=7)
            elif search_clicked and search_term.strip():
                st.markdown(f"### Resultados para: '{search_term}'")
                news_list = news_service.search_custom_term(search_term, days_back, max_results)
            else:
                # Carregar notícias fixas sobre os tópicos específicos (automático ou busca padrão)
                # Usar período fixo de 30 dias e 15 resultados para carregamento automático
                fixed_days = 30
                fixed_results = 15
                news_list = news_service.search_fraud_news(days_back=fixed_days, max_results=fixed_results)

            # Exibir resultados com título e contador na mesma linha
            if news_list:
                col_title, col_count = st.columns([3, 1])

                with col_title:
                    st.markdown("### Notícias sobre Fraudes em Financiamento de Veículos")

                with col_count:
                    if st.session_state.auto_load_news:
                        st.markdown(f"**{len(news_list)} notícias** (último mês)")
                    else:
                        st.markdown(f"**{len(news_list)} notícias** ({period_option.lower()})")

                # Formatar notícias para exibição
                formatted_news = news_service.format_news_for_display(news_list)

                for i, news in enumerate(formatted_news, 1):
                    # Determinar se o link está disponível
                    link_html = f'<a href="{news["link"]}" target="_blank" class="news-link">Ler notícia completa</a>' if news.get('is_valid_link', True) else '<span class="news-link" style="background: #ccc; cursor: not-allowed;">Link indisponível</span>'

                    st.markdown(f"""
                        <div class="news-card">
                            <div class="news-title">{i}. {news['title']}</div>
                            <div class="news-meta">
                                <span>{news['date']}</span>
                                <span>{news['source']}</span>
                            </div>
                            <div class="news-summary">{news['summary']}</div>
                            {link_html}
                        </div>
                    """, unsafe_allow_html=True)

            else:
                st.warning(f"""
                    Nenhuma notícia encontrada para os critérios selecionados.

                    **Sugestões:**
                    • Tente aumentar o período de busca
                    • Use termos mais específicos ou mais gerais
                    • Verifique se há notícias recentes sobre o tema
                """)

        except Exception as e:
            st.error(f"""
                Erro ao buscar notícias: {str(e)}

                **Possíveis causas:**
                • Problema de conectividade
                • Limite de requisições atingido
                • Erro no serviço do Google News

                Tente novamente em alguns minutos.
            """)

# Footer
st.markdown("""
    <div class="bv-footer">
        <div class="footer-content">
            <p>
                <strong>Desenvolvido para análise de risco e prevenção de fraudes em concessionárias e lojistas.</strong>
            </p>
            <p style="margin-top: 1.5rem; font-size: 0.85rem; opacity: 0.8;">
                © 2025 Banco BV. Todos os direitos reservados.
            </p>
        </div>
    </div>
""", unsafe_allow_html=True)
