"""Uctan uca: PDF/TXT -> CRS verisi (LLM) -> GEXF."""
import os
import json
from . import textio, extractor, graph, config


def run(input_path, out_prefix=None, log=print):
    out_prefix = out_prefix or os.path.splitext(os.path.basename(input_path))[0]
    log("=== CREFT-TR | saglayici=%s ===" % config.PROVIDER)
    text = textio.read_text(input_path)
    log("Metin: %d karakter" % len(text))

    data = extractor.run(text, log=log)
    data["novel"] = os.path.basename(input_path)

    data_path = out_prefix + "_crs_data.json"
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    G = graph.build(data)
    gexf = out_prefix + "_undirected.gexf"
    graph.save(G, gexf)
    log("CRS: %s" % data_path)
    log("GEXF: %s (%d dugum / %d kenar)" % (gexf, G.number_of_nodes(), G.number_of_edges()))
    return data_path, gexf
