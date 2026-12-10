"""Downloads every lodging in Spain from Overture Maps Places (free, CDLA-Permissive-2.0; mixes Meta, Microsoft and other sources).

Writes a compact JSON list: [id, name, basic_category, primary, hierarchy, confidence, operating_status, lat, lon, locality, postcode, freeform, region, sources]
Usage: python tools/overture.py out.json [release]
"""
import json, sys, urllib.request
import duckdb

def latest():
    try:
        js = json.loads(urllib.request.urlopen("https://stac.overturemaps.org/catalog.json", timeout=60).read())
        rel = sorted(l["href"].split("/")[1] for l in js["links"] if l.get("rel") == "child" and l["href"].startswith("./20"))
        return rel[-1]
    except Exception as e:
        print("stac", e); return None

def main(out, rel=None):
    rel = rel or latest() or "2026-11-18.0"
    print("release", rel)
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
    q = f"""
    SELECT id, names.primary, basic_category, taxonomy.primary, taxonomy.hierarchy, confidence, operating_status,
           (bbox.ymin + bbox.ymax) / 2, (bbox.xmin + bbox.xmax) / 2,
           addresses[1].locality, addresses[1].postcode, addresses[1].freeform, addresses[1].region,
           list_transform(sources, s -> s.dataset)
    FROM read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme=places/type=place/*', hive_partitioning=1)
    WHERE bbox.xmin BETWEEN -18.5 AND 4.6 AND bbox.ymin BETWEEN 27.4 AND 44.0
      AND (list_contains(taxonomy.hierarchy, 'lodging') OR list_contains(taxonomy.hierarchy, 'accommodation')
           OR basic_category IN ('hotel','motel','hostel','bed_and_breakfast','resort','inn','guest_house','lodging','accommodation','holiday_rental','apartment_hotel','campground','cottage'))
    """
    rows = con.execute(q).fetchall()
    rows = [[r[0], r[1], r[2], r[3], r[4], round(r[5] or 0, 3), r[6], round(r[7], 5), round(r[8], 5), r[9], r[10], r[11], r[12], r[13]] for r in rows if r[1]]
    json.dump(rows, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print(len(rows), "filas")
    print(Counter(r[3] for r in rows).most_common(60))
    print(Counter(r[2] for r in rows).most_common(40))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
