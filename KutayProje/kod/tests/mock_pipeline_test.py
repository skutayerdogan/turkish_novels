"""Sahte LLM ile uctan uca test: API anahtari GEREKMEZ.
SPO/merge/filtre/iliski/rol-grup adimlari sahtelenir; ama co-occurrence GERCEK
metin uzerinde calisir -> genel (alias tabanli, foldlamali) sayimin dogrulugunu kanitlar.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import creft_tr.llm as llm
import creft_tr.config as config
from creft_tr import pipeline

config.CHUNK_SIZE = 2_000_000   # tek parca -> tek sahte SPO cagrisi
config.PROVIDER = "mock"

# Mock LLM'in dondurecegi karakterler (alias'lar eski imlayi da iceriyor)
MOCK_CHARS = [
    {"primary_name": "Adnan Bey", "aliases": ["Adnan"]},
    {"primary_name": "Bihter", "aliases": ["Bihter"]},
    {"primary_name": "Behlul", "aliases": ["Behlûl", "Behlül", "Behlu"]},
    {"primary_name": "Nihal", "aliases": ["Nihal"]},
    {"primary_name": "Bulent", "aliases": ["Bülend", "Bülent"]},
    {"primary_name": "Matmazel de Courton", "aliases": ["Courton", "Matmazel"]},
    {"primary_name": "Firdevs Hanim", "aliases": ["Firdevs"]},
    {"primary_name": "Peyker", "aliases": ["Peyker"]},
    {"primary_name": "Besir", "aliases": ["Beşir"]},
]
VALID = [c["primary_name"] for c in MOCK_CHARS]


def fake_call_json(prompt, temperature=None):
    if "etkilesimleri cikar" in prompt:           # BASE_GRAPH
        return {"interactions": [{"subject": "Bihter", "object": "Behlul", "evidence": "x"},
                                 {"subject": "Adnan Bey", "object": "Nihal", "evidence": "y"}]}
    if "varlik cozumleme" in prompt:              # MERGE_NODES
        return {"characters": MOCK_CHARS}
    if "doğruluyorsun" in prompt or "dogruluyorsun" in prompt:  # FILTER
        return {"valid_characters": VALID}
    if "iliski cikarimi yapiyorsun" in prompt:    # RELATIONS
        return {"relationships": [
            {"subject": "Bihter", "object": "Behlul", "explicit": "Sevgililer", "implicit": "Yasak ask", "evidence": "-"},
            {"subject": "Adnan Bey", "object": "Matmazel de Courton", "explicit": "Ev sahibi-murebbiye", "implicit": "Guven", "evidence": "-"}]}
    if "HER karaktere ata" in prompt:             # ROLE_GROUP
        return {"character_details": [
            {"character": n, "role": "rol", "group": ("Konak" if n != "Firdevs Hanim" else "Firdevs Ailesi")}
            for n in VALID]}
    return {}


llm.call_json = fake_call_json
# extractor modulu call_json'u dogrudan import etti -> orada da degistir
import creft_tr.extractor as ex
ex.call_json = fake_call_json

import os
_ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
data_path, gexf = pipeline.run(os.path.join(_ROOT,"kaynak_metinler","txt","Aski_Memnu.txt"), "/tmp/mock_out")

import json, networkx as nx
d = json.load(open(data_path, encoding="utf-8"))
G = nx.read_gexf(gexf)
print("\n--- DOGRULAMA ---")
ment = {c["name"]: c["mentions"] for c in d["characters"]}
print("Behlul mentions (foldlama eski imlayi buldu mu?):", ment.get("Behlul"))
print("Bulent mentions:", ment.get("Bulent"))
print("Dugum/kenar:", G.number_of_nodes(), "/", G.number_of_edges())
print("Adnan Bey -- Matmazel kenari:", G.has_edge("Adnan Bey", "Matmazel de Courton"))
print("Bihter -- Behlul kenari:", G.has_edge("Bihter", "Behlul"),
      "w=", G["Bihter"]["Behlul"]["weight"] if G.has_edge("Bihter","Behlul") else None)
assert ment.get("Behlul", 0) > 300, "foldlama basarisiz!"
assert G.has_edge("Adnan Bey", "Matmazel de Courton")
print("\nMOCK TEST GECTI ✔  (API olmadan uctan uca calisti)")
