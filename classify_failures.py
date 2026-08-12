#!/usr/bin/env python3
"""Sınıflandır: probe'un 'ERİŞİLEMEDİ' dediği host gerçekten ölü mü, yoksa DSpace 6 mı?

probe_repos.py yalnızca DSpace 7 yolunu (/server/oai/request) deniyor. DSpace 6
depoları /oai/request altında yaşıyor ve 404 alıp 'erişilemedi' damgası yiyor.
Bu, sağlam depoları sessizce eliyor — Sakarya elle doğrulandı: 404 değil, DSpace 6.

Host başına EN FAZLA 2 istek (Identify + ListIdentifiers), 3 sn ara. Nazik.
Sadece sınıflandırır ve kayıt sayısını okur; TEXT kapsamı ölçmez — o, DSpace 6
REST API'si (/rest/...) gerektirir ve harvest.py'de o kod yolu henüz yok.
"""
import json
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"oai": "http://www.openarchives.org/OAI/2.0/"}
UA = {"User-Agent": "ITU-LLM-corpus-builder/1.0 (academic use; contact via ITU)"}
DELAY = 3.0


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def classify(base):
    """DSpace 6 yolunu dene. Döner: (durum, depo_adi, kayit_sayisi)"""
    oai6 = f"{base}/oai/request"
    try:
        root = ET.fromstring(fetch(f"{oai6}?verb=Identify"))
    except Exception as e:
        code = getattr(e, "code", None)
        return (f"gercekten-erisilemez ({code or type(e).__name__})", "", 0)

    el = root.find(".//oai:repositoryName", NS)
    name = el.text.strip() if el is not None and el.text else "?"

    time.sleep(DELAY)
    n = 0
    try:
        page = ET.fromstring(fetch(f"{oai6}?verb=ListIdentifiers&metadataPrefix=oai_dc"))
        tok = page.find(".//oai:resumptionToken", NS)
        if tok is not None and tok.get("completeListSize"):
            n = int(tok.get("completeListSize"))
        else:
            n = len(page.findall(".//oai:header", NS))
    except Exception:
        pass
    return ("DSPACE-6-AYAKTA", name, n)


def main():
    probe_out = Path(sys.argv[1] if len(sys.argv) > 1 else "data/repo_probe.jsonl")
    failed = []
    for line in probe_out.open():
        r = json.loads(line)
        if "error" in r:
            failed.append(r["base"])
    # aynı host iki kez koşulduysa tekilleştir, sırayı koru
    failed = list(dict.fromkeys(failed))
    print(f"{len(failed)} 'erişilemedi' host sınıflandırılıyor "
          f"(host başına <=2 istek, {DELAY:.0f}s ara)\n")

    rows = []
    for base in failed:
        status, name, n = classify(base)
        # "records" degil "records_metadata_only": bugun tam da bu karisiklik
        # yuzunden filo en cok kayda sahip / en az belge veren depoya yonlendirildi.
        # Kayit sayisi bir UST SINIRDIR, beklenen belge DEGILDIR.
        rows.append({"base": base, "status": status, "name": name,
                     "records_metadata_only": n,
                     "text_coverage": "OLCULMEDI",
                     "expected_docs": "BILINMIYOR"})
        shown = f"{n:,} kunye (TEXT ?)" if n else ""
        print(f"{base.replace('https://',''):<34} {status:<30} {shown:<22}{name[:34]}",
              flush=True)
        time.sleep(DELAY)

    alive = [r for r in rows if r["status"] == "DSPACE-6-AYAKTA"]
    dead = [r for r in rows if r["status"] != "DSPACE-6-AYAKTA"]
    print("\n" + "=" * 78)
    print(f"YANLIS NEGATIF : {len(alive)}/{len(rows)} host aslinda AYAKTA (DSpace 6)")
    print(f"GERCEKTEN OLU  : {len(dead)}/{len(rows)}")
    if alive:
        tot = sum(r["records_metadata_only"] for r in alive)
        print()
        print("!!! ASAGIDAKI SAYILAR KUNYE SAYISIDIR, BEKLENEN BELGE DEGILDIR !!!")
        print("    TEXT kapsami OLCULMEDI. Bu depolarin verimi BILINMIYOR.")
        print("    Olcum icin DSpace 6 REST (/rest/...) yolu gerekiyor; harvest.py'de")
        print("    o kod dali YOK. Kunye sayisi sadece bir ust sinirdir.")
        print(f"    Karsilastirma: Ege 118.818 kunyeye sahip ve sadece ~4.800 belge veriyor.")
        print()
        print(f"    {'depo':<34}{'kunye (TEXT ?)':>16}  ad")
        for r in sorted(alive, key=lambda x: -x["records_metadata_only"]):
            print(f"    {r['base'].replace('https://',''):<34}"
                  f"{r['records_metadata_only']:>16,}  {r['name'][:40]}")
        print(f"\n    TOPLAM {tot:,} kunye — beklenen belge: OLCULENE KADAR BILINMIYOR")
    if dead:
        print("\n  gercekten erisilemez:")
        for r in dead:
            print(f"    {r['base'].replace('https://',''):<34}{r['status']}")
        print("  (not: 'kapali' ile 'bizi bloke ediyor' bu vantaj noktasindan ayirt edilemez)")
    Path("dspace6_classification.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2))
    print("\nkaydedildi: dspace6_classification.json")


if __name__ == "__main__":
    main()
