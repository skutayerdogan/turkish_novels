"""5 CREFT ajani: SPO -> birlestir(+alias) -> filtre -> iliski(explicit+implicit) ->
rol+grup. Sonra co-occurrence ile objektif agirlik. Donus: CRS verisi (dict)."""
import json
import itertools
from . import config, prompts, cooccurrence
from .llm import call_json

PALETTE = [
    [201, 58, 58], [54, 96, 201], [64, 160, 84], [201, 148, 38],
    [140, 72, 170], [38, 170, 184], [170, 90, 60], [110, 110, 110],
]


def _chunks(text):
    cs, ov = config.CHUNK_SIZE, config.CHUNK_OVERLAP
    i, out = 0, []
    while i < len(text):
        out.append(text[i:i + cs])
        i += (cs - ov)
    return out


def run(text, log=print):
    # 1) SPO
    interactions = []
    chunks = _chunks(text)
    for i, ch in enumerate(chunks):
        log("  [1/5] SPO  parca %d/%d" % (i + 1, len(chunks)))
        r = call_json(prompts.BASE_GRAPH.format(chunk=ch))
        interactions += r.get("interactions", [])

    raw_names = sorted({str(x.get(k, "")).strip()
                        for x in interactions for k in ("subject", "object") if x.get(k)})

    # 2) birlestir + alias
    log("  [2/5] Birlestirme (%d ham ad)" % len(raw_names))
    merged = call_json(prompts.MERGE_NODES.format(names=", ".join(raw_names)))
    chars = merged.get("characters", [])
    alias_to_primary = {}
    for c in chars:
        for a in [c["primary_name"]] + c.get("aliases", []):
            alias_to_primary[a.strip()] = c["primary_name"]

    def resolve(n):
        return alias_to_primary.get(n.strip(), n.strip())

    # 3) filtre
    primaries = sorted({c["primary_name"] for c in chars})
    log("  [3/5] Filtreleme (%d aday)" % len(primaries))
    valid = set()
    for i in range(0, len(primaries), 60):
        r = call_json(prompts.FILTER.format(names=", ".join(primaries[i:i + 60])))
        valid |= set(r.get("valid_characters", []))
    chars = [c for c in chars if c["primary_name"] in valid]

    # co-occurrence (objektif agirlik + mentions) — alias'lardan otomatik
    cooc, mentions = cooccurrence.compute(text, chars, config.COOC_SEGMENT)

    # en onemli N karakteri tut (dugum gucune gore)
    strength = {}
    for (a, b), w in cooc.items():
        strength[a] = strength.get(a, 0) + w
        strength[b] = strength.get(b, 0) + w
    ranked = sorted(valid, key=lambda n: -strength.get(n, 0))[:config.TOP_N_CHARACTERS]
    valid = set(ranked)
    chars = [c for c in chars if c["primary_name"] in valid]

    # 4) iliski cikarimi (esik ustu ciftler)
    pairs = sorted(((p, w) for p, w in cooc.items()
                    if p[0] in valid and p[1] in valid and w >= config.EDGE_THRESHOLD),
                   key=lambda x: -x[1])
    lines = ["%s -> %s (birlikte gecme: %d)" % (a, b, w) for (a, b), w in pairs]
    log("  [4/5] Iliski cikarimi (%d cift)" % len(lines))
    rels = []
    impl = ", ".join(prompts.IMPLICIT_LIST)
    for i in range(0, len(lines), 30):
        r = call_json(prompts.RELATIONS.format(implicit=impl, pairs="\n".join(lines[i:i + 30])))
        rels += r.get("relationships", [])

    # 5) rol + grup
    log("  [5/5] Rol + grup")
    rg = call_json(prompts.ROLE_GROUP.format(
        names=", ".join(sorted(valid)),
        relationships=json.dumps(rels, ensure_ascii=False)[:6000]))
    details = {d["character"]: d for d in rg.get("character_details", [])
               if d.get("character") in valid}

    return _assemble(valid, details, rels, cooc, mentions)


def _assemble(valid, details, rels, cooc, mentions):
    # gruplar + renk
    gnames = []
    for n in valid:
        g = (details.get(n, {}).get("group") or "Diger").strip()
        if g not in gnames:
            gnames.append(g)
    groups = [{"id": "g%d" % i, "name": g, "color": PALETTE[i % len(PALETTE)]}
              for i, g in enumerate(gnames)]
    gid = {g["name"]: g["id"] for g in groups}

    characters = []
    for n in sorted(valid):
        d = details.get(n, {})
        characters.append({
            "name": n,
            "role": d.get("role", ""),
            "group": gid.get((d.get("group") or "Diger").strip(), "g0"),
            "kind": "main",
            "mentions": mentions.get(n, 0),
        })

    # iliski etiketlerini cooc agirligiyla birlestir
    relationships = []
    for r in rels:
        s, o = r.get("subject"), r.get("object")
        if s not in valid or o not in valid or s == o:
            continue
        key = tuple(sorted([s, o]))
        relationships.append({
            "subject": s, "object": o,
            "explicit": r.get("explicit", ""),
            "implicit": r.get("implicit", ""),
            "weight": max(1, cooc.get(key, 1)),
            "evidence": r.get("evidence", ""),
        })

    cooc_list = [{"a": a, "b": b, "weight": w} for (a, b), w in cooc.items()
                 if a in valid and b in valid]

    return {
        "method": "CREFT-TR otomatik pipeline",
        "implicit_relationship_list": prompts.IMPLICIT_LIST,
        "groups": groups or [{"id": "g0", "name": "Diger", "color": PALETTE[0]}],
        "characters": characters,
        "relationships": relationships,
        "cooccurrence": cooc_list,
    }
