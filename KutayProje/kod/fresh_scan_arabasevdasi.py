"""Araba Sevdasi — paket deterministik asamalar (kesif->cooccurrence->graf) gercek
metinde; yorum katmani bu oturumdaki Claude. Cikti: araba_sevdasi_pipeline_*"""
import os, sys, json
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = Path(__file__).resolve().parents[1]
from creft_tr import cooccurrence, graph, config
config.EDGE_THRESHOLD = 3

chars_raw = [
    ("Bihruz Bey", ["Bihruz"], "Mirasyedi züppe, başkahraman", "Bihruz Bey ve çevresi"),
    ("Periveş Hanım", ["Periveş", "Perives"], "Bihruz'un idealize ettiği kadın", "Periveş çevresi"),
    ("Çengi Hanım", ["Çengi", "Cengi"], "Periveş'in refakatçisi", "Periveş çevresi"),
    ("Keşfi Bey", ["Keşfi", "Kesfi"], "Bihruz'u kandıran tanıdık", "Bihruz Bey ve çevresi"),
    ("Mösyö Piyer", ["Piyer"], "Bihruz'un Fransızca öğretmeni", "Bihruz Bey ve çevresi"),
    ("Mişel", ["Mişel", "Misel"], "Bihruz'un Rum arkadaşı", "Bihruz Bey ve çevresi"),
    ("Andon", ["Andon"], "Bihruz'un arabacısı", "Bihruz Bey ve çevresi"),
    ("Kondoraki", ["Kondoraki"], "Tefeci", "Bihruz Bey ve çevresi"),
    ("Vasıf Bey", ["Vasıf", "Vasif"], "Bihruz'un arkadaşı", "Bihruz Bey ve çevresi"),
]
chars = [{"name": n, "aliases": a} for n, a, _, _ in chars_raw]
cooc, mentions = cooccurrence.compute(open(ROOT / "kaynak_metinler/txt/Araba_Sevdasi.txt", encoding="utf-8").read(), chars, 512)

print("mentions:", {n: mentions[n] for n in sorted(mentions, key=lambda x:-mentions[x])})
print("en yüksek co-occurrence:")
for (a, b), w in sorted(cooc.items(), key=lambda x:-x[1])[:12]:
    print("  %-14s -- %-14s %d" % (a, b, w))

labels = {
    frozenset(["Bihruz Bey","Periveş Hanım"]): ("Hayran olduğu kadın","Tek taraflı aşk"),
    frozenset(["Bihruz Bey","Keşfi Bey"]): ("Tanıdık","Yalan/Aldatma"),
    frozenset(["Bihruz Bey","Mösyö Piyer"]): ("Öğrenci–öğretmen","Güven"),
    frozenset(["Bihruz Bey","Mişel"]): ("Arkadaş","İş birliği"),
    frozenset(["Bihruz Bey","Andon"]): ("Efendi–arabacı","Bağımlılık"),
    frozenset(["Bihruz Bey","Kondoraki"]): ("Borçlu–tefeci","Sömürü"),
    frozenset(["Bihruz Bey","Vasıf Bey"]): ("Arkadaş","Güven"),
    frozenset(["Periveş Hanım","Çengi Hanım"]): ("Refakatçi/arkadaş","İş birliği"),
    frozenset(["Keşfi Bey","Periveş Hanım"]): ("Tanıdık","Yalan/Aldatma"),
}
PAL = {"Bihruz Bey ve çevresi":[201,58,58], "Periveş çevresi":[54,96,201]}
gnames=[]; 
for _,_,_,g in chars_raw:
    if g not in gnames: gnames.append(g)
groups=[{"id":"g%d"%i,"name":g,"color":PAL[g]} for i,g in enumerate(gnames)]
gid={g["name"]:g["id"] for g in groups}
characters=[{"name":n,"role":r,"group":gid[g],"kind":"main","mentions":mentions.get(n,0)} for n,a,r,g in chars_raw]
relationships=[{"subject":a,"object":b,"explicit":labels[frozenset([a,b])][0],
                "implicit":labels[frozenset([a,b])][1],"weight":w,"evidence":""}
               for (a,b),w in cooc.items() if frozenset([a,b]) in labels]
cooc_list=[{"a":a,"b":b,"weight":w} for (a,b),w in cooc.items()]
data={"novel":"Araba Sevdası","author":"Recaizade Mahmut Ekrem","method":"CREFT-TR otomatik (deterministik+Claude yorum)",
      "groups":groups,"characters":characters,"relationships":relationships,"cooccurrence":cooc_list}
json.dump(data,open(ROOT / "ciktilar/araba_sevdasi_pipeline_crs_data.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
G=graph.build(data); graph.save(G,str(ROOT / "ciktilar/araba_sevdasi_pipeline_undirected.gexf"))
print("\nGraf:",G.number_of_nodes(),"düğüm /",G.number_of_edges(),"kenar (eşik=5)")
import networkx as nx
pr=nx.get_node_attributes(G,'pagerank')
print("PageRank:", [n for n,_ in sorted(pr.items(),key=lambda x:-x[1])])
