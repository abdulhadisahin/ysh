# D243 V5.0.0 — Sürüm kaydı (kaynak sürümü)

V4.5.0'dan bu yana yapılan her şeyin sürüm adıdır (hesap kabulleri, elle girilen ara değerler, Türkçe ve Word denetimleri, sakin sayfalar).
**Exe derlenmedi**; ZIP, boyut ve SHA-256 yoktur. Exe, kullanıcının onayıyla `build\build_exe.ps1 -SkipTests` ile üretilir
(önce bu kayıttaki doğrulama durumuna bakın).

| Alan | Değer |
|---|---|
| Sürüm | D243 5.0.0 (`YSH/product.py`, `pyproject.toml` ×2, `build/version_info.txt`, `build/installer/ysh.iss`) |
| Git etiketi | `D243-V5.0.0` (açıklamalı etiket; bu kaydı içeren commit'e kullanıcının bilgisayarında konur) |
| Tarih | 2026-12-25 (son düzeltmeler 2026-12-29) |
| Kütüphane şeması | 23 (proje şeması 1) |
| Önceki sürüm | `D243-V4.5.0` (commit `f35aa1d`) |

## Neler var

- Hesap kabulleri penceresi: g, yük kaybı yöntemi, istenen ENPY emniyet payı, CuNi10Fe izin verilen gerilmesi; projeyle saklanır,
  Word raporuna varsayılandan farklıysa yazılır.
- Elle girilen ara değerler (Basma, Emme, asgari et kalınlığı), Standart/Manuel seçimsiz pürüzlülük, yuvarlanmayan f ve ε/D.
- CuNi10Fe1Mn yakıt projelerinde; Basma ve Emme'de tek satırlık boru kartı; iki satırlı proje kartları; hız ve Word iyileştirmeleri.
- Anlaşılır kural uyarıları (cümle, ondalık virgül, tek ifadeli referans aralığı); Pipe Design kimlik satırında devre adı çevirisi.
- Denetim araçları: Türkçe denetimi, Word denetimi, kaydet/aç denetimi, yerleşim ve performans ölçümleri, belge projeleri aracı.

## Doğrulama durumu

| Kontrol (29.12.2026) | Nerede | Sonuç |
|---|---|---|
| Tam test paketi, `a6321fb` kodu | Linux, gerçek Tk 9 (sanal ekran) | 3594 geçti, 26 düştü; aynı 26 test `d8aacc8`'de de düşüyor |
| Sol panel testleri, `19a92c4` | Linux ve Windows | 38 geçti (yukarıdaki 26'nın 20'si; eski panel ölçüsünü bekliyorlardı) |
| Kalan 6 test | Windows | geçti (yalnızca Linux'ta düşüyorlar) |
| Dar listeler, `d8aacc8` ve `a6321fb` | Windows | 278 geçti; 204 geçti + yukarıdaki 20 sol panel testi |
| Türkçe denetimi | Windows | çıkış 0, kod görünümlü metin 0 |
| Word denetimi | Windows | çıkış 0, G=0, N=0, 14 belge |
| Kılavuz ekran görüntüleri, `c60c638` | Windows | 20/20, hepsi gözle kontrol edildi |

- **Tam test paketi Windows'ta bu sürümde çalıştırılmadı.** `-SkipTests` yalnızca bu bilinerek kullanılır.
- Gerçek `libraries.db`/`projects.db` ve üç yedek dosyası bütün turlarda değişmedi.
- Tablodaki Windows sonuçları elle kontrol düzeltmelerinden öncedir; ilgili testler ve iki denetim etiketten önce Windows'ta yinelenir.
- Kullanıcının elle kontrolü: sürüyor. Etiket bu kontrolden sonra konur.

## Bilinenler

- Boru Tasarımı'nda Excel çalışma kitabı 273,05 mm, 16 bar, Rp0,2 190 MPa, B 1,8, v 1, c 1 mm için 3,35 mm, program 3,054 mm verir.
  Fark Excel'in formülü görülmeden kapatılamaz; program formülü bilerek değiştirilmedi (doğrulanmamış bir sayıya ayarlanmaz).
- ENPY: kalan uyarı panelinde ENPYm = NPSHr "yetmiyor" sayılır; hesap katmanında ΔENPY = 0 uyarı üretmez. Gerçek sayılarla eşitlik pratikte
  olmaz; iki katman da testlerle bilerek sabittir.
- Elle yazılan ve "Güncel Değil" işaretlenen ε'yu temizleyen ayrı bir düğme yoktur (görsel iş; taslak onayıyla V5 sonrasına bırakıldı).
- Kural kaydındaki `service` alanı kullanılmıyor görünür; proje dosyalarında ve veritabanında saklandığı için kaldırılmadı (göç gerektirir).
- Viskozite ve yoğunluk kütüphaneden doldurulmaz, yalnızca gri bilgi satırı gösterilir (bilinçli karar).
- `EN_10220_ISO_4200.pdf` lisanslı olduğu için git dışındadır; exe'yi başka bilgisayarda derleyen kişi `YSH/resources/standards/` içine elle koyar.
- Exe imzasızdır (SmartScreen uyarısı verebilir); bu sürümde exe üretilmemiştir.
