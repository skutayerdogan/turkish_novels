# CREFT-TR — Türk Romanları Karakter İlişki Ağı Otomasyonu · MANUEL

Bu proje, bir Türk romanının PDF/TXT'sini alıp **CREFT** (Chun et al., 2025) yöntemiyle
karakterleri ve aralarındaki ilişkileri çıkarır, sonucu **Gephi**'de açılabilen bir ağ
(GEXF) olarak üretir. En güçlü LLM olarak **Anthropic Claude** kullanılır (OpenAI / OpenRouter
/ Ollama da seçilebilir).

---

## 1. Klasör yapısı

```
KutayProje/
├── kaynak_metinler/
│   ├── pdf/                 # Roman PDF'leri + CREFT makalesi
│   └── txt/                 # Metne çevrilmiş romanlar (Aski_Memnu.txt, Araba_Sevdasi.txt)
├── kod/
│   ├── creft_tr/            # ASIL OTOMASYON PAKETİ (aşağıda sıralı modüller)
│   ├── tests/               # mock_pipeline_test.py (API'siz uçtan uca test)
│   ├── compute_cooccurrence.py   # (kürate yol) metinden objektif ağırlık
│   ├── build_crs_graph.py        # (kürate yol) CRS JSON -> GEXF
│   ├── fresh_scan_askimemnu.py   # demo: Aşk-ı Memnu pipeline taraması
│   └── fresh_scan_arabasevdasi.py# demo: Araba Sevdası pipeline taraması
├── ciktilar/                # TÜM çıktılar (gexf, json, csv, karşılaştırma)
├── .env.example             # API anahtarı şablonu (kopyala -> .env)
├── requirements.txt
└── MANUEL.md                # bu dosya
```

---

## 2. Paket modülleri — çalıştırılma/akış sırası

`kod/creft_tr/` içindeki modüller boru hattında şu sırayla devreye girer:

| # | Modül | Görevi |
|---|-------|--------|
| 1 | `config.py` | `.env`'i (kökten) okur; sağlayıcı, model ve parametreleri belirler |
| 2 | `textio.py` | PDF/TXT → düz metin (pdftotext → pypdf → OCR sırasıyla) |
| 3 | `prompts.py` | CREFT'e sadık 5 ajan prompt'u (sabit implicit ilişki listesi) |
| 4 | `llm.py` | LLM çağrısı (anthropic/openai/openrouter/ollama) + `selftest()` |
| 5 | `extractor.py` | **5 ajan:** SPO → birleştirme+alias → filtre → ilişki(explicit/implicit) → rol+grup |
| 6 | `cooccurrence.py` | Metinden objektif ağırlık (alias + Türkçe/eski-imlâ "folding") |
| 7 | `graph.py` | CRS verisi → yönsüz GEXF (renkli gruplar, PageRank, mentions) |
| 8 | `pipeline.py` | Hepsini uçtan uca bağlar |
| 9 | `__main__.py` | Komut satırı arayüzü (`python -m creft_tr ...`) |

**Veri akışı:** `PDF → textio → extractor(5 LLM ajanı) → cooccurrence → graph → GEXF`

---

## 3. Kurulum (bir kez)

```bash
cd KutayProje
pip install -r requirements.txt
copy .env.example .env        # Windows  | mac/linux: cp .env.example .env
```

`.env`'i aç ve doldur (anahtarı KİMSEYLE paylaşma):

```
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...senin anahtarın...
ANTHROPIC_MODEL=claude-opus-4-8        # ucuz/hızlı: claude-sonnet-4-6
```

> `.env` her zaman proje kökünden okunur; nereden çalıştırırsan çalıştır bulunur.

---

## 4. Çalıştırma — A) Otomatik pipeline (genel, her roman için)

