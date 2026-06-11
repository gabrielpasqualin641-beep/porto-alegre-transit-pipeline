"""
download_gtfs.py — Download e extração dos dados GTFS da EPTC Porto Alegre.

Este script baixa o arquivo ZIP contendo os dados GTFS (General Transit Feed
Specification) do transporte público de Porto Alegre, disponibilizado pela
EPTC através do portal DataPoa.

O arquivo é descompactado na pasta ./data/raw/, onde cada .txt representa
uma tabela do padrão GTFS (routes, stops, trips, stop_times, shapes, etc.).

Uso:
    python ingestion/download_gtfs.py
"""

import os
import sys
import zipfile
from pathlib import Path

import requests
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

# URL oficial do GTFS da EPTC Porto Alegre
GTFS_URL = "https://www.eptc.com.br/empresa/datapoa/gtfs.zip"

# Diretório de destino para os dados brutos
RAW_DATA_DIR = Path("./data/raw")

# Caminho temporário do ZIP baixado
ZIP_PATH = Path("./data/gtfs.zip")


def criar_diretorios():
    """Cria os diretórios necessários para armazenar os dados."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    print(f"📁 Diretório de dados criado: {RAW_DATA_DIR.resolve()}")


def baixar_gtfs():
    """
    Baixa o arquivo GTFS ZIP da EPTC Porto Alegre.

    Returns:
        Path: Caminho do arquivo ZIP baixado.

    Raises:
        requests.exceptions.RequestException: Se houver erro na requisição HTTP.
    """
    print(f"⬇️  Baixando GTFS de: {GTFS_URL}")
    print("   Isso pode levar alguns minutos dependendo da conexão...")

    try:
        response = requests.get(GTFS_URL, timeout=120, stream=True)
        response.raise_for_status()

        # Salva o ZIP em disco com barra de progresso simples
        tamanho_total = int(response.headers.get("content-length", 0))
        tamanho_baixado = 0

        with open(ZIP_PATH, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                tamanho_baixado += len(chunk)

                if tamanho_total > 0:
                    percentual = (tamanho_baixado / tamanho_total) * 100
                    print(f"\r   Progresso: {percentual:.1f}%", end="", flush=True)

        print()  # Quebra de linha após o progresso
        tamanho_mb = ZIP_PATH.stat().st_size / (1024 * 1024)
        print(f"✅ Download concluído: {ZIP_PATH} ({tamanho_mb:.1f} MB)")
        return ZIP_PATH

    except requests.exceptions.Timeout:
        print("❌ Erro: Timeout na conexão. Tente novamente mais tarde.")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print("❌ Erro: Não foi possível conectar ao servidor da EPTC.")
        print("   Verifique sua conexão com a internet.")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"❌ Erro HTTP: {e}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro inesperado no download: {e}")
        sys.exit(1)


def extrair_gtfs(zip_path: Path):
    """
    Extrai o conteúdo do arquivo ZIP para o diretório de dados brutos.

    Args:
        zip_path: Caminho do arquivo ZIP a ser extraído.

    Raises:
        zipfile.BadZipFile: Se o arquivo não for um ZIP válido.
    """
    print(f"\n📦 Extraindo arquivos para: {RAW_DATA_DIR.resolve()}")

    try:
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            arquivos = zip_ref.namelist()
            zip_ref.extractall(RAW_DATA_DIR)

        # Lista os arquivos extraídos com seus tamanhos
        print(f"\n{'─' * 50}")
        print(f"{'Arquivo':<30} {'Tamanho':>15}")
        print(f"{'─' * 50}")

        total_arquivos = 0
        for arquivo in sorted(arquivos):
            caminho = RAW_DATA_DIR / arquivo
            if caminho.is_file():
                tamanho_kb = caminho.stat().st_size / 1024
                print(f"  {arquivo:<28} {tamanho_kb:>10.1f} KB")
                total_arquivos += 1

        print(f"{'─' * 50}")
        print(f"  Total: {total_arquivos} arquivos extraídos")

    except zipfile.BadZipFile:
        print("❌ Erro: O arquivo baixado não é um ZIP válido.")
        print("   A URL pode ter mudado ou o download foi corrompido.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erro ao extrair arquivos: {e}")
        sys.exit(1)


def limpar_zip(zip_path: Path):
    """Remove o arquivo ZIP após extração bem-sucedida."""
    try:
        zip_path.unlink()
        print(f"\n🧹 Arquivo ZIP temporário removido: {zip_path}")
    except OSError as e:
        print(f"⚠️  Aviso: Não foi possível remover o ZIP: {e}")


def main():
    """Fluxo principal: cria diretórios, baixa, extrai e limpa o ZIP."""
    print("=" * 50)
    print("  GTFS Porto Alegre — Download e Extração")
    print("=" * 50)
    print()

    # Passo 1: Criar diretórios
    criar_diretorios()

    # Passo 2: Baixar o arquivo GTFS
    zip_path = baixar_gtfs()

    # Passo 3: Extrair os arquivos
    extrair_gtfs(zip_path)

    # Passo 4: Remover o ZIP temporário
    limpar_zip(zip_path)

    print("\n🎉 Dados GTFS prontos para carga no BigQuery!")
    print(f"   Diretório: {RAW_DATA_DIR.resolve()}")


if __name__ == "__main__":
    main()
