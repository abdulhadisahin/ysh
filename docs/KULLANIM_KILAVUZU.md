# D243 Boru ve Tulumba Boyutlandırma Programı — Kullanım Kılavuzu

**Sürüm 3.0.0** · Windows masaüstü uygulaması · İnternet gerektirmez

Bu kılavuz D243'ü kullanacak mühendisler içindir. Programın nasıl kurulduğunu,
proje açıp hesap yapmayı, sonucun nasıl kontrol edileceğini ve sorun çıktığında
ne yapılacağını anlatır. Programı geliştirecek kişiler için ayrı bir
[Geliştirici Kılavuzu](GELISTIRICI_KILAVUZU.md) vardır.

> **Önemli.** D243 bir hesap yardımcısıdır. Sonuçlar, girdilerinizin ve
> kütüphanedeki kaynak değerlerin doğruluğuna bağlıdır. Sınıflandırma kuruluşuna
> veya idareye sunulacak bir sonucu, kullanılan standardın güncel metniyle
> kontrol etmeden kullanmayın. Program, bir kaydın ya da değerin standarda uygun
> olduğunu **onaylamaz**; yalnızca kaynağını gösterir.

---

## İçindekiler

1. [Kurulum ve ilk açılış](#1-kurulum-ve-ilk-açılış)
2. [Ekranı tanıyalım](#2-ekranı-tanıyalım)
3. [Proje oluşturma ve kaydetme](#3-proje-oluşturma-ve-kaydetme)
4. [Hesap modülleri](#4-hesap-modülleri)
5. [Formül, Geçmiş ve PDF](#5-formül-geçmiş-ve-pdf)
6. [Kütüphane](#6-kütüphane)
7. [Kaynak durumları](#7-kaynak-durumları)
8. [Kapsam dışı bırakılan hesaplar](#8-kapsam-dışı-bırakılan-hesaplar)
9. [Verileriniz, yedekler ve günlük](#9-verileriniz-yedekler-ve-günlük)
10. [Sorun giderme](#10-sorun-giderme)
11. [Sürüm 3.0.0 notları](#11-sürüm-300-notları)

---

## 1. Kurulum ve ilk açılış

1. Size verilen `D243_V2_Windows_x64.zip` (ya da yeni sürümün ZIP) dosyasını
   bilgisayarınızda bir klasöre **tamamen çıkarın**.
2. Çıkan `D243` klasöründeki **`D243.exe`** dosyasını çift tıklayın.
3. `D243.exe` dosyasını `_internal` klasöründen **ayırmayın**; kısayol
   oluşturabilirsiniz ama dosyanın kendisini tek başına başka yere kopyalamayın.

Python, internet ya da başka bir program kurmanız gerekmez.

**Windows uyarısı.** Program dijital olarak imzalı değilse Windows ilk açılışta
"Windows bilgisayarınızı korudu" (SmartScreen) uyarısı gösterebilir. Dosyanın
size güvendiğiniz kişiden geldiğinden eminseniz **Ek bilgi → Yine de çalıştır**
seçeneğini kullanın. Bu uyarı programın hatalı olduğu anlamına gelmez.

**Güncelleme.** Yeni sürümü eski sürümün yanına ayrı bir klasöre çıkarıp
açabilirsiniz. Projeleriniz ve kütüphaneniz klasörün içinde değil, kullanıcı
hesabınızın veri klasöründe durur (bkz. [9](#9-verileriniz-yedekler-ve-günlük)),
bu yüzden sürüm değiştirince kaybolmaz. Yeni sürüm ilk açılışta veritabanını
otomatik yükseltir ve yükseltmeden önce bir yedek alır.

---

## 2. Ekranı tanıyalım

> *Ekran görüntüsü: ana pencere — `docs/ekranlar/01_ana_pencere.png`*

**Menü çubuğu:** Dosya · Kütüphane · Proje · Yardım.

**Üst düğme şeridi:** Yeni · Aç · Kaydet · Farklı Kaydet · Sil · Boru
Malzemeleri · Akışkanlar · Mühendislik Sabitleri · Standartlar.
İlk beşi proje işlemleridir; sonraki dördü kütüphaneyi açar.

**Sol kenar:** Logo, **Sistem** seçicisi, proje arama kutusu ve **Projeler**
listesi. Bir projeyi listeden çift tıklayarak (ya da seçip Enter'a basarak)
açarsınız; arama kutusu listeyi yazdığınıza göre süzer.

**Orta alan:** Seçili sistem ailesinin hesap sekmeleri. Sekmelerin altında girdi
alanları, sonuç kartları ve "Formül" düğmeleri vardır.

**Alt çubuk:** Son işlemin durumunu yazar ("Proje başarıyla açıldı" gibi).

### Sistem aileleri

Bir proje bir **sistem ailesine** aittir. Aile hangi hesap sekmelerinin
görüneceğini belirler:

| Aile | Sekmeler |
| --- | --- |
| **Yakıt** | Boru Tasarımı · Yakıt Transfer Tulumbası · Tulumba Basma Yük Kaybı · Tulumba Emme Yük Kaybı ve ENPY |
| **Yangın** | Köpük Sistemi · Hazen-Williams |
| **Deniz suyu** | Boru Tasarımı · Tulumba Basma Yük Kaybı · Tulumba Emme Yük Kaybı ve ENPY |

Aile seçimi bir katsayıyı, akışkan özelliğini ya da standardı **kendiliğinden
seçmez**. Bunları siz seçer ya da girersiniz.

---

## 3. Proje oluşturma ve kaydetme

1. **Dosya → Yeni Proje** (ya da **Yeni** düğmesi).
2. Proje adını ve isteğe bağlı açıklamayı yazın.
3. **Sistem ailesini** seçin.
4. **Akışkanı** seçin. Listede yalnızca seçtiğiniz aileye uygun ve hidrolik
   hesapta kullanılabilecek akışkanlar çıkar. (Yakıtlarda yoğunluk verisi
   kayıtlı olmayanlar listede gösterilmez; bkz. [6](#6-kütüphane).)
5. **Kaydet**. Proje listede görünür ve açık kalır.

**Kaydetmek.** Hesap sonuçlarınızın geçmişi, proje **kayıtlıyken** saklanır.
Proje olmadan yaptığınız hesaplar yalnızca o oturumda kalır. Çalışmanızı sık
sık **Kaydet** ile kaydedin. **Farklı Kaydet** projenin bir kopyasını yeni adla
oluşturur. **Sil**, seçili projeyi siler; önce onay ister ve geri alınamaz.

**Proje ayarları.** Hidrolik sekmelerinde **Proje ayarları** düğmesi projenin
akışkanını ve ilgili bağlamını değiştirir. **Bu hesap için değiştir** yalnızca
o sekmedeki hesabı etkiler. **Proje ayarlarını kullan** sekmeyi projenin
ayarlarına geri döndürür.

---

## 4. Hesap modülleri

### Girdi yazma kuralları

- Ondalık ayırıcı için virgül ya da nokta kullanabilirsiniz (`12,5` veya `12.5`).
  **Binlik ayırıcı kullanmayın** ve virgül ile noktayı bir arada yazmayın.
- Her alanın yanında birimi yazar. Birimi değiştirebiliyorsanız (bar, cSt gibi)
  açılır kutudan seçin.
- Alanların üzerine geldiğinizde ya da altındaki kısa notta açıklama bulursunuz.
- Boş sonuç alanındaki kısa mesaj bir sonraki adımı söyler.
- Bir girdiyi değiştirirseniz önceki sonuç geçersiz olabilir; yeniden hesaplayın.

### 4.1 Boru Tasarımı (Yakıt ve Deniz suyu)

İki aşamalı çalışır: önce **çap**, sonra **et kalınlığı**.

**Çap aşaması**

- Girdiler: debi **Q** [m³/h], tasarım hızı **V** [m/s] ve **boru standardı**.
- Teorik iç çap: **D = √(4·Q / (π·V))** (Q m³/s olarak alınır).
- Program seçtiğiniz standardın kütüphanesinden, iç çapı gereken çapı sağlayan
  **ilk anma çapını (DN)** önerir. Her DN için en ince et kalınlığı satırı
  (en büyük iç çap) esas alınır. Sonuç kartında teorik çap, önerilen DN, dış çap
  ve standart yazılır.
- Mevcut boru standartları: **EN 10220 / ISO 4200**, **ASME B36.19M SCH 10S** ve
  **ASME B36.19M SCH 5S**. Standart seçimi sonucu etkiler: örneğin DN125 dış
  çapı EN 10220'de 139,7 mm, ASME B36.19M'de 141,3 mm'dir.

**Et kalınlığı aşaması**

| Girdi | Anlamı |
| --- | --- |
| Malzeme | Kütüphaneden seçilir; akma dayanımı Rp0,2 ve kaynak bilgisi gelir. |
| Emniyet katsayısı B | σ = Rp0,2 / B ile izin verilen gerilmeyi verir. |
| Tasarım basıncı pc [bar] | |
| Kaynak faktörü v | |
| Korozyon artımı c [mm] | Kütüphanedeki devre varsayılanından gelir; değiştirilebilir. |
| Bükme | Bükme payı kullanılacaksa bükme yarıçapı R (1,5D / 2D / 3D / 5D / 10D ya da elle). |

Formüller: **s₀ = da · pc / (20 · σ · v + pc)**, **b = 0,4 · (da / R) · s₀**,
**s = s₀ + c + b**. Bükme kullanılmazsa b = 0.

**Önemli ayrımlar.** *Teorik çap*, *DN* ve *gerçek iç çap* farklı şeylerdir;
sonraki hesaplar gerçek seçilen boruyu kullanır. Program standart tabloda
olmayan bir ölçü ya da et kalınlığı **üretmez**; uygun et bulunamazsa anma çapını
kendiliğinden büyütmez.

**Formül düğmesi.** Çap ve et kalınlığı sonuç kartlarındaki **Formül** düğmesi
hesabın adım adım açıklamasını açar; sonuç kartındaki her değere tıklayınca
formül penceresi o değerin adımına gider.

> *Ekran görüntüsü: Boru Tasarımı sonuçları — `docs/ekranlar/10_boru_sonuc.png`*

### 4.2 Yakıt Transfer Tulumbası (Yakıt)

İki **ayrı** yöntem vardır; ikisini karıştırmayın:

- **Tasarım kapasitesi:** Yakıt hacmi (ya da kütlesi) ve boşaltma süresinden
  gerekli tulumba kapasitesi hesaplanır. Kütle girerseniz hacme sabit
  **0,83 ton/m³** yoğunlukla çevrilir. Ayrıca bilgi olarak **Q₁₂ = V / 12**
  referans değeri gösterilir; bu değer asıl sonucun yerine geçmez.
- **Ampirik referans-gemi tahmini:** Referans gemilerden elde edilen bir
  bağıntıyla kapasite tahmini. Bu **normatif bir kapasite değildir**.

Seçilen gerçek tulumba kapasitesini girmek isteğe bağlıdır; girdiğiniz değer
gerekli tasarım kapasitesinin **yerine geçmez**. Yöntem değiştirmek hesap
yapmaz; hesabı siz başlatırsınız.

### 4.3 Tulumba Basma Yük Kaybı (Yakıt ve Deniz suyu)

Basma hattının sürtünme ve lokal kayıplarını ve toplam basma yüksekliğini bulur;
sonuçta bu yüksekliğin bar cinsinden basınç karşılığı da gösterilir.

- **Akışkan ve yoğunluk.** Listeden akışkanı seçin. Yoğunluğu **siz** kg/m³ olarak
  yazarsınız; seçili akışkanın kayıtlı yoğunluk aralığı varsa alanın yanında
  bilgi olarak gösterilir (örneğin 800–876 kg/m³). Program akışkan sıcaklığını,
  basıncını ya da tuzluluğunu **sormaz**.
- **Hidrolik girdiler:** boru iç çapı Di [mm], debi Q [m³/h], kinematik
  viskozite ν [cSt veya m²/s], boru uzunluğu L [m], pürüzlülük (malzemeden ya da
  elle ε [mm]) ve statik basma yüksekliği Hgeo [m].
- **Boru kaynağı.** Boru çapını *Manuel* yazabilir ya da Boru Tasarımı
  sonucuna **bağlayabilirsiniz**. Bağlı değerler kopyalanır: kaynak sonradan
  değişirse sonucunuz kendiliğinden değişmez, "Güncelle" ya da "Mevcut Değeri
  Koru" ile siz karar verirsiniz.
- **Lokal kayıplar.** Dirsek, vana, süzgeç vb. elemanları adet ve K katsayısıyla
  ekleyin. Hiç eleman eklenmezse lokal kayıp sıfır alınır, ekranda bu belirtilir.
- **Hesap:** Darcy–Weisbach; sürtünme faktörü **Colebrook–White** ile bulunur.
  Sonuçta Reynolds sayısı, sürtünme faktörü, boru sürtünme kaybı hf, lokal kayıp
  hL, toplam hat kaybı ve **Hs = Hgeo + toplam kayıp** gösterilir.

### 4.4 Tulumba Emme Yük Kaybı ve ENPY (Yakıt ve Deniz suyu)

İki aşamalı: önce **emme hattı hidrolik kaybı** (Basma sekmesindeki gibi),
sonra **mevcut ENPY** (NPSH):

**ENPY = PE/(ρg) − Pb/(ρg) − HEgeo − he**

| Girdi | Açıklama |
| --- | --- |
| PE | Emme haznesi **mutlak** basıncı |
| Pb | Akışkanın **buharlaşma basıncı** (mutlak) |
| ρ | Akışkan yoğunluğu |
| HEgeo | Statik emme yüksekliği. **Pozitif** değer, tulumbanın sıvı seviyesinin **üzerinde** olduğunu gösterir. |
| NPSHr | Gerekli ENPY — **isteğe bağlıdır** |

PE ve Pb **mutlak** basınç olmalıdır (bar veya Pa seçebilirsiniz). Gerekli ENPY
(NPSHr) girmezseniz ENPY marjı hesaplanamaz ve program "uygun" ya da "yetersiz"
demez; yalnızca mevcut ENPY'yi gösterir. Program kendiliğinden bir güvenlik
payı eklemez. Girdi değiştiğinde yalnızca etkilenen aşama yeniden hesap ister.

### 4.5 Köpük Sistemi (Yangın)

Korunan alan, uygulama yoğunluğu, uygulama süresi ve köpük konsantre oranıyla
**çözelti**, **konsantre** ve **su** ihtiyacını hesaplar.

- Konsantre oranını yüzde olarak yazın: **%3 için `3`** girin.
- Oran, **konsantre hacmi / nihai çözelti hacmi** olarak yorumlanır; yani
  genleşmiş köpük hacmi değildir.
- Uygulama yoğunluğu ve süre için program **varsayılan bir değer önermez**.
  Bunlar, korunan alana ve ilgili kurala göre **sizin belirlediğiniz** proje
  girdileridir. Örneklerde geçen 5 L/(dk·m²) ve 30 dk, genel bir mevzuat değeri
  değildir.
- Girdileri kütüphanedeki Yangın kayıtlarından alabilir (**Kütüphane**) ya da
  elle yazabilirsiniz. Kütüphane önerisinden farklı bir değer kullanırsanız
  gerekçe yazmanız istenebilir.

### 4.6 Hazen-Williams (Yangın)

Yangın su hattının **sürtünme basınç kaybını** hesaplar.

- Yalnızca **su** servisi ve onaylanmış su kapsamı için çalışır. Deniz suyu,
  yakıt/yağ ya da köpük konsantresi için hesap **yapılmaz** (bkz.
  [8](#8-kapsam-dışı-bırakılan-hesaplar)).
- Girdiler: debi [L/dk], iç çap [mm], boru uzunluğu [m] ve **C katsayısı**.
  C katsayısı kaynağı belli bir değer olarak girilmeli ya da kütüphaneden
  seçilmelidir; program varsayılan bir C önermez.
- İç çap ve debi, Boru Tasarımı sonucundan **bağlanabilir**.
- Sonuç hattın **sürtünme basınç kaybıdır** (bar); pompa seçimi ya da toplam
  sistem tasarımı değildir.

---

## 5. Formül, Geçmiş ve PDF

### Formül

**Formül** (ya da **Formülü Göster / Hesabı Açıkla**) geçerli bir sonuç olduğunda
etkinleşir. Hesabı adım adım gösterir: her adımda formül, kullanılan değerler ve
varsa değerin **kaynağı** (malzeme dayanım standardı, boru standardı vb.) yer alır.
Bu pencere hesabı yeniden yapmaz, kaydedilen adımları gösterir.

### Geçmiş

**Geçmiş**, o projedeki önceki hesap kayıtlarını listeler. Güncel bir sonucunuz
olmasa da açılabilir. Eski kayıtlar **salt okunurdur**; kütüphane sonradan
değişse bile eski kayıtta o günkü değerler ve kaynaklar kalır.

### PDF

Sayfadaki **PDF** düğmesi **güncel** sonuç için rapor üretir. Girdileri
değiştirdiyseniz eski sonuç güncelmiş gibi dışa aktarılmaz; önce yeniden
hesaplayın. Eski bir kaydın raporunu **Geçmiş**'ten alabilirsiniz; bu rapor o
kaydın donmuş değerlerini kullanır.

---

## 6. Kütüphane

Üst şeritteki düğmeler ya da **Kütüphane** menüsü kayıtları açar. Kütüphane tüm
projeler için ortaktır; bir kaydı görüntülemek ya da yenilemek hesabınızdaki
değeri **değiştirmez**.

| Bölüm | İçerik |
| --- | --- |
| **Boru Malzemeleri** | Malzeme adı, akma dayanımı Rp0,2 [MPa], pürüzlülük [mm], açıklama ve **kaynak** |
| **Akışkanlar** | Akışkanlar, yoğunluk ve viskozite aralıkları ve kaynakları |
| **Mühendislik Sabitleri** | Hesaplarda kullanılan sabitler (kaynaklarıyla) |
| **Standartlar** | Boru standartları ve boyut tabloları; korozyon artımı devreleri |

**Fabrika kayıtları.** Programla gelen kayıtlar fabrika kaydıdır. Bir fabrika
kaydını değiştirirseniz sizin değerinizdir ve sonraki sürüm yükseltmeleri
**değiştirdiğiniz değerin üzerine yazmaz**; yalnızca hiç dokunmadığınız fabrika
kayıtları güncellenir.

**Bazı değerler (sürüm 3.0.0).**

- **AISI 304L** Rp0,2 = **180 MPa** (EN 10216-5). **AISI 316L** = **190 MPa**
  (EN 10216-5 / EN 10217-7). Aynı çelikler için ASTM A312 daha düşük (170 MPa)
  verir. Boruyu hangi standarda göre alıyorsanız onun değerini kullanın;
  gerekiyorsa kütüphanede kendi değerinizi girin.
- **Boru standartları:** EN 10220 / ISO 4200; ASME B36.19M SCH 10S; ASME
  B36.19M SCH 5S. DN125 dış çapı ASME'de 141,3 mm'dir.
- Malzemenin ve boru standardının **kaynağı**, Formül penceresinde ilgili adımın
  yanında da görünür.

**Yoğunluğu kayıtlı olmayan akışkanlar.** Hidrolik sekmelerde (yakıt ailesi)
yoğunluk bilgisi olmayan akışkanlar (şu an RMG 380, RMK 500, RME 180, RMA 20)
listelenmez. Bu akışkanlar kütüphanede durur; yoğunluğu doğrulanmış bir kaynakla
girildiğinde listede görünür.

---

## 7. Kaynak durumları

Birçok alanda değerin nereden geldiğini gösteren bir durum etiketi görürsünüz:

| Durum | Anlamı |
| --- | --- |
| **Manuel** | Sizin yazdığınız değer. Önerilen bir değer yoksa manuel değer "değiştirme" sayılmaz. |
| **Kütüphane** | Açıkça seçtiğiniz bir kütüphane kaydından gelen öneri/kaynak. |
| **Bağlı** | Başka bir sonuçtan (örneğin Boru Tasarımı) alınmış; kimliği ve uygulanmış sürümü saklanır. |
| **Değiştirildi** | Önerilenden farklı bir değer kullanıyorsunuz; gerekiyorsa gerekçe girilir. |
| **Güncel değil** | Kaynak sonradan değişmiş ya da kaybolmuş; uygulanmış değer henüz yenilenmemiştir. |
| **Kaynak gerekli** | Değer için doğrulanmış kaynak yok; hesap yapılabilir ama sonucu kaynak olmadan kullanmayın. |

**Güncel değil** durumunda iki seçeneğiniz vardır: **Güncelle** (yeni değerleri
alır; etkilenen hesabı yeniden yapın) ya da **Mevcut Değeri Koru** (eski değerler
kalır, durum "güncel değil" olarak sürer). Program kaynak değişimini fark eder
ama değerlerinizi **sessizce değiştirmez**.

Bu etiketler kaynağın doğrulandığını ya da standarda uygunluğu **göstermez**.

---

## 8. Kapsam dışı bırakılan hesaplar

Aşağıdaki iki konu bilerek **kapalıdır**: hesabı yapılmaz, çünkü güvenilir bir
kaynak kararı yoktur. Program bu konularda sayı üretmek yerine uyarı verir.

**Nozul (püskürtme ucu) debisi — Yangın.** Nozul hesabı için nozulun üreticisi,
modeli, orifis çapı ve **K katsayısının** tanımı (birimi ve geçerli basınç
aralığıyla) gerekir; K bütün nozullar için ortak değildir ve nozul girişindeki
*akış halindeki artık basınca* bağlıdır (pompa basma basıncına değil). Elde buna
uygun bir cihaz kaydı olmadığı için program varsayılan bir K kullanmaz ve
nozul hesabı sekmesi yoktur.

**Deniz suyu için hidrolik yöntem uygunluğu.**
- *Yangın sistemi, Hazen-Williams:* Hazen-Williams, **deniz suyu** için
  uygulanabilirliği doğrulanmadığından kapalıdır. Program "Deniz suyu için
  Hazen–Williams uygulanabilirliği doğrulanmadı. Kaynak gerekli." uyarısını verir.
- *Deniz suyu ailesi:* Deniz suyunun yoğunluğu ve viskozitesi sıcaklığa ve
  tuzluluğa bağlıdır. Bu özellikler için doğrulanmış kaynak bulunmadığından
  program onları sizin yerinize **varsaymaz**; yoğunluğu ve viskoziteyi siz
  girersiniz.

Bu iki konu, gerekli kaynak karar verildiğinde açılabilir. Açılana kadar bu
alanlardaki hesaplarınızı program dışında yapın.

---

## 9. Verileriniz, yedekler ve günlük

Veriler programın klasöründe değil, **kullanıcı hesabınızın** yerel veri
klasöründedir (`%LOCALAPPDATA%\YSH`; adres çubuğuna bu yolu yazarak açabilirsiniz):

| Klasör | İçerik |
| --- | --- |
| `data\projects.db` | Projeleriniz ve hesap geçmişi |
| `data\libraries.db` | Kütüphane (malzeme, akışkan, standart, sabitler) |
| `data\settings.json` | Dil ve arayüz tercihleri |
| `backups\` | Sürüm yükseltmesinden önce otomatik alınan veritabanı yedekleri |
| `logs\ysh.log` | Program günlüğü (hata ayıklama için) |

**Yedekleme.** Program yeni bir sürümde veritabanını yükseltmeden önce eski
veritabanının bir kopyasını `backups` klasörüne yazar (en yeni 5 kopya saklanır).
Önemli projeleriniz için ayrıca `data` klasörünü düzenli olarak kopyalamanızı
öneririz. Başka bir bilgisayara taşımak için programı kapatıp `data` klasörünü
aynı yere kopyalayın.

**Yedeği geri yükleme.** Programı kapatın, `backups` klasöründeki uygun dosyayı
`data` klasörüne `projects.db` ya da `libraries.db` adıyla kopyalayın (mevcut
dosyanın yerine). Dosyanın adındaki `v14` gibi sayı, o yedekteki veri sürümüdür.
Eski bir yedeği geri yüklerseniz, program sonraki açılışta yeniden yükseltir.

**Günlük.** `ysh.log` dosyası 1 MB'a ulaşınca yenilenir; en fazla dört dosya
(toplam yaklaşık 4 MB) tutulur. Hata bildirirken bu dosyayı ekleyin. Günlük yalnızca
yerelde kalır; program hiçbir şeyi internete göndermez.

---

## 10. Sorun giderme

| Belirti | Ne yapmalı |
| --- | --- |
| Program açılmıyor, "başlatılamadı" uyarısı çıkıyor | `%LOCALAPPDATA%\YSH\logs\ysh.log` dosyasının son satırlarına bakın; geliştiriciye gönderin. |
| "Beklenmeyen hata" penceresi çıktı | Pencere kapanmaz ve çalışmanız açık kalır. Önce projenizi **Kaydet**, sonra programı yeniden başlatın. Ayrıntı günlüktedir. |
| Windows uyarısı (SmartScreen) | [1](#1-kurulum-ve-ilk-açılış) numaralı bölüme bakın. |
| Akışkan listesinde aradığım yakıt yok | Yoğunluğu kayıtlı olmayan yakıtlar listelenmez (bkz. [6](#6-kütüphane)). Yoğunluğu kaynağıyla birlikte kütüphaneye eklenmesini isteyin. |
| "Kaynak gerekli" etiketi çıkıyor | Değerin doğrulanmış kaynağı yok; kendi kaynağınızı belgeleyerek girin ya da sonucu bu belirsizlikle değerlendirin. |
| PDF düğmesi etkin değil | Güncel bir sonuç yok; hesabı yeniden yapın ya da eski kaydın raporunu Geçmiş'ten alın. |
| Hesap sonucum Excel'den biraz farklı | Sürtünme faktörü Colebrook–White yinelemesiyle bulunur; yineleme toleransı farklı bir tabloda küçük sapma verebilir. Girdilerin (özellikle birimlerin) aynı olduğunu kontrol edin. |
| Sürüm yükseltme sonrası veri eksik | Programı kapatın ve `backups` klasöründeki yedeği geri yükleyin (bkz. [9](#9-verileriniz-yedekler-ve-günlük)). |

---

## 11. Sürüm 3.0.0 notları

- **Yeni boru standartları:** ASME B36.19M SCH 10S ve SCH 5S (DN10–DN600).
  Mevcut "EN 10220" standardı "EN 10220 / ISO 4200" adını aldı; eski projeler
  çalışmaya devam eder.
- **Malzeme dayanımları kaynaklarıyla:** AISI 304L 180 MPa, AISI 316L 190 MPa
  (EN 10216-5). Kaynak, kütüphanede ve Formül penceresinde gösterilir.
- **ASME DN125 dış çapı 141,3 mm.**
- **Formül düğmesi:** Boru Tasarımı sonuç kartlarından hesabın adımına gider;
  formül sırası D → Di → σ → s₀ → b → c → s olarak düzeltildi.
- **Akışkan seçici:** Yoğunluk verisi olmayan yakıtlar listelenmez; akışkan adında
  aynı bilgi iki kez gösterilmez ("RMG 380 · RMG_380" gibi).
- **Terim:** "Buhar basıncı", "**buharlaşma basıncı**" olarak değiştirildi.
- **Veri güvenliği:** Sürüm yükseltmesinden önce otomatik yedek; beklenmeyen
  hatalarda program kapanmadan uyarı; günlük dosyası sınırlı büyüklükte.
- Birçok arayüz düzeltmesi: sol kenar ve üst şerit boyutları, %115 bölümü,
  Kütüphane → Korozyon payı devreleri açılışı.
