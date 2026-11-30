#!/usr/bin/env bash
# Membuat data store Azure untuk hasil ingestion lalu menyimpan connection string sebagai GitHub Secret.
# Jalankan di Azure Cloud Shell (Bash) dari dalam folder repo, setelah `gh auth login`.
set -euo pipefail

LOCATION="${LOCATION:-australiaeast}"      # region yang diizinkan kebijakan langganan
RG="${RG:-rg-cicd-telco}"
CONTAINER="${CONTAINER:-telco-data}"
SUB_ID="$(az account show --query id -o tsv)"
SUFFIX="$(echo -n "$SUB_ID" | sha1sum | cut -c1-6)"   # deterministik: aman dijalankan ulang
SA="${SA:-stcicdtelco${SUFFIX}}"

echo "== Langganan : $(az account show --query name -o tsv)"
echo "== Resource group : $RG ($LOCATION)"
az group create -n "$RG" -l "$LOCATION" -o none

echo "== Storage account : $SA"
if ! az storage account show -n "$SA" -g "$RG" -o none 2>/dev/null; then
  az storage account create -n "$SA" -g "$RG" -l "$LOCATION" \
    --sku Standard_LRS --kind StorageV2 --access-tier Hot \
    --min-tls-version TLS1_2 --allow-blob-public-access false \
    --allow-shared-key-access true -o none
fi

CS="$(az storage account show-connection-string -n "$SA" -g "$RG" --query connectionString -o tsv)"
az storage container create --name "$CONTAINER" --connection-string "$CS" -o none
echo "== Container : $CONTAINER"

echo "== Menyimpan GitHub Secret AZURE_STORAGE_CONNECTION_STRING"
gh secret set AZURE_STORAGE_CONNECTION_STRING --body "$CS"
gh secret list

az tag create --resource-id "$(az group show -n "$RG" --query id -o tsv)" \
  --tags project=tcba-cicd owner="$(az account show --query user.name -o tsv)" -o none
echo
echo "Selesai. Data store: https://${SA}.blob.core.windows.net/${CONTAINER}"
