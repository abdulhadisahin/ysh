# D243 V5.0.0 — Sürüm kaydı (kaynak sürümü)

V4.5.0'dan bu yana yapılan her şeyin sürüm adıdır (hesap kabulleri, elle girilen ara değerler, Türkçe ve Word denetimleri, sakin sayfalar).
**Exe derlenmedi**; ZIP, boyut ve SHA-256 yoktur. Exe, kullanıcının onayıyla `build\build_exe.ps1 -SkipTests` ile üretilir
(önce bu kayıttaki doğrulama durumuna bakın).

| Alan | Değer |
|---|---|
| Sürüm | D243 5.0.0 (`YSH/product.py`, `pyproject.toml` ×2, `build/version_info.txt`, `build/installer/ysh.iss`) |
| Git etiketi | `D243-V5.0.0` (açıklamalı etiket; bu kaydı içeren commit'e kullanıcının bilgisayarında konur) |
| Tarih | 2026-12-25 (son düzeltmeler 2026-12-30) |
| Kütüphane şeması | 23 (proje şeması 1) |
| Önceki sürüm | `D243-V4.5.0` (commit `f35aa1d`) |

## Neler var

- Hesap kabulleri penceresi: g, yük kaybı yöntemi, istenen ENPY emniyet payı, CuNi10Fe izin verilen gerilmesi; projeyle saklanır,
  Word raporuna varsayılandan farklıysa yazılır.
- Elle girilen ara değerler (Basma, Emme, temel et kalınlığı s₀; gerekçe sorulmaz), Standart/Manuel seçimsiz pürüzlülük, yuvarlanmayan f ve ε/D.
- CuNi10Fe1Mn yakıt projelerinde; Basma ve Emme'de tek satırlık boru kartı; iki satırlı proje kartları; hız ve Word iyileştirmeleri.
- Anlaşılır kural uyarıları (cümle, ondalık virgül, tek ifadeli referans aralığı); Pipe Design kimlik satırında devre adı çevirisi.
- CuNi10Fe boru ölçüleri (EEMUA 234; 16 bar, yetmezse 20 bar) ve her malzemede Basma / Emme'ye aktarım.
- Ana sonuçlar ekranda koyu sarı kutuda ve büyük yazıyla; eksi ya da yetersiz ENPY kırmızı.
- Sadeleşen Word raporu: referans gemiler tek satırda ve bir kez.
- Denetim araçları: Türkçe denetimi, Word denetimi, kaydet/aç denetimi, yerleşim ve performans ölçümleri, belge projeleri aracı.

## Doğrulama durumu

Son program kodu `d7ef79a`; sonrasında yalnızca görüntüler (`9216ee5`) ve belgeler değişti. Kontrol tarihi 29.12.2026.

| Kontrol | Nerede | Sonuç |
|---|---|---|
| İlgili testler (31 dosya + `regression`) | Windows | 537 geçti, düşen ve atlanan 0 |
| Türkçe denetimi | Windows | çıkış 0, F=0, G=0 |
| Word denetimi | Windows | çıkış 0, G=0, N=0, 14 belge |
| Kılavuz görüntüleri | Windows | 20/20, hepsi gözle kontrol edildi |
| Tam test paketi | Linux, gerçek Tk 9 (sanal ekran) | 3621 geçti, 6 düştü; bu 6 test önceki kodda da yalnızca orada düşüyor, Windows'ta geçti (3 dosyanın ikisi `a6321fb` kodunda) |
| Elle kontrol | Kullanıcı | tamam; bulguları düzeltildi |

- **Tam test paketi Windows'ta bu sürümde çalıştırılmadı.** `-SkipTests` yalnızca bu bilinerek kullanılır.
- Testler, denetimler ve görüntü alımı gerçek `.db` dosyalarını değiştirmedi (7 dosya). `libraries.db`, programın kendisi açılınca şema 23'e geçti; yedeği alındı.
- **Hesap onayı (30.12.2026): verildi.** Boru Tasarımı, Transfer, Basma ve Emme/ENPY kullanıcının Excel çalışma kitabıyla karşılaştırıldı.
  Kalan fark sürtünme katsayısındandır (Excel Haaland, program Colebrook-White): basınçta %0,15, ENPY'de 0,017 m. Örnek
  `YSH/tools/excel_projesi.py` ile yeni proje olarak eklenir; araç başka projeye dokunmaz.
- **Sonuç kutuları (30.12.2026), Linux, gerçek Tk 9:** tam paket 3631 geçti, 6 düştü. Doğru boyutlanan yazı tipiyle bu 6 testin 5'i geçti; kalan biri
  pencere yöneticisi ister. Türkçe, Word, kaydet/aç ve yerleşim denetimleri çıkış 0. Hesap kodu değişmedi.
- **Etiketten önce kalan:** aynı kodda Windows tam testi, denetimleri ve kılavuz görüntüleri. Etiket ve exe bundan sonra.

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
