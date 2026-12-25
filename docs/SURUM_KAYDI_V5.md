# D243 V5.0.0 — Sürüm kaydı (kaynak sürümü)

V4.5.0'dan bu yana yapılan her şeyin sürüm adıdır (hesap kabulleri, elle girilen ara değerler, Türkçe ve Word denetimleri, sakin sayfalar).
**Exe derlenmedi**; ZIP, boyut ve SHA-256 yoktur. Exe, kullanıcının onayıyla `build\build_exe.ps1 -SkipTests` ile üretilir
(önce bu kayıttaki doğrulama durumuna bakın).

| Alan | Değer |
|---|---|
| Sürüm | D243 5.0.0 (`YSH/product.py`, `pyproject.toml` ×2, `build/version_info.txt`, `build/installer/ysh.iss`) |
| Git etiketi | `D243-V5.0.0` (açıklamalı etiket; bu kaydı içeren commit'e kullanıcının bilgisayarında konur) |
| Tarih | 2026-12-25 |
| Kütüphane şeması | 22 (proje şeması 1) |
| Önceki sürüm | `D243-V4.5.0` (commit `f35aa1d`) |

## Neler var

- Hesap kabulleri penceresi: g, yük kaybı yöntemi, istenen ENPY emniyet payı, CuNi10Fe izin verilen gerilmesi; projeyle saklanır,
  Word raporuna varsayılandan farklıysa yazılır.
- Elle girilen ara değerler (Basma, Emme, asgari et kalınlığı), Standart/Manuel seçimsiz pürüzlülük, yuvarlanmayan f ve ε/D.
- CuNi10Fe1Mn yakıt projelerinde; Basma ve Emme'de tek satırlık boru kartı; iki satırlı proje kartları; hız ve Word iyileştirmeleri.
- Anlaşılır kural uyarıları (cümle, ondalık virgül, tek ifadeli referans aralığı); Pipe Design kimlik satırında devre adı çevirisi.
- Denetim araçları: Türkçe denetimi, Word denetimi, kaydet/aç denetimi, yerleşim ve performans ölçümleri, belge projeleri aracı.

## Doğrulama durumu

- Sandbox (Tk yok): tam paket temel çizgiye göre yeni hata vermez; Tk gerektiren arayüz testleri yalnızca Windows'ta koşar.
- Windows'ta son turlar (kodu değiştirmeden önceki `182e5df`): `test_assumptions_realtk.py` 14/14, dar liste 549 test, Word denetimi G=0/N=0,
  git temiz. Kural uyarısı metni, devre adı ve sürüm numarası değişiklikleri sonrasındaki Windows turu bu kaydın altına eklenir.
- **Tam test paketi (Windows'ta 25–30 dk) bu sürümde çalıştırılmadı.** `-SkipTests` yalnızca bu bilinerek kullanılır.
- Gerçek `libraries.db`/`projects.db` ve üç yedek dosyası bütün turlarda değişmedi (kopya veriyle çalışıldı).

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
