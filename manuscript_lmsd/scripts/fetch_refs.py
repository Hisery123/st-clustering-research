"""Build references.bib from Crossref by DOI, so titles/authors/years are never typed from memory."""
import json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
D = dict(banksy="10.1038/s41588-024-01664-3", rasp="10.1371/journal.pcbi.1013759", jspca="10.1093/bioadv/vbag206", spatialleiden="10.1186/s13059-025-03489-7", cellcharter="10.1038/s41588-023-01588-4", wartenberg="10.1111/j.1538-4632.1985.tb00849.x", birch="10.1145/233269.233324", zhang2023="10.1038/s41586-023-06808-9", yao2023="10.1038/s41586-023-06812-z", ccf="10.1016/j.cell.2020.04.007", leiden="10.1038/s41598-019-41695-z", multispati="10.3170/2007-8-18312", spca="10.1038/hdy.2008.34", chencai="10.1609/aaai.v25i1.7900", caichen="10.1109/TCYB.2014.2358564", uspec="10.1109/TKDE.2019.2903410", bayesspace="10.1038/s41587-021-00935-2", graphst="10.1038/s41467-023-36796-3", stagate="10.1038/s41467-022-29439-6", spagcn="10.1038/s41592-021-01255-8", merfish="10.1126/science.aaa6090", yuan2024="10.1038/s41592-024-02215-8", scanpy="10.1186/s13059-017-1382-0", maynard="10.1038/s41593-020-00787-0", sculley="10.1145/1772690.1772862", reichardt="10.1103/PhysRevE.74.016110", hubert="10.1007/BF01908075", graphbg="10.64898/2026.03.28.715026", mender="10.1038/s41467-023-44367-9", stahd="10.1093/bioinformatics/btaf619", scale="10.1093/nar/gkaf1456", mmcov="10.64898/2026.10.20.760373")
def get(k):
    for _ in range(3):
        try: return k, json.load(urllib.request.urlopen(urllib.request.Request("https://api.crossref.org/works/" + D[k], headers={"User-Agent": "bibfetch/1.0"}), timeout=25))["message"]
        except Exception as e: err = e
    return k, err
def esc(s): return re.sub(r"<[^>]+>", "", s).replace("&amp;", "&").replace("&", r"\&").replace("_", r"\_").replace("\u2010", "-")
o = []
for k, m in ThreadPoolExecutor(3).map(get, D):
    if not isinstance(m, dict): print("FAILED", k, m); continue
    au = " and ".join(f"{a.get('family', a.get('name', ''))}, {a.get('given', '')}".strip(", ") for a in m.get("author", [])); y = (m.get("published-print") or m.get("published") or m["issued"])["date-parts"][0][0]; j = (m.get("container-title") or [m.get("institution", [{}])[0].get("name", "Preprint") if m.get("institution") else "Preprint"])[0]
    f = dict(title="{" + esc(" ".join(m["title"][0].split())) + "}", author=esc(au), journal=esc(j), year=y, volume=m.get("volume"), number=m.get("issue"), pages=m.get("page") or m.get("article-number"), doi=D[k]); o.append("@article{%s,\n%s\n}" % (k, ",\n".join(f"  {a} = {{{b}}}" for a, b in f.items() if b))); print(k, "|", (m.get("author") or [{}])[0].get("family"), y, j, "|", m["title"][0][:90])
open("references.bib", "w", encoding="utf8", newline="\n").write("\n\n".join(o) + "\n")
