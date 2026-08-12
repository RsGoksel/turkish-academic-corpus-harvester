#!/bin/bash
# PC-1 birikmiş teslimat — bir kez çalıştırılır.
# upload_loop.sh yalnız selcuk/shard1'i gönderiyor; bu script geride kalan
# Ege paketini ve Selçuk'un 5 tarama dosyasını gönderir.
set -u
HARVEST=/root/turkish-academic-corpus-harvester
HF="$HARVEST/.venv-hf/bin/hf"
DS=RsGoksel/turkish-academic-corpus
cd "$HARVEST" || exit 1

"$HF" auth whoami >/dev/null 2>&1 || { echo "HATA: hf oturumu yok"; exit 1; }

# 1) Selçuk tam TEXT haritası — filonun tamamına yarar, PC-2/3/4 kendi taramasını
#    hiç çalıştırmak zorunda kalmasın diye beşi birden gidiyor.
for S in 0 1 2 3 4; do
  F="data/repos/selcuk/scan.shard$S.jsonl"
  [ -s "$F" ] || continue
  "$HF" upload "$DS" "$F" "scans/selcuk/pc1_scan_shard$S.jsonl" --repo-type dataset \
    && echo "gonderildi scan.shard$S ($(wc -l < "$F") kayit)"
done

# 2) Ege shard1 — durdurulan koşunun hasadı, tek kopya diskte duruyor
SRC=data/repos/ege/text.shard1.jsonl
if [ -s "$SRC" ]; then
  STAMP=$(date -u +%Y%m%dT%H%M)
  PKG=pc1_ege_shard1_${STAMP}.jsonl.gz
  gzip -c "$SRC" > "/tmp/$PKG"
  "$HF" upload "$DS" "/tmp/$PKG" "shards/ege/$PKG" --repo-type dataset \
    && echo "gonderildi $PKG ($(wc -l < "$SRC") belge)"
  rm -f "/tmp/$PKG"
fi

# 3) TEXT'i olmayan tezlerin listesi — kurumla konuşulacaksa kanıt dosyası
F=data/repos/selcuk/textsiz_tezler.csv
[ -s "$F" ] && "$HF" upload "$DS" "$F" "reports/selcuk_textsiz_tezler.csv" \
  --repo-type dataset && echo "gonderildi textsiz_tezler.csv"

echo "birikmis teslimat tamam"
