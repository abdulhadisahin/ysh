# D243 — Geliştirici Kılavuzu

**Sürüm 5.0.0** · Python 3.14 · Tkinter · SQLite · Windows · çevrimdışı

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
docs/                    Kullanıcı ve geliştirici kılavuzları (.md ve .docx), sürüm kayıtları
                         (SURUM_KAYDI_V4.md: etiket, ZIP boyutu ve SHA-256, bilinen sınırlar; SURUM_KAYDI_V4_5.md ve
                         SURUM_KAYDI_V5.md: kaynak sürümleri, exe yok)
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
  resources/             Logo, ikonlar (icons/toolbar: araç çubuğu), görseller
  tools/                 Yardımcı betikler (ekran görüntüsü, araç çubuğu ikonları, denetimler)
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
  (arama: `SCHEMA_VERSION`; yeni testlerde sabit sayı yerine `LibraryDatabase.SCHEMA_VERSION` kullanın).
- `tests/regression/golden_calculations.json` hesap ve formül adımlarının altın
  değerleridir. Bilinçli bir değişiklikte güncelleyin ve nedenini commit mesajına
  yazın; plansız sapma bir hatadır.
- Excel ile karşılaştırma gibi yineleme içeren hesaplarda sapmayı testte **açık
  bir toleransla** yazın.
- `tests/test_save_open_integrity.py` kaydet/aç katmanını ekransız sınar: kayıt kapatıp açınca belge birebir geri gelir (Türkçe harfler, uç sayılar, 200 bin karakter), kaydet-aç döngüsü belgeyi değiştirmez, her ad alanı kendi çözücüsünce okunur, bozuk ya da daha yeni dosya kontrollü hatayla reddedilir ve açık proje korunur. Gerçek pencerelerle sınama için `tools\kaydet_ac_denetimi.py` (4.4). `tests/test_no_code_hidden_in_comments.py` bir yorumun arkasında kalmış (çalışmayan) kod olmadığını ve her sayfanın `load_state` içinde kaydettiğini geri yüklediğini sözdizimi ağacıyla denetler; gerçek pencereli karşılığı `tests/test_save_open_realtk.py` (yalnızca Tk olan bilgisayarda çalışır). `tests/test_rules_changed_without_velocity.py` hız değeri olmayan bir hesabın (et kalınlığı, pompa tasarımı) kural değişikliğiyle "bağlam değişti" sayılmamasını sınar.
- `tests/test_word_report_numbers.py` Word raporlarını ekransız sınar: raporun sonuç sayıları, **raporun kendi girdilerinden** bağımsız olarak yeniden hesaplanır (ayrı Colebrook çözücüsü, kapalı biçimli cebir; Basma, Emme, Boru Tasarımı, Transfer), her sayı Word tablosunda etiketi ve birimiyle aynı satırda ve gösterilen basamağa kadar doğru bulunur, rapora boru seçimi UUID'si gibi saklanan kimlikler girmez, her modülün ve yangın raporunun Türkçe metni `tools/turkce_siniflandirma.py` ile sınanır. `tests/test_word_denetimi.py` aynı katmanın gerçek pencere aracının (`tools/word_denetimi.py`) saf yardımcılarını sınar (ekrandaki sayıyı okuma, ekranın yuvarladığı gibi yuvarlama, Word metnini okuma, rapor dosyası ve çıkış kodları).
- `tests/test_calculation_accuracy.py` hesapların **bağımsız doğruluk** testidir (yarım
  saniyede çalışır, Tk ve veritabanı gerekmez; hesap koduna dokunduktan sonra ilk bunu
  çalıştırın). Referansları programın kendi aritmetiğinden almaz: ayrı bir Colebrook
  çözücüsü (ikiye bölme), tam SI Darcy-Weisbach ve Hagen-Poiseuille, `statistics`
  regresyonu, kapalı biçimli cebir, Moody çizelgesi değerleri ve elle yazılmış sayılar
  (türetimi yanındaki yorumda). Basma/Emme katsayıları proje kabullerinden gelir
  (`engineering/assumptions.py`): varsayılan tam SI'dır ve test bunu bağımsız denklemlerle
  1e-12'ye kadar doğrular; Excel'in 6,4×10⁶ ve 6400 katsayıları (`EXCEL_ASSUMPTIONS`) tam SI
  sabitinden %0,35 yüksektir, bu oran testte bilerek sabitlenmiştir, değişirse Excel yöntemini
  seçen projelerin sonuçları değişir. Hesap formülüne yeni bir
  dal eklerseniz referansını da bu dosyaya, programın koduna bakmadan yazın.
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
| `turkce_denetimi.py` | Türkçe sürümde her şeyin Türkçe olduğunu denetler: geçici veri klasörüyle uygulamayı açar; yakıt, yangın ve deniz suyu projelerinin boş sayfalarını, örnek projeyi, "Hesapla" düğmelerine basıldıktan sonraki uyarıları, kütüphane pencerelerini (tüm kategoriler), proje ayarlarını, geçmişi, yeni proje penceresini, ipuçlarını ve ileti kutularını dolaşır; İngilizce okunan, çeviri anahtarı gösteren ya da doldurulmamış `{yer tutucu}` kalan her metni raporlar. Tam çalıştırma ayrıca her kütüphane listesinde satırlar seçerek ayrıntı panellerini de okur. `--statik` yalnızca katalogları ve geçici bir kütüphane veritabanındaki tüm fabrika kayıtlarını denetler (pencere gerekmez). Ekranda kod olarak görünen simgeler (`FRESH_WATER` gibi) rapor F bölümünde bilgi olarak ayrıca listelenir. Çıktı: `turkce_denetimi_raporu.txt` (düzeltilecekler), `turkce_denetimi_tum_metinler.txt` (görülen tüm arayüz metinleri). Gerçek verinizi etkilemez. Sınıflandırıcı `turkce_siniflandirma.py` Tk gerektirmez ve `tests\test_turkce_denetimi.py` ile sınanır; yeni bir kaynak başlığı ya da özel ad gerekirse `ALLOWED_PHRASES`'a eklenir. |
| `kaydet_ac_denetimi.py` | Kaydetme ve açmanın hiçbir şeyi kaybetmediğini ya da değiştirmediğini denetler: geçici veri klasörüyle uygulamayı iki kez, ikinci kez yeni bir süreç olarak açar. Hesaplanmış örnek projeyi ve yakıt, deniz suyu ve yangın için her girdisi (kutu, seçim, işaret, liste) kendi değerini taşıyan birer proje kurar; "Hesapla" düğmelerine basar, kaydeder, kapatır, yeniden açar ve sayfaların gösterdiği girdileri, kaydedecekleri durumu ve yeniden "Hesapla" sonuçlarını kaydedilenle karşılaştırır; ikinci kaydın ilkiyle aynı olduğunu da bakar. `python YSH\tools\kaydet_ac_denetimi.py [cikti_klasoru]` (yaklaşık iki dakika, fareye dokunmayın); `kaydet_ac_raporu.txt` yazar. Çıkış kodu 0 = sorun yok, 1 = düzeltilecek fark var, 3 = denetim bitmedi. Yalnızca "Hesapla" ile biten düğmelere basar ("Tüm Hesaplar (Word)" değil); açılmak istenen her dosya penceresine "iptal" yanıtı verir (rapor bölümü W), programın günlüğe yazdığı hataları rapora kopyalar (bölüm L) ve açılış sonrası "mühendislik bağlamı değişti" diyen sayfanın nedenini rapor başlığında açıklar. Pencere ortak yardımcıları `pencere_ortak.py`'dedir. Karşılaştırma işlevleri Tk gerektirmez (`kaydet_ac_karsilastirma.py`, `tests/test_kaydet_ac_karsilastirma.py`). |
| `word_denetimi.py` | Word raporlarının ekranla aynı sayıları taşıdığını ve Türkçe olduğunu denetler: geçici veri klasörüyle uygulamayı iki aşamada açar (kendini ayrı süreç olarak başlatır); örnek projeyi ve yakıt, deniz suyu ve yangın projelerini kurar, "Hesapla"ya basar, her sekmenin gerçek "Word" düğmesine (ve "Tüm Hesaplar (Word)" düğmesine) basar; kaydetme penceresini geçici klasördeki bir dosya yoluyla yanıtlar. Her dosyada şunlara bakar: açılıyor mu, boş değil mi, proje adı var mı (F); metinde Türkçe olmayan söz, açık anahtar, yer tutucu, `None`/`nan` var mı (T); raporun sonuç ve girdi sayıları o sekmenin ekranında, ekranın gösterdiği basamağa yuvarlanmış olarak var mı (N, G); birleşik raporda tek raporların sayıları var mı (B). `python YSH\tools\word_denetimi.py [cikti_klasoru]` (birkaç dakika, fareye dokunmayın); `word_raporu.txt` ve her raporun `word\NN_ad.docx` kopyasını yazar. Çıkış kodu 0 = sorun yok, 1 = düzeltilecek fark var, 3 = denetim bitmedi. Saf yardımcıları Tk gerektirmez (`tests/test_word_denetimi.py`). Rapor Pa ile çalışır, sayfa basıncı seçilen birimle (bar, kPa) gösterir: Pa cinsinden bir basınç ekranda bar ya da kPa karşılığıyla bulunursa sorun sayılmaz; standart yerçekimi ivmesi (9,80665 m/s²) hesabın sabitidir, hiçbir sayfa göstermez ve sayılmaz. |
| `belge_projeleri.py` | Proje hesap belgesindeki iki sistemi (pürifayer besleme tulumbası, transfer tulumbası) gerçek pencerede iki yakıt projesi olarak yazar: Basma ve Emme sekmelerine belgenin değerlerini elle yazılır gibi girer, "Hesapla"ya basar, sayfada görünen sayıları hesap motoruyla (sayfa bağlantısı) ve belgede basılı sayılarla karşılaştırır, kaydeder, projeyi yeniden açıp girdileri kıyaslar. `--veri <klasör>` veri klasörünün kopyasında çalışır; `--gercek --yedek <klasör>` gerçek veride önce `projects.db`'yi yedekler, sonra diğer tüm projeleri siler. Belgenin kendi içinde çeliştiği yerlerde (Tablo 9 çapı, transfer emme T adedi) belgenin toplamlarını veren değerler yazılır; Boru Tasarımı ve Transfer sekmeleri boş kalır. Testler: `tests/test_belge_projeleri.py` (ekransız), `tests/test_belge_projeleri_realtk.py` (gerçek pencere) |
| `excel_projesi.py` | Kullanıcının Excel çalışma kitabındaki onaylı örneği dört sekmeye yazar, Hesapla'ya basar, sonuçları Excel ile karşılaştırır ve **yeni bir proje olarak ekler**. Başka projeye dokunmaz; `--gercek` yalnızca `--yedek` ile çalışır. |
| `pencere_ortak.py` | Gerçek pencereyi süren denetim araçlarının ortak parçaları (Tk içe aktarmadan): "Hesapla" düğmesi tanıma, mesaj kutusu / dosya penceresi / günlük koruması, sekme kökleri (aile kısıtlı), arama kutusunu atlama, genel doldurma. `kaydet_ac_denetimi.py` ve `word_denetimi.py` kullanır. |
| `toolbar_ikonlari_uret.py` | Dokuz araç çubuğu ikonunu (`resources/icons/toolbar/btn_*.png`) üretir: plakalar onaylı ana dosyalardan (`resources/icons/actions/`, `library/`) alınır, etiket hapları yeniden çizilir (Carlito Bold ya da Calibri Bold, Pillow ve numpy gerekir). Ana dosyalar silinmemeli; testler SHA'larını sabitler. Çalıştırma: `python tools/toolbar_ikonlari_uret.py` (`YSH\` içinden). |
| `source_audit.py` | Mühendislik kaynak envanteri ve katalog tamlığı denetimi (yalnızca okuma; kullanıcı veritabanına yazmaz). |
| `performans_olc.py` | Uygulamanın takılmasını ölçer (uygulama koduna dokunmaz): `--senaryo` sekmeleri, Basma hesabını, formül panelini, tuş vuruşlarını ve pencere boyutlandırmayı kendisi sürer; `--elle` normal kullanımı izler; `--profil` cProfile dökümü verir. 16 ms'lik bir nabız geç kalınca ana iş parçacığının hangi kodda olduğunu örnekler ve `performans_raporu.txt` yazar. Gerçek veriyi kullanmaz: geçici klasör ya da `--veri <KOPYA>`. Tk'siz kısmı `performans_cekirdek.py`. |
| `tk_karsilastirma.py` | Yalnızca standart kütüphane: boş pencerede düz etiketlerin boyutlandırma/kaydırma süresini ölçer; Python 3.14 (Tk 9.0) ile 3.13 (Tk 8.6) ve `--dpi-farkinda` ile çalıştırılıp Tk sürümünün/temanın etkisi ayrılır. Uygulamaya dokunmaz. |

