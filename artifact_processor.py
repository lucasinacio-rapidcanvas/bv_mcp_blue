"""
Processador de artefatos para análise de dados de propostas do BV.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import io
import json
import logging
from dataclasses import dataclass


@dataclass
class ProposalAnalysis:
    """Resultado da análise de propostas."""
    total_proposals: int
    approved_proposals: int
    denied_proposals: int
    pending_proposals: int
    approval_rate: float
    average_amount: float
    total_amount: float
    risk_distribution: Dict[str, int]
    monthly_trends: pd.DataFrame
    top_dealers: pd.DataFrame
    risk_factors: List[str]
    recommendations: List[str]


class ArtifactProcessor:
    """Processador de artefatos da Rapid Canvas."""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def detect_file_type(self, df: pd.DataFrame) -> str:
        """
        Detecta o tipo de arquivo baseado nas colunas.

        Args:
            df: DataFrame para análise

        Returns:
            Tipo detectado: 'proposals', 'clients', 'dealers', 'unknown'
        """
        columns = [col.lower() for col in df.columns]

        # Padrões para identificar tipos de arquivo
        proposal_keywords = ['proposta', 'proposal', 'valor', 'amount', 'status', 'aprovad', 'negad']
        client_keywords = ['cliente', 'client', 'cpf', 'cnpj', 'nome', 'name', 'endereco']
        dealer_keywords = ['lojista', 'dealer', 'concessionaria', 'vendedor', 'seller']

        proposal_score = sum(1 for keyword in proposal_keywords if any(keyword in col for col in columns))
        client_score = sum(1 for keyword in client_keywords if any(keyword in col for col in columns))
        dealer_score = sum(1 for keyword in dealer_keywords if any(keyword in col for col in columns))

        if proposal_score >= 3:
            return 'proposals'
        elif client_score >= 3:
            return 'clients'
        elif dealer_score >= 2:
            return 'dealers'
        else:
            return 'unknown'

    def standardize_columns(self, df: pd.DataFrame, file_type: str) -> pd.DataFrame:
        """
        Padroniza nomes de colunas baseado no tipo de arquivo.

        Args:
            df: DataFrame original
            file_type: Tipo do arquivo detectado

        Returns:
            DataFrame com colunas padronizadas
        """
        df_copy = df.copy()

        if file_type == 'proposals':
            # Mapeamento de colunas para propostas
            column_mapping = {
                # Status
                'status': 'status',
                'situacao': 'status',
                'situation': 'status',
                # Valores
                'valor': 'amount',
                'amount': 'amount',
                'value': 'amount',
                'vlr_proposta': 'amount',
                'valor_proposta': 'amount',
                # Datas
                'data': 'date',
                'date': 'date',
                'data_proposta': 'date',
                'created_at': 'date',
                # Cliente
                'cliente': 'client_name',
                'client': 'client_name',
                'nome_cliente': 'client_name',
                'cpf': 'client_document',
                'cnpj': 'client_document',
                # Lojista
                'lojista': 'dealer_name',
                'dealer': 'dealer_name',
                'vendedor': 'dealer_name',
                'concessionaria': 'dealer_name'
            }

            # Aplicar mapeamento
            for old_col, new_col in column_mapping.items():
                matching_cols = [col for col in df_copy.columns
                               if old_col.lower() in col.lower()]
                if matching_cols:
                    df_copy = df_copy.rename(columns={matching_cols[0]: new_col})

        return df_copy

    def clean_and_validate_data(self, df: pd.DataFrame, file_type: str) -> pd.DataFrame:
        """
        Limpa e valida os dados.

        Args:
            df: DataFrame para limpeza
            file_type: Tipo do arquivo

        Returns:
            DataFrame limpo
        """
        df_clean = df.copy()

        if file_type == 'proposals':
            # Limpar valores monetários
            if 'amount' in df_clean.columns:
                # Remover caracteres não numéricos exceto vírgula e ponto
                df_clean['amount'] = df_clean['amount'].astype(str).str.replace(r'[^\d.,]', '', regex=True)
                # Converter vírgula para ponto
                df_clean['amount'] = df_clean['amount'].str.replace(',', '.')
                # Converter para float
                df_clean['amount'] = pd.to_numeric(df_clean['amount'], errors='coerce')

            # Padronizar status
            if 'status' in df_clean.columns:
                status_mapping = {
                    'aprovado': 'APROVADO',
                    'approved': 'APROVADO',
                    'aceito': 'APROVADO',
                    'negado': 'NEGADO',
                    'denied': 'NEGADO',
                    'rejeitado': 'NEGADO',
                    'pendente': 'PENDENTE',
                    'pending': 'PENDENTE',
                    'em_analise': 'PENDENTE',
                    'analise': 'PENDENTE'
                }

                df_clean['status'] = df_clean['status'].astype(str).str.lower()
                df_clean['status'] = df_clean['status'].map(status_mapping).fillna('OUTROS')

            # Converter datas
            if 'date' in df_clean.columns:
                df_clean['date'] = pd.to_datetime(df_clean['date'], errors='coerce')

        return df_clean

    def analyze_proposals(self, df: pd.DataFrame) -> ProposalAnalysis:
        """
        Analisa dados de propostas.

        Args:
            df: DataFrame com dados de propostas

        Returns:
            Análise completa das propostas
        """
        # Calcular métricas básicas
        total_proposals = len(df)

        if 'status' in df.columns:
            status_counts = df['status'].value_counts()
            approved_proposals = status_counts.get('APROVADO', 0)
            denied_proposals = status_counts.get('NEGADO', 0)
            pending_proposals = status_counts.get('PENDENTE', 0)
            approval_rate = (approved_proposals / total_proposals * 100) if total_proposals > 0 else 0
        else:
            approved_proposals = denied_proposals = pending_proposals = 0
            approval_rate = 0

        # Calcular valores
        if 'amount' in df.columns:
            valid_amounts = df['amount'].dropna()
            average_amount = valid_amounts.mean() if len(valid_amounts) > 0 else 0
            total_amount = valid_amounts.sum() if len(valid_amounts) > 0 else 0
        else:
            average_amount = total_amount = 0

        # Distribuição de risco (baseada em valores)
        risk_distribution = self._calculate_risk_distribution(df)

        # Tendências mensais
        monthly_trends = self._calculate_monthly_trends(df)

        # Top dealers
        top_dealers = self._calculate_top_dealers(df)

        # Fatores de risco
        risk_factors = self._identify_risk_factors(df)

        # Recomendações
        recommendations = self._generate_recommendations(df, approval_rate)

        return ProposalAnalysis(
            total_proposals=total_proposals,
            approved_proposals=approved_proposals,
            denied_proposals=denied_proposals,
            pending_proposals=pending_proposals,
            approval_rate=approval_rate,
            average_amount=average_amount,
            total_amount=total_amount,
            risk_distribution=risk_distribution,
            monthly_trends=monthly_trends,
            top_dealers=top_dealers,
            risk_factors=risk_factors,
            recommendations=recommendations
        )

    def _calculate_risk_distribution(self, df: pd.DataFrame) -> Dict[str, int]:
        """Calcula distribuição de risco baseada em valores."""
        if 'amount' not in df.columns:
            return {'Baixo': 0, 'Médio': 0, 'Alto': 0}

        valid_amounts = df['amount'].dropna()
        if len(valid_amounts) == 0:
            return {'Baixo': 0, 'Médio': 0, 'Alto': 0}

        # Definir faixas de risco baseadas em percentis
        low_threshold = valid_amounts.quantile(0.33)
        high_threshold = valid_amounts.quantile(0.67)

        low_risk = len(valid_amounts[valid_amounts <= low_threshold])
        medium_risk = len(valid_amounts[(valid_amounts > low_threshold) & (valid_amounts <= high_threshold)])
        high_risk = len(valid_amounts[valid_amounts > high_threshold])

        return {'Baixo': low_risk, 'Médio': medium_risk, 'Alto': high_risk}

    def _calculate_monthly_trends(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula tendências mensais."""
        if 'date' not in df.columns:
            return pd.DataFrame()

        df_with_date = df.dropna(subset=['date'])
        if len(df_with_date) == 0:
            return pd.DataFrame()

        # Agrupar por mês
        df_with_date['month'] = df_with_date['date'].dt.to_period('M')
        monthly_data = df_with_date.groupby('month').agg({
            'amount': ['count', 'sum', 'mean'] if 'amount' in df.columns else 'count',
            'status': lambda x: (x == 'APROVADO').sum() if 'status' in df.columns else 0
        }).reset_index()

        return monthly_data

    def _calculate_top_dealers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calcula top dealers por volume."""
        if 'dealer_name' not in df.columns:
            return pd.DataFrame()

        dealer_stats = df.groupby('dealer_name').agg({
            'amount': ['count', 'sum', 'mean'] if 'amount' in df.columns else 'count',
            'status': lambda x: (x == 'APROVADO').sum() / len(x) * 100 if 'status' in df.columns else 0
        }).reset_index()

        if 'amount' in df.columns:
            dealer_stats = dealer_stats.sort_values(('amount', 'sum'), ascending=False)

        return dealer_stats.head(10)

    def _identify_risk_factors(self, df: pd.DataFrame) -> List[str]:
        """Identifica fatores de risco nos dados."""
        risk_factors = []

        if 'status' in df.columns:
            denial_rate = (df['status'] == 'NEGADO').sum() / len(df) * 100
            if denial_rate > 30:
                risk_factors.append(f"Alta taxa de negação: {denial_rate:.1f}%")

        if 'amount' in df.columns:
            valid_amounts = df['amount'].dropna()
            if len(valid_amounts) > 0:
                high_value_proposals = (valid_amounts > valid_amounts.quantile(0.95)).sum()
                if high_value_proposals > len(valid_amounts) * 0.1:
                    risk_factors.append("Alto volume de propostas de valor elevado")

        # Verificar concentração de dealers
        if 'dealer_name' in df.columns:
            dealer_counts = df['dealer_name'].value_counts()
            top_dealer_percentage = dealer_counts.iloc[0] / len(df) * 100 if len(dealer_counts) > 0 else 0
            if top_dealer_percentage > 40:
                risk_factors.append(f"Concentração alta em um dealer: {top_dealer_percentage:.1f}%")

        return risk_factors

    def _generate_recommendations(self, df: pd.DataFrame, approval_rate: float) -> List[str]:
        """Gera recomendações baseadas na análise."""
        recommendations = []

        if approval_rate < 60:
            recommendations.append("Revisar critérios de aprovação - taxa muito baixa")
        elif approval_rate > 90:
            recommendations.append("Verificar se os critérios estão adequados - taxa muito alta")

        if 'amount' in df.columns:
            valid_amounts = df['amount'].dropna()
            if len(valid_amounts) > 0:
                if valid_amounts.std() > valid_amounts.mean():
                    recommendations.append("Alta variabilidade nos valores - considerar segmentação")

        if 'dealer_name' in df.columns:
            unique_dealers = df['dealer_name'].nunique()
            if unique_dealers < 5:
                recommendations.append("Expandir rede de dealers para reduzir concentração")

        return recommendations

    def process_artifact_data(self, file_content: bytes, filename: str) -> Dict[str, Any]:
        """
        Processa dados de um artefato.

        Args:
            file_content: Conteúdo do arquivo em bytes
            filename: Nome do arquivo

        Returns:
            Resultado do processamento
        """
        try:
            # Determinar tipo de arquivo e carregar
            if filename.endswith('.csv'):
                df = pd.read_csv(io.BytesIO(file_content))
            elif filename.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(io.BytesIO(file_content))
            else:
                return {'error': 'Formato de arquivo não suportado'}

            # Detectar tipo de dados
            file_type = self.detect_file_type(df)

            # Padronizar colunas
            df_standardized = self.standardize_columns(df, file_type)

            # Limpar dados
            df_clean = self.clean_and_validate_data(df_standardized, file_type)

            result = {
                'filename': filename,
                'file_type': file_type,
                'original_shape': df.shape,
                'clean_shape': df_clean.shape,
                'columns': list(df_clean.columns),
                'data_preview': df_clean.head(5).to_dict('records'),
                'summary_stats': {}
            }

            # Análise específica por tipo
            if file_type == 'proposals':
                analysis = self.analyze_proposals(df_clean)
                result['analysis'] = analysis
                result['summary_stats'] = {
                    'total_proposals': analysis.total_proposals,
                    'approval_rate': analysis.approval_rate,
                    'average_amount': analysis.average_amount,
                    'total_amount': analysis.total_amount
                }

            return result

        except Exception as e:
            self.logger.error(f"Erro ao processar arquivo {filename}: {str(e)}")
            return {'error': f'Erro ao processar arquivo: {str(e)}'}

    def generate_consolidated_report(self, processed_files: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Gera relatório consolidado de múltiplos arquivos.

        Args:
            processed_files: Lista de arquivos processados

        Returns:
            Relatório consolidado
        """
        proposal_files = [f for f in processed_files if f.get('file_type') == 'proposals']

        if not proposal_files:
            return {'error': 'Nenhum arquivo de propostas encontrado'}

        # Consolidar métricas
        total_proposals = sum(f.get('analysis', {}).total_proposals or 0 for f in proposal_files)
        total_approved = sum(f.get('analysis', {}).approved_proposals or 0 for f in proposal_files)
        total_amount = sum(f.get('analysis', {}).total_amount or 0 for f in proposal_files)

        overall_approval_rate = (total_approved / total_proposals * 100) if total_proposals > 0 else 0

        # Consolidar fatores de risco
        all_risk_factors = []
        for f in proposal_files:
            if f.get('analysis'):
                all_risk_factors.extend(f['analysis'].risk_factors)

        # Recomendações consolidadas
        consolidated_recommendations = [
            "Implementar monitoramento contínuo de métricas",
            "Revisar periodicamente critérios de aprovação",
            "Manter diversificação da rede de dealers"
        ]

        return {
            'files_analyzed': len(proposal_files),
            'total_proposals': total_proposals,
            'total_approved': total_approved,
            'overall_approval_rate': overall_approval_rate,
            'total_amount': total_amount,
            'risk_factors': list(set(all_risk_factors)),
            'recommendations': consolidated_recommendations,
            'generated_at': datetime.now().isoformat()
        }