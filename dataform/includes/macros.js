/**
 * macros.js — Funções reutilizáveis para os modelos SQLX do Dataform.
 *
 * Este módulo contém helpers que podem ser usados em qualquer arquivo .sqlx
 * através da sintaxe: ${macros.nome_da_funcao(args)}
 *
 * Para usar nos arquivos SQLX, adicione no início:
 *   const macros = require("includes/macros");
 */

/**
 * Gera uma surrogate key (chave substituta) a partir de uma lista de campos.
 *
 * Concatena os campos como STRING separados por hífen e aplica MD5 + TO_HEX
 * para gerar um hash determinístico de 32 caracteres.
 *
 * Exemplo de uso em SQLX:
 *   ${macros.surrogate_key(["trip_id", "stop_sequence"])}
 *
 * SQL gerado:
 *   TO_HEX(MD5(CONCAT(CAST(trip_id AS STRING), '-', CAST(stop_sequence AS STRING))))
 *
 * @param {string[]} fields - Lista de nomes de colunas para compor a chave.
 * @returns {string} Expressão SQL que gera o hash MD5 hexadecimal.
 */
function surrogate_key(fields) {
  const concat = fields.map((f) => `CAST(${f} AS STRING)`).join(", '-', ");
  return `TO_HEX(MD5(CONCAT(${concat})))`;
}

/**
 * Gera uma expressão TRIM() para limpar espaços de um campo.
 *
 * Exemplo de uso em SQLX:
 *   ${macros.clean("route_short_name")}
 *
 * SQL gerado:
 *   TRIM(route_short_name)
 *
 * @param {string} field - Nome da coluna a ser limpa.
 * @returns {string} Expressão SQL com TRIM aplicado.
 */
function clean(field) {
  return `TRIM(${field})`;
}

/**
 * Gera uma expressão SAFE_CAST para converter um campo para o tipo desejado.
 *
 * SAFE_CAST retorna NULL em vez de erro quando a conversão falha,
 * tornando a transformação resiliente a dados sujos.
 *
 * Exemplo de uso em SQLX:
 *   ${macros.safe_cast("stop_lat", "FLOAT64")}
 *
 * SQL gerado:
 *   SAFE_CAST(stop_lat AS FLOAT64)
 *
 * @param {string} field - Nome da coluna a ser convertida.
 * @param {string} type - Tipo de destino no BigQuery (INT64, FLOAT64, etc.).
 * @returns {string} Expressão SQL com SAFE_CAST.
 */
function safe_cast(field, type) {
  return `SAFE_CAST(${field} AS ${type})`;
}

module.exports = { surrogate_key, clean, safe_cast };
