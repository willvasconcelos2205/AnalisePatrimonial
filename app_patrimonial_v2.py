import pandas as pd
import streamlit as st
import numpy as np
import os
import io
import re
import traceback

# Imports para geração de PDF com ReportLab
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- TENTA REGISTRAR FONTE ARIA ---
try:
    # Assumindo que 'arial.ttf' e 'arialbd.ttf' estão na mesma pasta do script
    pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
    pdfmetrics.registerFont(TTFont('Arial-Bold', 'arialbd.ttf'))
    FONTE_PADRAO_PDF = 'Arial'
except Exception:
    FONTE_PADRAO_PDF = 'Helvetica'  # Fallback
# -----------------------------------------------------------------------------

# Constante da coluna numérica limpa
COLUNA_VALOR_NUMERICO = "Valor_Numerico_Limpo"


# =========================================================================
# --- FUNÇÃO DE LIMPEZA DE DADOS (TRATAMENTO COMPLETO) ---
# =========================================================================
@st.cache_data(show_spinner="Limpando e tratando dados de valor...")
def limpar_valor_coluna(df, coluna_original, coluna_destino):
    """
    Remove caracteres não numéricos, trata separadores BR (vírgula como decimal)
    e cria a nova coluna float COLUNA_VALOR_NUMERICO.
    """
    if coluna_original not in df.columns:
        return pd.DataFrame()

    def limpar_valor_unitario(valor):
        if pd.isna(valor) or valor in (None, ''):
            return np.nan
        try:
            valor_str = str(valor).strip()

            # 1. Remove tudo que não for dígito, ponto ou vírgula
            valor_str = re.sub(r'[^\d\.\,]', '', valor_str)

            # 2. Lógica para tratar separadores de milhar e decimal (padrão BR)
            if valor_str.count(',') == 1 and valor_str.count('.') >= 1:
                if valor_str.rfind(',') > valor_str.rfind('.'):
                    valor_str = valor_str.replace('.', '').replace(',', '.')
                else:
                    valor_str = valor_str.replace(',', '')
            elif valor_str.count(',') >= 1 and valor_str.count('.') == 0:
                if valor_str.count(',') > 1:
                    # Se houver mais de uma vírgula, a última é o separador decimal
                    last_comma_index = valor_str.rfind(',')
                    valor_str = valor_str[:last_comma_index].replace(',', '') + '.' + valor_str[last_comma_index + 1:]
                else:
                    valor_str = valor_str.replace(',', '.')
            elif valor_str.count('.') > 1:
                valor_str = valor_str.replace('.', '')

            return float(valor_str)
        except Exception:
            return np.nan

    # CRIAÇÃO DA NOVA COLUNA NUMÉRICA
    df[coluna_destino] = df[coluna_original].apply(limpar_valor_unitario)

    # Remove linhas onde a limpeza resultou em NaN
    df = df.dropna(subset=[coluna_destino]).reset_index(drop=True)

    return df


# =========================================================================
# --- CONFIGURAÇÃO INICIAL E UPLOAD ---
# =========================================================================
st.set_page_config(layout="wide")
st.title("🛡️ RELATÓRIO EXECUTIVO DE INCONSISTÊNCIAS PATRIMONIAIS")
st.markdown("#### Foco em Erros Lógicos e Outliers Extremos, com Filtro Contábil")
st.markdown("---")

uploaded_file = st.file_uploader(
    "Carregue seu arquivo de dados (Excel ou CSV - O valor será limpo automaticamente)",
    type=["xlsx", "csv"]
)

