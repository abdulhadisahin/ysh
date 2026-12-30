# D243 V5.0.0 — Sürüm kaydı

V4.5.0'dan bu yana yapılan her şeyin sürüm adıdır (hesap kabulleri, elle girilen ara değerler, Türkçe ve Word denetimleri, sakin sayfalar).
Exe 30.12.2026'da kullanıcının onayıyla, kullanıcının bilgisayarında `17444eb` commit'inden üretildi; sürüm kapandı.

| Alan | Değer |
|---|---|
| Sürüm | D243 5.0.0 (`YSH/product.py`, `pyproject.toml` ×2, `build/version_info.txt`, `build/installer/ysh.iss`) |
| Git etiketi | `D243-V5.0.0` (açıklamalı etiket, commit `17444eb`; bu satırlar etiketten sonra yazıldı) |
| Tarih | 2026-12-25 (son düzeltmeler 2026-12-30) |
| Kütüphane şeması | 23 (proje şeması 1) |
| Paket | `D243_V5_Windows_x64.zip`, 62,6 MB (açılmış 111 MB, 651 dosya); `D243.exe` dosya sürümü 5.0.0 |
| SHA-256 (ZIP) | `D56979683DF22206333F8F4121681DC94EB7D32928E1E89983528E015A5B7B6E` |
| Derleme | `build_exe.ps1 -SkipTests -ProbeOptional -TclLibrary C:\BuildResources\tcl9.0 -TkLibrary C:\BuildResources\tk9.0` |
| Önceki sürüm | `D243-V4.5.0` (commit `f35aa1d`) |

## Neler var

- Hesap kabulleri penceresi: g, yük kaybı yöntemi, istenen ENPY emniyet payı, CuNi10Fe izin verilen gerilmesi; projeyle saklanır,
  Word raporuna varsayılandan farklıysa yazılır.
- Elle girilen ara değerler (Basma, Emme, temel et kalınlığı s₀; gerekçe sorulmaz), Standart/Manuel seçimsiz pürüzlülük, yuvarlanmayan f ve ε/D.
- CuNi10Fe1Mn yakıt projelerinde; Basma ve Emme'de tek satırlık boru kartı; iki satırlı proje kartları; hız ve Word iyileştirmeleri.
- Anlaşılır kural uyarıları (cümle, ondalık virgül, tek ifadeli referans aralığı); Pipe Design kimlik satırında devre adı çevirisi.
- CuNi10Fe boru ölçüleri (EEMUA 234; 16 bar, yetmezse 20 bar) ve her malzemede Basma / Emme'ye aktarım.
- Ana sonuçlar ekranda koyu sarı kutuda ve büyük yazıyla; eksi ya da yetersiz ENPY kırmızı.
- Hız (ölçülerek): formül çizim kütüphanesi açılıştan sonra, kullanıcı boştayken parça parça yüklenir (`ui/formula_preload.py`); proje açarken bağlam
  satırları tekrar tekrar yenilenmez; hesap geçmişi kayıtları bir kez çözülür; metin ölçüleri saklanır. Sonuçlar değişmez.
- Windows'ta boyutlandırma: Tk'nin "boyut değişince her şeyi yeniden boya" bayrağı kapatılır (`ui/windows_redraw.py`). Matplotlib yalnızca kendi
  yazı tiplerini listeler; liste programın veri klasöründe saklanır (exe her açılışta bütün yazı tiplerini taramaz).
- Paket temizliği: geliştirici araçları, test kütüphaneleri, AVIF / WebP çözücüler, Matplotlib örnekleri ve PDF yazı tipleri exe paketine girmez.
- Word raporu boru malzemesini adıyla yazar (eski kayıtlarda da); P235 / S235 kaynakları yalnızca o çelikte listelenir; tarih yerel saattir.
- Sadeleşen Word raporu: referans gemiler tek satırda ve bir kez.
- Denetim araçları: Türkçe denetimi, Word denetimi, kaydet/aç denetimi, yerleşim ve performans ölçümleri, belge projeleri aracı.

## Doğrulama durumu

Son program kodu bu kaydı içeren sürümdür (hız ve paket temizliği `619b06d` sonrasında eklendi). Tablodaki Windows sonuçları `1509099` kodundadır; sonraki değişiklik yalnızca Word raporu ve yazılardır (tablonun altına bakın). Kontrol tarihi 30.12.2026.

