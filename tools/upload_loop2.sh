#!/bin/bash
# PC-1 teslimat döngüsü v2 — diskteki TÜM text.shard*.jsonl dosyalarını gönderir.
# v1'in hatası: REPO/SHARD sabitti, yalnız selcuk/shard1 gidiyordu; Ege ve yeni
# shard'lar sessizce geride kalıyordu.
set -u
PC=1
HARVEST=/root/turkish-academic-corpus-harvester
HF="$HARVEST/.venv-hf/bin/hf"
DS=RsGoksel/turkish-academic-corpus
cd "$HARVEST" || exit 1

"$HF" auth whoami >/dev/null 2>&1 || { echo "$(date -u) HATA: hf oturumu yok"; exit 1; }

while true; do
  for SRC in data/repos/*/text.shard*.jsonl; do
    [ -s "$SRC" ] || continue
    # text.shardN.failed.jsonl hata kaydidir, belge degil -- gonderilmez.
    case "$SRC" in *.failed.jsonl) continue;; esac
    REPO=$(basename "$(dirname "$SRC")")
    SHARD=$(basename "$SRC" .jsonl); SHARD=${SHARD#text.shard}
    # Değişmediyse tekrar gönderme: satır sayısını son gönderimle karşılaştır.
    MARK=".delivered/${REPO}_shard${SHARD}"
    mkdir -p .delivered
    N=$(wc -l < "$SRC")
    [ -f "$MARK" ] && [ "$(cat "$MARK")" = "$N" ] && continue
    STAMP=$(date -u +%Y%m%dT%H%M)
    PKG=pc${PC}_${REPO}_shard${SHARD}_${STAMP}.jsonl.gz
    gzip -c "$SRC" > "/tmp/$PKG"
    if "$HF" upload "$DS" "/tmp/$PKG" "shards/$REPO/$PKG" --repo-type dataset; then
      echo "$(date -u) gonderildi $PKG ($N belge)"
      echo "$N" > "$MARK"
    else
      echo "$(date -u) YUKLEME BASARISIZ $PKG"
    fi
    rm -f "/tmp/$PKG"
  done

  # Tarama dosyaları: bir kez, değişmedikçe tekrar gönderilmez.
  for SC in data/repos/*/scan.shard*.jsonl; do
    [ -s "$SC" ] || continue
    REPO=$(basename "$(dirname "$SC")")
    SHARD=$(basename "$SC" .jsonl); SHARD=${SHARD#scan.shard}
    MARK=".delivered/${REPO}_scan${SHARD}"
    N=$(wc -l < "$SC")
    [ -f "$MARK" ] && [ "$(cat "$MARK")" = "$N" ] && continue
    if "$HF" upload "$DS" "$SC" "scans/$REPO/pc${PC}_scan_shard${SHARD}.jsonl" \
        --repo-type dataset; then
      echo "$(date -u) gonderildi scan $REPO/$SHARD ($N kayit)"
      echo "$N" > "$MARK"
    fi
  done

  sleep 7200
done