```bash
cd kod

# 1) Önce API bağlantısını doğrula (tek küçük çağrı)
python -m creft_tr --selftest          # "BAGLANTI OK ✔" görmelisin

# 2) Tam tarama (çıktılar ../ciktilar/ içine yazılır)
python -m creft_tr "../kaynak_metinler/pdf/Halit-Ziya-Usakligil-Aski-memnu.pdf" "../ciktilar/aski_memnu_canli"
python -m creft_tr "../kaynak_metinler/pdf/Araba_Sevdasi.pdf" "../ciktilar/araba_sevdasi_canli"
```

Her çalıştırma üretir:
- `<önek>_crs_data.json` — karakterler, ilişkiler, gruplar, co-occurrence
- `<önek>_undirected.gexf` — Gephi ağı

Parametreleri `.env`'den ayarla: `CREFT_EDGE_THRESHOLD` (kenar eşiği), `CREFT_TOP_N`
(maks. karakter), `CREFT_CHUNK_SIZE`, `CREFT_COOC_SEGMENT`.

---

## 5. Çalıştırma — B) Kürate Aşk-ı Memnu yolu (LLM'siz, deterministik)

`ciktilar/aski_memnu_crs_data.json` elle kürate edilmiş "altın referans"tır. Ağırlıkları
metinden yeniden hesaplamak ve grafı kurmak için:

```bash
cd kod
python compute_cooccurrence.py        # ../ciktilar/cooccurrence_report.csv + JSON ağırlıkları
python build_crs_graph.py             # ../ciktilar/aski_memnu_creft_v2_undirected.gexf
```

## 6. Çalıştırma — C) Demo taramalar (LLM yerine bu oturum yorumladı)

```bash
cd kod
python fresh_scan_askimemnu.py        # ../ciktilar/aski_memnu_pipeline_*
python fresh_scan_arabasevdasi.py     # ../ciktilar/araba_sevdasi_pipeline_*
```

## 7. Test (API anahtarı gerekmez)

```bash
cd kod
python tests/mock_pipeline_test.py    # "MOCK TEST GECTI ✔" -> boru hattı sağlam
```

---

## 8. Yöntem detayları

**Ağırlık (weight):** Metin ~512 karakterlik ardışık segmentlere bölünür; aynı segmentte
geçen iki karakter için sayaç artar (co-occurrence). 2. ajan her karaktere ait yazım/eski-imlâ
varyantlarını (alias) üretir; `cooccurrence.py` bunları "folding" (â/î/û/ü→a/i/u, ç/ş/ğ→c/s/g)
ile eşler — böylece "Behlûl" gibi eski yazımlar elle tanımlanmadan otomatik sayılır.

**Kenarlar:** Yönsüz grafta kenar = co-occurrence ≥ `EDGE_THRESHOLD` olan her çift. Bilinen
çiftlere explicit (aile/romantik/meslek) + implicit (sabit listeden duygu) etiketi eklenir.

**Düğüm öznitelikleri:** `role`, `group` (+renk), `mentions`, `pagerank`, `betweenness`, `degree`.

---

## 9. Gephi'de açma

1. File → Open → `ciktilar/<önek>_undirected.gexf`
2. Renkler gruba göre otomatik gelir.
3. Düğüm boyutu: Appearance → Nodes → Ranking → `pagerank` veya `mentions`.
4. Kenar kalınlığı: `weight`. Kenar etiketi: `label` (explicit | implicit).
5. Yerleşim: Layout → ForceAtlas 2 → Run.

İngilizce arayüz / OpenGL hatası için: `gephi.conf`'a `--locale en`; Tools → Options →
Visualization → Anti-aliasing = disabled; çift GPU'da gephi64.exe'yi dedike GPU'ya ata.

---

## 10. Notlar ve sınırlar

- **Maliyet/süre:** roman ~12.000 karakterlik parçalara bölünür; her parça = 1 LLM çağrısı
  (Aşk-ı Memnu ~55 çağrı). Opus pahalı olabilir → deneme için `claude-sonnet-4-6` ya da
  `LLM_PROVIDER=ollama`.