| Kontrol | Nerede | Sonuç |
|---|---|---|
| Tam test paketi | Windows | **3637 geçti**, düşen ve atlanan 0 (iki grup: 2806 + 831; yaklaşık 22 dk) |
| Türkçe denetimi | Windows | çıkış 0 |
| Word denetimi | Windows | çıkış 0, 14 belge |
| Kaydet/aç denetimi | Windows | çıkış 0, bütün başlıklar 0 |
| Yerleşim denetimi | Windows | çıkış 0, sorunlu senaryo 0 |
| Kılavuz görüntüleri | Windows | 20/20, değişen 11 görüntü gözle kontrol edildi |
| Tam test paketi | Linux, gerçek Tk 9 (`f8448cc`) | 3643 geçti, 6 düştü (yazı tipi ve pencere yöneticisi; Windows'ta geçiyor) |
| Paket denetimi (exe) | Windows | bütün satırlar PASS |
| Exe denemesi | Kullanıcı | "her şey düzgün çalışıyor" (30.12.2026) |
| Elle kontrol | Kullanıcı | tamam (30.12.2026, `619b06d`; hız düzeltmelerinden sonra yeniden, `f8448cc`) |

- **`1509099`'dan sonra değişen (30.12.2026):** Word raporunda malzeme adı, referans seçimi ve yerel saat; "Sistem Ailesi" yerine "Sistem Türü". Hesap formülleri aynı. Linux'ta tam paket
  Türkiye saatiyle çalıştırıldı (yalnızca bilinen 6 yazı tipi / pencere testi düştü), Word ve Türkçe denetimleri çıkış 0. Windows'ta otomatik test
  kullanıcının isteğiyle yinelenmedi; program ve rapor elle denendi.
- Testler, denetimler ve görüntü alımı gerçek `.db` dosyalarını değiştirmedi (7 dosya). `libraries.db`, programın kendisi açılınca şema 23'e geçti; yedeği alındı.
- **Hesap onayı (30.12.2026): verildi.** Boru Tasarımı, Transfer, Basma ve Emme/ENPY kullanıcının Excel çalışma kitabıyla karşılaştırıldı.
  Kalan fark sürtünme katsayısındandır (Excel Haaland, program Colebrook-White): basınçta %0,15, ENPY'de 0,017 m. Örnek
  `YSH/tools/excel_projesi.py` ile yeni proje olarak eklenir; araç başka projeye dokunmaz.
- **Hız ve paket temizliğinden sonra** Windows'ta tam paket yinelenmedi (kullanıcının isteği); ilgili dar testler çalıştırıldı. Hesap formülleri değişmedi.
- **Kalan:** yok. Tam Windows test paketi en son `1509099` kodunda çalıştırıldı; `17444eb` üzerinde yinelenmesi isteğe bağlıdır.

## Bilinenler

- Boru Tasarımı, Excel karşılaştırması (30.12.2026) **kapandı**: 273,05 mm için Excel'in 3,35 mm'si bükme payını içerir (R = 750 mm, b = 0,299 mm);
  programın 3,054 mm'si bükme payı kapalıyken alınmıştı. Aynı girdilerle ikisi de 3,352963 mm verir. Çalışma kitabının 6 çap ve 6 et
  kalınlığı satırı programla aynıdır. Program formülü değişmedi.
- ENPY: kalan uyarı panelinde ENPYm = NPSHr "yetmiyor" sayılır; hesap katmanında ΔENPY = 0 uyarı üretmez. Gerçek sayılarla eşitlik pratikte
  olmaz; iki katman da testlerle bilerek sabittir.
- Elle yazılan ve "Güncel Değil" işaretlenen ε'yu temizleyen ayrı bir düğme yoktur (görsel iş; taslak onayıyla V5 sonrasına bırakıldı).
- Kural kaydındaki `service` alanı kullanılmıyor görünür; proje dosyalarında ve veritabanında saklandığı için kaldırılmadı (göç gerektirir).
- Viskozite ve yoğunluk kütüphaneden doldurulmaz, yalnızca gri bilgi satırı gösterilir (bilinçli karar).
- `EN_10220_ISO_4200.pdf` lisanslı olduğu için git dışındadır; exe'yi başka bilgisayarda derleyen kişi `YSH/resources/standards/` içine elle koyar.
- CuNi10Fe ölçüleri üretici tablolarından alındı; EEMUA 234 standardının kendisi görülmedi.
- Exe imzasızdır (SmartScreen uyarısı verebilir); bu sürümde exe üretilmemiştir.
