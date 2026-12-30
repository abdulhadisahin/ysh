# D243 Boru ve Tulumba Boyutlandırma Programı — Kullanım Kılavuzu

**Sürüm 5.0.0** · Windows masaüstü uygulaması · İnternet gerektirmez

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
2. [Hızlı başlangıç: ilk hesabınız](#2-hızlı-başlangıç-ilk-hesabınız)
3. [Ekranı tanıyalım](#3-ekranı-tanıyalım)
4. [Proje oluşturma, kaydetme ve proje ayarları](#4-proje-oluşturma-kaydetme-ve-proje-ayarları)
5. [Hesap modülleri](#5-hesap-modülleri)
6. [Formül, Geçmiş, Uyarılar ve Word raporu](#6-formül-geçmiş-uyarılar-ve-word-raporu)
7. [Kütüphane](#7-kütüphane)
8. [Kaynak durumları](#8-kaynak-durumları)
9. [Programda bulunmayan hesaplar](#9-programda-bulunmayan-hesaplar)
10. [Verileriniz, yedekler ve günlük](#10-verileriniz-yedekler-ve-günlük)
11. [Sorun giderme](#11-sorun-giderme)
12. [Sürüm notları](#12-sürüm-notları)

---

## 1. Kurulum ve ilk açılış

1. Size verilen `D243_V5_Windows_x64.zip` dosyasını bilgisayarınızda bir klasöre
   **tamamen çıkarın**. Klasörde bu kılavuzun Word sürümü (`Kullanim_Kilavuzu.docx`) de bulunur.
2. Çıkan `D243` klasöründeki **`D243.exe`** dosyasını çift tıklayın.
3. `D243.exe` dosyasını `_internal` klasöründen **ayırmayın**; kısayol
   oluşturabilirsiniz ama dosyanın kendisini tek başına başka yere kopyalamayın.

Python, internet ya da başka bir program kurmanız gerekmez.

**Windows uyarısı.** Program dijital olarak imzalı değilse Windows ilk açılışta
"Windows bilgisayarınızı korudu" (SmartScreen) uyarısı gösterebilir. Dosyanın
size güvendiğiniz kişiden geldiğinden eminseniz **Daha fazla bilgi → Yine de çalıştır**
seçeneğini kullanın (düğme adları Windows sürümüne göre biraz değişebilir). Bu uyarı
programın hatalı olduğu anlamına gelmez.

*Uyarıyı baştan önlemek için:* ZIP dosyasını çıkarmadan önce üzerine sağ tıklayıp
**Özellikler**'i açın; altta **Engellemeyi kaldır** kutusu varsa işaretleyin ve
**Tamam**'a basın, sonra dosyayı çıkarın. İnternetten ya da e-postayla gelen dosyalar
Windows tarafından "engelli" işaretlenir; bu işaret kalkınca ilk açılışta uyarı
çıkmaz.

**Güncelleme.** Yeni sürümü eski sürümün yanına ayrı bir klasöre çıkarıp
açabilirsiniz. Projeleriniz ve kütüphaneniz klasörün içinde değil, kullanıcı
hesabınızın veri klasöründe durur (bkz. [10](#10-verileriniz-yedekler-ve-günlük)),
bu yüzden sürüm değiştirince kaybolmaz.

- **Projeler** yeni sürümde otomatik yükseltilir; yükseltmeden önce bir yedek alınır.
- **Kütüphane (4.0.0 ile değişti).** 4.0.0'dan önceki bir sürümde oluşmuş
  kütüphane dosyası yükseltilmez: silinmeden `backups` klasörüne taşınır ve
  fabrika değerleriyle **yeni bir kütüphane** oluşturulur. Eski kütüphanede kendiniz
  eklediğiniz ya da değiştirdiğiniz malzeme, akışkan ve sabitleri yeniden girmeniz
  gerekir; yedek dosyadan değerlere bakabilirsiniz (bkz. [10](#10-verileriniz-yedekler-ve-günlük)).
  4.0.0 ve sonrası sürümlerde kütüphaneniz korunur; yalnızca fabrika verisinde eksik
  olan bir kayıt gerekirse eklenir (örnekler: D243 deniz suyu hız kuralı, 3 m/s; referans
  gemi listesi ve lokal kayıp eleman listesi). Aynı adı kendiniz kullandıysanız sizin kaydınız
  korunur.

---

## 2. Hızlı başlangıç: ilk hesabınız

Aşağıdaki örnek bir **yakıt hattının** boru çapını ve et kalınlığını bulur. Yaklaşık
5 dakika sürer; rakamları kendi değerlerinizle değiştirebilirsiniz.

**1. Proje açın.** **Dosya → Yeni Proje…** seçin. Proje adını yazın, **Sistem**
olarak *Yakıt Sistemi*'ni, **Akışkan / Yakıt** olarak yakıtınızı seçin ve **Kaydet**'e
basın.

![Yeni Proje penceresi](ekranlar/33_yeni_proje.png)

**2. Boru Tasarımı sekmesini açın.** Proje açılınca Yakıt Sistemi'nin sekmeleri
görünür; ilk sekme **Boru Tasarımı**'dır.

![Yakıt projesi, Boru Tasarımı sekmesi](ekranlar/01_yakit_pipe_design.png)

**3. Çapı bulun (Bölüm 1).** Debiyi **Q = 120 m³/h**, tasarım hızını **V = 2,0 m/s**
yazın, boru standardı olarak **EN 10220 / ISO 4200**'ü seçin ve **Çapı Hesapla**'ya
basın. Teorik çap 145,67 mm çıkar; program **DN150** (dış çap 168,3 mm, iç çap
159,3 mm) önerir.

**4. Et kalınlığını bulun (Bölüm 2).** Dış çap 168,3 mm, tasarım basıncı 16 bar,
malzeme **AISI 316L**, emniyet katsayısı 1,80, kaynak faktörü 1,00, korozyon
artımı 1,0 mm, bükme yarıçapı **3D** girin ve **Et Kalınlığını Hesapla**'ya basın.
İzin verilen gerilme 105,56 MPa (190 / 1,8), temel et kalınlığı 1,27 mm, bükme
ilavesi 0,17 mm ve korozyon artımı 1,00 mm olduğundan gereken et kalınlığı
**2,43 mm** çıkar.

![Et kalınlığı sonucu](ekranlar/10_boru_sonuc.png)

**5. Hesabı kontrol edin.** Sonuç kartındaki **Formül** düğmesine basın: yalnızca o
hesabın formülü, kullanılan değerler ve kaynağıyla (örneğin malzeme dayanımının
standardı) görünür. Sayfanın altındaki **Formülü Göster** düğmesi ise o sekmenin
tüm formüllerini tek pencerede, kaydırarak gösterir.

![Formül penceresi](ekranlar/11_boru_adim_adim_s.png)

**6. Raporlayın ve kaydedin.** **Word Raporu** düğmesiyle düzenlenebilir bir `.docx`
oluşturun (dört sekmenin tüm hesaplarını tek dosyada almak için **Tüm Hesaplar (Word)**
düğmesi vardır), **Projeyi Kaydet** ile projenizi saklayın.

Diğer modüller (tulumba, yük kaybı, ENPY, yangın) aynı mantıkla çalışır; ayrıntılar
[5](#5-hesap-modülleri). Ekrandaki alanların altındaki kısa notlar ve renkli
etiketler ([8](#8-kaynak-durumları)) değerin nereden geldiğini söyler.

---

## 3. Ekranı tanıyalım

![Ana pencere](ekranlar/00_acilis.png)

**Menü çubuğu**

| Menü | Komutlar |
| --- | --- |
| **Dosya** | Yeni Proje… · Proje Aç… · Projeyi Kaydet · Farklı Kaydet… · Projeyi Kapat · Projeyi Sil… · Çıkış |
| **Kütüphane** | Malzemeler… · Boru Ölçüleri… · Mühendislik Sabitleri… · Devre / Korozyon Artımı… · Akışkanlar / Yakıtlar · Mühendislik Kuralları · Malzeme / Yüzey Pürüzlülüğü |
| **Proje** | Yenile · Hesap Geçmişi · Proje ayarları… |
| **Yardım** | Hakkında |

**Üst düğme şeridi:** Yeni · Aç · Kaydet · Farklı Kaydet · Sil · Malzemeler ·
Akışkanlar · Sabitler · Standartlar. Dokuz düğmenin hepsi aynı boyuttadır ve adı
simgenin üzerinde yazar. İlk beşi proje işlemleridir (Sil, yanlışlıkla basılmasın diye ayırıcı bir çizgiyle
Kaydet'ten ayrı durur), sonraki dördü kütüphaneyi
açar (Malzemeler, Akışkanlar, Sabitler ve Standartlar; menüdeki **Kütüphane**
komutlarıyla aynı pencereler). Düğmenin üzerine gelince açıklaması görünür.

**Sol kenar:** Logo ve **PROJELER** listesi. Üstteki kutuya yazdıkça liste
süzülür. Bir projeyi **çift tıklayarak** ya da seçip **Enter**'a basarak açarsınız;
**Delete** tuşu seçili projeyi silmek için onay ister.

**Orta alan:** Açık projenin sistem türüne ait hesap sekmeleri. En üstte
"Proje: *ad* · *sistem türü*" satırı vardır.

**Alt çubuk:** Son işlemin durumunu yazar ("Proje başarıyla açıldı" gibi).

### Sistem türleri

Bir proje oluşturulurken bir **sistem türü** seçilir ve sonradan değiştirilemez.
Sistem türü hangi hesap sekmelerinin görüneceğini belirler:

| Sistem türü | Sekmeler |
| --- | --- |
| **Yakıt Sistemi** | Boru Tasarımı · Yakıt Transfer Tulumbası · Tulumba Basma Yük Kaybı · Tulumba Emme Yük Kaybı ve ENPY |
| **Yangın Söndürme Sistemi** | Köpük Sistemi · Hazen-Williams |
| **Yardımcı Deniz Suyu** | Boru Tasarımı · Tulumba Basma Yük Kaybı · Tulumba Emme Yük Kaybı ve ENPY |

Sistem türü seçimi bir katsayıyı, akışkan özelliğini ya da standardı **kendiliğinden
seçmez**. Bunları siz seçer ya da girersiniz.

---

## 4. Proje oluşturma, kaydetme ve proje ayarları

### Yeni proje

1. **Dosya → Yeni Proje…** (ya da **Yeni** düğmesi).
2. **Proje Adı**'nı yazın (zorunlu).
3. **Sistem** türünü seçin.
4. **Akışkan / Yakıt** seçin. Liste yalnızca seçtiğiniz sistem türüne uygun ve hidrolik
   hesapta kullanılabilecek akışkanları içerir. Yardımcı Deniz Suyu projesinde
   akışkan *Deniz Suyu* olarak sabittir. Akışkanı sonradan Proje ayarları'ndan
   değiştirebilirsiniz.
5. İsterseniz **Açıklama (İsteğe Bağlı)** yazın ve **Kaydet**'e basın. Proje
   listede görünür ve açık kalır.

### Örnek proje

Programı ilk kez kullanıyorsanız **Dosya → Örnek Projeyi Aç** (proje listesi boşken listedeki **Örnek Projeyi Aç**
düğmesi) dört sekmesi de doldurulmuş ve hesaplanmış bir **yakıt (F-76)** projesi oluşturur: Boru Tasarımı (AISI 316L,
168,3 mm, 16 bar), Yakıt Transfer Tulumbası (480 m³ / 4 saat → 120 m³/h ve %115 debide boşaltma), Basma ve Emme
(boru çapı ve debi Boru Tasarımı sonucundan alınır; 6 × 90° dirsek, 2 × kelebek valf, 1 × T bağlantı gibi lokal
kayıplar; yoğunluk 838 kg/m³ ve viskozite 3,0 cSt, Emme'de Pb = 100 Pa). Program bu üç akışkan değerini kütüphaneden
doldurmaz; örnekte de sizin yazacağınız gibi elle yazılmıştır. Proje **"Örnek proje"** adıyla (varsa "Örnek proje (2)") kaydedilir ve açıklaması
"Gösterim amaçlı değerler; gerçek gemi verisi değildir." der. Değerleri değiştirip yeniden hesaplayabilir ya da projeyi
silebilirsiniz. Bir sekme doldurulamazsa program hangisi olduğunu söyler; diğer sekmeler hazır kalır.

### Açma, kaydetme, kapatma, silme

| İşlem | Nasıl |
| --- | --- |
| **Aç** | **Dosya → Proje Aç…** ya da soldaki listede çift tıklama. |
| **Kaydet** | **Dosya → Projeyi Kaydet** ya da **Kaydet** düğmesi. Hesap geçmişi proje **kayıtlıyken** saklanır; çalışmanızı sık sık kaydedin. |
| **Farklı Kaydet** | Projenin bir kopyasını yeni adla oluşturur. |
| **Kapat** | **Dosya → Projeyi Kapat**. |
| **Sil** | **Soldaki listede seçili** projeyi siler (açık olan proje olması gerekmez). Onay penceresi projeyi adıyla sorar ve varsayılan düğmesi **Hayır**'dır; silinen projenin kayıtlı hesapları da gider ve işlem **geri alınamaz**. |

### Proje ayarları

**Proje → Proje ayarları…** projenin akışkanını ve mühendislik bağlamını belirler.
Bu seçimler hesap sekmelerindeki öneri ve uyarıları etkiler.

![Proje Ayarları penceresi](ekranlar/30_proje_ayarlari.png)

| Alan | Anlamı |
| --- | --- |
| **Akışkan / Yakıt** | Projenin akışkanı. Yoğunluk ve viskozite için kayıtlı bilgi aralıklarını bu seçim belirler. |
| **Boru Malzemesi** | Kütüphanedeki malzemelerden biri (AISI 304L, ST37, CuNi10Fe1Mn gibi). **Malzeme bir kez seçilir**; gerisini program ondan çıkarır: pürüzlülük (ε) kaydı, deniz suyunda malzemeye bağlı hız sınırı ve Boru Tasarımı'nda ön seçili gelen malzeme (Rp0,2). Paslanmaz çelikler (AISI 304L, 316L, 316; 1.43xx/1.44xx) → paslanmaz, ST37/ST52/P235TR2 gibi karbon çelikler → karbon çelik, CuNi10Fe1Mn → Cu-Ni 90/10 olarak tanınır. Kütüphanede ayrıca her tür için bir hazır örnek vardır: **Galvanized Steel, Copper, Aluminium Brass, GRE, HDPE, PVC, Cast Iron**. Bunlar yalnızca hidrolik örnektir (pürüzlülüğü Hydraulic Institute Tablo 3.A.1'den gelir, dayanım değeri yoktur); bu yüzden Boru Tasarımı'nın malzeme listesinde görünmezler ve **yakıt projelerinde** de önerilmez (yakıt projesinde yalnızca çelikler görünür). Deniz suyu ve yangın projelerinde seçilebilirler (Cu-Ni yangın projesinde yine görünmez). Programın tanımadığı bir malzemede (örneğin kendi eklediğiniz, adı tanınmayan) pürüzlülük kaydı bağlanmaz ve malzemeye bağlı hız sınırı uygulanmaz; ε'yu hesap sayfasında kendiniz girersiniz. **Malzemeyi Boru Tasarımı, Basma ya da Emme sekmesinde de seçebilirsiniz**: seçim Proje Ayarları'na ve diğer sekmelere kendiliğinden geçer, bir daha seçmeniz gerekmez. Malzemeyi sekmelerde seçmiş ama Proje Ayarları'nda *Seçilmedi* kalmış eski bir proje açıldığında o malzeme proje ayarlarına alınır (projenin kendi pürüzlülük kaydı varsa dokunulmaz). **Malzemeyi sonradan değiştirirseniz** Basma ve Emme sayfalarındaki ε, kütüphaneden gelmişse yeni malzemenin değerine kendiliğinden geçer (ST37 0,045 → AISI 304L 0,015); kendi yazdığınız ε'ya dokunulmaz ve "Güncel değil" diye işaretlenir. Yeni malzemenin kaydında ε değeri yoksa ya da malzeme tanınmıyorsa, kütüphaneden gelen eski ε boş bırakılır (eski metalin değeri taşınmaz). Kendi malzemenizin tanınması için adında *galvaniz*, *bakır*, *aluminium brass*, *GRE/GRP*, *HDPE*, *PVC* veya *dökme demir (cast iron)* geçmesi yeter. |
| **Kural Profili** | Hangi kural setinin (D243 vb.) kullanılacağı. Profil seçimi standarda uygunluk **onayı değildir**. |
| **Kural kapsamı** | Yalnızca **Yangın** ve **Deniz Suyu** projelerinde görünür (ör. *Yangın Söndürme Gemileri*, *500 GT altındaki gemiler*). Yakıt projesinde seçilecek kapsam yoktur, bu bölüm gösterilmez. |

**Kütüphaneyi Yenile**, kütüphanede sonradan yaptığınız değişiklikleri bu pencereye
getirir. **Kaydet** seçimleri projeye yazar. Penceredeki "Manuel değişiklik
yalnızca bu hesap içindir" notu, hesap sekmelerinde yaptığınız tek seferlik
değişikliklerin projeyi değiştirmediğini hatırlatır.

Hesap sekmelerinin üstündeki tek satır, hesabın neye dayandığını söyler:
*Akışkan · Boru · Kaynak* (proje ayarları, bu hesaba özel ya da — hiçbir seçim yapılmadıysa — seçilmedi).
**Seçimi değiştir ▸** seçimleri açar (**Seçimi gizle ▾** kapatır). Açılan bölümde akışkan ve boru malzemesi
kutularının altında üç düğme tek satırda durur: **Proje ayarlarını düzenle** projenin ayarlarını açar,
**Yalnızca bu hesap için değiştir** yalnızca o sekmedeki hesabı etkiler, **Projedeki seçime dön** (Basma ve Emme)
sekmenin akışkanını projedeki akışkana geri döndürür. Boru malzemesi kutusu salt okunurdur; yanındaki not,
malzemenin bu düğmelerle değiştirildiğini söyler.

Sekme başlıklarındaki işaret hesabın durumunu gösterir: **●** sekmede güncel bir
sonuç var, **○** henüz sonuç yok ya da girdiler değişti. Emme ve Basma
sekmelerinde pürüzlülük kaynağı, boru malzemesi ve pürüzlülük değeri
**Gelişmiş ▸** başlığının altındadır; kapalıyken tek satırlık özet
(*Pürüzlülük: Standart · AISI 316L · ε = 0,046 mm*) görünür. Sayfanın
üstündeki tek satırlık **Boru** şeridi boru değerlerinin nereden geldiğini gösterir: **Manuel** ile
**Boru Tasarımı** arasındaki seçim her zaman görünür, bağlamak için önce bir düğmeye basmanız gerekmez.
Boru Tasarımı'nı seçince kullanılacak sonuç yanında açılır kutudan seçilir (tek sonuç varsa kendiliğinden
bağlanır). Şeridin ortasında değerlerin kısa özeti (*Di 206,50 mm · Q 25,00 m³/h*), sağında durum etiketi
vardır: **Güncel**, **Sonuç değişti**, **Manuel** ya da sorunu adıyla söyleyen bir etiket. Sonuç değişince
etikette *DN200 → DN250* gibi yeni boy görünür, **Güncelle** ve **Mevcut değeri koru** düğmeleri çıkar;
ikisine de basmadıkça hesabınız değişmez. Etiketin ve özetin üzerine gelince tam metin (revizyon dahil)
görünür; pencere dar olduğunda özetin sonu kesilebilir, tam metni yine üzerine gelince görürsünüz. Kullanılabilir bir Boru Tasarımı sonucu yoksa şerit bunu söyler ve **Boru Tasarımı'na git**
düğmesi sizi o sekmeye götürür.

Projede seçili akışkan Basma ya da Emme sekmesinin akışkan listesinde yoksa (kütüphaneden
kaldırılmış ya da yoğunluk verisi olmayan bir akışkan) bağlam satırında akışkan adının yanında
*(listede yok)* yazar. **Hesapla** bu durumda reddedilmez; elle girdiğiniz yoğunluk ve
viskozite aynen kullanılır. Kütüphane değerlerine bağlamak için **Seçimi değiştir ▸** ile listeden
bir akışkan seçin.

### Hesap kabulleri

**Proje → Hesap kabulleri…** projenin hesaplarında kullanılan dört kabulü gösterir ve değiştirmenizi sağlar.
Kabuller **projeyle birlikte** kaydedilir: her proje kendi kabullerini taşır, yeni proje varsayılanlarla başlar,
kabul anahtarı olmayan eski bir proje de varsayılanlarla açılır. Pencere çalışan sekmeleri etkilemez; **Tamam**'a
basana kadar hiçbir şey değişmez.

![Hesap Kabulleri penceresi](ekranlar/32_hesap_kabulleri.png)

| Satır | Anlamı |
| --- | --- |
| **Yerçekimi ivmesi (g)** | Varsayılan 9,80665 m/s². Nokta ya da virgülle yazılır; 9 ile 10 m/s² dışı kabul edilmez. Yanındaki etiket **Varsayılan** ya da **Değiştirildi** der; **↺ Varsayılan** değeri geri getirir. Basınç eşdeğeri (bar), ENPY ve hız yüksekliği aynı g'yi kullanır. |
| **Yük kaybı katsayıları** | **Tam SI** (varsayılan): Cl ve Cf yukarıdaki g'den türetilir (g = 9,80665 için Cl = 6.377,71 ve Cf = 6.377.707,02). **Yaklaşık değerler**: Excel çalışma kitabındaki gibi yuvarlatılmış 6400 ve 6,4 × 10⁶; g bunları etkilemez. Her satırın yanında o yöntemin güncel Cl ve Cf değerleri görünür. |
| **İstenen emniyet payı (ENPYm − NPSHr)** | Emme / ENPY bölümünde. Varsayılan **0 m**: ENPY, NPSHr'nin altına düşmedikçe uyarı çıkmaz. Buraya bir değer (0 ile 20 m) yazarsanız mevcut ENPY ile gerekli ENPY arasındaki fark bu paydan küçük kaldığında da (fark sıfırın üstünde olsa bile) **uyarı panelinde ve formül penceresinde** uyarı çıkar. Mevcut ENPY'ye pay eklenmez ya da ondan düşülmez; yalnızca karşılaştırma değişir. Gerekli ENPY girilmemişse karşılaştırılacak bir şey olmadığından uyarı çıkmaz. |
| **CuNi10Fe izin verilen gerilme** | Boru tasarımı bölümünde. Varsayılan **68 MPa** (DPO Standardı); 20 ile 200 MPa arası kabul edilir. Boru Tasarımı'nda CuNi10Fe seçiliyken et kalınlığı bu değerle hesaplanır, formül penceresi ve rapor değeri σCuNi olarak gösterir. Varsayılandan farklı bir değer standart kaynağı değil **sizin kabulünüz** olarak yazılır ("Hesap Kabulleri"). Altında bilgi satırı olarak CuNi standart et serisi (EEMUA 234/1, 16 bar, 38 °C'ye kadar geçerli) yazar; programda tek seri vardır, bu satır değiştirilemez. |

Her sayı satırında kutu, birim, **Varsayılan / Değiştirildi** etiketi ve **↺ Varsayılan** düğmesi aynı satırdadır; düğme
yalnızca o satırı geri alır. **Excel çalışma kitabı değerleri (g 9,81; Cl 6400)** düğmesi yalnızca g'yi ve katsayı
yöntemini çalışma kitabına getirir (emniyet payı ve CuNi gerilmesine dokunmaz); kendi sonuçlarınızı Excel'le
karşılaştırırken kullanın. **Tümünü varsayılana al** dört kabulü de varsayılana döndürür (yine **Tamam**'a basana
kadar uygulanmaz). **İptal** ya da pencerenin kapatılması değişikliği atar. Yazdığınız bir sayı geçersizse (ör. g için
20, CuNi gerilmesi için 500 ya da harf) nedeni ve izin verilen sınırlar pencerede yazar ve **Tamam** kapalı kalır.

Kabuller değişince Basma ve Emme sekmelerindeki eski sonuç silinir (bu kabullerle hesaplanmamıştır); **Hesapla**
ile yeniden hesaplayın. Boru Tasarımı'nda CuNi gerilmesi değiştiyse ekrandaki gerilme ve et kalınlığı yeni değere
göre yenilenir. Proje değişmiş sayılır ve kaydedilmelidir.

---

## 5. Hesap modülleri

### Girdi yazma kuralları

- Ondalık ayırıcı için virgül ya da nokta kullanabilirsiniz (`12,5` veya `12.5`).
  **Binlik ayırıcı kullanmayın** ve virgül ile noktayı bir arada yazmayın.
- Her alanın yanında birimi yazar. Birimi değiştirebiliyorsanız (bar, cSt gibi)
  açılır kutudan seçin.
- Yanlış bir sayı yazarsanız kutu **kırmızıya** döner ve yazmayı bıraktığınızda (yaklaşık yarım saniye sonra) imlecin
  yanında nedeni görünür (ör. "Hacimsel debi sıfırdan büyük olmalıdır."); sayıyı düzeltir düzeltmez kırmızılık kalkar.
  Henüz hiç yazmadığınız boş alanlar kırmızı olmaz; **Hesapla** boş kalan alanı yine adıyla söyler. Kırmızı işaret yalnızca
  bir uyarıdır: **Hesapla** ile aynı sınırları kullanır, hesabı ya da kaydı değiştirmez.
- Alanların üzerine geldiğinizde ya da altındaki kısa notta açıklama bulursunuz. Adı yanında yazmayan kısaltmaların
  (**ΣK**, **ENPYg**, **ENPY marjı**, **Rp0,2**) etiketi üzerine gelince (imleç soru işaretine döner) kısa bir açıklama
  çıkar; adı zaten yazılı olanlara (ör. "Boru sürtünme kaybı hf") ipucu konmamıştır.
- Boş sonuç alanındaki kısa mesaj bir sonraki adımı söyler.
- **Ana sonuçlar koyu sarı kutuda, büyük yazıyla** durur: Boru Tasarımı'nda iç çap ve et kalınlıkları, Transfer'de öngörülen
  kapasite ve 12 saatte boşaltma debisi, Basma'da toplam kayıp, toplam basma yüksekliği ve basınç, Emme'de hat kaybı ve ENPY.
  ENPY eksi çıkarsa ya da gerekli değere yetmezse kutusu **kırmızı** olur.
- Kayıtlı bir proje açılınca girdiler gelir; sonuçları görmek için **Hesapla**'ya basın.
- Bir girdiyi değiştirirseniz önceki sonuç geçersiz olabilir; yeniden hesaplayın.
- Sayfa pencereye sığmazsa dikey kaydırma çubuğuyla aşağı inin; sonuç kartları
  girdilerin altında yer alır.

### 5.1 Boru Tasarımı (Yakıt ve Deniz suyu)

İki aşamalı çalışır: önce **çap**, sonra **et kalınlığı**.

Sayfanın sağ üstündeki **EN 10220 / ISO 4200 (PDF)** düğmesi, programla birlikte gelen standart
belgesini bilgisayarınızdaki PDF okuyucuda açar (proje açık olmasa da çalışır). Belge
bu kurulumda yoksa ya da bilgisayarda PDF okuyucu bulunamazsa program nedenini ve
beklenen dosya yolunu yazar.

**Çap aşaması (Bölüm 1)**

- Girdiler: debi **Q** [m³/h], tasarım hızı **V** [m/s] ve **boru standardı**.
- Teorik iç çap: **D = √(4·Q / (π·V))** (Q m³/s olarak alınır).
- Program seçtiğiniz standardın kütüphanesinden, iç çapı gereken çapı sağlayan
  **ilk anma çapını (DN)** önerir. Her DN için en ince et kalınlığı satırı
  (en büyük iç çap) esas alınır. Sonuç kartında teorik çap, önerilen DN, dış çap
  ve standart yazılır.
- **Toplu hesap.** Sayfanın sonundaki **Toplu Boru Çapı Hesabı** tablosu birden çok hattı
  aynı anda hesaplar: hat adı, debi ve hızı yazın, **Tüm Satırları Hesapla**'ya basın; her
  satır için hesaplanan iç çap, önerilen DN ve o DN'in standart **et kalınlığı** (en ince
  et satırı) yazılır. Sayılar hücrelerde ortalanır. Bu et kalınlığı kataloğun değeridir;
  basınca göre gerekli et kalınlığını Bölüm 2'de hesaplarsınız.
- Mevcut boru standartları: **EN 10220 / ISO 4200**, **ASME B36.19M SCH 10S**,
  **ASME B36.19M SCH 5S** ve CuNi borular için **CuNi10Fe · EEMUA 234 (16 bar)**. Standart seçimi sonucu etkiler: örneğin DN125 dış
  çapı EN 10220'de 139,7 mm, ASME B36.19M'de 141,3 mm'dir; DN250 çelikte 273 mm, CuNi'de 267 mm'dir.

![Boru Tasarımı sayfası (alt bölüm)](ekranlar/01_yakit_pipe_design_alt.png)

**Et kalınlığı aşaması (Bölüm 2)**

| Girdi | Anlamı |
| --- | --- |
| Boru dış çapı da [mm] | Çap aşamasından alınabilir ya da elle yazılır. |
| Tasarım basıncı pc [bar] | |
| Malzeme (Rp0,2) | Kütüphaneden seçilir; akma dayanımı ve **kaynağı** gelir. Rp0,2 değerini değiştirebilirsiniz; kaynak bilgisi (Standart / kendi değeriniz) gösterilir. |
| Emniyet katsayısı B | σ = Rp0,2 / B ile izin verilen gerilmeyi verir. **Emniyet katsayısı tablosu** düğmesi Türk Loydu Tablo 8.9'u açar (aşağıya bakın). |
| Kaynak faktörü v | |
| Korozyon artımı c [mm] | Kütüphanedeki devre varsayılanından gelir; değiştirilebilir. |
| Bükme | Bükme payı kullanılacaksa bükme yarıçapı R (1,5D / 2D / 3D / 5D / 10D ya da elle). D243'te D, boru dış çapı olarak alınır. Bükme yoksa b = 0. |

Boru dış çapı, tasarım basıncı ve malzeme hep görünür. **Emniyet katsayısı, kaynak faktörü,
korozyon artımı ve bükme** **Gelişmiş ▸** düğmesinin altındadır; kapalıyken tek satırlık özet
(*Emniyet 1,8 · Kaynak 1,0 · Korozyon 1 mm · Bükme 3D*) değerleri gösterir, düğmeye basınca dört
girdi açılır. **Et Kalınlığı Hesapla** bu dört girdiden birinde hata bulursa bölüm kendiliğinden
açılır.

Formüller: **s₀ = da · pc / (20 · σ · v + pc)**, **b = 0,4 · (da / R) · s₀**,
**s = s₀ + c + b**.

**Temel et kalınlığını (s₀) elle değiştirme.** *Et Kalınlığı Hesapla* düğmesinin üstündeki **Temel et kalınlığı s0**
kutusu hesaplanan s₀ değerini gösterir. Bu kutuya sayı yazıp **Et Kalınlığı Hesapla**'ya basarsanız bükme payı b, minimum
et kalınlığı s ve standart et seçenekleri yazdığınız s₀'dan devam eder. Etiket **Hesaplanan**dan **Manuel**e döner, gri not
programın hesapladığı değeri gösterir. Kutuyu boş bırakırsanız ya da **↺ Hesaplanan**a basarsanız hesaplanan değere dönülür.
Formül penceresi ve Word raporu (**Elle Değiştirilen Değerler** tablosu) iki değeri birlikte gösterir; yazdığınız değer proje
dosyasında saklanır. Program yazılan değere kural kontrolü yapmaz; Türk Loydu asgari et kalınlığı standart et listesinde yine
uygulanır.

**Emniyet katsayısı tablosu.** *Gelişmiş ▸* altındaki **Emniyet katsayısı tablosu** düğmesi, Türk Loydu
Askeri Gemi Kuralları (Ocak 2022) Cilt E, Kısım 107, Bölüm 8, Tablo 8.9'u (s. 8-18) açar. İzin verilen
gerilme, çekme dayanımına uygulanan A (Rm / A) ve akma dayanımına uygulanan B (Rp0,2 / B) ile bulunan
değerlerin en küçüğüdür (tasarım sıcaklığı 350 °C'ye kadar, madde 2.3.1, s. 8-17). D243 yalnızca B'yi
kullanır: **σ = Rp0,2 / B**; A bilgi içindir. Pencerede projedeki malzemenin satırı ve kullanılan B ile aynı
değer işaretlenir. Malzeme tablonun kapsamında değilse (örneğin CuNi) ya da satırı belirlenemiyorsa pencere
bunu yazar ve satır vurgulamaz. Pencere yalnızca bilgi içindir; girdileri değiştirmez. Boru sınıfı (I, II,
III), Tablo 8.1'e göre ortama, tasarım basıncına ve sıcaklığa bağlıdır (s. 8-5).

**CuNi10Fe1Mn (bakır-nikel) borular.** Deniz suyu ve yakıt projelerinde malzeme listesinde
**CuNi10Fe1Mn, CW352H** de bulunur (Proje Ayarları'nda da seçilebilir; yangın projelerinde
bulunmaz). Yakıt projesinde de **aynı değerler** kullanılır; 68 MPa ve EEMUA serisi deniz suyu
dokümanından gelir, yakıt sıcaklığı ve basıncının bu kritere uygun olduğunu siz doğrulamalısınız. Bu
malzemede akma dayanımı kullanılmaz: izin verilen gerilme **doğrudan 68 MPa**'dır
(DPO Standardı; TL Kısım 107 Tablo 8.8 yalnızca 50 ve 75 °C için doğrulanmıştır; değeri **Proje → Hesap kabulleri…**
penceresinden değiştirebilirsiniz, bkz. 4) ve
emniyet katsayısı B'ye **bölünmez**. Bu yüzden malzemeyi seçince "Akma Dayanımı
Rp0,2" etiketi **"İzin verilen gerilme σmüs (doğrudan)"** olur ve 68 MPa görünür;
başka bir malzemeye geçince eski etiket geri gelir. En küçük et kalınlığı TL
Tablo 8.7'den alınır. Önerilen standart et kalınlığı
EEMUA 234/1 **16 bar serisinden** gelir; tasarım basıncı 16 bar'ı aşarsa standart et
önerilmez. Seri 38 °C'ye kadar akışkan sıcaklığı için geçerlidir, program bunu sormaz. Tasarım sıcaklığı sorulmaz; tavlanmış durum ve çalışma
sıcaklığının bu kritere uygun olduğunu mühendislik olarak siz doğrulamalısınız.

![CuNi10Fe1Mn seçili, et kalınlığı girdileri](ekranlar/13_boru_cuni.png)

![CuNi10Fe1Mn sonucu: σmüs 68 MPa, et kalınlığı 1,93 mm](ekranlar/13_boru_cuni_sonuc.png)

Sonuç kartında gereken et kalınlığı, izin verilen gerilme, temel et kalınlığı,
bükme ilavesi ve korozyon artımı birlikte gösterilir; kartın altında, seçilen et
kalınlığı kaynağıyla ve ilgili TL kural notu yazılır.

**Et kalınlığı seçimi.** Et kalınlığı hesaplandıktan sonra sonuç kartının altında
**Et Kalınlığı Seçimi** kartı açılır. Hesapladığınız değer *minimum* et kalınlığıdır;
bu kart, o minimuma en yakın ve ondan **az olmayan** standart değerleri gösterip son
kararı size bırakır:

1. **Hesaplanan minimum et kalınlığı** yazılır (sonuç kartında bu değerin etiketi
   **Minimum et kalınlığı**dır). Türk Loydu asgari değeri biliniyorsa
   ve hesaplanandan büyükse esas alınan odur (kartta belirtilir).
2. Minimumdan az olmayan **en yakın üç standart et kalınlığı** listelenir (azdan çoğa).
   Her satırda et kalınlığı, o et kalınlığıyla **iç çap** ve minimuma göre **fark** vardır;
   ilk satır **Önerilen**dir (en ince uygun değer). Minimuma tam eşit bir standart değer
   uygundur. Değerler, malzemeye özel doğrulanmış tablodan (CuNi: EEMUA 234/1 16 bar, yetmezse 20 bar;
   paslanmaz: ISO 4200) ya da tablo yoksa seçili **boru standardının** kütüphane
   satırlarından, girdiğiniz **dış çapa** göre alınır. Hiçbiri uygun değilse kart bunu
   yazar ve **Manuel** değer girmenizi ister.
3. İki seçenekten birini seçersiniz:
   - **Önerileni kullan** (varsayılan): ilk satır nihai et kalınlığı olur; hemen uygulanır.
   - **Manuel**: istediğiniz et kalınlığını yazarsınız (nokta ya da virgül) ve **Uygula**'ya
     basarsınız (Enter da çalışır). Bir satıra tıklarsanız değeri kutuya kopyalanır. Değer
     minimumdan küçükse ya da boruda iç boşluk bırakmıyorsa kabul edilmez ve nedeni
     yazılır; standart listede olmayan bir değer kabul edilir ama kart sizi uyarır.
4. **Tavsiye edilen et kalınlığı** kartta ve sonuç kartındaki büyük değerde görünür; **Manuel**
   değer uygulandıysa aynı yerde **Manuel et kalınlığı** yazar (Word raporunda da böyle). Bu değer
   sonraki hesaplara (boru iç çapı ve gerçek hız), Formül penceresine ve Word raporuna
   **nihai et kalınlığı** olarak geçer; raporda ayrıca seçim yöntemi (*Önerilen* /
   *Manuel*) yazılır. Çap aşamasındaki debi ve hız girdiliyse kart gerçek hızı da gösterir
   ve seçilen et kalınlığı tasarım hızını aşırtıyorsa uyarır.

Seçimi değiştirdiğinizde bu boruya bağlı sonraki sayfalar *güncel değil* olarak
işaretlenir; **Bağlı Değerleri Güncelle** ile yeni et kalınlığını alırsınız. Et kalınlığı
girdilerinden birini değiştirirseniz sonuç silinir; yeniden hesapladığınızda manuel
değeriniz hâlâ yeni minimumdan küçük değilse korunur, küçükse önerilene dönülür ve kart
bunu bildirir.

**Asgari et kalınlığı (TL).** Hesaplanan et kalınlığı, Türk Loydu Kısım 107
Bölüm 8'deki asgari et kalınlığıyla karşılaştırılır; ancak program bu asgari değeri
**yalnızca tabloları kayıtlı olan malzemeler** için bilir:

| Malzeme | Asgari et kalınlığı kaynağı |
| --- | --- |
| AISI 316L, AISI 304L, AISI 316 (paslanmaz) | TL Tablo 8.6 (dış çapa göre) |
| CuNi10Fe1Mn | TL Tablo 8.7 (dış çapa göre) |
| ST37, ST52, P235TR2 (karbon çelikler) | **Programda yok** (bkz. [9](#9-programda-bulunmayan-hesaplar)) |

Asgari değer bilinmiyorsa sonuç kartı "*Uygulanabilir TL minimumu / montaj grubu
doğrulaması gerekli*" notunu yazar; Et Kalınlığı Seçimi kartı seçenekleri yalnızca
hesaplanan değere göre listeler ve bunu belirtir. Asgari değeri TL'den siz kontrol
edersiniz.

**Önemli ayrımlar.** *Teorik çap*, *DN* ve *gerçek iç çap* farklı şeylerdir;
sonraki hesaplar gerçek seçilen boruyu kullanır. Program standart tabloda
olmayan bir ölçü ya da et kalınlığı **üretmez**; uygun et bulunamazsa anma çapını
kendiliğinden büyütmez. Standart dışı bir et kalınlığını yalnızca siz **Manuel** olarak
yazarsanız kullanılır ve kart bunu uyarıyla işaretler.

**Formül düğmesi.** Çap sonuç kartındaki **Formül** düğmesi yalnızca çap formülünü,
et kalınlığı sonuç kartındaki düğme yalnızca et kalınlığı hesabının formüllerini
(müsaade edilen gerilme, temel et kalınlığı, varsa bükme ilavesi ve toplam et kalınlığı)
gösterir. Karttaki her değere tıklayınca yalnızca o değerin adımı açılır. Sayfanın
altındaki **Formülü Göster** düğmesi sekmenin tüm formüllerini kaydırılabilir tek
pencerede açar.

![Formül penceresi, çap adımı](ekranlar/12_boru_adim_adim_D.png)

### 5.2 Yakıt Transfer Tulumbası (Yakıt)

![Yakıt Transfer Tulumbası](ekranlar/01_yakit_transfer_pump.png)

Sayfanın üstündeki **iki kart** hesap yöntemini seçer; seçili kart mavi çerçeve ve
açık mavi zeminle işaretlidir (varsayılan: *Tasarım kapasitesi*). İki yöntem **ayrıdır**,
ikisini karıştırmayın; kart değiştirmek hesap yapmaz ve diğer yöntemin girdilerine ya da
sonucuna dokunmaz:

- **Tasarım kapasitesi** (*Hacim ve süreden gerekli debi*): Transfer hacmi V [m³] ve hedef
  transfer süresi t [h] girilir; gerekli kapasite **Qgerekli = V / t** olarak hesaplanır.
  Sonuç kartında *Varsayılan tasarım marjı uygulanmaz.* notu yazar.
- **Ampirik kapasite tahmini** (*Referans gemilere göre tahmini kapasite*): Yakıt kapasitesi hacim
  [m³] ya da kütle [ton] olarak girilir (kütle sabit **0,83 ton/m³** ile hacme çevrilir);
  referans gemilerden elde edilen bağıntıyla tulumba kapasitesi ve boşaltma süresi tahmin edilir.
  Bilgi olarak **Q₁₂ = V / 12** referans değeri de gösterilir; bu değer asıl sonucun yerine
  geçmez. Bu bir tahmindir, **normatif bir kapasite değildir**; sonuç kartındaki not bunu söyler.

Transfer sonucu **başka bir sekmeye aktarılmaz**: Basma ve Emme sekmeleri Boru Tasarımı
sonucundan beslenir, Transfer sonucundan değil.

Sayfanın altındaki **%115 Debide Depo Boşaltma Süresi** bölümü iki yöntemden de
bağımsızdır: boşaltılacak hacmi ve nominal tulumba debisini yazın; süre
**Q₁₁₅ = 1,15 × Qnominal** ile hesaplanır.

**Referans gemi listesi (fabrika ayarı).** Liste ve regresyon grafiği yalnızca *Ampirik* kart seçiliyken
görünür ve **Referans gemiler ve regresyon ▸** satırının arkasında kapalı durur; açmak için satıra
tıklayın. Satırın yanında gemi sayısı ve listenin hâlâ fabrika listesi olup olmadığı yazar
(*18 gemi · fabrika listesi* ya da *… · özelleştirilmiş liste*). Program 18 referans gemiyle gelir:
G, Barbaros, Ada ve İ sınıfı, TCG Alemdar, TCG Akın, Lojistik Destek Gemisi, TCG Kılıç ve A sınıfı
mayın gemisi (kaynak: D243 proje belgesi Tablo 5) ile TEPE SINIFI HSHM, TCG UFUK, TCG AKAR,
TCG YB.K.G., TCG DERYA, TCG Ü.A.E., TCG YZB. G.D., TCG ALB.H.B. ve TCG YZB.İ.T. (kaynak: D243 gemi
listesi). Bu gemiler listede kullanıcının
gemileriyle birlikte görünür ve bağıntıya dahildir. Listeyi dilediğiniz gibi
değiştirebilirsiniz: **Ekle**, **Düzenle**, **Sil**. Listenin altındaki **Fabrika
Ayarlarına Dön** düğmesi, değiştirdiğiniz ya da sildiğiniz fabrika gemilerini ilk
değerleriyle geri getirir; kendi eklediğiniz gemilere dokunmaz. Silinen bir fabrika gemisi
program yeniden açıldığında kendiliğinden geri gelmez. TF-2000 HSHM tasarlanan gemidir,
referans değildir ve listede yoktur.

Hesabı her zaman siz başlatırsınız; girdiyi değiştirmek eski sonucu siler, kendiliğinden yeni
sonuç üretmez.

### 5.3 Tulumba Basma Yük Kaybı (Yakıt ve Deniz suyu)

![Tulumba Basma Yük Kaybı](ekranlar/01_yakit_discharge_head_loss.png)

Basma hattının sürtünme ve lokal kayıplarını ve toplam basma yüksekliğini bulur;
sonuçta bu yüksekliğin bar cinsinden basınç karşılığı da gösterilir.

- **Akışkan ve yoğunluk.** Akışkan projenizin akışkanıyla başlar; sayfadaki
  **Akışkan / Yakıt** listesinden bu hesap için değiştirebilirsiniz. Yoğunluğu **siz** kg/m³ olarak yazarsınız;
  seçili akışkanın kayıtlı yoğunluk aralığı varsa alanın yanında bilgi olarak
  gösterilir (örneğin 800–876 kg/m³). Program akışkan sıcaklığını, basıncını ya da
  tuzluluğunu **sormaz**.
- **Hidrolik girdiler:** boru iç çapı Di [mm], debi Q [m³/h], kinematik
  viskozite ν [cSt veya m²/s], boru uzunluğu L [m], pürüzlülük (malzemeden ya da
  elle ε [mm]) ve statik basma yüksekliği Hgeo [m]. Viskoziteyi de **siz** yazarsınız
  (çalışma sıcaklığına bağlıdır, program sıcaklık sormaz); seçili akışkanın kayıtlı
  aralığı alanın yanında gri bilgi satırı olarak görünür (örneğin F-76: 1,7–4,3 cSt, 40 °C’de).
- **Boru bilgileri.** Boru çapını *Manuel* yazabilir ya da Boru Tasarımı
  sonucuna **bağlayabilirsiniz**. Bağlı değerler kopyalanır: kaynak sonradan
  değişirse sonucunuz kendiliğinden değişmez, "Bağlı Değerleri Güncelle" ya da "Mevcut Değeri
  Koru" ile siz karar verirsiniz.
- **Lokal kayıplar.** Dirsek, vana, süzgeç vb. elemanları adet ve K katsayısıyla
  ekleyin. Eleman penceresindeki **Listeden seç** kutusu, programla gelen fabrika elemanlarını
  (Kelebek Valf K = 2,15; 90° Dirsek (r = 2D) K = 0,50; 45° Dirsek K = 0,27; T Bağlantı K = 0,70;
  kaynak: D243 proje belgesi Tablo 7–10) ve sizin eklediklerinizi sunar; seçince ad ve K
  kutulara yazılır (değiştirebilirsiniz), adedi siz girersiniz. **Listeyi Düzenle** ile elemanları
  ekleyebilir, değiştirebilir, silebilirsiniz; **Fabrika Ayarlarına Dön** değiştirdiğiniz ya da
  sildiğiniz fabrika elemanlarını geri getirir, kendi elemanlarınıza dokunmaz. Aynı liste Tulumba Emme
  sekmesinde de kullanılır. Hiç eleman eklenmezse lokal kayıp sıfır alınır, ekranda bu belirtilir.
- **Hesap:** Darcy–Weisbach; sürtünme faktörü **Colebrook–White** ile bulunur.
  Yük kaybı katsayıları tam SI değerleridir: **hL = Cl × ΣK × Q² / Di⁴** ve **hf = Cf × f × L × Q² / Di⁵**
  (Q m³/h, Di mm, L m); varsayılan **g = 9,80665 m/s²** ile Cl = 6377,7 ve Cf = 6,3777 × 10⁶ olur. Excel
  çalışma kitabı bu katsayıları 6400 ve 6,4 × 10⁶ diye yuvarlar, bu yüzden yük kayıpları Excel'dekinden
  yaklaşık %0,35 düşük çıkar. Basınç eşdeğeri (bar) ve Emme'nin ENPY hesabı da aynı g'yi kullanır
  (Excel'de 9,81). Formül penceresi ve Word raporu Cl ve Cf değerlerini girdi olarak gösterir. g'yi ve
  katsayı yöntemini **Proje → Hesap kabulleri…** penceresinden değiştirebilirsiniz (bkz. 4).
  Sonuçta Reynolds sayısı, sürtünme faktörü, boru sürtünme kaybı hf, lokal kayıp
  hL, toplam hat kaybı ve **Hs = Hgeo + toplam kayıp** gösterilir.
- **Akış hızı uyarısı.** Hesaplanan akış hızı, seçili akışkan ve hat (basma ya da emme) için
  kayıtlı referans aralığın dışındaysa sonuç alanındaki [uyarı
  paneli](#uyarılar)nde uyarı görünür; hesap yine de yapılır.
- **Ara sonuçları elle değiştirme.** Sonuç kartında hız V, Reynolds sayısı Re, bağıl pürüzlülük ε/D,
  sürtünme faktörü f, boru sürtünme kaybı hf ve lokal kayıp hL birer kutudur; birine sayı yazabilirsiniz
  (örneğin f yerine Moody diyagramından okuduğunuz değeri). Yazmaya başladığınız anda kutunun yanındaki etiket
  **Hesaplanan**dan **Manuel**e döner ve gri bir not programın hesapladığı değeri gösterir. Sonraki
  adımlar yazdığınız değerden devam eder, önceki adımlar hesaplanmış kalır. Kutuyu boş bırakır ya da
  hesaplanan değeri yazarsanız (ya da **↺ Hesaplanan** düğmesine basarsanız) kutu yeniden hesaplanana döner.
  Yazdıkça eski sonuç silinir; **Hesapla**ya basınca yazdığınız değer kullanılır. Formül penceresi ve Word raporu elle
  girilen değeri hesaplanan değerle birlikte gösterir (raporda ayrı bir **Elle Değiştirilen Değerler** tablosu), yazdığınız değerler proje dosyasında
  saklanır. Hiçbir şey elle değiştirilmediyse sonuçlar öncekiyle birebir aynıdır. Toplam değerler (Hs, P,
  ENPY, toplam kayıp) hep hesaplanır; elle yalnızca ara adımlar değiştirilir.
- **Pürüzlülük kutusu.** Standart (malzeme kütüphanesinden) pürüzlülük gösterilirken kutuya doğrudan
  yazabilirsiniz: kaynak seçimi kendiliğinden **Manuel**e döner ve standart sayı kutuda kalır, üzerinde
  düzeltme yaparsınız. **Standart Değeri Kullan** düğmesi malzemenin değerine geri döner.

### 5.4 Tulumba Emme Yük Kaybı ve ENPY (Yakıt ve Deniz suyu)

![Tulumba Emme Yük Kaybı ve ENPY](ekranlar/01_yakit_suction_npsh.png)

İki aşamalı: önce **emme hattı hidrolik kaybı** (Basma sekmesindeki gibi),
sonra **mevcut ENPY**:

**ENPY = PE/(ρg) − Pb/(ρg) − HEgeo − he**

| Girdi | Açıklama |
| --- | --- |
| PE | Emme haznesi **mutlak** basıncı |
| Pb | Akışkanın **buharlaşma basıncı** (mutlak). Girişin yanındaki gri satırda, seçtiğiniz akışkan için kütüphanede kayıtlı bir değer varsa gösterilir (Pa ve bar olarak, sıcaklığı ve kaynağıyla). **Yalnızca bilgidir**: Pb kutusunu program doldurmaz; değeri siz girersiniz. |
| ρ | Akışkan yoğunluğu. Girişin yanındaki gri satır, seçtiğiniz akışkanın kayıtlı yoğunluk aralığını gösterir; değeri siz yazarsınız. |
| HEgeo | Statik emme yüksekliği. **Pozitif** değer, tulumbanın sıvı seviyesinin **üzerinde** olduğunu gösterir. |
| ENPYg | Gerekli ENPY (tulumba üreticisinin verdiği değer) — **isteğe bağlıdır** |

PE ve Pb **mutlak** basınç olmalıdır (bar, kPa veya Pa seçebilirsiniz; PE kutusu bar ile, Pb kutusu buhar basınçları küçük olduğu için Pa ile açılır; gri satır Pa ve bar değerini birlikte verir). Gri satırda bugün şu akışkanlar için değer vardır, hepsi 20 °C içindir: NATO F-76 yaklaşık 100 Pa (projenin kendi hesap belgesi), NATO F-44 / JP-5 yaklaşık 74–138 Pa (iki kaynak arasında aralık), tatlı su yaklaşık 2339 Pa ve deniz suyu yaklaşık 2291 Pa (ITTC 7.5-02-01-03). DMA, DMZ ve DMB için okunan güvenlik bilgi formları yalnızca üst sınır verdiğinden (< 1 kPa) satır boş kalır. Sıcaklık değişince buhar basıncı hızla değişir; gerçek sıcaklığınıza ve tedarikçi değerine göre kendi değerinizi girin. Kaynak ayrıntıları Kütüphane → Akışkanlar bölümündeki `…_VAPOR_PRESSURE` kayıtlarındadır. Gerekli ENPY
(ENPYg) girmezseniz ENPY marjı hesaplanamaz ve program "uygun" ya da "yetersiz"
demez; yalnızca mevcut ENPY'yi gösterir. ENPYg girilmişse ve mevcut ENPY bunu
karşılamıyorsa uyarı panelinde uyarı çıkar. Program kendiliğinden bir
güvenlik payı eklemez; bir pay istiyorsanız **Proje → Hesap kabulleri…** penceresinde **İstenen emniyet payı**
satırına yazarsınız (bkz. 4): fark o paydan küçük kalınca ayrı bir uyarı çıkar, ENPY değeri değişmez. Girdi değiştiğinde yalnızca etkilenen aşama yeniden hesap
ister.

Sonuç kartındaki ara değerler (V, Re, ε/D, f, hf, hL ve ENPY aşamasındaki PE/(ρg) ile Pb/(ρg)) 5.3'teki
gibi elle değiştirilebilir. Hidrolik bir değer yazarsanız iki aşama da
yeniden hesap ister, PE/(ρg) ya da Pb/(ρg) yazarsanız yalnızca ENPY aşaması. Pürüzlülük kutusuna yazınca
kaynak seçimi yine kendiliğinden **Manuel**e döner.

### 5.5 Köpük Sistemi (Yangın)

![Köpük Sistemi](ekranlar/02_yangin_foam.png)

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
  elle yazabilirsiniz.

### 5.6 Hazen-Williams (Yangın)

![Hazen-Williams](ekranlar/02_yangin_hw.png)

Yangın su hattının **sürtünme basınç kaybını** hesaplar.

- Yalnızca **su** servisi ve onaylanmış su kapsamı için çalışır. Deniz suyu,
  yakıt/yağ ya da köpük konsantresi için hesap **yapılmaz** (bkz.
  [9](#9-programda-bulunmayan-hesaplar)).
- Girdiler: debi [L/dk], iç çap [mm], boru uzunluğu [m] ve **C katsayısı**.
  C katsayısı kaynağı belli bir değer olarak girilmeli ya da kütüphaneden
  seçilmelidir; program varsayılan bir C önermez.
- İç çap ve debi, Boru Tasarımı sonucundan **bağlanabilir**.
- Sonuç hattın **sürtünme basınç kaybıdır** (bar); pompa seçimi ya da toplam
  sistem tasarımı değildir.

---

## 6. Formül, Geçmiş, Uyarılar ve Word raporu

### Formül

**Formül** (ya da **Formülü Göster / Hesabı Açıkla**) geçerli bir sonuç olduğunda
etkinleşir. Hesabı adım adım gösterir: her adımda formül, kullanılan değerler ve
varsa değerin **kaynağı** (malzeme dayanım standardı, boru standardı vb.) yer alır.
Bu pencere hesabı yeniden yapmaz, kaydedilen adımları gösterir.

Pencerede yalnızca **gerçek hesaplar** adım olarak yer alır. Standart tablodan okunan
değerler (seçilen boru iç çapı ve standart et kalınlığı) formül olmadığı için ayrı
adım değildir; bunları sonuç kartında ve Word raporunun **Ana Sonuç** tablosunda
görürsünüz. Aynı şekilde korozyon artımı c, imalat toleransı ve yapılandırılmış minimum
et seçilen değerlerdir; ayrı adım olmazlar, **Et kalınlığı** adımında değişken olarak ve
kaynaklarıyla listelenir. **Bükme** adımı yalnızca bükme payı kullandığınızda görünür. Seçilen borunun ölçü kaynağı, bu iç çapı kullanan **Ortalama akış hızı**
adımında görünür. Eski sürümlerde kaydedilmiş sonuçlar bu iki tablo adımını hâlâ
gösterebilir.

Formül düğmesi tüm hesap sayfalarında bulunur: Boru Tasarımı, Yakıt Transfer
Tulumbası, Tulumba Basma, Tulumba Emme ve ENPY, Köpük Sistemi ve Hazen-Williams.
İki farklı görünüm vardır:

- **Hesaptan sonraki Formül düğmesi** (Boru Tasarımı sonuç kartları) ve karttaki bir
  değere tıklamak: pencere yalnızca o hesabın (ya da o değerin) formülünü gösterir.
- **Sayfanın altındaki Formülü Göster düğmesi:** o sekmenin tüm formülleri, sırayla
  alt alta, kaydırarak okunur. Tek bir formül açıkken bu düğmeye basmak pencereyi
  tüm formüllere genişletir; tüm formüller açıkken düğme (Formülü Gizle) pencereyi kapatır.

**Formül kartları.** Formüller, üstte koyu lacivert bir başlık, altın rengi bir ayraç
(ortasında dümen simidi) ve altında koyu lacivert harflerle altın rengi kesir
çizgilerinden oluşan bir kart olarak çizilir. Kartın başlığı, açık olan hesap
adımının adıdır. Türkçe arayüzde formül simgelerindeki indis sözcükleri de
Türkçedir: **σmüs** (izin verilen gerilme), **Qtulumba**, **Vyakıt**, **Σ(adet)**, **ENPYg** (gerekli ENPY; mevcut ENPY için ENPYm).
İngilizce arayüzde aynı simgeler σallow, Qpump, Vfuel, Σ(quantity), NPSHr diye yazılır.
Word raporundaki formüller de aynı lacivert-altın kartlardır (düz yazı ya da gri bant
yoktur); simge sütunları ve yerine koyma satırları da rapor diline göre yazılır
(σmüs, Cköpük, Qçözelti, Ktoplam). Bir değeri olmayan adımlar Word raporuna yazılmaz.

### Geçmiş

**Proje → Hesap Geçmişi**, o projedeki önceki hesap kayıtlarını listeler; modüle
göre süzebilir ve kayıtlarda arama yapabilirsiniz. Güncel bir sonucunuz olmasa da
açılabilir. Eski kayıtlar **salt okunurdur**; kütüphane sonradan değişse bile eski
kayıtta o günkü değerler ve kaynaklar kalır. Pencereden eski bir kaydın **Word
Raporu**'nu alabilirsiniz.

![Hesap Geçmişi](ekranlar/31_gecmis.png)

### Uyarılar

Mühendislik uyarıları, ilgili hesabın **sonuç alanındaki uyarı panelinde** görünür
(örneğin akış hızı referans aralığın dışındaysa ya da mevcut ENPY gerekli ENPY'yi
karşılamıyorsa). Uyarılar hesabı **engellemez**; karar sizindir.

| Durum | Anlamı |
| --- | --- |
| **Bilgi** | Bilgilendirme. |
| **Uyarı** | Değer kayıtlı referans aralığın dışında ya da dikkat gerektiriyor. |
| **Aralık dışı / Kırmızı**, **Kritik / Siyah** | Ciddi sapma; sonucu bu bilgiyle değerlendirin. |
| **Güncel değil** | Girdiler değişti; önceki sonuç artık güncel değil. |
| **Kaynak gerekli** | Değerin doğrulanmış kaynağı yok. |
| **Hata**, **Engelli** | Hesap yapılamadı ya da bu koşulda yapılmıyor. |

Word raporundaki **Mühendislik Uyarıları** bölümü bu bilgileri aktarır.

### Word raporu

Hesap sayfasındaki **Word Raporu** düğmesi **güncel** sonuç için düzenlenebilir bir
A4 `.docx` raporu üretir; kaydedeceğiniz klasörü ve dosya adını sorar. Rapor
şu bölümleri içerir: **Proje**, **Girdi Verileri**, **Kullanılan Katsayılar /
Seçimler**, **Ana Sonuç** (ve diğer sonuçlar), **Hesap Adımları**, **Mühendislik
Uyarıları**, **Kontroller ve Notlar**, **Kaynaklar ve Doğrulama** ve **Onay / İmza**
alanı. **Girdi Verileri**nin ilk satırı **Boru malzemesi**dir (ör. AISI 316L (1.4404) ve standardı); Rp0,2 ya da pürüzlülük
kütüphaneden değil elle girildiyse bu satır yazılmaz. Rapora bilgisayarınızdaki dosya yolları yazılmaz. Bir ara değeri elle
değiştirdiyseniz (5.3) **Kullanılan Katsayılar / Seçimler**in ardına **Elle Değiştirilen
Değerler** tablosu eklenir: parametre, sembol, hesaplanan değer, kullanılan değer ve birim.
Hesap kabullerinden (4) biri varsayılandan farklıysa **Hesap Kabulleri** tablosu da eklenir: yalnızca farklı olan kabul,
kullanılan değeri ve yerine geçtiği varsayılanla yazılır (ör. g = 9,81 m/s², varsayılan 9,80665). İstenen emniyet payı
yalnızca Emme / ENPY raporunda, CuNi gerilmesi yalnızca CuNi10Fe ile yapılmış Boru Tasarımı raporunda yer alır. Hepsi varsayılansa bu
tablo yoktur. Tablo, hesabın yapıldığı andaki kabulleri gösterir; sonradan değiştirseniz de eski kaydın raporu değişmez.

**Tüm hesaplar tek Word dosyasında.** Boru Tasarımı, Yakıt Transfer Tulumbası, Tulumba
Basma Yük Kaybı ve Tulumba Emme Yük Kaybı ve ENPY sekmelerinin hesap sonrası düğme
satırındaki **Tüm Hesaplar (Word)** düğmesi (ya da **Proje** menüsündeki **Tüm
Hesaplar için Word Raporu…**) dört sekmenin güncel sonuçlarını tek `.docx` dosyasına
toplar. İlk sayfada proje bilgisi bulunur; her hesap (boru çapı,
et kalınlığı, transfer tasarımı, ampirik referans tahmini, basma hidroliği, emme
hidroliği, emme + ENPY) kendi sayfasında tek hesap raporuyla aynı bölümlerle yazılır
ve **Onay / İmza** alanı dosyanın sonunda bir kez yer alır. Henüz hesaplanmamış ya da
girdisi değiştiği için eskimiş bir hesap rapora yazılmaz;
kayıttan sonra çıkan pencere eklenmeyen hesapları sayar. Hiçbir hesap yoksa dosya oluşturulmaz.
Proje değiştirildiğinde önceki projenin hesapları rapora girmez.

Bir kural eksikse ya da kaynağı doğrulanmamışsa, **Mühendislik Uyarıları** ve **Kontroller ve
Notlar** bölümleri hangi kalemin etkilendiğini ve sonucu nasıl etkilediğini yazar (örneğin
"Üretim toleransı kuralı için doğrulanmış kaynak gerekli; tolerans payı hesaba katılmadı."
ve bağlam sütununda "Boru Tasarımı · Üretim toleransı"). **Referanslar** tablosunda uzun web
adresi yazılmaz; dokümanın altında kısa bir bağlantı (örneğin `turkloydu.org`) bulunur,
tıklandığında tam adrese gider.

Girdileri değiştirdiyseniz eski sonuç güncelmiş gibi dışa aktarılmaz; önce yeniden
hesaplayın. Eski bir kaydın raporunu **Hesap Geçmişi**'nden alabilirsiniz; bu rapor
o kaydın donmuş değerlerini kullanır.

---

## 7. Kütüphane

Üst şeritteki düğmeler ya da **Kütüphane** menüsü kayıtları açar. Kütüphane tüm
projeler için ortaktır; bir kaydı görüntülemek ya da yenilemek hesabınızdaki
değeri **değiştirmez**.

| Bölüm | İçerik |
| --- | --- |
| **Malzemeler** (Boru Malzemeleri) | Malzeme adı, akma dayanımı Rp0,2 [MPa], pürüzlülük [mm], açıklama ve **kaynak** |
| **Akışkanlar / Yakıtlar** | Akışkanlar, yoğunluk ve viskozite aralıkları ve kaynakları |
| **Mühendislik Sabitleri** | Hesaplarda kullanılan sabitler (kaynaklarıyla) |
| **Boru Ölçüleri** (Standartlar) | Boru standartları ve boyut tabloları. Liste **Standart, DN, Dış Çap, Et ve İç Çap** sütunlarını gösterir (standart ve boyuta göre sıralı); sahiplik ve durum sağdaki ayrıntıda yazar |
| **Devre / Korozyon Artımı** | Devre başına varsayılan korozyon artımı (yakıt 1,0 mm; deniz suyu 3,0 mm; kazan blöf 1,5 mm) |
| **Mühendislik Kuralları** | Hız gibi kriterlerin kural kayıtları, kaynakları ve doğrulama durumları |
| **Malzeme / Yüzey Pürüzlülüğü** | Malzeme ve yüzey durumuna göre mutlak pürüzlülük kayıtları |

Hiçbir listede **Doğrulama** ve **Aktif** sütunu yoktur; listeler kaydı tanıtan ve
kayıtları ayıran değerleri gösterir. Bir kaydın doğrulama durumu ve etkinliği sağdaki
**ayrıntıda** yazar; **Filtreler** ile de bunlara göre süzebilirsiniz.

Pencereyi büyüttüğünüzde fazla yer **listeye** gider; sol gezinti ve sağ ayrıntı alanı
okunur bir genişlikte kalır. Sütun başlıkları hiçbir zaman kesilmez. Pencere dardır ve
sütunlar sığmazsa en uzun metinli sütunlar önce daralır (tam metin sağdaki ayrıntıda
yazar); yine de sığmıyorsa liste yana kayar, sütun gizlenmez.

![Kütüphane: Malzemeler](ekranlar/20_kutuphane_malzemeler.png)

![Kütüphane: Akışkanlar](ekranlar/21_kutuphane_akiskanlar.png)

![Kütüphane: Boru standartları ve ölçüleri](ekranlar/22_kutuphane_boru_standartlari.png)

**Kayıt ekleme ve düzenleme.** Pencerelerde kayıt seçince ayrıntıları görürsünüz;
değiştirmek için **Düzenle**, eklemek için **Yeni** düğmesini kullanın. Değerler
yalnızca **Kaydet** ile yazılır. **Ara** kutusu ve **Filtreler** listeyi daraltır
(örneğin kayıt sahipliğine göre).

**Kayıt sahipliği.** Programla gelen kayıtlar **Fabrika Kaydı**dır; sizin
eklediğiniz kayıtlar **Kullanıcı Kaydı**dır. Bazı kayıtlar (**Korunan Referans Kaydı**, **Uygulama Varsayılanı**) salt
okunurdur. Bir fabrika kaydını değiştirirseniz sizin
değerinizdir; programın sonraki sürümleri bu değeri yeniden yazmaz. Kütüphane
değişikliği, açık projenin mevcut hesabını kendiliğinden değiştirmez; yeni değerleri
almak için Proje ayarları'ndaki **Kütüphaneyi Yenile** düğmesini ve ilgili alandaki
**Bağlı Değerleri Güncelle** düğmesini kullanın.

**Bazı değerler (sürüm 4.0.0).**

- **AISI 304L** (1.4307) Rp0,2 = **180 MPa** (EN 10216-5). **AISI 316L** (1.4404) = **190 MPa**
  (EN 10216-5 / EN 10217-7). **AISI 316** (1.4401, L'siz) = **205 MPa** (aynı standartlar; kütüphaneye
  sonradan eklendi, mevcut kütüphaneler ilk açılışta alır). Aynı çelikler için ASTM A312 daha düşük (170 MPa)
  verir. Boruyu hangi standarda göre alıyorsanız onun değerini kullanın;
  gerekiyorsa kütüphanede kendi değerinizi girin. Ayrıca **ST37** (235 MPa),
  **ST52** (355 MPa) ve **P235TR2** (235 MPa, EN 10216-1) tanımlıdır.
- **Boru standartları:** EN 10220 / ISO 4200; ASME B36.19M SCH 10S; ASME
  B36.19M SCH 5S. DN125 dış çapı ASME'de 141,3 mm'dir.
- Malzemenin ve boru standardının **kaynağı**, Formül penceresinde ilgili adımın
  yanında da görünür.

**Yakıt akışkanları.** Yakıt sisteminde **F-76, F-44, DMA, DMZ ve DMB** bulunur. Ağır
yakıt sınıfları (RMA 20, RME 180, RMG 380, RMK 500) yoğunluk verisi olmadığı için
programdan çıkarılmıştır; yoğunluğunu kendiniz girerek hesaplarınızı yapabileceğiniz
bir yakıt gerekirse kütüphaneye **Yeni** ile kendi akışkanınızı ekleyin.

---

## 8. Kaynak durumları

Birçok alanda değerin nereden geldiğini gösteren bir durum etiketi görürsünüz:

| Durum | Anlamı |
| --- | --- |
| **Manuel** | Sizin yazdığınız değer. Önerilen bir değer yoksa manuel değer "değiştirme" sayılmaz. |
| **Kütüphane** | Açıkça seçtiğiniz bir kütüphane kaydından gelen öneri/kaynak. |
| **Bağlı** | Başka bir sonuçtan (örneğin Boru Tasarımı) alınmış; kimliği ve uygulanmış sürümü saklanır. |
| **Değiştirildi** | Önerilenden farklı bir değer kullanıyorsunuz. |
| **Güncel değil** | Kaynak sonradan değişmiş ya da kaybolmuş; uygulanmış değer henüz yenilenmemiştir. |
| **Kaynak gerekli** | Değer için doğrulanmış kaynak yok; hesap yapılabilir ama sonucu kaynak olmadan kullanmayın. |

**Güncel değil** durumunda iki seçeneğiniz vardır: **Bağlı Değerleri Güncelle** (yeni değerleri
alır; etkilenen hesabı yeniden yapın) ya da **Mevcut Değeri Koru** (eski değerler
kalır, durum "güncel değil" olarak sürer). Program kaynak değişimini fark eder
ama değerlerinizi **sessizce değiştirmez**.

Bu etiketler kaynağın doğrulandığını ya da standarda uygunluğu **göstermez**.

---

## 9. Programda bulunmayan hesaplar

Aşağıdaki konular programda **yoktur**; güvenilir bir kaynak kararı olmadan sayı
üretmemek için bilerek eklenmemiştir.

- **Nozul (püskürtme ucu) debisi — Yangın.** Nozul hesabı için nozulun üreticisi,
  modeli, orifis çapı ve K katsayısının tanımı (birimi ve geçerli basınç aralığıyla)
  gerekir; K bütün nozullar için ortak değildir. Bu bilgi olmadığı için programda
  nozul hesabı ve sekmesi yoktur.
- **Çelik boruların TL asgari et kalınlığı (Tablo 8.4 ve 8.5).** TL, çelik boruların
  asgari et kalınlığını borunun **montaj grubuna** göre bu iki tablodan seçer.
  Tablolar programa girilmemiştir ve program montaj grubunu sormaz; bu yüzden çelik
  borularda asgari değer gösterilmez; Et Kalınlığı Seçimi kartı seçenekleri yalnızca
  hesaplanan değere göre listeler ve TL asgarisini sizin ayrıca kontrol etmeniz gerektiğini
  yazar. Paslanmaz
  çelik (Tablo 8.6) ve CuNi (Tablo 8.7) için asgari değerler programdadır
  (bkz. [5.1](#51-boru-tasarımı-yakıt-ve-deniz-suyu)).
- **Hazen-Williams yalnızca tatlı su içindir.** Yangın hattı hesabında akışkan su
  değilse (deniz suyu, yakıt, köpük konsantresi) program sonuç üretmez.
- **Deniz suyu özellikleri.** Deniz suyunun yoğunluğu ve viskozitesi sıcaklığa ve
  tuzluluğa bağlıdır; program bunları sizin yerinize varsaymaz. Yoğunluğu ve
  viskoziteyi siz girersiniz.

Bu alanlardaki hesaplarınızı program dışında yapın.

---

## 10. Verileriniz, yedekler ve günlük

Veriler programın klasöründe değil, **kullanıcı hesabınızın** yerel veri
klasöründedir (`%LOCALAPPDATA%\YSH`; adres çubuğuna bu yolu yazarak açabilirsiniz):

| Klasör | İçerik |
| --- | --- |
| `data\projects.db` | Projeleriniz ve hesap geçmişi |
| `data\libraries.db` | Kütüphane (malzeme, akışkan, standart, sabitler) |
| `data\settings.json` | Dil ve arayüz tercihleri |
| `backups\` | Sürüm yükseltmesinden önce alınan proje yedekleri ve yeni sürüme geçişte kenara alınan eski kütüphane dosyaları |
| `logs\ysh.log` | Program günlüğü (hata ayıklama için) |

**Yedekleme.** Program yeni bir sürümde proje veritabanını yükseltmeden önce eski
veritabanının bir kopyasını `backups` klasörüne yazar (en yeni 5 kopya saklanır).
Önemli projeleriniz için ayrıca `data` klasörünü düzenli olarak kopyalamanızı
öneririz. Başka bir bilgisayara taşımak için programı kapatıp `data` klasörünü
aynı yere kopyalayın.

**Eski kütüphaneyi geri alma.** 4.0.0'a geçerken eski kütüphane dosyası
`backups\libraries-v<sürüm>-<tarih>.db` adıyla kenara alınır. Kendi eklediğiniz
değerlere bakmak için bu dosyayı bir SQLite görüntüleyiciyle açabilirsiniz. Dosyayı
`data\libraries.db` yerine **kopyalamayın**: yeni program eski sürümlü kütüphaneyi
tekrar kenara alır.

**Proje yedeğini geri yükleme.** Programı kapatın, `backups` klasöründeki uygun
`projects-v…` dosyasını `data` klasörüne `projects.db` adıyla kopyalayın (mevcut
dosyanın yerine). Dosyanın adındaki sayı, o yedekteki veri sürümüdür. Eski bir
yedeği geri yüklerseniz, program sonraki açılışta yeniden yükseltir.

**Günlük.** `ysh.log` dosyası 1 MB'a ulaşınca yenilenir; en fazla dört dosya
(toplam yaklaşık 4 MB) tutulur. Hata bildirirken bu dosyayı ekleyin. Günlük yalnızca
yerelde kalır; program hiçbir şeyi internete göndermez.

---

## 11. Sorun giderme

| Belirti | Ne yapmalı |
| --- | --- |
| Program açılmıyor, "başlatılamadı" uyarısı çıkıyor | `%LOCALAPPDATA%\YSH\logs\ysh.log` dosyasının son satırlarına bakın; geliştiriciye gönderin. |
| "Beklenmeyen hata" penceresi çıktı | Pencere kapanmaz ve çalışmanız açık kalır. Önce projenizi **Kaydet**, sonra programı yeniden başlatın. Ayrıntı günlüktedir. |
| Windows uyarısı (SmartScreen) | [1](#1-kurulum-ve-ilk-açılış) numaralı bölüme bakın. |
| Akışkan listesinde aradığım yakıt yok | Yoğunluğu kayıtlı olmayan yakıtlar listelenmez (bkz. [7](#7-kütüphane)). Yoğunluğu kaynağıyla birlikte kütüphaneye eklenmesini isteyin. |
| Yeni sürümden sonra eklediğim malzeme/akışkan kayboldu | 4.0.0 eski kütüphaneyi yenisiyle değiştirir; eski dosya `backups` klasöründedir (bkz. [10](#10-verileriniz-yedekler-ve-günlük)). Değerleri kütüphanede yeniden girin. |
| "Kaynak gerekli" etiketi çıkıyor | Değerin doğrulanmış kaynağı yok; kendi kaynağınızı belgeleyerek girin ya da sonucu bu belirsizlikle değerlendirin. |
| Word Raporu düğmesi etkin değil | Güncel bir sonuç yok; hesabı yeniden yapın ya da eski kaydın raporunu Hesap Geçmişi'nden alın. |
| Tüm Hesaplar (Word) raporunda bir hesap eksik | O sekmedeki hesap yapılmamış ya da girdi değiştiği için eskimiş; hesabı yeniden yapıp raporu tekrar alın (kayıttan sonra çıkan pencere eklenmeyenleri yazar). |
| Word raporu kaydedilemedi | Klasörü, yazma iznini ve disk alanını kontrol edin; aynı adlı dosya Word'de açıksa kapatın. |
| Hesap sonucum Excel'den biraz farklı | Yük kaybı katsayıları tam SI değerleridir (Cl = 6377,7; Excel 6400) ve g = 9,80665'tir (Excel 9,81): kayıplar yaklaşık %0,35 düşük, basınç (bar) yaklaşık %0,03 düşük çıkar. Sürtünme faktörü Colebrook–White yinelemesiyle bulunur; yineleme toleransı farklı bir tabloda küçük sapma verebilir. Girdilerin (özellikle birimlerin) aynı olduğunu kontrol edin. Excel'le birebir karşılaştırmak için **Proje → Hesap kabulleri…** penceresinde **Excel çalışma kitabı değerleri** düğmesini kullanın. |
| Proje yükseltmesi sonrası veri eksik | Programı kapatın ve `backups` klasöründeki proje yedeğini geri yükleyin (bkz. [10](#10-verileriniz-yedekler-ve-günlük)). |

---

## 12. Sürüm notları

### Sürüm 5.0.0

- **Hesap kabulleri (Proje → Hesap kabulleri…).** Yerçekimi ivmesi g, yük kaybı katsayı yöntemi, istenen ENPY emniyet payı
  ve CuNi10Fe izin verilen gerilmesi artık projeyle birlikte saklanan kabullerdir (bkz. 4). Varsayılan **tam SI**'dır:
  Cl ve Cf g'den türetilir, bu yüzden basma ve emme yük kayıpları Excel çalışma kitabına göre yaklaşık %0,35 düşük çıkar.
  Excel'le karşılaştırmak için **Excel çalışma kitabı değerleri** düğmesi vardır. Varsayılandan farklı bir kabul Word
  raporuna "Hesap Kabulleri" tablosuyla yazılır.
- **Ara değerler elle değiştirilebilir.** Basma ve Emme sonuç kartındaki V, Re, ε/D, f, hf, hL (ENPY'de PE/(ρg) ve Pb/(ρg)),
  Boru Tasarımı'nda da temel et kalınlığı s₀ kutusuna yazılarak değiştirilir; değişiklik raporda "Elle
  Değiştirilen Değerler" tablosunda görünür (5.3).
- **Pürüzlülük (ε).** Standart/Manuel seçimi kalktı: standart ε'nun yazılı olduğu kutuya yazmak kaynağı kendiliğinden elle girilmiş yapar.
  f ve ε/D artık ekranda iki ondalığa yuvarlanmaz (f 0,02508 gibi görünür).
- **CuNi boru ölçüleri.** Boru Standardı listesinde **CuNi10Fe · EEMUA 234 (16 bar)** vardır; çap önerisi CuNi borunun kendi DN'lerinden
  gelir (DN250 = 267 mm; çelikte 273 mm). Çelik ölçüsü yazılırsa kart CuNi ölçüsünü tek düğmeyle önerir. 16 bar serisi yetmezse 20 bar serisi önerilir.
- **Boru Tasarımı sonucu her malzemede Basma ve Emme'ye aktarılır.** Standart et bulunamasa bile hesaplanan minimum aktarılır.
- **CuNi10Fe1Mn** yakıt projelerinde de seçilebilir (68 MPa ve EEMUA serisi için doğrulamayı siz yaparsınız).
- **Daha anlaşılır uyarılar.** Hız ve kaynak kuralı uyarıları artık "değer referans aralığının üstünde" gibi cümlelerle yazılır;
  sayılar ondalık virgülle, referans "en çok 7 m/s" ya da "1 – 6 m/s" biçimindedir. Word raporunda ham anahtar adı çıkan hız
  ve Emme uyarıları düzeltildi.
- **Sakinleşen sayfalar.** Basma ve Emme'de "Boru" tek satırdır; proje listesi iki satırlı kartlardır; sol panel ve logo büyüdü;
  emniyet katsayısı tablosu sadeleşti; kaydırma ve açılış hızlandı; Basma'da "Sistem yüksekliğinin dağılımı" çubuğu var.
- **Doğruluk ve denetim.** Hesap motorları, Word rapor sayıları ve kaydet/aç turları ayrı testlerle doğrulanır; Türkçe
  denetimi arayüzde kalan İngilizce metinleri bulur. Yardım → Hakkında'da sürüm satırı ve yapımcı adı yazar.
- Kütüphane şeması 22'dir: ampirik transfer hesabının fabrika referans gemileri 18 gemi olur. Eski kütüphane açılışta yükselir
  ve değerlerini değiştirdiğiniz kayıtlar korunur.

### Sürüm 4.5.0

- **Boru malzemesi bir kez seçilir.** Proje Ayarları'nda, Boru Tasarımı'nda, Basma'da ya da Emme'de seçtiğiniz
  malzeme diğer sayfalara da gider; pürüzlülük (ε) ve deniz suyu hız kuralı ona göre alınır. "Yüzey Durumu" ve
  "Mekanik Malzeme" soruları kalktı. Malzemeyi değiştirirseniz ε de yeni malzemeye göre güncellenir; elle yazdığınız
  ε korunur ve "Güncel değil" olarak işaretlenir.
- **Malzeme kütüphanesi genişledi:** AISI 316 (1.4401) ve her tür boru için birer örnek (galvanizli çelik, bakır,
  alüminyum pirinç, GRE, HDPE, PVC, dökme demir). Hydraulic Institute pürüzlülük tablosu kaynağıyla kütüphanededir.
- **Basma ve Emme sayfaları:** Boru kartı "Boru Bilgileri" adını aldı; el ile girme ya da Boru Tasarımı sonucuna
  bağlama seçimi her zaman görünür. Kinematik viskozite ve buharlaşma basıncı (Pb) yanında kütüphanedeki kayıtlı
  aralığı gösteren gri bir bilgi satırı vardır. Program bu değerleri kendisi doldurmaz; değeri siz yazarsınız.
  Pb birimi Pa ile açılır.
- **Hesapla** artık akışkan listede olmasa da yazdığınız yoğunluk ve viskoziteyle çalışır.
- **Örnek proje:** Dosya → Örnek Projeyi Aç, dört sekmesi doldurulmuş ve hesaplanmış bir yakıt projesi oluşturur.
- **Anlık doğrulama:** Hesaplamanın kabul etmeyeceği bir giriş kırmızı olur ve nedeni kısa bir ipucuyla söylenir.
- **Daha sakin sayfalar:** Sekme başlıklarında ● (sonuç güncel) ve ○ (henüz yok) işaretleri; akışkan, boru ve kaynak
  tek satırda; Boru Tasarımı'nda "Gelişmiş" bölümü; Transfer sayfasında iki kapasite kartı.
- **Et kalınlığı seçimi:** Hesaplanan asgari kalınlığın altına inmeyen üç standart et kalınlığı listelenir;
  önerileni kullanabilir ya da kendiniz yazabilirsiniz (karar Word raporuna yazılır).
- **Birleşik Word raporu:** "Tüm Hesaplar (Word)" dört sekmenin güncel sonuçlarını tek dosyaya yazar; hesaplanmamış
  ya da değişmiş aşamalar eksik olarak listelenir, yazılmaz.
- **Fabrika listeleri:** On referans gemi ve dört lokal kayıp elemanı (K değerleriyle) her kurulumda vardır;
  düzenleyebilir, "Fabrika Ayarlarına Dön" ile geri getirebilirsiniz.
- **Silme güvenliği:** Sil düğmesi ayrı durur; onay sorusu proje adını söyler ve varsayılanı "Hayır"dır.
- **Daha geniş sol panel:** Proje paneli %10 büyüdü; pencerenin varsayılan genişliği buna göre arttı.
- **Aramada eşleşme yoksa:** Proje listesinin üstündeki aramaya yazdığınız ad hiçbir projeyle eşleşmezse liste
  "Eşleşen proje yok" der ve **Aramayı temizle** düğmesi sunar; "Henüz proje yok" yalnızca hiç proje yokken görünür.
- **Elle yazılan ε'dan dönüş:** Basma ve Emme sayfalarında *Gelişmiş* bölümünde, ε'u elle yazdığınızda (Pürüzlülük
  kaynağı *Manuel*) ε kutusunun yanında **Standarda dön** düğmesi etkinleşir; elle yazdığınız değeri bırakır ve
  seçili boru malzemesinin standart ε değerini geri getirir (malzeme seçili değilse kutu boşalır).
- **"Güncel" etiketi:** Boru şeridindeki etiket yalnızca "sayfadaki değerler Boru Tasarımı sonucuyla aynı" der.
  Sonucun kontrolü gerçekten açıksa (örneğin kaynak eksik ya da standart et kalınlığı bulunamadı) şeritte
  "kural kontrolü tamamlanmadı" yazar ve etiket yeşil değil sarıdır. Üretim toleransı ile asgari et kalınlığı
  kuralları henüz tanımlı olmadığından bu iki kural her projede eksiktir; şerit bunu ayrıca göstermez
  (rapor yazar: tolerans payı hesaba katılmadı, asgari sınır uygulanmadı).
  "Güncel değil" her yerde aynı yazılır.
- **Proje listesi kartlar hâlinde:** Soldaki listede her proje iki satırlı bir kartla görünür: üstte adı, altta son
  değiştirilme zamanı (*17.12.2026 · 13:20*). Çok uzun bir ad sonda "…" ile kısalır; tamamını kartın üzerine gelince
  görürsünüz. Açık projenin kartında turkuaz bir çubuk vardır, seçili kart koyu renklidir. Çift tıklama ya da Enter
  projeyi açar, Delete siler; ↑ ↓ Home End ile listede gezebilirsiniz.
- **Düzeltmeler:** Kayıtlı Boru Tasarımı durumu olan projeler artık "değişti" diye açılmıyor; kütüphane sayıları
  yuvarlanmadan gösteriliyor (GRE 0,005 mm); Word raporundaki formüller kartlarla çizilir.
- Kütüphane sürümü 21'dir; eski kütüphaneniz açılışta kendiliğinden yükseltilir (silinen ya da düzenlediğiniz kayıt
  geri gelmez).

### Sürüm 4.0.0

- **Kütüphane yenilendi.** Eski kütüphane dosyaları yükseltilmez; yedeğe alınıp
  fabrika değerleriyle yeni bir kütüphane oluşturulur (bkz. [1](#1-kurulum-ve-ilk-açılış)).
- **Yeni boru standartları:** ASME B36.19M SCH 10S ve SCH 5S (DN10–DN600).
  Mevcut "EN 10220" standardı "EN 10220 / ISO 4200" adını aldı.
- **Malzeme dayanımları kaynaklarıyla:** AISI 304L 180 MPa, AISI 316L 190 MPa
  (EN 10216-5); AISI 316 (1.4401) 205 MPa eklendi. Kaynak, kütüphanede ve Formül penceresinde gösterilir.
- **ASME DN125 dış çapı 141,3 mm.**
- **Formül düğmesi:** Boru Tasarımı sonuç kartlarından hesabın adımına gider;
  formül sırası D → Di → σ → s₀ → b → c → s olarak düzeltildi. Diğer hesap
  sayfalarında da Formül düğmesi vardır (bkz. [6](#6-formül-geçmiş-uyarılar-ve-word-raporu)).
- **Formül kartları ve Türkçe simgeler:** Tüm formüller tek bir kart görünümünde
  (lacivert başlık, altın ayraç ve kesir çizgileri) çizilir; Türkçe arayüzde indis
  sözcükleri Türkçedir (σmüs, Qtulumba, Vyakıt, Σ(adet)).
- **Yeni araç çubuğu simgeleri:** Dokuz düğme aynı boyutta ve okunur adlarla yenilendi
  (Malzemeler, Akışkanlar, Sabitler, Standartlar dahil).
- **Asgari et kalınlığı:** Paslanmaz çelik (Tablo 8.6) ve CuNi (Tablo 8.7) için
  TL asgari değeri gösterilir; çelik borular için Tablo 8.4/8.5 programda yoktur
  (bkz. [9](#9-programda-bulunmayan-hesaplar)).
- **Deniz suyu hız ölçütü:** Fabrika kütüphanesinde D243 deniz suyu ölçütü (en çok
  3 m/s; kaynak: yardımcı deniz suyu sistemi hesap belgesi, Tablo 4) bulunur. Bu bir
  D243 iç ölçütüdür, sınıflandırma sınırı değildir ve hesabı engellemez.
- **Akışkanlar:** Yoğunluk verisi olmayan dört ağır yakıt sınıfı (RMA 20, RME 180,
  RMG 380, RMK 500) programdan çıkarıldı; akışkan adında aynı bilgi iki kez
  gösterilmez. Nozul stub'ı ve ona bağlı kalıntılar kaldırıldı.
- **Raporlama:** Rapor yalnızca **Word (.docx)** olarak üretilir; PDF raporu
  kaldırıldı.
- **Arayüz:** Malzeme ve yüzey durumu listeleri Türkçe; Et kalınlığı sonuç kartı
  girdilerin altında tam genişlikte; Proje ayarları'nda yakıt projesi için kural
  kapsamı bölümü gizlendi; "Ortalama değerleri kullan" seçeneği kaldırıldı.
- **Terim:** "Buhar basıncı", "**buharlaşma basıncı**" olarak değiştirildi.
- **Veri güvenliği:** Sürüm yükseltmesinden önce otomatik yedek; beklenmeyen
  hatalarda program kapanmadan uyarı; günlük dosyası sınırlı büyüklükte.
