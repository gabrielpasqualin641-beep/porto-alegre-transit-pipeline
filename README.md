# 🚌 Pipeline de Dados — Transporte Público de Porto Alegre

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![BigQuery](https://img.shields.io/badge/BigQuery-4285F4?style=for-the-badge&logo=googlebigquery&logoColor=white)
![Dataform](https://img.shields.io/badge/Dataform-SQLX-4285F4?style=for-the-badge&logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

Pipeline de dados **end-to-end** que ingere, transforma e modela dados do transporte público de Porto Alegre (RS), usando **arquitetura Medallion (Bronze/Silver/Gold)** e **modelagem dimensional Star Schema**.

Os dados são do **GTFS (General Transit Feed Specification)** da EPTC, o padrão mundial para dados de transporte público — contendo linhas de ônibus, pontos de parada, horários e rotas geográficas de toda a capital gaúcha.

---

## 📋 Sobre o Projeto

### Qual problema resolve?

Dados de transporte público de Porto Alegre estão disponíveis publicamente, mas em formato bruto (GTFS) — difícil de consultar, sem tipos corretos e sem modelagem analítica. Este pipeline transforma esses dados brutos em um **data warehouse estruturado e testado**, pronto para alimentar dashboards, análises de cobertura e otimização de rotas.

### Por que é relevante?

- **Dados reais** — não é dataset de tutorial, são dados oficiais da EPTC/DataPoa
- **Arquitetura profissional** — Medallion (Bronze/Silver/Gold) é o padrão de mercado
- **Modelagem dimensional** — Star Schema usado em empresas de todos os portes
- **Qualidade de dados** — assertions automatizadas que validam integridade
- **100% reproduzível** — qualquer pessoa clona e executa em minutos

---

## 🛠️ Stack Técnica

| Ferramenta | Uso |
|---|---|
| **Python 3.11** | Ingestão e carga dos dados no BigQuery |
| **Google BigQuery** | Data warehouse principal (armazenamento e processamento) |
| **Dataform (SQLX)** | Transformações SQL com versionamento e testes |
| **pandas** | Leitura e tratamento dos CSVs do GTFS |
| **google-cloud-bigquery** | SDK Python para interagir com o BigQuery |
| **python-dotenv** | Gerenciamento seguro de variáveis de ambiente |

---

## 🏗️ Arquitetura

```
  ┌─────────────┐     ┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
  │  EPTC/GTFS  │     │   🥉 BRONZE       │     │   🥈 SILVER       │     │   🥇 GOLD         │
  │  (DataPoa)  │────▶│   raw_transit     │────▶│  staging_transit  │────▶│ analytics_transit │
  │  ZIP / CSV  │     │                  │     │                  │     │                  │
  └─────────────┘     │  Python + pandas │     │  Dataform Views  │     │ Dataform Tables  │
                      │  Tudo STRING     │     │  TRIM, CAST     │     │  Star Schema     │
                      │  WRITE_TRUNCATE  │     │  Filtros + Test  │     │  JOINs + Labels  │
                      └──────────────────┘     └──────────────────┘     └──────────────────┘
```

**Bronze** — Dados brutos como vieram da fonte, todos como STRING, sem nenhuma transformação. Garante rastreabilidade total.

**Silver** — Dados limpos e padronizados: `TRIM()` em textos, `SAFE_CAST()` para tipos corretos, filtros de qualidade (ex: coordenadas dentro da região de Porto Alegre), assertions de integridade.

**Gold** — Modelagem dimensional Star Schema com nomes de negócio, labels traduzidos para português, JOINs pré-calculados e tabela fato incremental.

---

## 📐 Modelo de Dados — Star Schema

```
                    ┌─────────────────────┐
                    │    dim_routes        │
                    ├─────────────────────┤
                    │ route_id (PK)       │
                    │ line_number         │
                    │ line_description    │
                    │ transport_type      │
                    │ route_color         │
                    └────────┬────────────┘
                             │
                             │ route_id
                             │
┌─────────────────────┐      │      ┌─────────────────────┐
│    dim_stops         │      │      │    dim_trips         │
├─────────────────────┤      │      ├─────────────────────┤
│ stop_id (PK)        │      │      │ trip_id (PK)        │
│ stop_name           │      │      │ route_id (FK)       │
│ stop_lat            │      │      │ trip_headsign       │
│ stop_lon            │      │      │ direction_id        │
└────────┬────────────┘      │      │ direction_label     │
         │                   │      │ shape_id            │
         │ stop_id           │      └────────┬────────────┘
         │                   │               │
         │    ┌──────────────┴───────────────┐│ trip_id
         └────┤     fct_stop_times           ├┘
              │     (TABELA FATO)            │
              ├──────────────────────────────┤
              │ stop_time_key (SK)           │
              │ trip_id (FK)                 │
              │ stop_id (FK)                 │
              │ route_id (FK)                │
              │ stop_sequence                │
              │ arrival_time                 │
              │ departure_time               │
              │ line_number                  │
              │ stop_name                    │
              │ stop_lat / stop_lon          │
              │ direction_label              │
              └──────────────────────────────┘

  Granularidade: 1 registro por parada por viagem
  3 dimensões  +  1 tabela fato incremental
```

---

## 📁 Estrutura de Pastas

```
porto-alegre-transit-pipeline/
├── ingestion/
│   ├── download_gtfs.py              # Baixa e descompacta o GTFS da EPTC
│   └── load_to_bigquery.py           # Carrega CSVs no BigQuery (Bronze)
├── dataform/
│   ├── dataform.json                 # Configuração do projeto Dataform
│   ├── definitions/
│   │   ├── staging/                  # 🥈 Camada Silver
│   │   │   ├── stg_routes.sqlx
│   │   │   ├── stg_stops.sqlx
│   │   │   ├── stg_trips.sqlx
│   │   │   ├── stg_stop_times.sqlx
│   │   │   └── assert_stop_coordinates.sqlx
│   │   └── analytics/                # 🥇 Camada Gold
│   │       ├── dim_routes.sqlx
│   │       ├── dim_stops.sqlx
│   │       ├── dim_trips.sqlx
│   │       └── fct_stop_times.sqlx
│   └── includes/
│       └── macros.js                 # Funções reutilizáveis (surrogate_key, clean, safe_cast)
├── docs/
│   └── architecture.md              # Documentação detalhada da arquitetura
├── .env.example                      # Template de variáveis de ambiente
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ✅ Pré-requisitos

- **Python 3.11+** instalado
- **Conta Google Cloud Platform** com projeto ativo
- **BigQuery API** habilitada no projeto GCP
- **Service Account** com permissão `BigQuery Admin` (ou `BigQuery Data Editor` + `BigQuery Job User`)
- **Dataform** configurado no GCP (ou CLI local)
- **Arquivo `credentials.json`** da Service Account na raiz do projeto

---

## 🚀 Como Executar

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/porto-alegre-transit-pipeline.git
cd porto-alegre-transit-pipeline
```

### 2. Crie o ambiente virtual e instale dependências

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou: venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

### 3. Configure as variáveis de ambiente

```bash
cp .env.example .env
# Edite o .env com seus valores reais:
# - GCP_PROJECT_ID: ID do seu projeto no GCP
# - GCP_CREDENTIALS_PATH: caminho do credentials.json
```

### 4. Baixe os dados GTFS

```bash
python ingestion/download_gtfs.py
```

Saída esperada:
```
📁 Diretório de dados criado: .../data/raw
⬇️  Baixando GTFS de: https://www.eptc.com.br/empresa/datapoa/gtfs.zip
✅ Download concluído: ./data/gtfs.zip (X.X MB)
📦 Extraindo arquivos...
🎉 Dados GTFS prontos para carga no BigQuery!
```

### 5. Carregue os dados no BigQuery (Bronze)

```bash
python ingestion/load_to_bigquery.py
```

Saída esperada:
```
✅ Configuração validada com sucesso
✅ Cliente BigQuery criado
📤 Iniciando carga de 5 arquivos...
   ✅ routes          |      234 linhas |   9 colunas | 2.1s
   ✅ stops           |    3.847 linhas |   6 colunas | 3.5s
   ✅ trips           |   12.456 linhas |   7 colunas | 4.2s
   ✅ stop_times      |  487.231 linhas |   7 colunas | 18.7s
   ✅ shapes          |  892.103 linhas |   5 colunas | 24.1s
📊 Resumo: ✅ Sucesso: 5/5
```

### 6. Execute as transformações no Dataform

No **Google Cloud Console** → **Dataform**:

1. Crie um repositório Dataform vinculado ao seu repo Git
2. Configure as variáveis de compilação (`GCP_PROJECT_ID`)
3. Clique em **"Start Execution"** → **"All Actions"**
4. Acompanhe a execução: staging (views) → analytics (tables) → assertions

Ou via **CLI do Dataform**:

```bash
cd dataform
dataform run
```

### 7. Verifique os resultados no BigQuery

```sql
-- Quantas linhas de ônibus existem?
SELECT COUNT(*) AS total_linhas FROM `seu-projeto.analytics_transit.dim_routes`;

-- Top 10 paradas com mais viagens
SELECT
  stop_name,
  COUNT(*) AS total_passagens
FROM `seu-projeto.analytics_transit.fct_stop_times`
GROUP BY stop_name
ORDER BY total_passagens DESC
LIMIT 10;
```

---

## 🧪 Testes de Qualidade

O pipeline inclui **assertions automáticas** do Dataform que validam a integridade dos dados em cada execução:

| Assertion | Camada | O que valida |
|---|---|---|
| `uniqueKey: route_id` | Silver/Gold | Cada rota aparece uma única vez |
| `uniqueKey: stop_id` | Silver/Gold | Cada parada é única |
| `uniqueKey: trip_id` | Silver/Gold | Cada viagem é única |
| `nonNull: route_id, route_short_name` | Silver | Rotas sempre têm ID e número |
| `nonNull: stop_id, stop_name, stop_lat, stop_lon` | Silver | Paradas sempre têm nome e coordenadas |
| `assert_stop_coordinates` | Silver | **Todas** as coordenadas estão dentro da bounding box de Porto Alegre (-30.3 a -29.8 lat, -51.4 a -51.0 lon) |

> **Nota:** A tabela `stg_stop_times` deliberadamente **não tem** `uniqueKey` — com centenas de milhares de registros, essa assertion travaria o pipeline sem benefício prático.

Se qualquer assertion falhar, o Dataform **interrompe a execução** e reporta exatamente quais registros violaram a regra.

---

## 🧠 Decisões Técnicas

Decisões de engenharia tomadas durante o desenvolvimento e seus motivos:

### Ingestão

| Decisão | Motivo |
|---|---|
| **Tudo como STRING na Bronze** | Evita erros de tipo na ingestão. A tipagem correta é responsabilidade da camada Silver (Dataform), não do loader Python. |
| **`WRITE_TRUNCATE`** | Torna o pipeline idempotente — pode rodar várias vezes sem duplicar dados. |
| **`keep_default_na=False` no pandas** | Dados GTFS podem conter strings como `"NA"` (ex: `route_color`). Sem essa flag, o pandas interpreta como `NaN` e corrompe a carga. |
| **Download com streaming** | `stream=True` + `iter_content` evita carregar o ZIP inteiro em memória — essencial se o arquivo crescer. |
| **Tolerância a falhas parciais** | Se `stops.txt` falhar, os outros 4 arquivos continuam carregando. O resumo final mostra quais falharam. |

### Transformações (Dataform)

| Decisão | Motivo |
|---|---|
| **Macros reutilizáveis** (`clean`, `safe_cast`, `surrogate_key`) | Elimina duplicação de código nos SQLX. Muda uma vez na macro, aplica em todos os modelos. |
| **`SAFE_CAST` em vez de `CAST`** | Retorna `NULL` em vez de erro quando a conversão falha — resiliência a dados sujos sem quebrar o pipeline. |
| **Views na Silver, Tables na Gold** | Silver como views não consome storage (recalcula sob demanda). Gold como tables materializa para performance de consulta. |
| **`fct_stop_times` incremental** | Evita reprocessar centenas de milhares de registros a cada execução. Só processa novos via `_loaded_at > MAX(_loaded_at)`. |
| **LEFT JOIN na fato** | Preserva registros de `stop_times` mesmo que alguma dimensão não tenha match — resiliência a dados incompletos. |
| **Sem `uniqueKey` em `stg_stop_times`** | Tabela com volume muito alto. Assertion de unicidade em ~500k registros travaria o pipeline sem benefício prático. |
| **Assertion geográfica** | Valida que as coordenadas estão dentro da bounding box de Porto Alegre. Funciona como guardrail: se dados de outra cidade vazarem, o pipeline para. |

### Modelagem

| Decisão | Motivo |
|---|---|
| **Star Schema** | Padrão de mercado para analytics. Fácil de entender, performático para agregações, compatível com qualquer ferramenta de BI. |
| **Nomes de negócio na Gold** | `line_number` em vez de `route_short_name`, `transport_type` em vez de `route_type`. Analistas não precisam conhecer o GTFS. |
| **Labels em português** | `'Ida'`/`'Volta'` em vez de `0`/`1`, `'Ônibus'` em vez de `3`. Dados prontos para dashboard sem tratamento adicional. |
| **Surrogate key na fato** | `stop_time_key` como hash MD5 de `(trip_id, stop_sequence)` — identificador único e determinístico para cada registro. |

---

## 📊 Consultas de Exemplo

### Linhas de ônibus com mais paradas

```sql
SELECT
  r.line_number,
  r.line_description,
  COUNT(DISTINCT f.stop_id) AS total_paradas
FROM `analytics_transit.fct_stop_times` f
JOIN `analytics_transit.dim_routes` r USING (route_id)
GROUP BY r.line_number, r.line_description
ORDER BY total_paradas DESC
LIMIT 15;
```

### Cobertura geográfica por linha

```sql
SELECT
  line_number,
  MIN(stop_lat) AS lat_sul,
  MAX(stop_lat) AS lat_norte,
  MIN(stop_lon) AS lon_oeste,
  MAX(stop_lon) AS lon_leste,
  COUNT(DISTINCT stop_id) AS paradas_unicas
FROM `analytics_transit.fct_stop_times`
GROUP BY line_number
ORDER BY paradas_unicas DESC;
```

### Primeiro e último horário por linha

```sql
SELECT
  line_number,
  direction_label,
  MIN(departure_time) AS primeiro_horario,
  MAX(departure_time) AS ultimo_horario
FROM `analytics_transit.fct_stop_times`
GROUP BY line_number, direction_label
ORDER BY line_number, direction_label;
```

---

## 🔮 Próximos Passos

- [ ] **Orquestração com Airflow/Cloud Composer** — agendar execução diária automática
- [ ] **Dashboard no Looker Studio** — visualizar rotas, cobertura e frequência
- [ ] **Mapa interativo** — plotar paradas e rotas no Kepler.gl ou Google Maps
- [ ] **Monitoramento de freshness** — alertar se os dados GTFS ficarem desatualizados
- [ ] **Análise de acessibilidade** — cruzar dados de paradas com dados censitários do IBGE
- [ ] **CI/CD** — GitHub Actions para validar SQLX a cada push
- [ ] **dbt comparativo** — branch alternativa com dbt para mostrar domínio das duas ferramentas

---

## 👤 Autor

**Gabriel Pasqualin Cantu**

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/gabriel-pasqualin-cantu/)

---

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.
