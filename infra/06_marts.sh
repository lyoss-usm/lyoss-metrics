#!/usr/bin/env bash
# Crea los datasets de marts (us-central1, sin expiracion) y da a sa-collector permisos para
# reconstruirlos. Los marts se regeneran en cada corrida, asi que no hace falta DDL.
#
#   marts            privado: todos los repos (informe privado)
#   marts_public     publico: solo repos con visibilidad actual public (informe publico)
#   marts_dev*       desarrollo local con `make marts` (sin permisos para sa-collector)
#
# Uso: PROJECT_ID=mi-proyecto ./infra/06_marts.sh   (idempotente)
# Opcionales: SA_NAME (sa-collector)
set -euo pipefail

: "${PROJECT_ID:?Define PROJECT_ID}"
LOCATION="us-central1"
SA_NAME="${SA_NAME:-sa-collector}"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

create_dataset() {  # <dataset> <descripcion>
  if ! bq --project_id="$PROJECT_ID" show --dataset "$PROJECT_ID:$1" >/dev/null 2>&1; then
    bq --project_id="$PROJECT_ID" --location="$LOCATION" mk --dataset --description "$2" "$PROJECT_ID:$1"
  fi
  bq --project_id="$PROJECT_ID" update --default_table_expiration 0 \
    --default_partition_expiration 0 "$PROJECT_ID:$1" >/dev/null
  echo "OK: dataset $1"
}

grant_editor() {  # <dataset>: dataEditor para sa-collector a nivel de dataset (no de proyecto)
  bq --project_id="$PROJECT_ID" query --use_legacy_sql=false --location="$LOCATION" --nouse_cache \
    "GRANT \`roles/bigquery.dataEditor\` ON SCHEMA \`$PROJECT_ID.$1\` TO \"serviceAccount:$SA_EMAIL\"" >/dev/null
  echo "OK: $SA_EMAIL es dataEditor en $1"
}

gcloud iam service-accounts describe "$SA_EMAIL" --project="$PROJECT_ID" >/dev/null \
  || { echo "ERROR: no existe $SA_EMAIL" >&2; exit 1; }

create_dataset marts            "Marts privados: todos los repos"
create_dataset marts_public     "Marts publicos: solo repos publicos"
create_dataset marts_dev        "Marts de desarrollo (privado)"
create_dataset marts_dev_public "Marts de desarrollo (publico)"

# sa-collector ya lee raw (dataEditor) y crea jobs (jobUser a nivel de proyecto).
grant_editor marts
grant_editor marts_public
