# Arquitetura do Pipeline — Transporte Público de Porto Alegre

## Visão Geral

Este documento descreve a arquitetura técnica do pipeline de dados, desde a ingestão dos dados GTFS até a modelagem dimensional pronta para análise.

---

## Fluxo de Dados

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                           FONTE DE DADOS                                    │
│                                                                              │
│   EPTC Porto Alegre (DataPoa)                                                │
│   https://www.eptc.com.br/empresa/datapoa/gtfs.zip                          │
│   Formato: GTFS (General Transit Feed Specification)                         │
│   Arquivos: routes.txt, stops.txt, trips.txt, stop_times.txt, shapes.txt    │
└──────────────────────────┬───────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  INGESTÃO (Python)                                                           │
│                                                                              │
│  download_gtfs.py ──► Download + Extração do ZIP                            │
│  load_to_bigquery.py ──► Carga no BigQuery (tudo como STRING)               │
│                                                                              │
│  Ferramentas: requests, pandas, google-cloud-bigquery                       │
└──────────────────────────┬───────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  🥉 BRONZE — raw_transit (BigQuery)                                          │
│                                                                              │
│  Dados brutos exatamente como vieram da fonte.                               │
│  Todos os campos como STRING. Sem transformação.                             │
│                                                                              │
│  Tabelas: routes, stops, trips, stop_times, shapes                          │
└──────────────────────────┬───────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  🥈 SILVER — staging_transit (Dataform Views)                                │
│                                                                              │
│  Dados limpos, tipados e padronizados.                                       │
│  TRIM em textos, SAFE_CAST para tipos corretos, filtros de qualidade.       │
│                                                                              │
│  Views: stg_routes, stg_stops, stg_trips, stg_stop_times                   │
│  Assertions: assert_stop_coordinates (validação geográfica)                 │
│                                                                              │
│  Ferramentas: Dataform (SQLX), macros reutilizáveis                         │
└──────────────────────────┬───────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  🥇 GOLD — analytics_transit (Dataform Tables)                               │
│                                                                              │
│  Modelagem dimensional Star Schema pronta para análise.                      │
│  Campos com nomes de negócio, labels traduzidos, JOINs pré-calculados.      │
│                                                                              │
│  Dimensões: dim_routes, dim_stops, dim_trips                                │
│  Fato: fct_stop_times (incremental)                                         │
│                                                                              │
│  Ferramentas: Dataform (SQLX), surrogate keys via macros                    │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## Modelo Dimensional — Star Schema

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
         │    ┌──────────────┴───────────────┐│
         │    │                              ││ trip_id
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
              │ _loaded_at                   │
              └──────────────────────────────┘
```

---

## Datasets no BigQuery

| Dataset              | Camada  | Tipo de Objetos  | Descrição                              |
|----------------------|---------|------------------|----------------------------------------|
| `raw_transit`        | Bronze  | Tables           | Dados brutos do GTFS (tudo STRING)     |
| `staging_transit`    | Silver  | Views            | Dados limpos e tipados                 |
| `analytics_transit`  | Gold    | Tables           | Star Schema para análise               |
| `dataform_assertions`| —       | Views            | Resultados dos testes de qualidade     |
