"""
load_to_bigquery.py — Carga dos dados GTFS brutos no Google BigQuery (camada Bronze).

Este script lê os arquivos .txt (CSVs) extraídos do GTFS e os carrega no
BigQuery com TODOS os campos como STRING. A tipagem correta é feita depois
pelo Dataform na camada Silver (staging).

Estratégia de carga:
    - WRITE_TRUNCATE: sobrescreve a tabela se já existir (idempotente)
    - Todos os campos como STRING: evita erros de tipo na ingestão
    - Processamento independente: se um arquivo falhar, os demais continuam

Arquivos carregados:
    routes.txt, stops.txt, trips.txt, stop_times.txt, shapes.txt

Uso:
    python ingestion/load_to_bigquery.py
"""

import os
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from google.cloud import bigquery

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

# Configurações do GCP via variáveis de ambiente
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
GCP_CREDENTIALS_PATH = os.getenv("GCP_CREDENTIALS_PATH", "./credentials.json")
BIGQUERY_DATASET_RAW = os.getenv("BIGQUERY_DATASET_RAW", "raw_transit")
BIGQUERY_LOCATION = os.getenv("BIGQUERY_LOCATION", "southamerica-east1")

# Diretório dos dados brutos extraídos
RAW_DATA_DIR = Path("./data/raw")

# Arquivos GTFS que serão carregados no BigQuery
ARQUIVOS_GTFS = [
    "routes.txt",
    "stops.txt",
    "trips.txt",
    "stop_times.txt",
    "shapes.txt",
]


def validar_configuracao():
    """
    Valida se todas as variáveis de ambiente necessárias estão configuradas.

    Raises:
        SystemExit: Se alguma variável obrigatória estiver faltando.
    """
    erros = []

    if not GCP_PROJECT_ID:
        erros.append("GCP_PROJECT_ID não definido no .env")

    if not Path(GCP_CREDENTIALS_PATH).exists():
        erros.append(
            f"Arquivo de credenciais não encontrado: {GCP_CREDENTIALS_PATH}\n"
            f"   Baixe a Service Account Key do GCP Console."
        )

    if not RAW_DATA_DIR.exists():
        erros.append(
            f"Diretório de dados não encontrado: {RAW_DATA_DIR}\n"
            f"   Execute primeiro: python ingestion/download_gtfs.py"
        )

    if erros:
        print("❌ Erros de configuração encontrados:\n")
        for erro in erros:
            print(f"   • {erro}")
        print()
        sys.exit(1)

    print("✅ Configuração validada com sucesso")
    print(f"   Projeto GCP: {GCP_PROJECT_ID}")
    print(f"   Dataset: {BIGQUERY_DATASET_RAW}")
    print(f"   Localização: {BIGQUERY_LOCATION}")


def criar_cliente_bigquery():
    """
    Cria e retorna um cliente autenticado do BigQuery.

    Returns:
        bigquery.Client: Cliente do BigQuery configurado.
    """
    # Define a variável de ambiente que o SDK do Google usa para autenticação
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GCP_CREDENTIALS_PATH

    client = bigquery.Client(
        project=GCP_PROJECT_ID,
        location=BIGQUERY_LOCATION,
    )

    print(f"✅ Cliente BigQuery criado para o projeto: {GCP_PROJECT_ID}")
    return client


def criar_dataset(client: bigquery.Client):
    """
    Cria o dataset no BigQuery se ele ainda não existir.

    Args:
        client: Cliente autenticado do BigQuery.
    """
    dataset_id = f"{GCP_PROJECT_ID}.{BIGQUERY_DATASET_RAW}"
    dataset = bigquery.Dataset(dataset_id)
    dataset.location = BIGQUERY_LOCATION
    dataset.description = "Camada Bronze — Dados brutos do GTFS Porto Alegre (tudo como STRING)"

    try:
        dataset = client.create_dataset(dataset, exists_ok=True)
        print(f"✅ Dataset pronto: {dataset_id}")
    except Exception as e:
        print(f"❌ Erro ao criar dataset: {e}")
        sys.exit(1)


