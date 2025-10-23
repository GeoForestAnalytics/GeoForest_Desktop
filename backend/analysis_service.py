# analysis_service.py
import firebase_admin
from firebase_admin import credentials, firestore
import pandas as pd

# Inicialize o Firebase Admin SDK
# Substitua 'caminho/para/seu/arquivo-de-chave.json' pelo nome do seu arquivo.
cred = credentials.Certificate('caminho/para/seu/arquivo-de-chave.json')
firebase_admin.initialize_app(cred)
db = firestore.client()

def fetch_and_analyze_costs(license_id: str):
    """
    Busca os dados do Firebase para uma licença específica e calcula os custos.
    """
    try:
        # 1. Buscar Diários de Campo
        diarios_ref = db.collection('clientes').document(license_id).collection('diarios_de_campo')
        diarios_docs = diarios_ref.stream()
        diarios_data = [doc.to_dict() for doc in diarios_docs]
        
        if not diarios_data:
            return {"error": "Nenhum diário de campo encontrado para esta licença."}
        
        diarios_df = pd.DataFrame(diarios_data)
        # Calcula o custo total por dia e por líder
        diarios_df['custo_total'] = pd.to_numeric(diarios_df['abastecimentoValor'], errors='coerce').fillna(0) + \
                                    pd.to_numeric(diarios_df['pedagioValor'], errors='coerce').fillna(0) + \
                                    pd.to_numeric(diarios_df['alimentacaoRefeicaoValor'], errors='coerce').fillna(0) + \
                                    pd.to_numeric(diarios_df['outrasDespesasValor'], errors='coerce').fillna(0)

        custos_por_dia_lider = diarios_df.groupby(['dataRelatorio', 'nomeLider'])['custo_total'].sum().reset_index()

        # 2. Buscar Coletas Concluídas (Parcelas)
        coletas_ref = db.collection('clientes').document(license_id).collection('dados_coleta')
        # Filtra por status 'concluida' ou 'exportada'
        coletas_docs = coletas_ref.where('status', 'in', ['concluida', 'exportada']).stream()
        coletas_data = [doc.to_dict() for doc in coletas_docs]
        
        if not coletas_data:
            return custos_por_dia_lider.to_dict(orient='records') # Retorna apenas os custos se não houver coletas

        coletas_df = pd.DataFrame(coletas_data)
        coletas_df['dataColeta'] = pd.to_datetime(coletas_df['dataColeta']).dt.strftime('%Y-%m-%d')
        
        coletas_por_dia_lider = coletas_df.groupby(['dataColeta', 'nomeLider']).size().reset_index(name='num_coletas')
        
        # 3. Juntar os dados e calcular o custo por coleta
        resultado_df = pd.merge(
            custos_por_dia_lider,
            coletas_por_dia_lider,
            left_on=['dataRelatorio', 'nomeLider'],
            right_on=['dataColeta', 'nomeLider'],
            how='left'
        )
        resultado_df['num_coletas'] = resultado_df['num_coletas'].fillna(0)
        resultado_df['custo_por_coleta'] = resultado_df.apply(
            lambda row: row['custo_total'] / row['num_coletas'] if row['num_coletas'] > 0 else 0,
            axis=1
        )

        # 4. Retornar como JSON
        return resultado_df.to_dict(orient='records')

    except Exception as e:
        print(f"Erro na análise: {e}")
        return {"error": str(e)}