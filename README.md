# 🛡️ Relatório Executivo de Inconsistências Patrimoniais

Uma aplicação web interativa desenvolvida em **Python** com **Streamlit** projetada para identificar, classificar e exportar anomalias financeiras e erros de escala em bases de dados de controle patrimonial. A ferramenta automatiza a varredura por *outliers* extremos baseados em análises estatísticas por agrupamento.

## 🎯 Objetivo do Sistema

Analisar grandes volumes de dados patrimoniais e isolar itens cujo valor de aquisição destoe severamente da média de itens similares (agrupados por categoria). O foco principal é a detecção de **erros lógicos de digitação** (ex: R$ 10.000,00 em vez de R$ 10,00) e **inconsistências contábeis** de alto risco.

## ✨ Funcionalidades Principais

* **Tratamento Inteligente de Moeda (Padrão BR):** Converte automaticamente strings formatadas com símbolos (R$) e separadores brasileiros (pontos para milhar, vírgulas para decimais) em valores numéricos flutuantes.
* **Mapeamento Dinâmico:** Permite ao usuário indicar quais colunas do seu arquivo original (Excel ou CSV) correspondem às chaves exigidas pelo sistema (ID, Descrição, Valor, Categoria Base, Localização, Conta Contábil).
* **Filtros Personalizados:** Seleção múltipla para inclusão/exclusão de Contas Contábeis específicas antes da análise estatística.
* **Motor Estatístico de Detecção:** Identifica anomalias utilizando Fator de Diferença e Z-Score.
* **Exportação Multiformato:** Gera relatórios dos itens inconsistentes em PDF (formatado em tabelas e agrupado por localização), Excel (.xlsx) e CSV.

## 🧠 Lógica de Detecção de Inconsistências (Regras de Negócio)

O sistema cruza o valor de cada item contra o comportamento da sua categoria (coluna "Base para Cálculo"). Um item é classificado como **Inconsistência de Alto Risco** se atender a pelo menos um dos critérios abaixo:

1. **Erro de Escala (Fator de Diferença):**
   * O valor do item é **10x maior ou mais** que a média do seu grupo.
   * O valor do item é **10x menor ou mais** (<= 0.1x) que a média do seu grupo (excluindo valores zero).
   * A média do grupo é R$ 0,00, mas o item possui valor cadastrado.

2. **Outlier Extremo (Z-Score):**
   * O item está a uma distância de **5 Desvios Padrões** (ou mais) da média de sua categoria (Z-Score absoluto >= 5).

## ⚙️ Pré-requisitos e Instalação

As seguintes bibliotecas Python são necessárias para a execução do script:

```bash
pip install pandas streamlit numpy reportlab XlsxWriter
```

**Arquivos de Fonte (Opcional):**
Para a geração de PDFs com formatação aprimorada, o sistema tenta buscar as fontes `arial.ttf` e `arialbd.ttf` na raiz do diretório. Caso não sejam encontradas, o sistema utiliza `Helvetica` como *fallback* automático.

## 🚀 Como Executar

1. Salve o código em um arquivo local, por exemplo: `app.py`.
2. Abra o terminal na pasta do projeto e execute o comando:
   ```bash
   streamlit run app.py
   ```
3. A aplicação será aberta automaticamente em seu navegador padrão.

## 📖 Guia de Uso Passo a Passo

1. **Upload de Dados:** Faça o upload de uma planilha patrimonial em formato `.xlsx` ou `.csv` (separado por ponto e vírgula).
2. **Mapeamento:** Selecione as colunas correspondentes no menu suspenso:
   * **Valor:** Coluna com o valor de aquisição bruto.
   * **Base:** Coluna que categoriza o item (ex: Tipo de Equipamento) para calcular a média.
   * **ID:** Identificador único (Chapa/Tombamento).
   * **Descrição:** Nome ou especificação do bem.
   * **Localização (UGE):** Setor ou unidade física do bem.
   * **Conta Contábil:** Classificação contábil para o filtro.
3. **Filtragem:** Selecione as contas contábeis que farão parte do escopo da auditoria.
4. **Análise:** Clique em **"GERAR RELATÓRIO EXECUTIVO"**.
5. **Resultados e Exportação:** Visualize a tabela colorida (mapa de calor) gerada em tela e utilize os botões ao final da página para baixar o relatório final em **PDF**, **Excel** ou **CSV**.

## 🏗️ Estrutura Técnica do Código

* `limpar_valor_coluna()`: Função protegida por `@st.cache_data`. Utiliza Expressões Regulares (`re`) para purgar caracteres alfa e alinhar os separadores decimais e de milhares segundo a lógica matemática brasileira, garantindo integridade dos cálculos.
* **Processamento Estatístico:** Utiliza funções vetorizadas do Pandas e do Numpy (`transform('mean')`, `transform('std')`, `np.where`) para garantir máxima performance mesmo em bases de dados com milhares de linhas.
* `gerar_relatorio_pdf_reportlab()`: Constrói o PDF iterativamente utilizando o `SimpleDocTemplate`. Agrupa os dados dinamicamente por Localização (UGE) através de `groupby` do Pandas e gera tabelas estilizadas exclusivas para cada ambiente.