- **Sağlayıcı değişimi:** `.env`'de `LLM_PROVIDER` = `openai` / `openrouter` / `ollama`; kod aynı.
- Mevcut `*_pipeline_*` ve kürate `aski_memnu_creft_v2_*` çıktıları bu oturumda üretildi;
  gerçek API ile (A yolu) kendi sonuçlarını üretip karşılaştırabilirsin
  (`ciktilar/KARSILASTIRMA_eski_vs_pipeline.md`).

---

## 11. Başka bir LLM'e geçiş — nereyi değiştireyim?

**Kod değiştirmene gerek yok.** Sadece `.env` dosyasındaki `LLM_PROVIDER` satırını değiştir:

| İstediğin LLM | `.env`'de yaz | Doldurman gereken satırlar |
|---|---|---|
| Anthropic Claude (varsayılan) | `LLM_PROVIDER=anthropic` | `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` (örn. `claude-opus-4-8` / `claude-sonnet-4-6`) |
| OpenAI GPT | `LLM_PROVIDER=openai` | `OPENAI_API_KEY`, `OPENAI_MODEL` (örn. `gpt-4o`) |
| OpenRouter (tek anahtarla Claude/GPT/diğer) | `LLM_PROVIDER=openrouter` | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` (örn. `anthropic/claude-3.5-sonnet`) |
| Yerel Ollama (anahtarsız) | `LLM_PROVIDER=ollama` | `OLLAMA_MODEL` (örn. `qwen2.5:14b`) — önce Ollama'yı kur/çalıştır |

- **Sadece modeli** değiştireceksen ilgili `*_MODEL` satırını güncelle (sağlayıcıyı değiştirmene gerek yok).
- Değişiklikten sonra `cd kod && python -m creft_tr --selftest` ile doğrula.
- İlgili kod yeri: `kod/creft_tr/config.py` (üstteki açıklama bloğu) ve `kod/creft_tr/llm.py`
  (`call_json` yönlendirmesi). **Yeni bir sağlayıcı eklemek** istersen `llm.py` içine bir
  `_yeni(prompt, t)` fonksiyonu yaz ve `call_json` içindeki `if p == "..."` zincirine ekle.

---

## 12. Başka bilgisayarda çalıştırma + GitHub

### Başka PC'ye taşıma (en basit)
1. `KutayProje` klasörünü kopyala (USB/bulut). **`.env`'i taşıma** — yeni PC'de yeniden oluştur.
2. Yeni PC'de: Python 3.10+ kur, sonra:
   ```bash
   cd KutayProje
   pip install -r requirements.txt
   cp .env.example .env        # anahtarını gir
   ```
3. `pdftotext` (poppler) yoksa PDF okuma `pypdf`'e düşer; sorun olursa romanı `kaynak_metinler/txt/`'ye .txt olarak koyup .txt yolunu ver.

### GitHub'a yükleme
Bu proje GitHub'a uygundur. **Tek kritik kural: `.env`'i ASLA yükleme** (`.gitignore` zaten engelliyor; depoda yalnızca `.env.example` durur).

```bash
cd KutayProje
git init
git add .
git status                      # .env'in listede OLMADIĞINI doğrula
git commit -m "CREFT-TR: Türk romanları karakter ilişki ağı otomasyonu"
git branch -M main
git remote add origin https://github.com/<kullanıcı-adın>/<repo-adı>.git
git push -u origin main
```

Notlar:
- `.env` yanlışlıkla eklendiyse: `git rm --cached .env` ile depodan çıkar, commit'le.
- PDF/TXT'ler GitHub için sorun değil (birkaç MB). Çok büyürse `kaynak_metinler/` veya
  `ciktilar/`'ı `.gitignore`'a ekleyebilirsin.
- Klonladıktan sonra yeni PC'de yine `pip install -r requirements.txt` + `.env` oluştur.
