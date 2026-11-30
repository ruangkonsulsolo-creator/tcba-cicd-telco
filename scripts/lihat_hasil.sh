#!/usr/bin/env bash
# Menampilkan isi data store dan run_log.csv (bukti scheduler berjalan tiap 6 jam).
set -euo pipefail
RG="${RG:-rg-cicd-telco}"
CONTAINER="${CONTAINER:-telco-data}"
SUFFIX="$(az account show --query id -o tsv | tr -d '\n' | sha1sum | cut -c1-6)"
SA="${SA:-stcicdtelco${SUFFIX}}"
CS="$(az storage account show-connection-string -n "$SA" -g "$RG" --query connectionString -o tsv)"

echo "== Isi container $CONTAINER (per lapisan)"
for layer in bronze silver gold; do
  n=$(az storage blob list -c "$CONTAINER" --connection-string "$CS" --prefix "$layer/" --query "length(@)" -o tsv)
  echo "  $layer/ : $n file"
done
echo
echo "== 15 file terbaru"
az storage blob list -c "$CONTAINER" --connection-string "$CS" \
  --query "sort_by(@, &properties.lastModified)[-15:].{file:name, ukuran:properties.contentLength, diubah:properties.lastModified}" -o table
echo
echo "== gold/run_log.csv"
az storage blob download -c "$CONTAINER" --connection-string "$CS" -n gold/run_log.csv -f /tmp/run_log.csv -o none
column -s, -t < /tmp/run_log.csv
echo
echo "== gold/ringkasan_harga.csv"
az storage blob download -c "$CONTAINER" --connection-string "$CS" -n gold/ringkasan_harga.csv -f /tmp/ring.csv -o none
column -s, -t < /tmp/ring.csv
