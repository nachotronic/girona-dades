"""Exploración temporal: liquidaciones CONPREL (Hacienda) en Access, tasas 300-303 en Girona."""
import io, pathlib, subprocess, zipfile, sys
import pandas as pd
import requests

S = pathlib.Path("exploracion/conprel"); S.mkdir(parents=True, exist_ok=True)
URL = "https://serviciostelematicosext.hacienda.gob.es/SGFAL/CONPREL/Consulta/DescargaFichero"
UA = {"User-Agent": "girona-dades/0.1 (+https://github.com/nachotronic/girona-dades)"}
inf = []
for any_ in sys.argv[1:] or ["2024"]:
    r = requests.get(URL, params={"CCAA": "", "TipoDato": "Liquidaciones", "Ejercicio": any_, "TipoPublicacion": "Access"}, headers=UA, timeout=900)
    inf.append(f"{any_}: HTTP {r.status_code} {len(r.content)} bytes {r.headers.get('content-type')} {r.headers.get('content-disposition')}")
    z = zipfile.ZipFile(io.BytesIO(r.content))
    inf.append("  zip: " + ", ".join(f"{i.filename} ({i.file_size})" for i in z.infolist()))
    d = pathlib.Path(f"/tmp/conprel{any_}"); z.extractall(d)
    for mdb in list(d.rglob("*.mdb")) + list(d.rglob("*.accdb")):
        tabs = subprocess.run(["mdb-tables", "-1", str(mdb)], capture_output=True, text=True).stdout.split()
        inf.append(f"  {mdb.name}: {tabs}")
        dfs = {}
        for t in tabs:
            csv = subprocess.run(["mdb-export", str(mdb), t], capture_output=True, text=True).stdout
            df = pd.read_csv(io.StringIO(csv), dtype=str)
            dfs[t] = df
            inf.append(f"    {t}: {len(df)} filas, cols {list(df.columns)}")
            df.head(15).to_csv(S / f"{any_}_{t}_head.csv", index=False)
        inv = next((v for k, v in dfs.items() if "inventario" in k.lower()), None)
        if inv is not None:
            mask = inv.apply(lambda c: c.astype(str).str.startswith("17")).any(axis=1)
            gi = inv[mask]
            gi.to_csv(S / f"{any_}_inventario_girona.csv", index=False)
            ids = set(gi.iloc[:, 0])
            for k, v in dfs.items():
                if k.lower().startswith("tb_") and k != "tb_inventario" and v.columns[0] == inv.columns[0]:
                    sub = v[v.iloc[:, 0].isin(ids)]
                    cc = [c for c in sub.columns if "cta" in c.lower() or "eco" in c.lower() or "concepto" in c.lower()]
                    if cc:
                        sub = sub[sub[cc[0]].astype(str).str.match(r"^3[0-3]")]
                    sub.to_csv(S / f"{any_}_{k}_girona_3x.csv.gz", index=False)
                    inf.append(f"    -> {k} Girona 30-33: {len(sub)} filas (col {cc})")
(S / "informe.md").write_text("\n".join(inf) + "\n")
print("\n".join(inf))
