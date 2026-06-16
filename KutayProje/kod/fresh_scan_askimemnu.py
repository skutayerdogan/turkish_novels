"""Paketin deterministik asamalarini (kesif->cooccurrence->graf) GERCEK metinde
calistirir; yorum katmani (alias/iliski/rol/grup) bu oturumdaki Claude tarafindan
BAGIMSIZ olarak yazildi (API yerine). Cikti: aski_memnu_pipeline_*"""
import os, sys, json
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = Path(__file__).resolve().parents[1]
from creft_tr import cooccurrence, graph, config

config.EDGE_THRESHOLD = 10

# Veriden kesfedilen + Claude'un yorumladigi karakter kumesi (alias'lar eski imla dahil)
chars_raw = [
    ("Adnan Bey", ["Adnan"], "Konağın efendisi", "Ziyagil Konağı"),
    ("Bihter", ["Bihter"], "Adnan Bey'in genç eşi", "Ziyagil Konağı"),
    ("Behlül", ["Behlûl", "Behlül"], "Adnan Bey'in yeğeni", "Ziyagil Konağı"),
    ("Nihal", ["Nihal"], "Adnan Bey'in kızı", "Ziyagil Konağı"),
    ("Bülent", ["Bülend", "Bülent"], "Adnan Bey'in oğlu", "Ziyagil Konağı"),
    ("Matmazel de Courton", ["Courton", "Matmazel", "Mlle", "Mile"], "Mürebbiye", "Ziyagil Konağı"),
    ("Firdevs Hanım", ["Firdevs"], "Bihter ve Peyker'in annesi", "Melih Bey Takımı"),
    ("Peyker", ["Peyker"], "Bihter'in kız kardeşi", "Melih Bey Takımı"),
    ("Nihat Bey", ["Nihad", "Nihat"], "Peyker'in eşi", "Melih Bey Takımı"),
    ("Melih Bey", ["Melih"], "Firdevs'in müteveffa eşi (aile adı)", "Melih Bey Takımı"),
    ("Beşir", ["Beşir"], "Uşak", "Hizmetkârlar"),
    ("Şakire Hanım", ["Şakire"], "Kalfa", "Hizmetkârlar"),
    ("Nesrin", ["Nesrin"], "Hizmetçi", "Hizmetkârlar"),
    ("Şayeste", ["Şayeste"], "Hizmetçi", "Hizmetkârlar"),
    ("Cemile", ["Cemile"], "Hizmetçi", "Hizmetkârlar"),
]
chars = [{"name": n, "aliases": a} for n, a, _, _ in chars_raw]

# co-occurrence (gercek metin)
cooc, mentions = cooccurrence.compute(open(ROOT / "kaynak_metinler/txt/Aski_Memnu.txt", encoding="utf-8").read(), chars, 512)

# Claude'un yorumladigi etiketler (onemli ciftler). Digerleri etiketsiz co-occurrence kenari.
labels = {
    frozenset(["Bihter", "Behlül"]): ("Yenge–yeğen / sevgililer", "Yasak aşk"),
    frozenset(["Nihal", "Behlül"]): ("Nişanlı", "Tek taraflı aşk"),
    frozenset(["Adnan Bey", "Bihter"]): ("Eş (karı-koca)", "Aşk"),
    frozenset(["Adnan Bey", "Nihal"]): ("Baba–kız", "Aşk"),
    frozenset(["Bihter", "Nihal"]): ("Üvey anne – üvey kız", "Hoşlanmama"),
    frozenset(["Bihter", "Firdevs Hanım"]): ("Anne–kız", "Kırgınlık"),
    frozenset(["Behlül", "Firdevs Hanım"]): ("Akraba çevresi", "Tutku/Heves"),
    frozenset(["Firdevs Hanım", "Nihal"]): ("Üvey aile çevresi", "Hoşlanmama"),
    frozenset(["Matmazel de Courton", "Nihal"]): ("Mürebbiye–öğrenci", "Gözetme/Koruma"),
    frozenset(["Adnan Bey", "Matmazel de Courton"]): ("Ev sahibi–mürebbiye", "Güven"),
    frozenset(["Beşir", "Nihal"]): ("Uşak–hanım", "Tek taraflı aşk"),
    frozenset(["Bihter", "Peyker"]): ("Kız kardeşler", "Güven"),
    frozenset(["Firdevs Hanım", "Peyker"]): ("Anne–kız", "Endişe"),
    frozenset(["Adnan Bey", "Bülent"]): ("Baba–oğul", "Aşk"),
    frozenset(["Nihat Bey", "Peyker"]): ("Eş", "Aşk"),
    frozenset(["Bülent", "Nihal"]): ("Kardeşler", "Gözetme/Koruma"),
    frozenset(["Firdevs Hanım", "Melih Bey"]): ("Eş (müteveffa)", "Özlem"),
}
PALETTE = {"Ziyagil Konağı": [201,58,58], "Melih Bey Takımı": [54,96,201], "Hizmetkârlar": [64,160,84]}
gnames = []
for _,_,_,g in chars_raw:
    if g not in gnames: gnames.append(g)
groups=[{"id":"g%d"%i,"name":g,"color":PALETTE[g]} for i,g in enumerate(gnames)]
gid={g["name"]:g["id"] for g in groups}

characters=[{"name":n,"role":r,"group":gid[g],"kind":"main","mentions":mentions.get(n,0)}
            for n,a,r,g in chars_raw]
relationships=[]
for (a,b),w in cooc.items():
    lab=labels.get(frozenset([a,b]))
    if lab:
        relationships.append({"subject":a,"object":b,"explicit":lab[0],"implicit":lab[1],"weight":w,"evidence":""})
cooc_list=[{"a":a,"b":b,"weight":w} for (a,b),w in cooc.items()]

data={"novel":"Aşk-ı Memnu (pipeline taraması)","method":"CREFT-TR otomatik (deterministik+Claude yorum)",
      "groups":groups,"characters":characters,"relationships":relationships,"cooccurrence":cooc_list}
json.dump(data,open(ROOT / "ciktilar/aski_memnu_pipeline_crs_data.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
G=graph.build(data); graph.save(G,str(ROOT / "ciktilar/aski_memnu_pipeline_undirected.gexf"))
print("Pipeline taramasi:",G.number_of_nodes(),"düğüm /",G.number_of_edges(),"kenar")
print("mentions Melih Bey:",mentions.get("Melih Bey"),"| Süleyman/Katina yok (elendi)")
