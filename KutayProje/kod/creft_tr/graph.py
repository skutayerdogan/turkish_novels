"""CRS verisinden YONSUZ GEXF uretir. Kenarlar gomulu co-occurrence listesinden
(>= esik) gelir; bilinen ciftlere explicit/implicit etiketi eklenir.
Dugumde grup rengi (viz), rol, mentions, pagerank/betweenness/derece."""
import networkx as nx
from . import config


def _labels(data):
    m = {}
    for r in data["relationships"]:
        k = frozenset([r["subject"], r["object"]])
        cur = m.setdefault(k, {"ex": set(), "im": set(), "ev": []})
        if r.get("explicit"):
            cur["ex"].add(r["explicit"])
        if r.get("implicit"):
            cur["im"].add(r["implicit"])
        if r.get("evidence"):
            cur["ev"].append(r["evidence"])
    return m


def build(data, threshold=None):
    th = config.EDGE_THRESHOLD if threshold is None else threshold
    G = nx.Graph()
    colors = {g["id"]: g["color"] for g in data["groups"]}
    gnames = {g["id"]: g["name"] for g in data["groups"]}
    nodeset = {c["name"] for c in data["characters"]}

    for c in data["characters"]:
        gid = c["group"]
        G.add_node(c["name"], role=c.get("role", ""),
                   group=gnames.get(gid, gid), group_id=gid,
                   kind=c.get("kind", "main"), mentions=int(c.get("mentions", 0)))
        r, g, b = colors.get(gid, [128, 128, 128])
        G.nodes[c["name"]]["viz"] = {"color": {"r": r, "g": g, "b": b, "a": 1.0}}

    labels = _labels(data)

    # 1) co-occurrence kenarlari
    for e in data.get("cooccurrence", []):
        a, b, w = e["a"], e["b"], int(e["weight"])
        if a not in nodeset or b not in nodeset or w < th:
            continue
        lab = labels.get(frozenset([a, b]), {"ex": set(), "im": set(), "ev": []})
        _add(G, a, b, w, lab)

    # 2) esigin altinda kalan etiketli ciftleri yine de ekle
    for r in data["relationships"]:
        a, b = r["subject"], r["object"]
        if a in nodeset and b in nodeset and not G.has_edge(a, b):
            lab = labels.get(frozenset([a, b]), {"ex": set(), "im": set(), "ev": []})
            _add(G, a, b, max(1, int(r.get("weight", 1))), lab)

    _metrics(G)
    return G


def _add(G, a, b, w, lab):
    ex = " / ".join(sorted(lab["ex"]))
    im = " / ".join(sorted(lab["im"]))
    G.add_edge(a, b, weight=w, explicit=ex, implicit=im,
               label=(ex + " | " + im).strip(" |"),
               evidence=" || ".join(lab["ev"])[:480])


def _metrics(G):
    try:
        pr = nx.pagerank(G, weight="weight")
    except Exception:
        pr = {n: 1.0 / max(1, G.number_of_nodes()) for n in G.nodes()}
    nx.set_node_attributes(G, pr, "pagerank")
    nx.set_node_attributes(G, nx.betweenness_centrality(G), "betweenness")
    nx.set_node_attributes(G, dict(G.degree()), "degree")
    if pr:
        lo, hi = min(pr.values()), max(pr.values())
        for n in G.nodes():
            frac = (pr[n] - lo) / (hi - lo) if hi > lo else 0.5
            G.nodes[n].setdefault("viz", {})["size"] = round(10 + 60 * frac, 2)


def save(G, path):
    nx.write_gexf(G, path, version="1.2draft")
