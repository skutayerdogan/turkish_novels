"""
build_crs_graph.py
CREFT CRS verisinden iki GEXF uretir:
  *_undirected.gexf : YONSUZ "base graph" -- kenarlar metindeki co-occurrence
                      verisinden (>= esik) gelir; bilinen ciftlere explicit/implicit
                      etiketi eklenir. Boylece metinde birlikte gecen hicbir anlamli
                      cift atlanmaz (orn. Adnan Bey -- Matmazel de Courton).
  *_directed.gexf   : YONLU, kuratorlu explicit + implicit etiketli iliski grafi.
Dugum: group(renk), role, kind, mentions, pagerank, betweenness, degree
Kenar: weight(=co-occurrence), explicit, implicit, label, evidence
"""
import json
import sys
import csv
import networkx as nx
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

COOC = str(ROOT / "ciktilar/cooccurrence_report.csv")
THRESHOLD = 10  # yonsuz grafa girmek icin minimum co-occurrence


def load_data(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ascii_key(s):
    table = str.maketrans("çğıöşüÇĞİÖŞÜûâî", "cgiosuCGIOSUuai")
    return s.translate(table)


def add_nodes(G, data):
    colors = {g["id"]: g["color"] for g in data["groups"]}
    gnames = {g["id"]: g["name"] for g in data["groups"]}
    for c in data["characters"]:
        gid = c["group"]
        G.add_node(
            c["name"],
            role=c.get("role", ""),
            group=gnames.get(gid, gid),
            group_id=gid,
            kind=c.get("kind", "minor"),
            mentions=int(c.get("mentions", 0)),
        )
        r, g, b = colors.get(gid, [128, 128, 128])
        G.nodes[c["name"]]["viz"] = {"color": {"r": r, "g": g, "b": b, "a": 1.0}}


def apply_metrics(G):
    und = G.to_undirected() if G.is_directed() else G
    try:
        pr = nx.pagerank(und, weight="weight")
    except Exception:
        pr = {n: 1.0 / max(1, G.number_of_nodes()) for n in G.nodes()}
    bc = nx.betweenness_centrality(und, weight=None)
    nx.set_node_attributes(G, pr, "pagerank")
    nx.set_node_attributes(G, bc, "betweenness")
    nx.set_node_attributes(G, dict(G.degree()), "degree")
    if pr:
        lo, hi = min(pr.values()), max(pr.values())
        for n in G.nodes():
            frac = (pr[n] - lo) / (hi - lo) if hi > lo else 0.5
            G.nodes[n].setdefault("viz", {})["size"] = round(10 + 60 * frac, 2)


def curated_label_map(data):
    """ascii frozenset(cift) -> {explicit, implicit, evidence} (kuratorlu etiketler)."""
    m = {}
    for r in data["relationships"]:
        key = frozenset([ascii_key(r["subject"]), ascii_key(r["object"])])
        # ayni cifte birden cok kayit varsa etiketleri birlestir
        cur = m.setdefault(key, {"ex": set(), "im": set(), "ev": []})
        if r.get("explicit"):
            cur["ex"].add(r["explicit"])
        if r.get("implicit"):
            cur["im"].add(r["implicit"])
        if r.get("evidence"):
            cur["ev"].append(r["evidence"])
    return m


def build_directed(data):
    G = nx.DiGraph()
    add_nodes(G, data)
    for rel in data["relationships"]:
        s, o = rel["subject"], rel["object"]
        if not G.has_node(s):
            G.add_node(s)
        if not G.has_node(o):
            G.add_node(o)
        label = (rel.get("explicit", "") + " | " + rel.get("implicit", "")).strip(" |")
        G.add_edge(
            s, o,
            weight=int(rel.get("weight", 1)),
            explicit=rel.get("explicit", ""),
            implicit=rel.get("implicit", ""),
            label=label,
            evidence=rel.get("evidence", ""),
        )
    apply_metrics(G)
    return G


def build_undirected(data, cooc_path=COOC, threshold=THRESHOLD):
    G = nx.Graph()
    add_nodes(G, data)
    ascii_to_node = {ascii_key(c["name"]): c["name"] for c in data["characters"]}
    labels = curated_label_map(data)

    # 1) co-occurrence verisinden kenarlar
    try:
        with open(cooc_path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                a, b = row["character_1"], row["character_2"]
                w = int(row["cooccurrence"])
                na, nb = ascii_to_node.get(a), ascii_to_node.get(b)
                if not na or not nb:
                    continue
                if w < threshold:
                    continue
                lab = labels.get(frozenset([a, b]), {"ex": set(), "im": set(), "ev": []})
                ex = " / ".join(sorted(lab["ex"]))
                im = " / ".join(sorted(lab["im"]))
                G.add_edge(na, nb, weight=w, explicit=ex, implicit=im,
                           label=(ex + " | " + im).strip(" |"),
                           evidence=" || ".join(lab["ev"])[:480])
    except FileNotFoundError:
        pass

    # 2) kuratorlu cift co-occurrence csv'de yoksa (esigin altinda) yine de ekle
    for r in data["relationships"]:
        na, nb = r["subject"], r["object"]
        if G.has_edge(na, nb):
            continue
        key = frozenset([ascii_key(na), ascii_key(nb)])
        lab = labels.get(key, {"ex": set(), "im": set(), "ev": []})
        ex = " / ".join(sorted(lab["ex"]))
        im = " / ".join(sorted(lab["im"]))
        G.add_edge(na, nb, weight=int(r.get("weight", 1)), explicit=ex, implicit=im,
                   label=(ex + " | " + im).strip(" |"),
                   evidence=" || ".join(lab["ev"])[:480])

    apply_metrics(G)
    return G


def main():
    data_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "ciktilar/aski_memnu_crs_data.json")
    prefix = sys.argv[2] if len(sys.argv) > 2 else str(ROOT / "ciktilar/aski_memnu_creft_v2")
    data = load_data(data_path)
    Gu = build_undirected(data)
    nx.write_gexf(Gu, prefix + "_undirected.gexf", version="1.2draft")
    print("[undirected] %dn / %de (co-occurrence esik=%d)" % (Gu.number_of_nodes(), Gu.number_of_edges(), THRESHOLD))
    pr = nx.get_node_attributes(Gu, "pagerank")
    for n, v in sorted(pr.items(), key=lambda x: -x[1])[:6]:
        print("  %-22s pr=%.3f" % (n, v))


if __name__ == "__main__":
    main()
