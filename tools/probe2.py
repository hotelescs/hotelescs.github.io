"""Exploración: prueba direcciones de registros que fallan (directo y copia de archive.org) y busca datasets en datos.gob.es."""
import json, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
UA = {"User-Agent": "Mozilla/5.0 (HotelesCS-catalogo/1.0; datos abiertos)"}
def get(u, t=90, cap=40_000_000):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read(cap), r.geturl()
C = [
 "https://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset/0022/rexistro-empresas-actividades-turisticas/103/acceso-aos-datos.csv",
 "http://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset/0022/rexistro-empresas-actividades-turisticas/103/acceso-aos-datos.csv",
 "https://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset/0022/rexistro-empresas-actividades-turisticas/101/acceso-aos-datos.xlsx",
 "https://datosabiertos.castillalamancha.es/sites/datosabiertos.castillalamancha.es/files/Hoteles.csv",
 "https://datosabiertos.castillalamancha.es/sites/datosabiertos.castillalamancha.es/files/Hoteles.xls",
 "https://datosabiertos.castillalamancha.es/sites/datosabiertos.castillalamancha.es/files/Alojamientos%20rurales.csv",
 "https://datosabiertos.castillalamancha.es/sites/datosabiertos.castillalamancha.es/files/Albergues.csv",
 "https://www.juntaex.es/documents/77055/5801338/AlojamientosHoteleros.csv",
 "https://www.juntaex.es/documents/77055/5801338/AptosTuristicos.csv",
 "https://www.juntaex.es/documents/77055/5801338/AlojamientosRurales.csv",
]
API = ["https://datos.gob.es/apidata/catalog/dataset/a11002926-alojamientos-hoteleros-en-extremadura.json",
       "https://datos.gob.es/apidata/catalog/dataset/a08002880-establecimientos-de-alojamiento-turistico-de-castilla-la-mancha.json",
       "https://datos.gob.es/apidata/catalog/dataset/a08002880-apartamentos-turisticos-y-viviendas-de-uso-turistico-en-castilla-la-mancha.json",
       "https://datos.gob.es/apidata/catalog/dataset/a08002880-alojamientos-de-turismo-rural-de-castilla-la-mancha.json"]
for kw in ["alojamientos", "alojamiento", "hoteles", "turismo", "establecimientos-turisticos", "aloxamentos", "allotjaments", "hoteleros"]:
    for p in range(4): API.append(f"https://datos.gob.es/apidata/catalog/dataset/keyword/{kw}.json?_pageSize=200&_page={p}")
out = {"probes": [], "datasets": {}}
def probe(u):
    res = []
    for v in (u, "https://web.archive.org/web/2026id_/" + u):
        try:
            st, ct, b, fin = get(v)
            res.append({"url": v, "status": st, "type": ct, "bytes": len(b), "final": fin, "first": b[:300].decode("utf-8", "replace")})
            if st == 200 and not b.lstrip()[:1] == b"<":
                import os, re; os.makedirs("explore/raw", exist_ok=True)
                open("explore/raw/" + re.sub(r"[^A-Za-z0-9.]+", "_", u)[-80:], "wb").write(b)
        except Exception as e: res.append({"url": v, "error": repr(e)[:200]})
    return res
with ThreadPoolExecutor(8) as ex:
    for r in ex.map(probe, C): out["probes"] += r
for u in API:
    try:
        js = json.loads(get(u)[2])
        items = js.get("result", {}).get("items", [])
        for it in items:
            t = it.get("title"); t = t[0]["_value"] if isinstance(t, list) and t and isinstance(t[0], dict) else t
            if isinstance(t, list): t = str(t[0])
            if isinstance(t, dict): t = t.get("_value")
            d = it.get("distribution") or []
            if isinstance(d, dict): d = [d]
            out["datasets"][it.get("_about")] = {"title": t, "publisher": it.get("publisher"), "modified": it.get("modified"),
                "files": [(x.get("accessURL"), (x.get("format") or {}).get("value") if isinstance(x.get("format"), dict) else x.get("format")) for x in d if isinstance(x, dict)]}
        if not items: out.setdefault("empty", []).append(u)
    except Exception as e: out.setdefault("errors", []).append([u, repr(e)[:200]])
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
for p in out["probes"]: print(p.get("url")[:120], p.get("status"), p.get("bytes"), p.get("error", "")[:80], (p.get("first") or "")[:60].replace("\n", " "))
print(len(out["datasets"]), "datasets")