### 4.5 Kılavuz ekran görüntülerini güncelleme

Kullanım Kılavuzu `docs/ekranlar/` altındaki PNG'lere bağlanır. Arayüz değiştiğinde
görüntüleri yeniden üretin (Windows, Pillow, sanal ortam açık; çalışırken fareyi
oynatmayın ve pencerenin üstünü kapatmayın, yaklaşık 1–2 dakika):

```powershell
python YSH\tools\ekran_goruntuleri.py --kilavuz docs\ekranlar
```

`--kilavuz` yalnızca `docs\KULLANIM_KILAVUZU.md`'nin bağlandığı PNG'leri (her
`ekranlar/…png`; şu an 20 dosya) kaydeder; başka görüntü ve `rapor.txt` yazmaz, bu yüzden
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
(şema sürümü **23**, `LibraryDatabase.SCHEMA_VERSION`; baseline **16**,
`LibraryDatabase.BASELINE_VERSION`).

- **Kütüphanenin geçiş zinciri yoktur.** `database/library_schema.py` tüm tabloları,
  indeksleri ve fabrika tohum verilerini son hâliyle tek adımda
  (`create_library_schema`) oluşturur; `LibraryDatabase.create_schema` bunu
  `database/migrations.py::migrate` ile **tek SAVEPOINT içinde** uygular. Hata olursa
  her şey geri alınır (`MigrationError`). Daha yeni bir sürüm reddedilir.
- **Numaralı adımlar.** Baseline'dan sonraki her sürüm bir adımdır
  (`LibraryDatabase.create_schema` içindeki `steps` sözlüğü). Şu an beş adım vardır:
  **17** = `library_schema.py::add_d243_seawater_rule` (D243 deniz suyu hız ölçütü
  `D243_SEAWATER_MAX`, 3 m/s; yalnızca eksik satırı ekler, idempotenttir) ve
  **18** = `library_schema.py::add_factory_lists` (`pump_references.factory_key` sütunu,
  `local_loss_components` tablosu, on fabrika referans gemisi ve dört fabrika lokal kayıp
  elemanı; `INSERT OR IGNORE` ve `factory_key` benzersiz indeksi ile idempotenttir) ve
  **19** = `library_schema.py::add_aisi_316` (fabrika malzemesi AISI 316 / 1.4401, Rp0,2 = 205 MPa;
  yalnızca zaten malzeme içeren bir kütüphaneye eklenir, çünkü boş malzeme tablosunu ilk kullanımda
  `MaterialService._seed` doldurur ve aynı kaydı içerir; `INSERT OR IGNORE` olduğundan aynı
  tanımla kullanıcı kaydı ezilmez, silinen kayıt geri gelmez) ve
  **20** = `library_schema.py::add_vapor_pressure` (Emme sayfasındaki Pb bilgi satırı için dört fabrika kaydı:
  `F76`, `F44`, `WATER`, `SEAWATER`; `property_name` `vapor_pressure`, birim Pa, 20 °C, varsayılan **yok**;
  verinin tek yeri `engineering/catalog_seeds.py::VAPOUR_PRESSURE_REFERENCES`; kütüphanede olan akışkana `INSERT OR IGNORE` ile eklenir,
  silinmiş akışkan yeniden oluşturulmaz, kullanıcının değiştirdiği ya da sildiği kayıt geri gelmez) ve
  **21** = `library_schema.py::add_roughness_table` (HI pürüzlülük tablosu: iki yeni yüzey kaydı `CUNI_7030_NEW` / `ALUMINIUM_BRASS_DRAWN`; özgün değerini ve notunu
  hâlâ taşıyan fabrika kayıtlarına tablo değeri/çapraz kontrol notu yazılır, yani GRE değer alır; kullanıcının değiştirdiği değer ya da not ve sildiği kayıt
  dokunulmaz; yedi hidrolik örnek malzeme yalnızca malzeme içeren kütüphaneye `INSERT OR IGNORE` ile eklenir, boş tabloyu `MaterialService` doldurur) ve
  **22** = `library_schema.py::update_factory_ships` (ampirik transfer hesabının fabrika referans gemileri 18 gemi olur: aynı gemiyi elle yazmış kullanıcı kaydı
  fabrika gemisi sayılır ve kendi değerlerini korur, listede olmayan yeni fabrika gemisi eklenir, listeden çıkan ve değerleri hâlâ fabrikaya ait olan gemi
  (TVEG, TCG UFUK ile aynı gemi) silinir; kullanıcının değiştirdiği kalır). 16, 17, 18,
  19, 20 ya da 21 sürümlü bir kütüphane açılışta bu adımlarla 22'ye yükselir; kullanıcı düzenlemeleri ve
  kendi gemileri korunur, fabrika adıyla önceden kaydedilmiş bir kullanıcı gemisi ezilmez.
  Malzeme verisi tek yerdedir: `core/factory_defaults.py` (`AISI_316_*`).
- **Fabrika listeleri.** Veri tek yerdedir: `core/factory_defaults.py` (`FACTORY_SHIPS`,
  `FACTORY_LOSS_COMPONENTS`); şema adımı ve geri yükleme aynı veriyi kullanır. `factory_key`,
  kaydı fabrika aslına bağlar; kullanıcı kaydı değiştirebilir ya da silebilir, açılışta yeniden
  eklenmez (adım yalnızca bir kez çalışır). `PumpReferenceRepository.restore_factory` /
  `LocalLossComponentRepository.restore_factory` değiştirilmiş kaydı fabrika değerine döndürür,
  silineni yeniden ekler, fabrika adıyla kaydedilmiş anahtarsız kaydı fabrika kaydı yapar,
  başka bir kaydın tuttuğu adı atlar ve kullanıcının eklediklerine dokunmaz. Servisler:
  `PumpReferenceService.restore_factory_references`, `LocalLossComponentService`
  (`services/local_loss_component_service.py`; adı benzersiz, K ≥ 0). `ship_name`/`name` sütunları
  `COLLATE NOCASE` benzersizdir; SQLite bu karşılaştırmada yalnızca ASCII harfleri katlar
  (`ı` ile `I` aynı sayılmaz). Fabrika listesi 18 gemidir: `TABLE_5_SHIPS` (proje belgesi Tablo 5'ten
  dokuz gemi; TF-2000 HSHM tasarlanan gemidir, referans değildir) ve `LISTED_SHIPS` (18.12.2026'da
  kullanıcının ampirik listesine eklediği dokuz gemi, adları yazıldığı gibi; tasarım basıncı bilinmediği için
  notu boştur, kaynağı `D243 gemi listesi`). Tablo 5'teki TVEG, TCG UFUK ile aynı gemi olduğu için listeden
  çıktı (`RETIRED_FACTORY_SHIPS`). On gemi (Tablo 5 + TVEG) proje belgesindeki bağıntıyı
  (y = 0,0582x + 5,9436; R² = 0,7743) üretir; 18 gemilik fabrika listesi y = 0,0390x + 31,754, R² = 0,9359
  verir (`tests/test_factory_lists.py`). Kütüphane adımı 22 (`update_factory_ships`) var olan kütüphaneleri
  günceller: kullanıcının aynı adla yazdığı gemi fabrika gemisi olur ve kendi değerlerini korur, eksik gemi
  eklenir, değişmemiş TVEG silinir, kullanıcının değiştirdiği TVEG kendi kaydı olarak kalır.