def carregar_arquivo(client: bigquery.Client, arquivo: str):
    """
    Lê um arquivo CSV do GTFS e carrega no BigQuery como STRING.

    Args:
        client: Cliente autenticado do BigQuery.
        arquivo: Nome do arquivo .txt a ser carregado (ex: 'routes.txt').

    Returns:
        bool: True se a carga foi bem-sucedida, False caso contrário.
    """
    caminho = RAW_DATA_DIR / arquivo
    nome_tabela = arquivo.replace(".txt", "")
    tabela_destino = f"{GCP_PROJECT_ID}.{BIGQUERY_DATASET_RAW}.{nome_tabela}"

    # Verifica se o arquivo existe
    if not caminho.exists():
        print(f"   ⚠️  Arquivo não encontrado: {caminho} — pulando")
        return False

    try:
        inicio = time.time()

        # Lê o CSV forçando todas as colunas como string
        df = pd.read_csv(
            caminho,
            dtype=str,           # Tudo como STRING — tipagem é feita no Dataform
            keep_default_na=False,  # Não interpretar strings como NaN
            encoding="utf-8",
        )

        num_linhas = len(df)
        num_colunas = len(df.columns)

        # Configuração de carga no BigQuery
        job_config = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # Sobrescreve
            # Schema é inferido automaticamente — todas as colunas serão STRING
            # porque o DataFrame já está todo como string
        )

        # Envia o DataFrame para o BigQuery
        job = client.load_table_from_dataframe(
            df,
            tabela_destino,
            job_config=job_config,
        )

        # Aguarda a conclusão do job
        job.result()

        duracao = time.time() - inicio
        print(
            f"   ✅ {nome_tabela:<15} | "
            f"{num_linhas:>8,} linhas | "
            f"{num_colunas:>3} colunas | "
            f"{duracao:.1f}s"
        )
        return True

    except Exception as e:
        print(f"   ❌ Erro ao carregar {nome_tabela}: {e}")
        return False


def main():
    """Fluxo principal: valida, conecta e carrega todos os arquivos GTFS no BigQuery."""
    print("=" * 60)
    print("  GTFS Porto Alegre — Carga no BigQuery (Camada Bronze)")
    print("=" * 60)
    print()

    # Passo 1: Validar configuração
    validar_configuracao()
    print()

    # Passo 2: Criar cliente BigQuery
    client = criar_cliente_bigquery()
    print()

    # Passo 3: Criar dataset se não existir
    criar_dataset(client)
    print()

    # Passo 4: Carregar cada arquivo GTFS
    print(f"📤 Iniciando carga de {len(ARQUIVOS_GTFS)} arquivos...")
    print(f"{'─' * 60}")

    resultados = {}
    for arquivo in ARQUIVOS_GTFS:
        sucesso = carregar_arquivo(client, arquivo)
        resultados[arquivo] = sucesso

    print(f"{'─' * 60}")

    # Resumo final
    sucessos = sum(1 for v in resultados.values() if v)
    falhas = sum(1 for v in resultados.values() if not v)

    print(f"\n📊 Resumo da carga:")
    print(f"   ✅ Sucesso: {sucessos}/{len(ARQUIVOS_GTFS)}")

    if falhas > 0:
        print(f"   ❌ Falhas:  {falhas}/{len(ARQUIVOS_GTFS)}")
        arquivos_falhos = [k for k, v in resultados.items() if not v]
        for af in arquivos_falhos:
            print(f"      • {af}")

    print(f"\n🎯 Dataset de destino: {GCP_PROJECT_ID}.{BIGQUERY_DATASET_RAW}")

    if falhas > 0:
        print("\n⚠️  Alguns arquivos falharam. Verifique os erros acima.")
        sys.exit(1)
    else:
        print("\n🎉 Carga concluída com sucesso! Dados prontos para o Dataform.")


if __name__ == "__main__":
    main()