if uploaded_file is not None:

    file_extension = os.path.splitext(uploaded_file.name)[1].lower()
    df_bruto = None

    # 1. Leitura do arquivo
    try:
        if file_extension == '.xlsx':
            df_bruto = pd.read_excel(uploaded_file, sheet_name=0)

        elif file_extension == '.csv':
            uploaded_file.seek(0)
            csv_string = uploaded_file.read().decode('utf-8')
            # Tentativa com separador padrão (;)
            df_bruto = pd.read_csv(io.StringIO(csv_string), sep=';')

    except Exception as e:
        st.error(f"Erro ao ler o arquivo. Verifique o formato ou o separador CSV. Detalhe: {e}")
        st.stop()

    st.success(f"Arquivo carregado com sucesso! Total de itens brutos: **{len(df_bruto)}**")

    # --- 2. Mapeamento das Colunas Chave ---

    colunas_disponiveis = list(df_bruto.columns)

    st.markdown("#### 2. Mapeamento das Colunas Chave e Filtros")

    # 0. Coluna Valor
    st.markdown("0. Coluna **Valor de Aquisição/Patrimonial**\n(Com símbolos R$/vírgulas):")
    coluna_valor_original = st.selectbox(
        "__valor__",
        options=colunas_disponiveis,
        index=0 if colunas_disponiveis else None,
        label_visibility="collapsed"
    )

    # 1. Coluna Base
    st.markdown("1. Coluna **BASE para CÁLCULO da Média**\n(Categoria/Tipo de Item):")
    coluna_base_calculo = st.selectbox(
        "__base__",
        options=colunas_disponiveis,
        index=0 if colunas_disponiveis else None,
        label_visibility="collapsed"
    )

    # 2. Coluna ID
    st.markdown("2. Coluna de **ID/Patrimônio (ID_Chapa)** (Chave Primária):")
    coluna_id = st.selectbox(
        "__id__",
        options=colunas_disponiveis,
        index=0 if colunas_disponiveis else None,
        label_visibility="collapsed"
    )

    # 3. Coluna Descrição
    st.markdown("3. Coluna de **Descrição** (Para exibição):")
    coluna_descricao = st.selectbox(
        "__descricao__",
        options=colunas_disponiveis,
        index=0 if colunas_disponiveis else None,
        label_visibility="collapsed"
    )

    # 4. Coluna Localização
    st.markdown("4. Coluna de **Localização (UGE)**\n(Para agrupamento no PDF):")
    coluna_localizacao = st.selectbox(
        "__localizacao__",
        options=colunas_disponiveis,
        index=0 if colunas_disponiveis else None,
        label_visibility="collapsed"
    )

    # 5. Coluna Conta Contábil
    st.markdown("5. Coluna de **Conta Contábil (Contábil)**\n(Para filtro e relatório):")
    coluna_conta_contabil = st.selectbox(
        "__conta_contabil__",
        options=colunas_disponiveis,
        index=0 if colunas_disponiveis else None,
        label_visibility="collapsed"
    )

    # =========================================================================
    # --- 1.1 LIMPEZA E CRIAÇÃO DA NOVA COLUNA NUMÉRICA ---
    # =========================================================================
    st.info(f"Preparando dados: Criando coluna '{COLUNA_VALOR_NUMERICO}'...")
    df_limpo = limpar_valor_coluna(df_bruto.copy(), coluna_valor_original, COLUNA_VALOR_NUMERICO)

    if df_limpo.empty or COLUNA_VALOR_NUMERICO not in df_limpo.columns:
        st.error("Erro na preparação de dados: O conjunto de dados ficou vazio ou a coluna de valor não foi criada.")
        st.stop()

    itens_validos = len(df_limpo)
    st.success(f"Coluna de valor limpa com sucesso. **{itens_validos}** itens com valores numéricos válidos.")

    # =========================================================================
    # --- 2.1 FILTRO DE CONTA CONTÁBIL ---
    # =========================================================================

    contas_unicas = df_limpo[coluna_conta_contabil].astype(str).unique()

    contas_selecionadas = st.multiselect(
        "**APLICAR FILTRO:** Selecione as Contas Contábeis que devem ser INCLUÍDAS na análise:",
        options=sorted(contas_unicas),
        default=list(contas_unicas)
    )

    if not contas_selecionadas:
        st.warning("Selecione pelo menos uma Conta Contábil para iniciar a análise.")
        st.stop()

    df_filtrado_contabil = df_limpo[df_limpo[coluna_conta_contabil].astype(str).isin(contas_selecionadas)].copy()

    if df_filtrado_contabil.empty:
        st.warning("O conjunto de dados ficou vazio após a aplicação do filtro de Conta Contábil.")
        st.stop()

    st.info(f"Análise será executada com **{len(df_filtrado_contabil)}** itens após o filtro contábil.")

    # Parâmetro de Sensibilidade (Mantido, mas sem uso direto na sinalização final sem a coluna Causa)
    contaminacao = st.slider(
        "Percentual de Anomalias Estatísticas Estimadas",
        min_value=0.001, max_value=0.10, value=0.01, step=0.001,
        format='%.3f'
    )

    if st.button("GERAR RELATÓRIO EXECUTIVO", type="primary"):

        st.info("Iniciando análise estatística...")

        # =========================================================================
        # --- 3. CÁLCULOS E SINALIZAÇÃO LÓGICA (Mantida para o filtro de alto risco) ---
        # =========================================================================

        # 1. Pré-Cálculos
        df_filtrado_contabil['Media_Categoria'] = df_filtrado_contabil.groupby(coluna_base_calculo)[
            COLUNA_VALOR_NUMERICO].transform('mean')
        df_filtrado_contabil['Desvio_Padrao_Categoria'] = df_filtrado_contabil.groupby(coluna_base_calculo)[
            COLUNA_VALOR_NUMERICO].transform('std')

        # 2. Fator de Diferença (Trata Divisão por Média = 0)
        df_filtrado_contabil['Fator_Diferenca'] = np.where(
            df_filtrado_contabil['Media_Categoria'] == 0,
            np.nan,
            df_filtrado_contabil[COLUNA_VALOR_NUMERICO] / df_filtrado_contabil['Media_Categoria']
        )

        # 3. Z-Score (Trata Divisão por Desvio Padrão = 0)
        df_filtrado_contabil['Z_Score'] = np.where(
            df_filtrado_contabil['Desvio_Padrao_Categoria'] == 0,
            np.where(df_filtrado_contabil[COLUNA_VALOR_NUMERICO] == df_filtrado_contabil['Media_Categoria'], 0, np.nan),
            (df_filtrado_contabil[COLUNA_VALOR_NUMERICO] - df_filtrado_contabil['Media_Categoria']) /
            df_filtrado_contabil['Desvio_Padrao_Categoria']
        )


        def checa_erro_escala(fator, media_zero):
            if media_zero and not pd.isna(fator):
                return "⚠️ ERRO DE ESCALA: Média do Grupo é R$ 0,00."

            if pd.isna(fator):
                return "OK"

            elif fator >= 10:
                return f"⚠️ ERRO DE ESCALA: {fator:.0f}x MAIOR que a média."
            elif fator <= 0.1 and fator > 0:
                return f"⚠️ ERRO DE ESCALA: {1 / fator:.0f}x MENOR que a média."
            else:
                return "OK"


        # Prepara a flag para média zero
        media_zero = df_filtrado_contabil['Media_Categoria'] == 0
        df_filtrado_contabil['Sinalizacao_Escala'] = df_filtrado_contabil.apply(
            lambda row: checa_erro_escala(row['Fator_Diferenca'], row['Media_Categoria'] == 0), axis=1
        )

        df_filtrado_contabil['Sinalizacao_Z_Score'] = np.where(
            np.abs(df_filtrado_contabil['Z_Score'].fillna(0)) >= 5,
            f"🚨 OUTLIER EXTREMO: {np.abs(df_filtrado_contabil['Z_Score'].fillna(0)).round(1)} DP de distância.",
            "OK"
        )

        # =========================================================================
        # --- 4. GERAÇÃO DO RELATÓRIO EXECUTIVO CONSOLIDADO ---
        # =========================================================================

        # Filtra apenas itens de alto risco
        df_consolidado = df_filtrado_contabil[
            (df_filtrado_contabil['Sinalizacao_Escala'].str.contains("ERRO DE ESCALA", na=False)) |
            (df_filtrado_contabil['Sinalizacao_Z_Score'] != "OK")
            ].copy()

        # Remove casos triviais (R$0,00 onde a média é R$0,00)
        df_consolidado = df_consolidado[
            ~((df_consolidado['Sinalizacao_Escala'].str.contains("Média do Grupo Zero", na=False)) & (
                        df_consolidado[COLUNA_VALOR_NUMERICO] == 0))
        ]

        # Removendo coluna 'Causa_Inconsistencia' do processamento final

        if df_consolidado.empty:
            st.balloons()
            st.success("🎉 Não foram encontradas inconsistências gritantes de valor no seu patrimônio após os filtros!")
            st.stop()

        # --- 4.1. Seleção e Renomeação de Colunas Finais (6 Colunas) ---

        required_cols = [
            coluna_id,
            coluna_descricao,
            coluna_localizacao,
            coluna_conta_contabil,
            COLUNA_VALOR_NUMERICO,
            'Media_Categoria',
        ]

        df_final = df_consolidado[required_cols].copy()

        # >>>>> RÓTULOS ATUALIZADOS <<<<<
        df_final.columns = [
            'ID_Chapa',
            'Descrição',
            'UGE',
            'Contábil',
            'R$ Aquisição',
            'Média',
        ]

        st.markdown("---")
        st.header("⭐ Relatório de Inconsistências de Alto Risco")

        # Nomes das colunas para exibição
        display_cols = ['ID_Chapa', 'Descrição', 'UGE', 'Contábil', 'R$ Aquisição', 'Média']  # <-- AJUSTADO (6 colunas)

        # --- 4.2. Visualização no Streamlit (6 Colunas) ---
        st.error(f"⚠️ **{len(df_final)} INCONSISTÊNCIAS DE ALTO RISCO ENCONTRADAS**")

        df_formatado_st = df_final[display_cols].style.format({
            'R$ Aquisição': "R$ {:,.2f}",
            'Média': "R$ {:,.2f}"
        }).background_gradient(
            cmap='Reds',
            subset=['R$ Aquisição'],
            vmax=df_final['R$ Aquisição'].quantile(0.95),
            vmin=df_final['R$ Aquisição'].min()
        )
        st.dataframe(df_formatado_st, use_container_width=True)


        # =========================================================================
        # --- 4.3. Geração do PDF (6 Colunas) ---
        # =========================================================================

        @st.cache_data(show_spinner="Formatando o relatório PDF...")
        def gerar_relatorio_pdf_reportlab(df):

            buffer = io.BytesIO()
            # Ajustando margem para melhor aproveitamento do espaço horizontal
            doc = SimpleDocTemplate(buffer, pagesize=letter,
                                    rightMargin=inch / 2, leftMargin=inch / 2,
                                    topMargin=inch / 2, bottomMargin=inch / 2)

            styles = getSampleStyleSheet()
            Story = []

            # Estilo de texto da tabela (ajustado para caber 6 colunas)
            styles.add(ParagraphStyle(name='TableText',
                                      fontName=FONTE_PADRAO_PDF,
                                      fontSize=9,
                                      leading=10))

            table_text_style = styles['TableText']
            styles['h1'].fontName = f'{FONTE_PADRAO_PDF}-Bold'
            styles['h2'].fontName = f'{FONTE_PADRAO_PDF}-Bold'

            Story.append(Paragraph("RELATÓRIO EXECUTIVO DE INCONSISTÊNCIAS PATRIMONIAIS", styles['h1']))
            Story.append(Paragraph(f"Total de Itens com Alto Risco: {len(df)}", styles['Normal']))
            Story.append(Spacer(1, 0.3 * inch))

            df['Localizacao_str'] = df['UGE'].astype(str)
            df['ID_Chapa_str'] = df['ID_Chapa'].astype(str)  # Garante que ID é sempre string no PDF
            grupos_locais = df.groupby('Localizacao_str')

            for local, grupo in grupos_locais:

                local_title = Paragraph(f"UGE: **{local.upper()}** ({len(grupo)} itens)", styles['h2'])
                local_title.style.textColor = HexColor('#004d99')
                Story.append(local_title)
                Story.append(Spacer(1, 0.1 * inch))

                # Cabeçalho da Tabela (6 colunas)
                table_data = [
                    ['ID Chapa', 'Descrição', 'UGE', 'Contábil', 'R$ Aquisição', 'Média']  # <-- AJUSTADO
                ]

                for index, row in grupo.iterrows():
                    # Formatação brasileira de moeda
                    v_aquisicao = f"R$ {row['R$ Aquisição']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                    v_media = f"R$ {row['Média']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

                    table_data.append([
                        row['ID_Chapa_str'],
                        Paragraph(str(row['Descrição']), table_text_style),
                        row['UGE'],
                        row['Contábil'],
                        v_aquisicao,
                        v_media,
                    ])

                # Ajuste para 6 colunas (Total ~7.5 inch)
                col_widths = [0.9 * inch, 2.7 * inch, 0.7 * inch, 0.9 * inch, 1.1 * inch, 1.0 * inch]  # <-- AJUSTADO
                table = Table(table_data, colWidths=col_widths)

                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#f2f2f2')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), f'{FONTE_PADRAO_PDF}-Bold'),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTNAME', (0, 1), (-1, -1), FONTE_PADRAO_PDF),
                ]))

                Story.append(table)
                Story.append(Spacer(1, 0.4 * inch))

            doc.build(Story)
            buffer.seek(0)
            return buffer.read()


        # --- 4.4. Geração do Excel/XLSX ---
        @st.cache_data(show_spinner="Formatando o relatório Excel...")
        def to_excel(df):
            output = io.BytesIO()
            writer = pd.ExcelWriter(output, engine='xlsxwriter')
            # Garante que a coluna ID_Chapa seja texto no Excel também
            df['ID_Chapa'] = df['ID_Chapa'].astype(str)
            df.to_excel(writer, index=False, sheet_name='Inconsistencias')
            writer.close()
            processed_data = output.getvalue()
            return processed_data


        # Prepara dados para download
        df_download = df_final[display_cols].copy()

        st.subheader("Opções de Download")
        col_pdf, col_xlsx, col_csv = st.columns(3)

        # --- Botão de Download PDF ---
        with col_pdf:
            try:
                st.info("Gerando relatório PDF...")
                pdf_data = gerar_relatorio_pdf_reportlab(df_final)

                st.download_button(
                    label="⬇️ Baixar Relatório (PDF)",
                    data=pdf_data,
                    file_name='relatorio_executivo_inconsistencias.pdf',
                    mime='application/pdf',
                    type="secondary"
                )
            except Exception as e:
                st.error("❌ ERRO FATAL ao gerar o arquivo PDF. Botão desativado.")
                st.warning("Detalhes do erro:")
                st.exception(e)

        # --- Botão de Download Excel ---
        with col_xlsx:
            st.info("Relatório pronto em formato de planilha.")
            excel_data = to_excel(df_download)
            st.download_button(
                label="⬇️ Baixar Relatório (Excel/XLSX)",
                data=excel_data,
                file_name='relatorio_executivo_inconsistencias.xlsx',
                mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                type="secondary"
            )

        # --- Botão de Download CSV ---
        with col_csv:
            st.info("Relatório pronto em formato de texto (CSV).")
            # Usa o df_download para garantir o ID como string
            csv_data = df_download.to_csv(index=False, sep=';', encoding='utf-8').encode('utf-8')
            st.download_button(
                label="⬇️ Baixar Relatório (CSV)",
                data=csv_data,
                file_name='relatorio_executivo_inconsistencias.csv',
                mime='text/csv',
                type="secondary"
            )

        st.info(
            f"O foco deste relatório é a divergência de valor que requer atenção para futuras divergências contábeis.")