- **Eski kütüphane dosyası** (16'dan küçük sürüm ya da sürümsüz eski dosya)
  `LibraryDatabase.initialize()` tarafından silinmeden `…\YSH\backups\libraries-v<eski>-<zaman>.db`
  olarak taşınır ve yeni bir kütüphane oluşturulur. Eski kütüphanedeki kullanıcı
  düzenlemeleri yeni dosyaya aktarılmaz.
- Adımlarda `executescript` **kullanılmaz** (örtük commit yapar).
- `projects.db` için `BaseDatabase.initialize()` şema sürümü eski olan mevcut bir dosyayı
  geçişten önce SQLite yedekleme arayüzüyle `…\YSH\backups\<ad>-v<eski>-<zaman>.db`
  olarak kopyalar ve en yeni 5 kopyayı tutar (en iyi çabayla; başarısız olursa uyarı yazılır).

### Kütüphane şemasını değiştirmek

**4.0.0 yayımlandı**: kullanıcıların elinde 16 ya da 17 sürümlü kütüphane vardır (18, 19, 20 ve 21 sürümlü olanlar bu çalışma sürümüyle gelir). Bu
yüzden temel şemayı düzenleyip `BASELINE_VERSION`'ı artırmak (eski dosyaların tümünü
yedeğe alıp kullanıcının düzenlemelerini düşürür) yalnızca bilerek, yayın notunda
duyurarak yapılacak bir karardır. Normal yol, kullanıcıların kütüphanesini koruyan
**numaralı adım** eklemektir:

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
4. Testleri güncelleyin: şema sürümü numaraları (`SCHEMA_VERSION`; sabit sayı yazılmış testler; örnekler:
   `test_database_migrations_v2.py`, `test_pipe_standard_phase2a.py`,
   `test_corrosion_allowance_circuit_phase3.py`) ve
   yeni adım testi (bkz. `tests/test_upgrade_backup.py`).
5. `YSH/docs/CHANGELOG.md` ve `YSH/database/MIGRATIONS.md` dosyasını güncelleyin.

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

**Tek malzeme seçimi.** Proje ayarlarında ve hesap sayfalarının bağlam şeridinde malzeme **bir kez**, kütüphane
malzemesi olarak seçilir (`SystemContext.material_id`). Pürüzlülük kaydı (`surface_profile_id`) ve deniz suyu kuralının malzeme
adı bu seçimden türetilir; kullanıcıya ayrıca sorulmaz. Eşleme tek yerde, `engineering/pipe_material_family.py::family_of(ad,
tanım)`: paslanmaz (`wall_standards.STAINLESS_CODES` + AISI/UNS/EN 1.43xx-1.45xx/`X…CrNi…`), karbon çelik (ST37, P235TR2, S355J2H,
EN 10216-1/2…), Cu-Ni 90/10 (`is_cuni10`), Cu-Ni 70/30, galvaniz, bakır, alüminyum pirinç, GRE/GRP, HDPE (PE100), PVC, dökme demir. Her ailenin `surface_code` (HI
yüzey kaydı) ve `rule_material` (`EngineeringRule.material`) değeri vardır; tanınmayan malzemenin ailesi yoktur ve **hiçbir şey
tahmin edilmez** (yüzey bağlanmaz, malzemeye bağlı kural uygulanmaz). `EngineeringCatalogService.surface_for_material` yüzey
kaydını bulur; `matching_rules` deniz suyunda aile adını (`Cu-Ni 90/10`…) kullanır, tanınmayan malzemede eskisi gibi
tasarım adını. `EngineeringSelectionForm.value()` malzeme seçilince yüzeyi buradan alır; malzeme hiç seçilmemiş eski bir projede
kayıtlı yüzeyi korur. Yeni bir aile eklemek için `FAMILIES` ve `family_of` güncellenir;
`tests/test_pipe_material_family.py` ailelerin gerçek yüzey/kural kayıtlarını gösterdiğini denetler.

**Hydraulic Institute tablosu ve hidrolik örnek malzemeler.** Yüzey kayıtlarının dayanağı HI Data Tool Tablo 3.A.1'dir (<https://datatool.pumps.org/fluid-flow-III/general>, güncelleme 19.07.2024; satırlar `tests/test_hi_roughness_table.py::HI_TABLE_MM` içinde, her kayıt satırına %2 içinde uymak zorundadır). D243 değeri tabloyla örtüşen kayıtlar (karbon, paslanmaz, galvaniz, Cu-Ni 90/10, bakır, HDPE) **değerini ve kaynağını korur**, tablo notta çapraz kontrol olarak yazılır (`catalog_seeds.HI_CROSSCHECKS`). Tabloda satırı olmayanlar (Cu-Ni 70/30, alüminyum pirinç, PVC, HDPE) tablonun pirinç/bakır veya çekme boru satırını kullanır ve notta bunu söyler; GRE tablodaki cam elyafı (0,005 mm) değerini aldı. Beton, perçinli çelik, ahşap, tüberkül ve çimento kaplı satırları gemi borusuna uymadığı için alınmadı; `CARBON_CORRODED` tabloda karşılığı olmadığından boş kalır. Her tür için bir hazır malzeme (`core/hydraulic_materials.py`, sabit kimlik, `yield_strength_mpa=None`, kimlikleri `HYDRAULIC_MATERIAL_IDS`) vardır; Boru Tasarımı listesi bunları atlar, `services/library_scope.material_relevant` yakıt projesinde yalnızca paslanmaz ve karbon çeliği (ve tanınmayanları) gösterir, yangın projesinde Cu-Ni dışını, deniz suyunda hepsini.

**ε proje malzemesini izler.** `EngineeringContextController.apply` (proje ayarları, yeni proje, örnek proje) malzeme/yüzey değişince ε bağlantısını `_follow_material_roughness` ile yeniler: kullanılan değer boş ya da hâlâ önceki kütüphane kaydının değeriyse (`_holds_library_value`) yeni kaydın değerine geçer; kullanıcının yazdığı değer değişmez ve bağlantı "Güncel değil" kalır (yalnızca yoğunluk/viskozite için güncelleme düğmesi vardır). Yeni kayıtta değer yoksa ε boşaltılır, kayıt hiç yoksa (`_drop_library_roughness`) bağlantı düşer; eski metalin ε'su taşınmaz. Proje açılışı `apply` çağırmaz, kayıtlı alanlara dokunulmaz. Testler: `tests/test_roughness_follows_project_material.py` (Tk'siz).

**Malzeme bir kez seçilir.** Üç sayfanın kendi malzeme kutusu vardır (Boru Tasarımı: dayanım Rp0,2; Basma ve Emme: pürüzlülük). `EngineeringContextController.__init__` bu kutuların `<<ComboboxSelected>>` olayına `material_chosen(module)` bağlar (sayfanın kendi işleyicisinden sonra çalışır, `add='+'`): seçilen malzeme projenin `material_id`'si ve `surface_for_material` ile bulunan yüzey kaydı olur (`apply` ile, Proje Ayarları penceresindeki Kaydet ile aynı yol). `apply` her çağrıda `show_material` ile malzemeyi malzeme listesinde bulunan her sayfada gösterir (Boru Tasarımı kütüphane modundaysa `_load_selected_material` de çalışır; hidrolik örnekler Boru Tasarımı listesinde yoktur, orada olduğu gibi kalır) ve bunu ε bağlantısından **önce** yapar, böylece Standart modundaki sayfa malzemeyi zaten gösterir. Projede henüz pürüzlülük kaydı yoksa `apply` sayfaların pürüzlülük kaynağı kipine dokunmaz (kayıtsız sayfayı "Manuel"e itmek, malzeme sonradan seçilse de sayfayı Manuel'de bırakıyordu). Sayfanın kendi işleyicisi ε'yu malzeme satırından yüklediyse ve değer yeni kaydın değerine eşitse bağlantı sessizce yeni kayda geçer ("Güncel değil" kalmaz). `adopt_page_material` (`load` sonunda ve örnek proje sonunda) projede malzeme ve yüzey kaydı yokken sayfalardan birinin malzemesini projeye alır; açılış bir düzenleme sayılmadığı için `ProjectPersistenceService.mark_clean` ile kirli işareti geri alınır. Basma ve Emme malzeme listeleri de artık proje ailesine göre süzülür (`_project_family`, `refresh_labels` aile değişince yeniden yükler). Testler: `tests/test_material_follows_everywhere.py` (Tk'siz). **Viskozite bilgi satırı:** `EngineeringPageContext._viscosity_hint_text` kayıtlı aralığı yazar, `page._viscosity_hint` Basma ve Emme'de viskozite birim kutusunun yanındaki etikettir; değer asla doldurulmaz. **Boru Bilgileri kartı** (`DischargePipeSourcePanel`): Manuel/Bağlı seçimi ve kaynak listesi kaynak varken hep görünür; eski `Değiştir ▸ / Gizle ▾` düğmesi kaldırıldı.

