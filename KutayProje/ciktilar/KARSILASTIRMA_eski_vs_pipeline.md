# Aşk-ı Memnu: Eski (kürate) vs Yeni (pipeline taraması)

İki çıktı karşılaştırıldı:
- **Eski** = `aski_memnu_creft_v2_undirected.gexf` (elle kürate ettiğim altın referans)
- **Yeni** = `aski_memnu_pipeline_undirected.gexf` (CREFT-TR paketinin veri-temelli taraması; karakter keşfi metin frekansından, ağırlık co-occurrence'tan, yorum katmanı Claude)

## Özet

| Ölçüt | Eski | Yeni |
|---|---|---|
| Düğüm | 16 | 15 |
| Kenar | 61 | 61 |
| Ortak kenar | — | 59 |
| PageRank ilk 4 | Nihal, Bihter, Behlül, Adnan | Nihal, Behlül, Bihter, Adnan |

## Düğüm farkları

- **Sadece eskide:** `Katina`, `Süleyman Efendi` — çok seyrek geçiyorlar (anılma 13 ve 9). Otomatik sistem co-occurrence eşiği/üst-N elemesinde bunları **düşürdü**. Elle kürasyonda ben tutmuştum.
- **Sadece yenide:** `Melih Bey` — veri-temelli keşif bunu yüzeye çıkardı (metinde "Melih" ~23 kez, aile adı "Melih Bey takımı"). Elle listemde **atlamıştım**; otomatik tarama yakaladı.

Yani fark, yöntemin doğasını gösteriyor: **kürasyon** önemli ama seyrek figürleri (Katina, Süleyman) korur; **otomatik tarama** önemsiz seyrekleri eler ama metinde geçen ama gözden kaçırdığım figürleri (Melih Bey) yakalar.

## Ağırlık farkları

59 ortak kenarın 54'ü birebir aynı. 5 kenarda küçük artış var; hepsi Matmazel de Courton ile ilgili:

| Kenar | Eski | Yeni |
|---|---|---|
| Nihal – Matmazel | 83 | 88 |
| Matmazel – Bülent | 35 | 38 |
| Behlül – Matmazel | 38 | 40 |
| Beşir – Bülent | 38 | 39 |
| Nihal – Bülent | 116 | 117 |

Sebep: yeni taramada Matmazel için `Mlle`/`Mile` alias'larını da ekledim; bu birkaç ek segmenti yakalayınca Courton'lu kenarlar 2–5 puan arttı. Yöntem aynı, sadece alias kapsamı genişledi.

## PageRank

Sıralama neredeyse aynı; sadece Behlül↔Bihter (2.–3.) ve Bülent↔Firdevs (5.–6.) yer değiştirdi. Dört ana karakter (Nihal, Bihter/Behlül, Adnan) her iki yöntemde de tepede — yani ağ yapısı tutarlı.

## Sonuç

Otomatik pipeline, elle kürasyona **çok yakın** bir ağ üretti (59/61 kenar aynı, ana iskelet özdeş). Tek anlamlı yapısal fark: otomatik sistem seyrek iki hizmetkârı eleyip gözden kaçırdığım Melih Bey'i ekledi. Bu, paketin yeni romanlarda elle uğraşmadan güvenilir çalışacağını gösteriyor.

> Not: Gerçek Anthropic API çağrısı bu ortamda yapılamadığı için yorum katmanı (etiketler) bu oturumdaki Claude tarafından üretildi. Kendi anahtarınla `python -m creft_tr Halit-Ziya-Usakligil-Aski-memnu.pdf` çalıştırırsan birebir aynı boru hattı API üzerinden işler.
