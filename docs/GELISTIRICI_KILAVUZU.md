# D243 — Geliştirici Kılavuzu

**Sürüm 4.0.0** · Python 3.14 · Tkinter · SQLite · Windows · çevrimdışı

Bu kılavuz D243'ü geliştirecek, test edecek ve paketleyecek kişiler içindir.
Kullanıcıya dönük anlatım için [Kullanım Kılavuzu](KULLANIM_KILAVUZU.md);
mimari kurallar için [ARCHITECTURE.md](../ARCHITECTURE.md) ve
[RULES.md](../RULES.md) dosyalarına bakın; modül ayrıntıları bu kılavuzun 3. (mimari) ve 7. (hesap ve Formül) bölümlerindedir.
Ürün adı **D243**'tür; iç Python paketi ve veri klasörü uyumluluk için **YSH**
adını korur.

---

## İçindekiler

1. [Hızlı başlangıç](#1-hızlı-başlangıç)
2. [Depo yapısı](#2-depo-yapısı)
3. [Mimari ve bağımlılık kuralı](#3-mimari-ve-bağımlılık-kuralı)
4. [Test](#4-test)
5. [Veritabanı ve şema](#5-veritabanı-ve-şema)
6. [Kütüphane verisi ekleme veya değiştirme](#6-kütüphane-verisi-ekleme-veya-değiştirme)
7. [Hesap ve Formül görünümü](#7-hesap-ve-formül-görünümü)
8. [Arayüz kuralları](#8-arayüz-kuralları)
9. [Çeviri (TR/EN)](#9-çeviri-tren)
10. [Paketleme ve yayın](#10-paketleme-ve-yayın)
11. [Günlük, veri yolu ve hata yönetimi](#11-günlük-veri-yolu-ve-hata-yönetimi)
12. [Git iş akışı](#12-git-iş-akışı)
13. [Bilinen sınırlar ve açık işler](#13-bilinen-sınırlar-ve-açık-işler)
14. [Sorun giderme](#14-sorun-giderme)

---

## 1. Hızlı başlangıç

Gereksinimler: **Python 3.14 (x64)**, Windows. Depo kökünde sanal ortam:

```powershell
py -3.14 -m venv .venv314
.\.venv314\Scripts\python -m pip install "python-docx>=1.2,<2" "matplotlib>=3.11,<3.12"
.\.venv314\Scripts\python -m pip install pytest  # test için
.\.venv314\Scripts\python main.py                      # uygulamayı çalıştır
```

Bağımlılıklar `pyproject.toml` içinde sabitlenmiştir (`python-docx>=1.2,<2`,
`matplotlib>=3.11,<3.12`). Çalışma sırasında
**internet kullanılmaz**; yeni bir bulut servisi, harici API ya da farklı bir
teknoloji açık talimat olmadan eklenmez.

Uygulamanın kendi verisi `%LOCALAPPDATA%\YSH` altında tutulur. Geliştirirken gerçek
verinizi etkilememek için o ortam değişkenini geçici bir klasöre yönlendirin
(`YSH\tools\ekran_goruntuleri.py` bunu yapar; bkz. [4.4](#44-yardımcı-betikler)).

---

## 2. Depo yapısı

```
main.py                  Giriş noktası (YSH/ klasörünü import yoluna ekler)
pyproject.toml           Sürüm, bağımlılıklar, pytest ayarı (testpaths = YSH/tests)
build/                   PyInstaller spec, build_exe.ps1, sürüm bilgisi, kurulum betiği
docs/                    Kullanıcı ve geliştirici kılavuzları (.md ve .docx)
  ekranlar/              Kılavuzun ekran görüntüleri (tools/ekran_goruntuleri.py üretir)
  arsiv/                 Tarihsel notlar: faz/sürüm belgeleri, Yangın faz belgeleri, eski yol
                         haritası, kaldırılan özellikler (PDF raporu, silinen akışkanlar)
YSH/
  app.py                 Bileşim kökü (servisler, depolar, günlük, Tk yaşam döngüsü)
  product.py             Ürün adı ve PRODUCT_VERSION
  paths.py               Kaynak ve kullanıcı veri yolları
  core/                  Eski/ortak modeller, proje ailesi, kullanıcı ayarları
  engineering/           Saf hesap (domain): boru, head_loss, suction_npsh, fire, formula, provenance
  services/              Uygulama servisleri ve iş akışları
  repositories/          SQLite erişimi (Repository Pattern)
  database/              Şema (library_schema.py), fabrika tohum verileri
  ui/                    Tkinter: ana pencere, sayfalar, widget'lar, diyaloglar, tema
  i18n/                  TR/EN mesajlar, terimler, katalog metinleri
  reporting/             Word (.docx) rapor üretimi
  resources/             Logo, ikonlar, görseller
  tools/                 Yardımcı betikler (ekran görüntüsü, denetimler)
  tests/                 Pytest paketi (yaklaşık 2490 test; rapor yardımcısı report_text.py)
```

Dosya adlarının çoğunda aşama numaraları (`phase9`, `v3e` vb.) geçer; bunlar
tarihsel geliştirme adımlarıdır, kodun işleyişini değil geçmişi gösterir.

---

## 3. Mimari ve bağımlılık kuralı

```
Tkinter UI → Servisler / İş akışları → Saf domain (engineering)
                     ↓
               Repository → SQLite
```

Bağımlılıklar **içe doğrudur**. Kurallar:

- `engineering/` Tkinter'a, SQLite'a ve kütüphane erişimine **bağımlı olamaz**.
- Hesap mantığı Tk geri çağrılarında ya da SQL içinde bulunmaz.
- SQL yalnızca `repositories/` ve `database/` içindedir.
- Servisler repository'yi soyut sözleşmesiyle kullanır.
- Formül görünümü ve Word raporu **hesap yapmaz**; önceden hesaplanmış, donmuş veriyi
  açıklar/raporlar.

Kod kuralları (RULES.md): PEP 8, tüm kodda tip ipuçları, her public sınıf ve
metot için docstring, tekrarın azaltılması, açık ve okunur kod, üretim kalitesinde
hata yönetimi ve girdi doğrulaması. Not: Bazı eski dosyalar tek satıra sıkıştırılmış,
`;` ile ayrılmış ifadeler içerir; yeni kodda bu stili kullanmayın, o dosyalara
dokunurken mümkünse okunur hâle getirin.

### Önemli mühendislik sözleşmeleri

- **Boru Tasarımı:** Çap ve et kalınlığı ayrı aşamalardır. *Teorik çap*, *DN* ve
  *gerçek iç çap* farklı şeylerdir; standart tabloda olmayan ölçü üretilmez.
  Wall: `s0 = da·pc / (20·σ·v + pc)`, `b = 0,4·(da/R)·s0`, `s = s0 + c + b`,
  `σ = Rp0,2 / B`. DN önerisi her DN için en büyük iç çaplı (en ince et) satırı
  kullanır; bu yüzden SCH 5S ve SCH 10S **ayrı standartlardır**.
- **Basma / Emme:** Darcy–Weisbach; sürtünme faktörü Colebrook–White sabit nokta
  yinelemesiyle. `Hs = Hgeo + hhat`. `ENPY = PE/(ρg) − Pb/(ρg) − HEgeo − he`
  (g = 9,80665). Akışkan sıcaklığı/basıncı/tuzluluğu sorulmaz; kullanıcı
  yoğunluğu girer, kütüphane yalnızca bilgi aralığı gösterir.
- **Hazen-Williams:** Yalnızca su servisi ve `WATER_ONLY` uygulanabilirlik
  kapısıyla; başka akışkanda `HWApplicabilityBlocked` fırlatılır (bilinçli güvenlik
  denetimi).
- **Nozul:** Programda yoktur (kod ve sekme kaldırıldı). İleride eklenecekse önce
  cihaz/K sözleşmesi ve kaynak kararı gerekir.
- **Kaynak/provenance:** Doğrulanmış sayılan her iddia gerçek bir kaynak, konum ve
  uygulanabilirlik ister. Çalışma kitabı ya da serbest metin kendiliğinden
  "VERIFIED" olamaz.

---

## 4. Test

### 4.1 Çalıştırma

Depo kökünden ya da `YSH` klasöründen çalıştırabilirsiniz. İki `pyproject.toml` vardır
(kök ve `YSH/`); pytest çalıştığı klasöre en yakın olanı yapılandırma olarak seçer.
İkisinde de `pythonpath` tanımlıdır, bu yüzden `import product` gibi içe aktarmalar her
iki yerden de çalışır. Yeni bir yol ayarı gerekirse **ikisini birden** güncelleyin.

```powershell
.\.venv314\Scripts\python -m pytest -q -p no:cacheprovider           # tamamı
.\.venv314\Scripts\python -m pytest YSH\tests\test_pipe_design_service.py -q
.\.venv314\Scripts\python -m pytest YSH\tests -k "pipe_step" -q       # ada göre süz
```

Tam paket (yaklaşık 2490 test) Windows'ta makineye göre **25 dakika ile 1,5 saat**
arasında sürer; çalışırken uygulamayı ya da ağır başka işleri açık tutmayın.

**Hızlı koşu.** Pencere açan testler (yaklaşık 320 test) sürenin %88'ini tutar. Bunları
paralel çalıştırmak için bir kez `pip install pytest-xdist` yapın (yalnızca `.venv314`)
ve `python -m pytest -n 4 -q` kullanın: seri koşu ≈19 dakika, `-n 4` ≈10 dakika (ölçüm
2026-12-02, 4 çekirdekli makine). Hızı sınırlayan, her işçinin her test modülü için
uygulamayı yeniden kurmasıdır. Parametre listelerine **rastgele değer koymayın**
(`uuid4()`, saat, vb.): xdist her işçide farklı test kimliği toplanınca koşuyu başlatmaz. Testlerin bir
bölümü gerçek Tk pencereleri açar; test çalışırken fareyi ve pencereyi bırakın.

### 4.2 Tk gerektirmeyen ortam

Tkinter'sız bir ortamda (bulut/CI) arayüz testleri toplanamaz ve "error" verir;
bu bilinen bir durumdur, hata değildir. Tk gerektirmeyen çekirdek (hesap, servis,
repository, veritabanı) bu ortamda da çalışır. Bu tür bir ortamda beklenen
durum: bilinen 5 tkinter kaynaklı başarısızlık (Yangın faz 2 ve faz 3 formül
çizici testleri ve palet testi) ve arayüz test dosyalarının toplama hataları.
**Arayüze dokunan her değişikliği Windows'ta tam paketle doğrulayın.**

### 4.3 Test yazma kuralları

- Her hesap/servis/veri değişikliği için test ekleyin. Tk gerektirmeyen mantığı
  testte Tk'ya bağlamayın.
- Veritabanı testleri `tmp_path` altında geçici dosya kullanır (`conftest.py`
  hazır `project_database`, `library_database` vb. sağlar); gerçek kullanıcı
  verisine dokunmayın.
- `conftest.py` içinde **otomatik bir fixture** `tkinter.messagebox` çağrılarını
  engellemeden kaydeder; böylece hata pencereleri testi bekletmez. Bir test
  messagebox çağrısını doğrulamak istiyorsa kaydedilen çağrılara bakar.
- Sürüm/şema numarası testlerde sabitlenmiş olabilir: kütüphane şeması
  değiştirdiğinizde `SCHEMA_VERSION` değerini kontrol eden testleri güncelleyin
  (arama: `SCHEMA_VERSION`, `== 16`).
- `tests/regression/golden_calculations.json` hesap ve formül adımlarının altın
  değerleridir. Bilinçli bir değişiklikte güncelleyin ve nedenini commit mesajına
  yazın; plansız sapma bir hatadır.
- Excel ile karşılaştırma gibi yineleme içeren hesaplarda sapmayı testte **açık
  bir toleransla** yazın.
- Rapor içeriğini doğrulayan testler üretilen `.docx` dosyasını okur:
  `tests/report_text.py` içindeki `docx_text(bytes)` (paragraflar ve tablo hücreleri
  gövde sırasıyla) ve `word_text(report)` (`render_word` çıktısı) yardımcılarını
  kullanın. Sayılar `ReportLanguage.number` biçimindedir (örn. `1,947`; `945,00`).
- Bir testte SQLite bağlantısını bir dosyayı taşımadan/silmeden önce kullanıyorsanız
  `contextlib.closing` ile **gerçekten kapatın**; `with sqlite3.connect(...)` bağlantıyı
  kapatmaz ve Windows'ta dosyayı kilitli bırakır.

### 4.4 Yardımcı betikler

`YSH\tools\`:

| Betik | Ne yapar |
| --- | --- |
| `ekran_goruntuleri.py` | Geçici veri klasörüyle uygulamayı açar, her sekmenin ve başlıca diyalogların PNG'sini kaydeder (Pillow gerekir). Gerçek verinizi etkilemez. Kılavuz görselleri için `--kilavuz`; bkz. 4.5. |
| `source_audit.py` | Mühendislik kaynak envanteri ve katalog tamlığı denetimi (yalnızca okuma; kullanıcı veritabanına yazmaz). |

### 4.5 Kılavuz ekran görüntülerini güncelleme

Kullanım Kılavuzu `docs/ekranlar/` altındaki PNG'lere bağlanır. Arayüz değiştiğinde
görüntüleri yeniden üretin (Windows, Pillow, sanal ortam açık; çalışırken fareyi
oynatmayın ve pencerenin üstünü kapatmayın, yaklaşık 1–2 dakika):

```powershell
python YSH\tools\ekran_goruntuleri.py --kilavuz docs\ekranlar
```

`--kilavuz` yalnızca `docs\KULLANIM_KILAVUZU.md`'nin bağlandığı PNG'leri (her
`ekranlar/…png`; şu an 19 dosya) kaydeder; başka görüntü ve `rapor.txt` yazmaz, bu yüzden
`docs\ekranlar`'da takip dışı dosya oluşmaz ve ardından `git status --short` yalnızca
değişen PNG'leri gösterir. Kılavuzun bağladığı bir görüntü üretilemezse konsola `FAIL`
yazılır ve betik 1 ile çıkar. Kılavuza yeni bir görüntü bağlarken önce betiğin o adı
ürettiğinden emin olun.

Seçeneksiz çalıştırma (`python YSH\tools\ekran_goruntuleri.py [klasör]`, varsayılan
klasör `ekran_goruntuleri`) inceleme içindir: her aile için sekmeleri (`01_yakit_*`,
`02_yangin_*`, `03_deniz_suyu_*`), sayfa kaydırılıyorsa alt kısmı (`*_alt`), boru sonucunu
ve formül adımlarını (`10_`–`13_`), kütüphane pencerelerini (`20_`–`24_`) ile proje
ayarları, geçmiş ve yeni proje pencerelerini (`30_`, `31_`, `33_`) kaydeder; `rapor.txt`
hangi görüntünün üretilemediğini yazar. Bu çıktıyı `docs\ekranlar`'a yazdırmayın
(kılavuzda kullanılmayan dosyalar orada takip dışı kalır). Görüntüler gerçek kullanıcı
verisi içermez (geçici veri klasörü kullanılır).
Kılavuzdaki her `ekranlar/…png` bağlantısının
dosyası olmalıdır; eksik bağlantıyı şöyle bulun:

```powershell
Select-String -Path docs\KULLANIM_KILAVUZU.md -Pattern 'ekranlar/[^)]+\.png' -AllMatches |
  ForEach-Object { $_.Matches.Value } | Sort-Object -Unique |
  Where-Object { -not (Test-Path ("docs\" + $_)) }
```

---

## 5. Veritabanı ve şema

İki SQLite dosyası vardır: `projects.db` (şema sürümü 1) ve `libraries.db`
(şema sürümü **16**, `LibraryDatabase.SCHEMA_VERSION`).

- **Kütüphanenin geçiş zinciri yoktur.** `database/library_schema.py` tüm tabloları,
  indeksleri ve fabrika tohum verilerini son hâliyle tek adımda
  (`create_library_schema`) oluşturur; `LibraryDatabase.create_schema` bunu
  `database/migrations.py::migrate` ile **tek SAVEPOINT içinde** uygular. Hata olursa
  her şey geri alınır (`MigrationError`). Daha yeni bir sürüm reddedilir.
- **Eski kütüphane dosyası** (16'dan küçük sürüm ya da sürümsüz eski dosya)
  `LibraryDatabase.initialize()` tarafından silinmeden `…\YSH\backups\libraries-v<eski>-<zaman>.db`
  olarak taşınır ve yeni bir kütüphane oluşturulur. Eski kütüphanedeki kullanıcı
  düzenlemeleri yeni dosyaya aktarılmaz.
- Adımlarda `executescript` **kullanılmaz** (örtük commit yapar).
- `projects.db` için `BaseDatabase.initialize()` şema sürümü eski olan mevcut bir dosyayı
  geçişten önce SQLite yedekleme arayüzüyle `…\YSH\backups\<ad>-v<eski>-<zaman>.db`
  olarak kopyalar ve en yeni 5 kopyayı tutar (en iyi çabayla; başarısız olursa uyarı yazılır).

### Kütüphane şemasını değiştirmek

Henüz yayımlanmış bir sürüm yokken en basit yol **temel şemayı düzenlemektir**:
tabloyu/tohumu `database/library_schema.py` içinde değiştirin ve
`LibraryDatabase.SCHEMA_VERSION` ile `BASELINE_VERSION` değerlerini bir artırın;
böylece eski dosyalar yedeğe alınır, yeni dosya oluşturulur. Kullanıcıların elindeki
kütüphaneyi koruyarak değiştirmek gerekiyorsa (yayından sonra):

1. `database/library_v<N>.py` içinde `create_v<N>_schema(connection)` yazın (tip
   ipuçlu, docstring'li). **Veri geçişleri idempotent olmalı** ve yalnızca
   *dokunulmamış fabrika satırlarına* uygulanmalıdır: `is_system = 1` ve beklenen
   **eski değer** koşuluyla `UPDATE`. Yeni satır için `INSERT OR IGNORE` ve sabit
   kimlik (`uuid5`) kullanın. Mevcut satırın değerini değiştirmek `INSERT OR IGNORE`
   ile **olmaz**; açık `UPDATE` yazın.
2. `LibraryDatabase.create_schema` içindeki `steps` sözlüğüne `N: create_v<N>_schema`
   ekleyin, `SCHEMA_VERSION = N` yapın ve `BASELINE_VERSION` değerini **değiştirmeyin**
   (yoksa o sürümden eski kütüphaneler yeniden yedeğe alınır).
3. Fabrika tohum verisini (`library_schema.py`, `MaterialService._seed`) yeni değerle de
   güncelleyin ki yeni kurulumda aynı değer çıksın.
4. Testleri güncelleyin: şema sürümü numaraları (`SCHEMA_VERSION`, `== 16`) ve
   yeni adım testi (bkz. `tests/test_upgrade_backup.py`).
5. `YSH/docs/CHANGELOG.md` ve `database/MIGRATIONS.md` dosyasını güncelleyin.

Malzemeler tohumdan değil, **ilk kullanımda** `MaterialService._seed()` ile
oluşturulur (değerler `services/material_seed.py` içindedir); bu yüzden ham bir
veritabanı testinde malzeme satırını elle eklemeniz gerekir.

---

## 6. Kütüphane verisi ekleme veya değiştirme

**Kaynak önceliği.** Bir hesap kuralı veya veri için kaynak seçerken sıra şudur:
(1) Türk Loydu'nun (veya proje belgelerinin atıf yaptığı kaynağın) **en güncel baskısı** esas alınır
ve değer `reporting/reference_catalog.py` içinde atıfla birlikte bildirilir;
(2) o hesap/veri için hiçbir kaynak metni yoksa proje hesap belgelerindeki değer alınır ve
**D243 değeri / ölçütü** olarak tanımlanır (örnek: yakıt hattı 7 m/s; deniz suyu hattı 3 m/s, CDA 3,5 ve Wärtsilä 4,5 m/s değerlerinden küçük olduğu için). Belge ile kaynak metni
çelişirse kaynak metni geçerlidir ve fark referans satırında not edilir (örnek: TL Tablo 8.7'de
DN250/DN300 için 3,0 / 3,5 mm; deniz suyu belgesi 4 mm yazar, uygulama TL değerini kullanır).

**Yüzey pürüzlülüğü kararı.** TL Kısım 107'nin (Ocak 2022) taranabilen bölümlerinde boru
pürüzlülüğü, sürtünme katsayısı veya akış hızı verisi bulunmadı (9. bölümün sabit sistem
sayfaları okunamadı); bu yüzden TL'den alınacak bir değer yoktur.
Uygulamadaki mutlak pürüzlülük değerleri Hydraulic Institute Data Tool, Tablo 3.A.1
(2024-07-19) kaynağından gelir ve referans listesinde bildirilidir; ikinci kural (belge değeri)
yalnızca hiçbir kaynak yokken işler, bu yüzden bu değerler korunur. Proje belgelerinin Moody
grafiğinden okuduğu pürüzlülükler (karbon çelik 0,035 mm, CuNi 0,002 mm; uygulamada 0,045 ve
0,0015 mm) Colebrook-White ile sürtünme katsayısını %1'den az değiştirir. Belgedeki
f değerleri grafik okuma ve yuvarlama farkı taşıdığı için uygulama sonuçlarından biraz
büyüktür (deniz suyu belgesi 0,0145; uygulama yaklaşık 0,0125).

**Boru standardı / ölçüleri.** `database/en_10220_pipe_size_seed.py` ve
`asme_b36_19_pipe_size_seed.py` DN, dış çap, et kalınlığı ve iç çap
(`round(OD − 2·s, 6)`) tablolarını tutar. Standart kodları
`EN_10220`, `ASME_B36_19_SCH10S`, `ASME_B36_19_SCH5S`; görünen adlar
"EN 10220 / ISO 4200", "ASME B36.19M SCH 10S/5S".
Mevcut bir DN'nin değerini düzeltmek için tohumu değiştirin ve şema sürümünü artırın
(bkz. 5).

**Malzeme.** Değerler `MaterialService._seed()` ve `services/material_seed.py`
(`STEEL_DESCRIPTIONS`, `p235tr2_material`) içindedir. Her değerin
**kaynağı** (`source`) ve açıklaması olmalı; Formül görünümü bu kaynağı gösterir
(bkz. 7). Mevcut kararlar: AISI 304L Rp0,2 = 180 MPa ve AISI 316L = 190 MPa
(EN 10216-5; ASTM A312 her ikisi için 170 MPa verir); ST37 = 235; ST52 = 355.

**Akışkan.** Yoğunluk kayıtları `property_records` içindeki `density` satırlarıdır.
Hidrolik sekmelerde, yakıt ailesi için **yoğunluk bilgisi olmayan** akışkanlar
`EngineeringCatalogService.selectable_fluids()` ile listeden çıkarılır
(`source_min/max/nominal/default_value`'dan hiçbiri yoksa). Bir yakıtın
yoğunluğunu kaynakla ekleyince kendiliğinden listede görünür.
Akışkan etiketleri `ui/fluid_labels.py` ile üretilir: kod, adın içinde zaten
geçiyorsa gösterilmez.

---

## 7. Hesap ve Formül görünümü

Hesap sonucu bir `CalculationSnapshot` içinde donar (girdiler, tam hassasiyetli sonuç,
bağlam, provenance ve `FormulaStep`'ler). Formül görünümü, Geçmiş ve Word raporu bu
donmuş veriden okur.

`engineering/formula/*.py` (örn. `pipe.py`) `FormulaStep` üretir:

```python
step("pipe.Di", "Di", value, "mm", "formula2.standard_selection", (), 1,
     selection_reason=SelectionReason.PIPE_STANDARD, sources=(source,))
```

- `step_id` (`pipe.D`, `pipe.Di`, `pipe.stress`, `pipe.s0`, `pipe.b`, `pipe.c`,
  `pipe.wall` …) adım **kimliğidir**; arayüz (örn. "Formül" düğmesinin adıma
  gitmesi) sıraya değil kimliğe bağlanmalıdır.
- `display_order` yalnızca gösterim sırasıdır. Boru için sıra: D(0), Di(1),
  σallow(2), s0(3), b(4), c(5), tolerans/minimum(6), s(7), seçilen et ve gerçek
  hız(8). Sırayı değiştirirseniz `tests/regression/golden_calculations.json`
  dosyasını da güncelleyin.
- **Kaynak gösterimi:** `SourceReference(source_type=…, document=…, notes=…)`.
  Kütüphane malzemesi seçildiğinde σallow adımı `MATERIAL_STANDARD` kaynağını
  (`trace['material']['source']`), Di adımı `PIPE_STANDARD` kaynağını okunur ad
  (`_standard_label`) ve ASME için "NPS 5 / DN125: OD 141.3 mm" notuyla gösterir.
  CuNi sabit gerilmesi (`TL_RULE`/`PROJECT_CRITERION`) kendi kaynağını taşır.
- **Word raporu.** `reporting/` tek rapor hattıdır (PDF hattı kaldırıldı; arşiv notu
  `docs/arsiv/phase18_pdf_reports.md`). `reporting/presentation.py` donmuş kaydı rapor
  modeline çevirir, `reporting/word_renderer.py::render_word` A4 `.docx` üretir
  (`python-docx`), `reporting/word_export.py::export_word` dosyaya yazar,
  `reporting/word_presentation.py::ReportLanguage` metin/sayı/durum biçimlendirir ve
  yerel dosya yollarını (`redact`) rapordan çıkarır. Arayüz tarafı
  `ui/dialogs/word_report.py::save_snapshot_word`; sayfalarda düğme `_word_button`,
  donmuş kayıt `_word_snapshot`, güncellik kapısı `MainWindow._word_is_current`.
  Rapor hesap yapmaz; yalnızca donmuş veriyi gösterir.
- Yeni bir hesap modülü ekliyorsanız: saf hesap `engineering/<modül>/` içinde,
  servis `services/` içinde, `FormulaStep` üretimi `engineering/formula/` içinde
  olur ve arayüz yalnızca bunları çağırır.

---

## 8. Arayüz kuralları

Tkinter ile çalışırken karşılaşılan, tekrar eden tuzaklar:

- Çerçeve (`ttk.Frame`) iç boşluğu `padding=` ile **widget'ın kendisinde**
  verilmelidir; üst çerçeveden dolgu beklemeyin.
- Görev çubuğu düğmesi olmayan diyaloglar öne gelmeyebilir: `grab_set`, `lift`
  ve `focus_force` (gerekirse `after_idle` ile) çağırın
  (`ui/dialogs/project_engineering_context.py`).
- Artan genişliği ağırlığı olan (`weight=1`) bir **sütuna** verin; aksi hâlde
  ipucu metinleri ile alanlar arasında boşluk açılır.
- Pencere geri çağrılarında yakalanmamış hata uygulamayı kapatmaz:
  `YSHApplication._report_callback_exception` hatayı günlüğe yazar ve kullanıcıya
  **5 saniyede bir** en fazla bir uyarı penceresi gösterir. Yine de kendi
  kodunuzda beklenen hataları yakalayıp kullanıcıya anlamlı mesaj verin.
- Messagebox'ları üst pencere (`parent=`) belirterek açın.
- Düğme, kenar çubuğu ve şerit ölçüleri testlerle sabitlenmiştir
  (`test_project_sidebar_correction_phase16`, `test_ui_polish_phase15` …); ölçü
  değişikliğinde testleri bilinçli güncelleyin.
- **Sayı gösterimi.** Kullanıcı ondalık ayırıcı olarak nokta ya da virgül yazabilir
  (`engineering/input_parsing.py` ikisini de kabul eder), ama arayüzün **gösterdiği her
  sayı virgüllüdür**. Alanlara ve etiketlere sayı yazarken `str(değer)` ya da f-string
  kullanmayın: yuvarlamadan, düzenlenebilir metin için `ui/formatting.py::format_input_number`,
  yuvarlanmış sonuç gösterimi için `format_user_number` kullanın. Raporlar dil ayarına göre
  biçimlenir (`ReportLanguage.number`) ve bu kuralın dışındadır.
- Kütüphane kayıtlarının (malzeme, yüzey durumu, akışkan, kural adı) İngilizce saklanan
  metinlerini listelerde ve etiketlerde **ham göstermeyin**: etiketi
  `i18n/catalog_text.py::catalog_text(translate, metin)` ile üretin, ama kayıt
  değerini (karşılaştırma ve kaydetme için) ham metin olarak tutun. Aynı Türkçe etiketi
  iki farklı ham metin üretirse çakışmayı ayırt edin. Yeni bir fabrika kaydı eklerken
  Türkçe karşılığını `catalog_text.py::PAIRS` içine ekleyin.
- Hesap sayfalarının birbirine benzemesi için `ui/widgets/` altındaki ortak
  bileşenleri (`engineering_page_context`, `engineering_selection`,
  `engineering_components`) kullanın.

---

## 9. Çeviri (TR/EN)

- Tüm kullanıcı metinleri `i18n/messages_tr.py` ve `i18n/messages_en.py` içinde,
  **aynı anahtar kümesiyle** durur. Bir anahtarı yalnızca bir dile eklemek testleri
  bozar. Yeni anahtarları dosyaların **sonuna** `MESSAGES.update({...})` ile
  ekleyin; mevcut satırları gereksiz yere değiştirmeyin.
- Birim ve sembol adları `i18n/terminology.py` içindedir (`TERMS_TR` / `TERMS_EN`,
  örn. `"Pb": "Akışkanın buharlaşma basıncı"`).
- Arayüz Türkçe önceliklidir; İngilizce karşılık eksiksiz olmalıdır.
- Veri (katalog) metinleri için `i18n/catalog_text.py::catalog_text` kullanılır.
- Metin koduna gömülmez; bir anahtarla çağrılır.

---

## 10. Paketleme ve yayın

### 10.1 Sürüm numarası

Tek kaynak: `YSH/product.py::PRODUCT_VERSION` (şu an `4.0.0`). Aynı numara şu
yerlerde de yazılıdır ve **bir test (`test_installer_packaging`) birbirine eşit
olduklarını denetler**: `pyproject.toml` (iki dosya), `build/version_info.txt`
(`filevers`, `prodvers`, `FileVersion`, `ProductVersion`) ve
`build/installer/ysh.iss` (`MyAppVersion`). Sürüm yükseltirken hepsini birlikte
değiştirin.

### 10.2 Derleme

PyInstaller **onedir** paketi (`build/ysh.spec`, `console=False`, UPX kapalı,
D243 ikonu). Gereksinimler: Python 3.14 x64, PyInstaller 6.22.3,
PyInstaller-hooks-contrib 2026.8, eşleşen **Tcl/Tk 9.0.x** betikleri.

```powershell
.\build\build_exe.ps1 -PythonPath .\.venv314\Scripts\python.exe
# Python'un Tcl/Tk betikleri bulunamıyorsa:
.\build\build_exe.ps1 -PythonPath .\.venv314\Scripts\python.exe `
  -TclLibrary C:\BuildResources\tcl9.0 -TkLibrary C:\BuildResources\tk9.0
```

`-SkipTests` eklenirse tam pytest atlanır; yalnızca **aynı commit'in tam testi zaten
geçmişse** kullanın (yayın öncesi son sürümde atlamayın).

Betik, `docs\KULLANIM_KILAVUZU.docx` ve `docs\GELISTIRICI_KILAVUZU.docx` dosyalarını (varsa)
sondadan sonra `D243` klasörüne `Kullanim_Kilavuzu.docx` ve `Gelistirici_Kilavuzu.docx`
adlarıyla kopyalar, yani ikisi de ZIP'e girer; dosya yoksa ya da `.md`'den eskiyse uyarı verir.
Word dosyalarını sürümden hemen önce, ekran görüntüleri güncellendikten sonra yeniden
üretip `docs\` altına commit edin (pandoc ile):

```powershell
pandoc docs/KULLANIM_KILAVUZU.md -f gfm -t docx --resource-path=docs -o docs/KULLANIM_KILAVUZU.docx
pandoc docs/GELISTIRICI_KILAVUZU.md -f gfm -t docx --resource-path=docs -o docs/GELISTIRICI_KILAVUZU.docx
```

`-ProbeOptional` eklenirse sonda başarısız olsa bile ZIP üretilir, adı
`D243_V4_Windows_x64_UNVERIFIED.zip` olur (yalnızca elle deneme için; yayın değildir).

Betik sırasıyla: tam pytest → PyInstaller → doğrulama klasörüne kopya ve
**paket sondası** (`build/package_probe.py`; gerçek Tk, PNG/MathText/TkAgg,
SQLite bütünlüğü, hesaplar, Kütüphane, Geçmiş) → sonda başarılıysa
`dist\D243_V4_Windows_x64.zip` ve SHA-256. İlk adım 25–30 dakika sürer. Çıktı
`dist\D243\D243.exe` ve `_internal` klasörüdür; **ikisi birlikte** dağıtılır.
`build/README_BUILD.md` ayrıntıları ve geçmiş kabul kayıtlarını içerir.

Paket; kaynak ağaç, test, sanal ortam, günlük ya da kullanıcı veritabanı
içermemelidir. Veri `%LOCALAPPDATA%\YSH` altında oluşur.

### 10.3 Yayın kontrol listesi (başka bilgisayarlarda kullanım için)

1. Sürüm numarasını güncelleyin (10.1) ve `CHANGELOG`'u yazın.
2. Windows'ta **tam test paketi** temiz geçsin.
3. `build_exe.ps1` ile paketi üretin; sonda başarılı olsun.
4. **Eski veriyle yükseltme denemesi:** önceki sürümün gerçek `libraries.db` ve
   `projects.db` kopyalarıyla yeni paketi açın. Projelerin yükseldiğini ve yedeğin
   `backups\` klasöründe oluştuğunu doğrulayın. Kütüphane için beklenen davranış:
   şema sürümü baseline'dan (16) küçükse eski dosya silinmeden
   `backups\libraries-v<eski>-<zaman>.db` olarak taşınır ve yeni kütüphane oluşur
   (kullanıcının eski kütüphane düzenlemeleri taşınmaz; yayın notunda belirtin).
   16 ve üstü sürümlü kütüphane aynen kalmalıdır.
5. **Temiz makine denemesi:** Python/geliştirme araçları olmayan bir Windows'ta
   ZIP'i çıkarıp çalıştırın; ilk açılış, proje oluşturma, her modülden bir hesap,
   Formül, Geçmiş, Word raporu ve kapanışı deneyin. Farklı ekran ölçeklemelerinde
   (%100/125/150) pencerenin sığdığını kontrol edin.
6. İmzalama: paket varsayılan olarak **imzasızdır**; Windows SmartScreen uyarısı
   çıkabilir. Başka kişilere dağıtılacaksa bir kod imzalama sertifikasıyla
   `D243.exe` imzalanmalıdır (imza ortamı bu depoda yoktur). İmzalanmadıysa
   kullanıcıya Kullanım Kılavuzu 1. bölümdeki notu iletin.
7. ZIP'in SHA-256 değerini yayın notuna yazın.
8. Etiket: `git tag -a D243-V4.0.0 -m "…"` ve `git push origin D243-V4.0.0`.
9. `docs/arsiv/V2_FINAL_RELEASE.md` benzeri bir yayın kaydı yazın (sürüm, commit, test
   sonucu, paket boyutu/hash, yapılan ve yapılmayan doğrulamalar).

Kurulum sihirbazı (`build/installer/ysh.iss`, Inno Setup) isteğe bağlıdır ve
eski YSH adıyla yazılmıştır; kullanılacaksa D243 adı ve yeni sürümle güncelleyin.

---

## 11. Günlük, veri yolu ve hata yönetimi

`paths.py::ApplicationPaths` tüm yolları verir:

| Özellik | Yol |
| --- | --- |
| `user_root` | `%LOCALAPPDATA%\YSH` |
| `data_directory` | `…\data` (`projects.db`, `libraries.db`, `settings.json`) |
| `logs_directory` | `…\logs` (`ysh.log`) |
| `backups_directory` | `…\backups` (proje yükseltme yedekleri ve kenara alınan eski kütüphane dosyaları) |
| `resource_root` | Kaynakta depo, pakette paket içi kaynaklar |

`app.py::configure_logging` **döndürmeli** günlük kullanır (`RotatingFileHandler`,
1 MB, 3 yedek). Günlük dosyası açılamazsa standart hataya düşer. Başlangıç satırı
sürümü, Python, çalışma modu ve veri yollarını yazar.

`main.py`, başlatma sırasında yakalanmayan hatayı günlüğe yazar ve bir hata kutusu
gösterir. Çalışma sırasındaki geri çağrı hataları için bkz. 8.

---

## 12. Git iş akışı

- Geliştirme dalı: `feature/visual-identity` (V3 öncesi `d243-v2-handoff` ve
  `V2-FINAL` etiketi `c9c8dfe`). Büyük işleri ayrı dallarda yapıp
  `--ff-only` ile birleştirmek çakışmayı azaltır.
- Commit'ler küçük ve açıklayıcı olmalı; ne **ve neden** yazın.
- Çalışma dosyaları ve referans çalışma kitapları depoya girmez
  (`.gitignore`: `YSH/work/`, `docs/references/*.xlsx`, `.venv*`, `dist/`).
- Yazar bilginizi kontrol edin: `git config user.email` GitHub hesabınızdaki
  bir adres olmalı; yer tutucu kalmasın.
- Birleştirmeden/etiketlemeden önce tam test paketini Windows'ta çalıştırın.
- Yapay zekâ destekli commit'lerde kullandığınız model adını ve oturum
  bağlantısını commit sonuna yazma alışkanlığı (örn. `Co-Authored-By:`) varsa
  gerçek modelle eşleştirin.

---

## 13. Bilinen sınırlar ve açık işler

**Programda olmayan hesaplar (bilerek).** Nozul debisi (cihaz ve K tanımı kararı
yok) ve deniz suyu özellikleri/Hazen-Williams uygulanabilirliği (kaynak yok).
Ayrıntı: `docs/arsiv/fire_fighting_source_decisions.md`.

**Doğrulanmamış ya da eksik veri.**
- ASME B36.19M tablosunun **DN350–DN600** değerleri (5S/10S: 3,962/4,775; 4,191/4,775;
  4,191/4,775; 4,775/5,537; 5,537/6,35 mm) 2026-12-02'de üç ikincil kaynakla (htpipe,
  Project Materials inç tablosu, Alleima katalog boyutları) karşılaştırıldı ve
  uyuştu; inç değerleri 25,4 ile çarpılınca tohumdaki milimetre değerleri çıkıyor.
  Standardın kendi metni görülmedi. Standardın güncel adı **ASME B36.19-2022**
  ("M" yok; B36.19M-2018'in revizyonu) ve içeriği bu karşılaştırmada incelenemedi;
  değerlerin 2022 baskısında değişip değişmediği doğrulanmadı.
- EN 10220 duvar kalınlıkları satır satır kontrol edilmedi (EN 10220:2002 Tablo 1,
  ISO 4200:1991 Tablo 2 ile aynıdır; standart metni erişilebilir olmadığı için
  2026-12-02'de de doğrulanamadı).
- CuNi10Fe1Mn için yalnızca EEMUA 234/1 **16 bar serisi** önerilir (20 bar serisi ve sıcaklık
  denetimi kaldırıldı). Tasarım basıncı 16 bar'ı aşarsa standart et önerilmez; sonuç notu
  16 bar ve 38 °C sınırını bildirir.

**Kod borcu.**
- Yaklaşık 295 public sınıf/işlevde (iç içe tanımlar dahil) docstring yok; bunların
  yaklaşık 130'u `ui/` altındadır, kalanı `engineering/fire`, `engineering`,
  `reporting`, `core` ve `database` içindedir. `services/` ve `repositories/`
  ana API'si tamamlandı.
- `ui/main_window.py` (~1800 satır) ve `ui/pages/pipe_design_page.py` (~1700 satır)
  çok büyüktür; bazı sayfalar sıkıştırılmış stilde yazılmıştır.
- Tip ipuçlarının tamlığı `mypy` ile ölçülmemiştir.
- Tam test paketi yavaştır (25–30 dk); ayrı bir hızlı küme faydalı olur.
- "Formül" düğmesi şimdilik yalnızca Boru Tasarımı sayfasında vardır.

---

## 14. Sorun giderme

| Belirti | Olası neden / çözüm |
| --- | --- |
| Testler `ModuleNotFoundError: tkinter` verir | Tk kurulu olmayan ortam; bkz. 4.2. Windows'ta Python'u Tcl/Tk ile kurun. |
| Tam test paketi saatlerce sürüyor | Bir test messagebox'ta beklemiş olabilir; `conftest.py` fixture'ı bunu engeller. Takılan testi `-o faulthandler_timeout=60` ile bulun. |
| `Python 3.14` ortamı bulunamıyor | `.venv314` oluşturun (bkz. 1). Başka Python sürümü kullanmayın. |
| PyInstaller "Tcl/Tk betikleri yok" der | `-TclLibrary`/`-TkLibrary` ile eşleşen betik klasörlerini verin (10.2). |
| Paket açılıyor ama kaynak/ikon yok | Paket sondası bunu yakalar; `ysh.spec` içindeki `datas` ve `resource_root` mantığına bakın. |
| Geçiş testi "== 16" diye düşüyor | Şemayı yükselttiniz; sürüm numaralı testleri güncelleyin (5). |
| Golden regresyon testi düşüyor | Hesap ya da formül adımı değişti; bilinçliyse JSON'u güncelleyin, değilse hatayı bulun. |
| Kütüphane değişikliği kullanıcıda görünmüyor | Şema sürümünü artırmadıysanız mevcut kütüphane dosyası yeniden oluşturulmaz; sürümü artırın (5). Sürüm artınca eski dosya yedeğe alınır ve düzenlemeler yeni dosyaya taşınmaz. |