**Pb bilgi satırı.** Emme sekmesinde Pb girişinin yanındaki gri satır, seçili akışkanın kütüphane kaydını (`property_name='vapor_pressure'`) gösterir: `EngineeringCatalogService.vapor_pressure(fluid_id)` kaydı verir, `EngineeringPageContext._vapour_hint_text` kısa metni kurar (Pa ve bar birlikte; Pb birim kutusu Pa ile, PE bar ile açılır), `page._vapour_hint` değişkeni Emme sayfasındaki etikete bağlıdır. Kayıt **varsayılan taşımaz** (`default_method='SOURCE_REQUIRED'`, değer `source_nominal` ya da `source_min/max` alanındadır) ve `references()` / `hydraulic_references()` içine **girmez**; yani hiçbir alanı doldurmaz ya da bağlamaz (programın akışkan değerlerini kütüphaneden doldurmama kuralı). Kaynak açıklaması kayıtların `source_note` alanındadır (İngilizce saklanır, Türkçesi `i18n/catalog_text.py::PAIRS` içindedir; bir test her notun çevirisini kontrol eder). DMA/DMZ/DMB için kayıt yoktur: okunan güvenlik bilgi formları yalnızca üst sınır verir. Yeni bir akışkan için değer eklemek: `VAPOUR_PRESSURE_REFERENCES` satırı, `PAIRS` çevirisi ve (mevcut kütüphaneler için) yeni bir numaralı adım gerekir.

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
(bkz. 7). Mevcut kararlar: AISI 304L (1.4307) Rp0,2 = 180 MPa, AISI 316L (1.4404) = 190 MPa ve
AISI 316 (1.4401) = 205 MPa (EN 10216-5 / EN 10217-7; ASTM A312 304L ve 316L için 170 MPa verir);
ST37 = 235; ST52 = 355. AISI 316 kaydı `aisi316_material()` ile kurulur (sabit kimlik; yeni kütüphane
ilk kullanımda, mevcut kütüphane 19. adımla alır).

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
step("pipe.actual_velocity", "V", value, "m/s", "V = 4Q / (πDi²)",
     (variable("Q", q, "m³/h"), variable("Di", di, "mm")), 8, sources=(source,))
```

- `step_id` (`pipe.D`, `pipe.stress`, `pipe.s0`, `pipe.b`,
  `pipe.wall`, `pipe.actual_velocity` …) adım **kimliğidir**; arayüz (örn. "Formül" düğmesinin adıma
  gitmesi) sıraya değil kimliğe bağlanmalıdır.
- `display_order` yalnızca gösterim sırasıdır. Boru için sıra: D(0),
  σallow(2), s0(3), b(4; yalnızca bükme payı kullanılıyorsa), s(7), gerçek hız(8). Sırayı değiştirirseniz
  `tests/regression/golden_calculations.json` dosyasını da güncelleyin.
- **Seçilen ya da yapılandırılan değer adım değildir.** Korozyon artımı c, uygulanan imalat toleransı ve
  yapılandırılmış minimum et birer hesap değil seçimdir; ayrı adım olmaz, `pipe.wall` adımının
  değişkenleri olarak yazılır ve kaynakları (`used_values`, `sources`) o adıma bağlanır. Arayüzde
  "pipe.b" / "pipe.c" etiketine tıklamak adım yoksa `pipe.wall` adımını açar
  (`pipe_design_page.py::_open_formula_step`). Eski kayıtlardaki `pipe.c`, `pipe.tolerance`, `pipe.minimum`
  adımları donmuş veri olarak okunur; Word raporu değeri olmayan bu adımları yazmaz.
- **Tablo bakma işlemi adım değildir.** Standart tablodan okunan değerler (seçilen
  boru iç çapı, seçilen standart et kalınlığı) formülü olmadığı için `FormulaStep`
  olarak eklenmez; değer sonuç kartında ve raporun Ana Sonuç tablosunda görünür. Bu
  değerin kaynağı (`dimension_source`) onu kullanan formül adımına bağlanır (Di için
  gerçek hız adımı). 4.0.0 ve öncesinde kaydedilmiş anlık görüntüler eski `pipe.Di` ve
  `pipe.selected_wall` adımlarını hâlâ taşır; donmuş veri olduğu için olduğu gibi okunur.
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
  Eksik kural / kaynak uyarıları `presentation.py::_rule_message` ile kalem adıyla yazılır: donmuş kural
  düğümünün (`manufacturing_tolerance`, `minimum_wall`, `allowable_stress`, `wall_standard`) `detail` kodu
  `report.rule.detail.<KOD>` anahtarına çevrilir (yeni kod = TR/EN anahtar çifti). Referans adresleri
  `word_renderer.py::Link` ile kısa bağlantı olarak yazılır. Kayıtta İngilizce saklanan kaynak notları
  `i18n/catalog_text.py::PAIRS` ile gösterimde Türkçeleşir; biçimlenen (`%s`) not metni kullanmayın.
  Kütüphane standart kodlarının okunur adı `engineering/pipe_design/standard_names.py` içindedir (rapor ve Basma
  boru kaynağı satırı kullanır; testi tohum verileriyle eşleştirir). Değiştirilen kütüphane borusu (`candidate`),
  seçilen borunun (`selected_pipe`) yanında satır olarak yazılmaz.
  Rapor hesap yapmaz; yalnızca donmuş veriyi gösterir.
  *Birleşik rapor.* `render_word` üç parçaya bölünmüştür (`_new_document`, `_write_head`/`_write_body`,
  `_write_approval`); tek rapor çıktısı aynıdır. `render_combined_word(stages, language, ...)` aynı
  parçalarla dört sekmenin aşamalarını (`CombinedStage(tab, stage, report|None)`) tek `.docx`'e yazar:
  kapak + Kapsam tablosu, her aşama kendi sayfasında, onay bloğu sonda bir kez. Rapor taşımayan aşama
  yalnızca Kapsam tablosunda "hesaplanmadı veya güncel değil" olur. `MainWindow` her aşamanın son
  donmuş kaydını `_stage_snapshots[(modül, aşama)]` içinde tutar (`_capture_calculation` doldurur,
  `_clear_word_snapshots` proje değişiminde boşaltır); `_combined_word_stages` bir aşamayı yalnızca
  `_engineering_context_stale` değilse ve kaydın `step_id`'leri sayfanın şu an gösterdiği adımların
  içindeyse (`_stage_current_steps`: Transfer için mod/aşamaya özel, Emme için `_last_loss`/`_last_enpy`)
  rapora alır. Düğme: `FormulaReferencePanel.configure_post_tools(on_all_word=...)` (dört yakıt
  sayfası) ve Proje menüsü; kaydetme `ui/dialogs/word_report.py::save_combined_word`, yazma
  `reporting/word_export.py::export_combined_word` (mevcut dosyanın üzerine yazmaz). Birleşik rapora
  yangın sekmeleri girmez. Testler: `tests/test_combined_word_report.py`.
  *Manuel et kalınlığı.* Raporda satır etiketi adayın `dimension_source.notes` değerinden gelir
  (`engineering/pipe_design/wall_selection.py::WALL_NOTES`): manuel ise `Manuel et kalınlığı`
  (`report.field.manual_wall`), değilse `Tavsiye edilen et kalınlığı`. Pipe Design TL tablo asgarisini
  (`minimum_wall_mm`) kendisi uyguladığı için `reporting/models.py::tl_minimum_wall` bulunduğunda
  "Asgari et kalınlığı" satırı `pipe.minimum_basis` metnini yazar ve "kural tanımlı değil" notu çıkmaz;
  manuel + listede olmayan seçimde `wall_standard` MATCH satırı yazılmaz (seçim notu açıklar).
- **Word'de formüller.** Her formül tasarımlı (lacivert/altın) bir resimdir: önce denetlenmiş
  tasarım görseli (`ui/formula_asset_policy.py::step_asset_names`), yoksa
  `reporting/formula_card.py` kartı (`word_renderer.py::_card_png`; denklem
  `reporting/equations.py::MATHTEXT_LINES` içinden, bilinmeyen satır kart içinde düz satır olarak).
  Gri metin bandı ve siyah Matplotlib resmi yoktur. İkisi de aynı ölçekte (`FORMULA_CM_PER_PX`) yazılır;
  görselin boş kenarları kırpılır. Değişkeni, yerine koymayı ya da gerçek denklemi olmayan adım
  yazılmaz (`word_renderer.py::_step_shown`). Yeni bir formül metni için `MATHTEXT_LINES`'a satırı ekleyin;
  katalog anahtarı olan (`formula2.*`) metinler hem anahtar hem çevirileriyle eklenir.
- **Formül kartları.** Formül penceresindeki formüller `reporting/formula_card.py`
  içinde kart olarak çizilir: Matplotlib mathtext (STIX, kalın/italik) glif
  konturlarından Pillow ile 4× aşırı örneklemeyle bir PNG üretir; harfler lacivert
  (0, 21, 53), kesir çizgileri altın (193, 137, 2), karekök çizgisi lacivert kalır;
  başlık Segoe UI Bold (yoksa DejaVu Sans Bold), ayraç altın, ortada dümen simidi.
  Genişlik sınırı arayüzde 480 px, Word'de 1800 px (`equation_px=190`); sığmayan formülde yazı küçülür. `render_formula_card(başlık,
  denklemler)` MathText metni ya da `("text", not)` çifti alır. Başlık, açık formül
  adımının adıdır (`formula_steps.py::render_step` `stage=tr(step.title_key)` verir;
  yedek başlık `formula.formula`). Kartı bir hata durumunda düz metne düşürme satır
  bazındadır (`formula_view.py::_render_mathtext_equations`). Yeni bir denklem
  eklerken `tests/test_formula_card.py` tüm bilinen denklemlerin 480 px içinde
  çizildiğini denetler.
- **Formül simgelerinin yerelleştirilmesi.** İndis sözcükleri (`allow`, `pump`,
  `fuel`, `total`, `quantity`, `foam`, `solution`, `water`, `required`, `target`) yalnızca **gösterimde** çevrilir: `reporting/equations.py`
  içindeki `SUBSCRIPT_WORDS`, `localized_mathtext(kaynak, dil)` ve
  `localize_symbols(metin, dil)` (σallow → σmüs, Qpump → Qtulumba, Σ(quantity → Σ(adet).
  Mühendislik katmanında, geçmişte ve aramalarda simge kimlikleri (`σallow`, `Qpump`)
  **nötr İngilizce** kalır; bunları çeviri anahtarı ya da arama anahtarı olarak
  değiştirmeyin. Arayüz dili `formula.symbol_language` anahtarından okunur (`tr`/`en`,
  `formula_view.py::_symbol_language`); Word raporu aynı tabloyu kullanır: formüllerde `word_renderer.py::_card_png`, simge sütunlarında ve
  yerine koyma satırlarında `word_presentation.py::symbol_segments` (σallow → σ + alt simge "müs").
  Düz metinde `localize_symbols` yalnızca büyük harften sonra gelen güvenli sözcükleri çevirir. Yeni bir indis sözcüğü eklemek için `SUBSCRIPT_WORDS` tablosuna iki
  dilli giriş ekleyin ve `tests/test_formula_localization.py` içine örnek koyun.
- Yeni bir hesap modülü ekliyorsanız: saf hesap `engineering/<modül>/` içinde,
  servis `services/` içinde, `FormulaStep` üretimi `engineering/formula/` içinde
  olur ve arayüz yalnızca bunları çağırır.

---

### 7.00 Hesap kabulleri (`engineering/assumptions.py`)

`CalculationAssumptions(gravity_m_s2=9,80665, loss_method="SI"|"EXCEL", npsh_margin_m=0, cuni_stress_mpa=68)` projeye aittir; kütüphaneden okunmaz,
böylece bir proje her zaman aynı sayıları üretir. `local_loss_coefficient` (Cl) ve `pipe_loss_coefficient` (Cf)
özellikleri katsayıları verir: SI'da `8·10¹² / (π² g 3600²)` ve bunun 1000 katı, EXCEL'de 6400 ve 6,4·10⁶ (g
katsayıya girmez). `assumptions=` parametresi `manual=` ile aynı yolu izler: `DischargeV2Input`/`SuctionV2Input`/
`ENPYV2Input` → servis → `DischargeHeadLossCalculator.calculate` / `SuctionNPSHCalculator.calculate_enpy`;
`pressure_equivalent_bar(density, head, assumptions)` aynı g'yi kullanır. Sonuç `metadata`sı `gravity_m_s2`,
`loss_method`, `local_loss_coefficient`, `pipe_loss_coefficient` taşır; formül adımları (`hL = Cl × Ktotal × Q² / Di⁴`,
`hf = Cf × f × L × Q² / Di⁵`) Cl ve Cf'yi değişken olarak bağlar, Word raporu girdi olarak yazar. Anlık görüntü
serileştirmesi `engineering.assumptions` modülünü kabul eder. `hf` formül resmi sabit 6,4×10⁶ gösterdiği için
`QUARANTINED_ASSETS`e alındı. Testler: `tests/test_assumptions.py`; eski sayıları sabitleyen testler
`EXCEL_ASSUMPTIONS` (g = 9,81) ya da testin kendi `WORKBOOK` kabulünü (g = 9,80665, yaklaşık değerler: Cl 6400, Cf 6,4 × 10⁶) verir.

**Projeyle birlikte saklama.** Kabuller proje dosyasında `state["assumptions"]` anahtarıyla durur (`to_payload()`:
`{"gravity_m_s2", "loss_method", "npsh_margin_m", "cuni_stress_mpa"}`; eksik anahtar varsayılanını alır, yani eski 2 anahtarlı dosya açılır). `MainWindow._export_all_page_states` her kayıtta yazar; `_load_all_page_states` proje
durumunu ayrıştırır (`CalculationAssumptions.from_payload`), **sayfalar yüklenmeden önce**, böylece bozuk bir kabul dosyayı hiçbir
sayfaya dokunmadan reddeder; anahtarı olmayan (eski) proje o günün varsayılanıyla açılır, önceki projenin kabulü sonrakine geçmez.
`_clear_all_pages` varsayılana döner. `MainWindow._apply_assumptions` kabulü `self._assumptions`a yazar ve `set_assumptions` taşıyan
her sayfaya (Basma, Emme, Boru Tasarımı) iletir; kabul değişince sayfa gösterdiği sonucu düşürür (`_invalidate_result` /
`_invalidate_hydraulics`), çünkü eski sonuç yeni kabulle üretilmemiştir. `MainWindow._change_assumptions` bunu yapıp çalışma
alanını değişmiş işaretler (kabul penceresi bunu çağıracak). Testler: `tests/test_assumptions_project.py` (Tk'siz: dışa/içe
aktarma, eksik ve bozuk anahtar, temizleme, dağıtım), `tests/test_assumptions_realtk.py` (gerçek Tk: Basma ve Emme 6400'ü ve
g = 9,81'i kullanır, sonuç düşer, proje dosyası turu).

**İstenen ENPY payı ve CuNi gerilmesi.** İki alan da sınırlı sayıdır (`_checked`: pay 0–20 m, gerilme 20–200 MPa, g 9–10;
`assumption_npsh_margin_range`, `assumption_cuni_stress_range`). *Pay:* `SuctionNPSHCalculator.calculate_enpy` ENPYm'i **değiştirmez**;
`ΔENPY = ENPYm − NPSHr` sıfırın altındaysa mevcut `npsh_below_required`, sıfır ile istenen pay arasındaysa yeni
`npsh_margin_insufficient` (parametreler `margin`, `wanted`) uyarısını üretir; `evaluate_npsh_margin` aynısını uyarı paneli
bulgusu olarak verir (`npsh.margin_below_wanted`, yalnızca 0 < ΔENPY < istenen pay; eşitlik yeterlidir). Formül kontrolü
`NPSHr + istenen pay` ile karşılaştırır (`formula2.npsh_check_margin`, pay 0 iken eski `formula2.npsh_check`). *Gerilme:*
`PipeDesignService.calculate(..., assumptions=)` değeri `auxiliary_cuni_stress(..., stress_mpa)`a verir; varsayılanda kaynak
"DPO Standardı" ve kapsam `pipe.cuni_direct_user`, değişmişse kaynak "Hesap Kabulleri" ve kapsam `pipe.cuni_direct_assumption`
olur (Word dalı `uses_cuni_direct_stress` ikisini de tanır). Formül metni sembolik kaldı (`σallow = σCuNi`, değişken `σCuNi`, terimler
`i18n/terminology.py`'de, LaTeX karşılığı `reporting/equations.py`'de): sabit "68 MPa" yazan eski metin kabul değişince
yanlış olurdu. Rapor satırları: pay yalnızca `suction_npsh` modülünde, gerilme yalnızca dondurulmuş
`allowable_stress_rule` kapsamı `pipe.cuni_direct_assumption` ise yazılır (`frozen_assumptions`, özyinelemeli `_find_frozen`).
"CuNi standart et serisi 16 bar" penceredeki **salt okunur bilgi satırıdır**: programda yalnızca 16 bar tablosu vardır, 20 bar
sütunu doğrulanmadığı için sunulmaz. "Excel çalışma kitabı değerleri" düğmesi yalnızca g ve yöntemi ayarlar. Pencere satırları
`ui/dialogs/calculation_assumptions_dialog.py::_NumberRow` (etiket, kutu, birim, Varsayılan/Değiştirildi, ↺) ve
`AssumptionsForm` satır API'sidir (`edit(satır, metin)`, `reset_row`, `row_problem`, `row_is_default`; satırlar `GRAVITY`,
`NPSH_MARGIN`, `CUNI_STRESS`). Testler: `test_assumptions.py`, `test_assumptions_form.py`, `test_assumptions_npsh_margin.py`,
`test_assumptions_cuni_stress.py`, `test_assumptions_realtk.py`.

**Pencere ve rapor.** `ui/assumptions_form.py` pencerenin Tk'siz durumudur (`AssumptionsForm`: yazılan sayı metinleri, seçili yöntem,
`parsed()`, `problem()`, `changed()`, `coefficients(yöntem)`); `ui/dialogs/calculation_assumptions_dialog.py` yalnızca widget'lardır.
Pencere bir kopyayı düzenler ve **Tamam**'da `MainWindow._change_assumptions(yeni)` çağırır (değişiklik yoksa hiçbir şey yapmaz);
Proje menüsü girdisi `MainWindow._open_assumptions` (tek pencere). Geçersiz g `ValidationIssue` olarak gelir
(`valid_number`, `required`, `assumption_gravity_range` + `minimum`/`maximum` parametreleri) ve `render_validation_issue` ile
yazılır. Word raporu: `EngineeringReport.assumptions` (`ReportAssumption(label, value, unit, default)`) `reporting.models.
frozen_assumptions` ile **dondurulmuş snapshot gerçeklerinden** (`facts[...]["assumptions"]`) okunur, bugünün kabullerinden değil;
yalnızca varsayılandan farklı satırlar yazılır, hepsi varsayılansa alan boştur ve renderer tablo eklemez. Yangın snapshot'ları
taranmaz. `tools/word_denetimi.py` artık g, Cl ve Cf'yi muaf saymaz: bu girdilerin sayılarını Hesap Kabulleri penceresini açıp
(`assumption_numbers`) o pencerenin metinlerinde arar. Testler: `test_assumptions_form.py`, `test_assumptions_report.py`,
`test_assumptions_realtk.py` (pencere bölümü), `test_word_denetimi.py`.

### 7.0 Elle girilen ara değerler

Kullanıcı bir hesabın ara adımını (`V, Re, k_Di, f, hf, hL`; ENPY için `PE, Pb`) sonuç kutusuna yazarak
değiştirebilir. Tasarım kuralları:

- **Motor.** `engineering/manual_values.py` adım anahtarlarını (`STEPS`), `ManualValue` (değer;
  hatalar `ValidationError` kodlarıyla: `valid_number`, `greater_than_zero`, `zero_or_greater`), `ManualApplied` (kullanılan + hesaplanan) ve değişmez `ManualValues`
  kümesini tanımlar. `head_loss/calculator.py` ve `suction_npsh/calculator.py` her adımda `pick(anahtar,
  hesaplanan)` ile yazılan değeri alır; **sonraki adımlar yazılan değerden devam eder, önceki adımlar
  hesaplanmış kalır**; hesaplanan değer, yazılan değerlerin yukarı akışındaki *kullanılan* değerlerden bulunur.
  Hiç değer yoksa sonuç, öncekiyle birebir aynıdır (20 000 rastgele girdiyle eski hesaplayıcıya karşı denendi);
  `metadata["manual"]` yalnızca değer uygulandıysa vardır. f elle girildiğinde Colebrook çözülemese de hesap
  sürer ve geçiş bölgesi uyarısı çıkmaz.
- **Boru Tasarımı, temel et kalınlığı.** Adım anahtarı `s0` (`BASE_WALL`, `WALL_STEPS`). `PipeDesignService.calculate(..., manual=)`
  s0 bulunduktan sonra `manual.pick("s0", ...)` uygular; `calculator.with_typed_base_wall` b ve `s = s0 + c + b`yi yazılan değerden
  yeniden kurar ve formülün verdiği s0'ı `calculated_base_wall_thickness_mm`de tutar (yalnız elle girildiyse `to_dict`e yazılır).
  Standart et önerisi, `wall_options` ve aktarım bu s'den devam eder. `tests/test_manual_wall.py`.
- **Basma/Emme'ye aktarım.** `services/discharge_source_adapter.py`: `calculate_v2` malzeme yüzünden yapılamıyorsa (CuNi10Fe'nin Rp0,2'si
  yoktur) ama et hesabı bitmişse seçim sayfanın kendi sonucundan kurulur. Et: kullanıcının seçimi, yoksa standart et, o da yoksa hesaplanan
  minimum (`CALCULATED`). Aktarılamıyorsa sayfa nedenini yazar (`pipe.handover_missing`). `tests/test_user_findings_29122026.py`.
- **CuNi ölçüleri.** Tek tablo `wall_standards.CUNI10_PIPES`; kütüphanedeki `CUNI_EEMUA_234` standardı (şema adımı 23,
  `add_cuni_pipe_sizes`) aynı tablodan üretilir.
- **Servis ve girdiler.** `DischargeV2Input.manual`, `SuctionV2Input.manual` ve `ENPYV2Input.manual`; servisler
  bunu hesaplayıcıya iletir. Emme sayfasında iki aşama aynı kümeyi alır, her aşama yalnız kendi anahtarlarını
  kullanır ve `metadata["manual"]`a yalnız kullandıklarını yazar.
- **Kanıt (provenance).** Mevcut çerçeve kullanılır: elle girilen değer `OverridePolicy.SUGGESTED` (hesaplanan
  değer önerilen, yazılan kullanılan) olarak `FormulaStep.used_values`a girer;
  hesaplanan boşsa ya da yazılana eşitse `USER_INPUT`. Kaynak notu
  `manual.source_note`tur (`MANUAL_SOURCE_NOTE`); Formül penceresi ve rapor bu notla elle girilenleri tanır.
  **Formül penceresi yalnızca gösterir** (mimari gereği hesap yapmaz); düzenleme sonuç kutularındadır.
  `engineering.manual_values` modülü `snapshots/serialization.py::_FACT_MODULES` içindedir (anlık görüntüye
  yazılabilmesi için).
- **Word.** `reporting/models.py::adapt_snapshot` elle girilenleri `EngineeringReport.manual_values`a toplar
  (seçim satırlarında tekrarlanmaz); `word_renderer.py::_write_body` **Elle Değiştirilen Değerler** tablosunu
  yazar.
- **Arayüz.** Davranış Tk'siz `ui/manual_entry.py`dedir (`ManualEntry`, `ManualEntrySet`, `edits_number`;
  ekransız test edilir); gereçler `ui/widgets/manual_value_block.py` (satırlar: etiket, kutu, birim, etiket
  *Hesaplanan/Manuel*, "↺ Hesaplanan", gri not; afiş "N değer elle değiştirildi").
  Yazmanın ilk tuşunda kutu Manuel olur, kutudan çıkarken boş ya da hesaplanana eşit değer Hesaplanan'a döner.
  Yazı yazmak eski sonucu geçersiz kılar (`_manual_changed`: Basma sayfasında sonucu, Emme sayfasında
  hidrolik anahtar için iki aşamayı, PE/Pb için yalnızca ENPY'yi); yeni sonuç **Hesapla** ile gelir. Sayfa
  durumu `"manual": {"values": {anahtar: yazılan metin}}` anahtarıyla proje dosyasına yazılır
  (yarım girilmiş metin de saklanır; hesapta `ManualValues` oluşturulurken doğrulanır). Pürüzlülük kutusu
  hep `normal`dir; `<Key>` ile rakam/işaret/BackSpace/Delete (`edits_number`) ya da yapıştır/kes, kaynağı
  `_set_source_mode(reset_value=False)` ile Manuel'e çevirir ve metni korur.
- **Testler.** `test_manual_values.py` (motor, servis, formül, anlık görüntü, Word), `test_manual_entry.py`
  (Tk'siz davranış), `test_manual_value_block_realtk.py` (gerçek Tk: yalnız kullanıcının bilgisayarında koşar).

### 7.1 Et kalınlığı seçimi (Boru Tasarımı)

Hesaplanan et kalınlığı *minimumdur*; nihai et kalınlığını kullanıcı seçer. Katmanlar:

| Katman | Dosya | Görev |
| --- | --- | --- |
| Motor (saf) | `engineering/pipe_design/wall_selection.py` | `wall_options(calculated, outside, floor_mm=, standard_walls=)` en ince **üç** uygun standart değeri verir (`>=`, aynı et bir kez, iç boşluk > 0); `choose_wall(options, mode, manual)` seçimi çözer ve doğrular. Anlamsal hata kodları: `wall_below_minimum` (`params['minimum']` 0,01'e yukarı yuvarlanır), `wall_exceeds_outside`, `required`, `valid_number`. |
| Servis | `PipeDesignService.wall_options(...)` | Kaynak sırası: malzemeye özel doğrulanmış tablo (`verified_nominal_walls`: CuNi → EEMUA 234/1 16 bar, 316L/304L/316 → ISO 4200) → yoksa seçili standardın `get_pipe_sizes_for_standard` satırları (dış çap ±0,05 mm). **CuNi hiçbir zaman kütüphane satırına düşmez.** TL asgari (`minimum_wall`) varsa yönetici minimum `max(hesaplanan, TL)` olur. |
| Denetleyici | `ui/pages/pipe_wall_choice.py::WallChoiceController` | Durum (seçenekler, uygulanan tercih, çözümlenen seçim), kullanıcı eylemleri, yayın ve görünüm modeli. Sayfa onu bileşim ile kullanır (`PipeDesignPage._wall_choices`; sayfa olaylarını `_wall_choice_event` iletir, çıplak test sayfalarında yoktur). |
| Görünüm | `ui/widgets/wall_selection_panel.py::WallSelectionPanel` | Salt çizim: sayfanın hazırladığı `WallPanelView` (hazır biçimli metinler) çizilir. Stiller `ui/theme/pipe_pilot.py` (`PipeChoice.TRadiobutton`, `PipeError.TLabel`). |

Akış ve kurallar:

- `_calculate_wall` sırası: servis hesabı → `_wall_choices.prepare()` (seçenekler + seçim + `trace['wall_choice']`)
  → `_notify_pipe_selection()` → `notify_success`. Seçim, yayından **önce** çözülmelidir.
- **Önerileni kullan** hemen uygulanır; **Manuel** yalnızca girişi açar, değer **Uygula** ile (Enter) doğrulanır
  ve uygulanır. Her uygulama `_publish`: `trace['wall_choice']` yenilenir, `_notify_pipe_selection()` (revizyon
  artar, aşağı akış bağlantıları `LINKED_STALE` olur), `_update_wall_summary`, formül paneli, **yeni `wall`
  anlık görüntüsü** (`notify_success`) ve proje kirli işaretlenir.
- Yeniden hesaplamada uygulanan **manuel** değer yeni minimumdan küçük değilse korunur; küçükse tercih
  önerilene döner ve `wall.choice.manual_reset` notu çıkar. Girdi değişince sonuç silinir (`invalidate`),
  tercih saklanır; **Temizle** tercihi de sıfırlar (`reset`).
- Kayıtlı durum (`export_state`): `wall_options`, `wall_choice` (çözümlenmiş seçim), `wall_choice_mode`,
  `wall_manual_mm`. Eski projelerde `wall_options` yoksa yükleme sırasında hesaplanır (malzeme/kaynak
  seçimi geri yüklendikten sonra çağrılır; `load_state` içindeki sıra önemlidir).
- Aşağı akış: `services/discharge_source_adapter.py::apply_recommended_wall` önce `state['wall_choice']['wall_mm']`
  değerini, yoksa tablodaki `nominal_wall_mm` değerini kullanır; iç çap = dış çap − 2·et, gerçek hız yeniden
  hesaplanır. İkisi de yoksa kütüphane tabanlı seçim değişmeden kalır.
- Rapor: `result.trace['wall_choice']` (`wall_choice_mode`, yalnızca standart dışı manuel için `wall_choice_note`)
  donar; `reporting/models.py::adapt_snapshot` bunları **Et kalınlığı seçimi** / **Seçim notu** satırlarına çevirir
  (`LABEL_KEYS`: `wall_choice`, `wall_choice_note`). **Tavsiye edilen et kalınlığı** satırı (eski adı Seçilen et kalınlığı), değişmeden,
  `published_selection.selected_pipe.wall_thickness_mm` değeridir (yani nihai seçim).
- Sayfa sınırı: `tests/test_pipe_design_page.py` sayfa kaynağında `.place(` metnini yasaklar (mutlak geometri
  koruması); bu yüzden denetleyici yöntemi `move_panel` adını taşır.

Test: `tests/test_wall_selection.py` (motor, servis, adaptör, rapor satırları ve `_FakePage` ile denetleyici; Tk
gerekmez). Gerçek sayfa kontrolleri Tk'li ortamda yapılır (bkz. 4.2).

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
- **Örnek proje.** `ui/example_project.py::ExampleProject.build()` yeni projeyi `MainWindow._create_project` ile açar (F-76
  bağlamı New Project penceresindeki gibi `controller.apply(context)` ile), dört sekmeyi **sayfaların kendi genel
  yollarıyla** doldurur ve kaydeder; her sekme ayrı denenir, başarısız olan `ExampleReport.failed` içinde raporlanır. Boru
  Tasarımı'nın yayımladığı boru kaynağı Basma ve Emme'de `_pipe_source_panel` ile bağlanır (bağlanamazsa sessizce elle
  değer yazılmaz, hata sayılır). Değerler modül sabitleridir (`PIPE_FIELDS`, `TRANSFER_*`, `DISCHARGE_*`, `SUCTION_*`);
  yeni bir sayfa alanı eklerseniz örneği de gözden geçirin. Girişler: Dosya menüsü (`FILE_MENU_INDEX["example"]`) ve
  boş proje listesindeki `EmptyState.set_action`. Ekransız mantık `tests/test_example_project.py` içindedir; gerçek
  pencereyle uçtan uca kontrol `tests/test_example_project_realtk.py` içindedir (yalnızca gerçek Tk'de çalışır).
- **Kısaltma ipuçları.** Ekranda adı yanında yazmayan bir sembol için etiketine `guidance.*` ipucu bağlanır:
  `ui/widgets/input_guidance.py::localize_guidance` içindeki modül listesine `(etiket, anahtar)` çifti ekleyin; anahtar TR ve
  EN'de bulunmalı ve ≤ 120 karakter olmalıdır (`test_input_guidance_clarity`). Adı zaten yazan etikete ipucu eklemeyin.
  Lokal kayıp ipucu formül içermez (hesap "YSH katsayı biçimi"ni kullanır).
- **Girdi doğrulaması (kırmızı alan).** `ui/widgets/inline_validation.py` yalnızca **gösterim** katmanıdır: bir `FieldRule`
  (alan adı anahtarı, alt sınır `POSITIVE`/`NON_NEGATIVE`/`ANY`, isteğe bağlı `optional`, `active()`) ile girişin metnini
  **Hesapla ile aynı** `parse_engineering_float` ayrıştırıcısından geçirir; hata varsa girişe ttk `invalid` durumunu verir
  ve nedeni `render_validation_issue` ile (Hesapla'nın iletisiyle) bir `Tooltip.show_now()` ipucunda gösterir. Yazma
  durunca `PAUSE_MS` (600 ms) sonra denetler, düzeltme **hemen** temizler; program tarafından yazılan değer (proje yükleme,
  Temizle) işareti sıfırlar; hiç yazılmamış boş alan nötr kalır. Yeni sayısal sayfada kuralları **modül düzeyinde**
  `INPUT_RULES` sözlüğü olarak tanımlayıp `attach_rules(girişler, değişkenler, kurallar, translate)` çağırın ve
  `tests/test_inline_validation.py` içindeki "kural = hesabın doğrulaması" testine ekleyin: bir kural hesabın doğrulamasından
  gevşek ya da sıkı olursa test başarısız olur. `invalid` durumu üç giriş stilinde tanımlıdır (`TEntry`, `Pipe.TEntry`,
  `<Önek>.TEntry/TCombobox`); yeni bir giriş stili eklerseniz haritaya `invalid`'i de ekleyin.
- **Kütüphane listeleri.** `ui/dialogs/engineering_library_workspace.py::_configure_catalog_columns`
  her kategori için **görünen** sütunları belirler (`displaycolumns`): Boru Ölçüleri 5 (Standart, DN, Dış Çap, Et,
  İç Çap), Mühendislik Kuralları 4, Malzeme/Yüzey Pürüzlülüğü 4, diğerleri 3 (Ad, Değer, Sahiplik). **Doğrulama** ve
  **Aktif** hiçbir listede sütun değildir; satırlar yine 5'li demet olarak eklenir (süzme ve ayrıntı bölmesi bu
  verilere dayanır). Eski `CorrosionAllowanceCircuitLibraryDialog` listesinden de "Aktif" sütunu kaldırılmıştır
  (düzenleyici alanı durur).
- **ENPY görünümü (yalnızca Türkçe).** Mühendislik katmanındaki simge kimlikleri `NPSHr` / `NPSHa` ve sınıf adları
  (`SuctionNPSH*`) değişmez; ekranda ve Word'de Türkçe çıkarken **ENPYg** (gerekli) ve **ENPYm** (mevcut) görünür:
  `reporting/equations.py::localize_symbols` ve `localized_mathtext` (`NPSHr`→`ENPYg`, `NPSH_r`→`ENPY_g`),
  `reporting/word_presentation.py::symbol_segments` (alt simge). İngilizce arayüzde "NPSH" kalır.
- Düğme, kenar çubuğu ve şerit ölçüleri testlerle sabitlenmiştir
  (`test_project_sidebar_correction_phase16`, `test_ui_polish_phase15` …); ölçü
  değişikliğinde testleri bilinçli güncelleyin.
- **Araç çubuğu ikonları.** Üstteki dokuz düğme `resources/icons/toolbar/btn_*.png`
  dosyalarını kullanır (hepsi 464×444, aynı ölçü ve hizada, etiket simgenin üzerindedir).
  `ui/assets.py` içindeki `TOOLBAR_ICON_FILENAMES` ve `TOOLBAR_ICON_FIT_MODE = "canvas"`
  bunları çözer; `ui/main_window.py` içinde `TOOLBAR_ICON_NAMES` eski simge adlarını
  yeni anahtarlara bağlar, `TOOLBAR_ICON_SIZE = 86` ve `TOOLBAR_SQUARE_SIZE = 90`
  düğme ölçüsünü belirler. İkonları değiştirmek için ana dosyaları değil
  `tools/toolbar_ikonlari_uret.py` betiğini düzenleyip yeniden çalıştırın; etiketler
  kısadır ("Malzemeler", "Sabitler"), tam adlar ipucunda kalır. Eski ana dosyalar
  (`icons/actions`, `icons/library`) başka pencerelerde kullanıldığı için durur.
- **Sayı gösterimi.** Kullanıcı ondalık ayırıcı olarak nokta ya da virgül yazabilir
  (`engineering/input_parsing.py` ikisini de kabul eder), ama arayüzün **gösterdiği her
  sayı virgüllüdür**. Alanlara ve etiketlere sayı yazarken `str(değer)` ya da f-string
  kullanmayın: yuvarlamadan, düzenlenebilir metin için `ui/formatting.py::format_input_number`,
  yuvarlanmış sonuç gösterimi için `format_user_number` kullanın. Doğası gereği küçük olan
  değerler (sürtünme katsayısı f, bağıl pürüzlülük k/Di, kinematik viskozite m²/s) iki ondalıkla
  sıfıra yuvarlanır (0,0251 → 0,03; 7,09 × 10⁻⁵ → 0,00): bunlar için
  `engineering/precision.py::format_small_number` (üç anlamlı rakam, 0,001'in altında
  `7,09 × 10⁻⁵`) ve `format_scientific` kullanılır; Word raporları aynı yazılışı verir.
  Raporlar dil ayarına göre biçimlenir (`ReportLanguage.number`) ve bu kuralın dışındadır.
- Kütüphane kayıtlarının (malzeme, yüzey durumu, akışkan, kural adı) İngilizce saklanan
  metinlerini listelerde ve etiketlerde **ham göstermeyin**: etiketi
  `i18n/catalog_text.py::catalog_text(translate, metin)` ile üretin, ama kayıt
  değerini (karşılaştırma ve kaydetme için) ham metin olarak tutun. Aynı Türkçe etiketi
  iki farklı ham metin üretirse çakışmayı ayırt edin. Yeni bir fabrika kaydı eklerken
  Türkçe karşılığını `catalog_text.py::PAIRS` içine ekleyin.
- Kütüphane listelerinin sütunları `ui/widgets/tree_columns.py::fit_tree_columns` ile boyutlanır: her sütun
  içeriğine göre genişler (`desired`), başlığı hiçbir zaman kesilmez (`floors` = `minwidth`); ağaç dar kalırsa
  `plan_widths` en çok boşluğu olan sütunları önce daraltır, tabanlar bile sığmazsa liste yana kayar. Plan her
  `<Configure>` olayında yenilenir (Tk'nin `stretch` küçültmesi bu planı bozamaz). Panolar:
  `ui/theme/library_visuals.py::pane_positions` gezinti (196–250 px) ve ayrıntıyı (320–400 px) sınırlar,
  geri kalanını listeye verir.
- Gömülü referans PDF: `YSH/resources/standards/EN_10220_ISO_4200.pdf` (`ui/standard_documents.py`:
  `standards_pdf_path`, `open_document`). Dosya lisanslı bir belge olduğu için `.gitignore` ile git dışındadır
  (`YSH/resources/standards/*.pdf`); elle bu klasöre kopyalanır. `build/ysh.spec` tüm `resources` klasörünü pakete
  aldığı için klasörde duran PDF exe'ye girer; Boru Tasarımı başlığındaki düğme (`SectionHeader.set_action`) `os.startfile` ile sistem
  okuyucusunda açar, dosya ya da okuyucu yoksa yolu yazan bir uyarı gösterir. Başka bir PDF eklemek için aynı klasöre koyup
  `standard_documents.py`'ye ad/yol işlevi ekleyin.
- Hesap sayfalarının birbirine benzemesi için `ui/widgets/` altındaki ortak
  bileşenleri (`engineering_page_context`, `engineering_selection`,
  `engineering_components`) kullanın.
- Sade sayfa kalıbı (en çok iki seviye): ilk seviye hep görünür bir özet satırıdır, seçimler isteğe bağlı açılır.
  `EngineeringPageContext` tek satır özet (`context_line`) + açılır `editor`; `DischargePipeSourcePanel` durum + `Değiştir`
  (sonuç yoksa `Boru Tasarımı'na git`, `<<YSHShowPipeDesign>>` olayıyla ana pencereyi yönlendirir);
  `AdvancedGroup` (`ui/widgets/advanced_group.py`) mevcut grid satırlarını `Gelişmiş ▸` arkasına katlar ve kapalıyken
  özet gösterir (`expand()` hatalı bir katlı girdi için bölümü açar; Boru Tasarımı'nda `_reveal_wall_field`). Etiket, giriş kutusu ve birim her zaman tek satırda kalır. Sekme başlıklarındaki ●/○ işareti
  `MainWindow._tab_mark` ile hesaplanır (`_stage_is_current`: kayıtlı sonuç sayfada hâlâ gösteriliyorsa ●) ve
  değişiklikler `_schedule_tab_status` ile 300 ms'de bir toplanır.
  Yöntem seçimi açılır kutu yerine `ModeCards` (`ui/widgets/mode_cards.py`) ile yapılır: her seçenek bir başlık ve tek satırlık
  ipucu taşır, seçili kartın yalnızca kenar rengi değişir (sayfa oynamaz), sığmayınca kartlar metni sarmak yerine alt alta dizilir.
  Yakıt Transfer sayfası bunu kullanır (`_choose_calculation_mode(index)`); referans gemi listesi ve grafik, `AdvancedGroup`
  `labels=` / `summary_style=` parametreleriyle `Referans gemiler ve regresyon ▸` satırının arkasına katlanır ve yalnızca
  ampirik yöntemde görünür (`_reference_section`). Bir hesabın "ne olduğu / ne olmadığı" notu sonuç kartında durur
  (`TransferResultNote.TLabel`).

---

## 9. Çeviri (TR/EN)

- Tüm kullanıcı metinleri `i18n/messages_tr.py` ve `i18n/messages_en.py` içinde,
  **aynı anahtar kümesiyle** durur. Bir anahtarı yalnızca bir dile eklemek testleri
  bozar. Yeni anahtarları dosyaların **sonuna** `MESSAGES.update({...})` ile
  ekleyin; mevcut satırları gereksiz yere değiştirmeyin. (Tek istisna:
  `formula.symbol_language` anahtarı iki dosyada da `formula.formula` satırının hemen
  arkasındadır; yerine dokunmayın, testler anahtarın iki katalogda da bulunduğunu
  denetler.)
- Birim ve sembol adları `i18n/terminology.py` içindedir (`TERMS_TR` / `TERMS_EN`,
  örn. `"Pb": "Akışkanın buharlaşma basıncı"`).
- Arayüz Türkçe önceliklidir; İngilizce karşılık eksiksiz olmalıdır.
- Veri (katalog) metinleri için `i18n/catalog_text.py::catalog_text` kullanılır.
- Metin koduna gömülmez; bir anahtarla çağrılır.

---

## 10. Paketleme ve yayın

### 10.1 Sürüm numarası

Tek kaynak: `YSH/product.py::PRODUCT_VERSION` (şu an `5.0.0`). Aynı numara şu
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
pandoc docs/KULLANIM_KILAVUZU.md -f gfm -t docx --resource-path=docs --lua-filter=docs/tablo_genislikleri.lua -o docs/KULLANIM_KILAVUZU.docx
pandoc docs/GELISTIRICI_KILAVUZU.md -f gfm -t docx --resource-path=docs --lua-filter=docs/tablo_genislikleri.lua -o docs/GELISTIRICI_KILAVUZU.docx
```

`-ProbeOptional` eklenirse sonda başarısız olsa bile ZIP üretilir, adı
`D243_V5_Windows_x64_UNVERIFIED.zip` olur (yalnızca elle deneme için; yayın değildir).

Betik sırasıyla: tam pytest → PyInstaller → doğrulama klasörüne kopya ve
**paket sondası** (`build/package_probe.py`; gerçek Tk, PNG/MathText/TkAgg,
SQLite bütünlüğü, hesaplar, Kütüphane, Geçmiş) → sonda başarılıysa
`dist\D243_V5_Windows_x64.zip` ve SHA-256. İlk adım 25–30 dakika sürer. Çıktı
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
   16 ve üstü sürümlü kütüphane korunmalı, gerekli adımlarla (şu an 22) yükselmelidir.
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

- Güncel dal yalnızca **`main`**dir. Eski dallar silinmedi; adlarına "(old)" eklenerek
  arşivlendi (`feature/visual-identity(old)`, `d243-v2-handoff(old)`,
  `release/no-watermark(old)`, `archive/visual-identity-wip-a3da(old)` …); bunlara iş
  yapmayın, gerekirse içeriğe bakın. Etiketler: `D243-V2-FINAL`, `D243-V4.0.0`
  (4.0.0 yayını), `D243-V4.5.0` (4.5.0 kaynak sürümü; exe derlenmedi) ve `D243-V5.0.0` (5.0.0 kaynak sürümü; exe
  derlenmedi; etiket kullanıcının bilgisayarında atılır). Sonraki yayın için yeni etiket açın, mevcut etiketi taşımayın.
  Büyük işleri ayrı dallarda yapıp `--ff-only` ile birleştirmek çakışmayı azaltır.
- Yayın kaydı `docs/SURUM_KAYDI_V4.md` içindedir (etiket, commit, ZIP adı, boyut ve
  SHA-256, sonda sonucu, bilinen sınırlar); yeni yayında benzer bir kayıt yazın ve ZIP'e
  koymayın. Kılavuz değişince iki `.docx` dosyası da yeniden üretilir (4.5).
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
- **TL Kısım 107 Tablo 8.4 ve 8.5** (çelik boruların asgari et kalınlığı, borunun montaj
  grubuna göre) programda **yoktur**. `engineering/pipe_design/wall_standards.py::minimum_wall`
  çelikler (ST37, ST52, P235TR2) için `(None, None)` döndürür; sonuç kartı
  `pipe.minimum_unverified` ("Uygulanabilir TL minimumu / montaj grubu doğrulaması
  gerekli") notunu yazar ve tablodan standart et önerisi (`recommend_wall`) yapılmaz; Et Kalınlığı
  Seçimi kartı (aşağıda) bu durumda `floor_mm=None` ile yalnızca hesaplanan değere göre kütüphane
  satırlarını listeler ve `wall.choice.floor_unknown` notunu yazar. Kayıtlı olanlar:
  Tablo 8.6 (austenitik paslanmaz borular: AISI 316L/304L/316; `wall_standards.STAINLESS_CODES`) ve Tablo 8.7 (CuNi10Fe1Mn). Eklemek için montaj grubu girdisi
  ile tablo değerlerinin TL metninden (sayfa atfıyla) alınması gerekir; hepsi
  `reference_catalog.py` içinde atıfla bildirilmelidir. Kullanım Kılavuzu 9'da kullanıcıya
  anlatılmıştır.
- CuNi10Fe1Mn **deniz suyu ve yakıt** projelerinde sunulur (`wall_standards.CUNI_FAMILIES`; yangın projelerinde sunulmaz). Aynı küme dört yerde
  kullanılır: malzeme listesi süzgeci (`library_scope.material_relevant`; Cu-Ni 70/30 yakıta sunulmaz), 68 MPa doğrudan gerilme
  (`auxiliary_cuni_stress`), EEMUA serisi (`verified_nominal_walls`) ve Pipe Design'ın malzeme listesi (`PipeDesignService.get_all_materials`).
  Word kaynakçasında CuNi kaynakları (`Reference.cuni_only`) yakıt raporunda yalnızca raporun dondurulmuş σ adımı CuNi'nin doğrudan gerilmesini
  taşıyorsa basılır (`word_renderer.uses_cuni_direct_stress`); çelik yakıt raporları değişmez.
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
- "Formül" düğmesi tüm hesap sayfalarında vardır. `FormulaReferencePanel` iki görünüm sunar:
  sayfanın alt düğmesi (`toggle`) o sekmenin **tüm** adımlarını kaydırılabilir tek pencerede
  alt alta çizer; `open_step` / `open_steps` yalnızca verilen adımları gösterir (`_focus_step_ids`;
  Önceki/Sonraki ve adım seçici yoktur). Yalnızca Boru Tasarımı sonuç kartlarında hesap düğmesi
  vardır: çap kartı `pipe.D` adımını, et kalınlığı kartı `_open_wall_formulas` ile
  `pipe.stress`, `pipe.s0`, `pipe.c`, `pipe.b`, `pipe.wall` adımlarını açar; karttaki bir değere
  tıklamak (`_open_formula_step`) yalnızca o değerin adımını açar. Tek formül açıkken alt düğme
  pencereyi tüm formüllere genişletir. Transfer, Basma, Emme ve Yangın sayfalarında hesap düğmesi
  yoktur; alt düğme sayfanın tüm formüllerini açar.

---

## 14. Sorun giderme

| Belirti | Olası neden / çözüm |
| --- | --- |
| Testler `ModuleNotFoundError: tkinter` verir | Tk kurulu olmayan ortam; bkz. 4.2. Windows'ta Python'u Tcl/Tk ile kurun. |
| Tam test paketi saatlerce sürüyor | Bir test messagebox'ta beklemiş olabilir; `conftest.py` fixture'ı bunu engeller. Takılan testi `-o faulthandler_timeout=60` ile bulun. |
| `Python 3.14` ortamı bulunamıyor | `.venv314` oluşturun (bkz. 1). Başka Python sürümü kullanmayın. |
| PyInstaller "Tcl/Tk betikleri yok" der | `-TclLibrary`/`-TkLibrary` ile eşleşen betik klasörlerini verin (10.2). |
| Paket açılıyor ama kaynak/ikon yok | Paket sondası bunu yakalar; `ysh.spec` içindeki `datas` ve `resource_root` mantığına bakın. |
| Geçiş testi sabit bir sürüm numarası (ör. "== 21") diye düşüyor | Şemayı yükselttiniz; sürüm numaralı testleri güncelleyin (5). |
| Golden regresyon testi düşüyor | Hesap ya da formül adımı değişti; bilinçliyse JSON'u güncelleyin, değilse hatayı bulun. |
| Kütüphane değişikliği kullanıcıda görünmüyor | Şema sürümünü artırmadıysanız mevcut kütüphane dosyası değişmez; numaralı bir adım ekleyip sürümü artırın (5). Yalnızca `BASELINE_VERSION` artarsa eski dosya yedeğe alınır ve düzenlemeler yeni dosyaya taşınmaz. |
