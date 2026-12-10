# D243 V4.0.0 — Sürüm kaydı

Bu dosya ZIP'in içinde değildir; ZIP kendi özetini taşıyamaz. Sürümü doğrulamak için kullanılır.

| Alan | Değer |
|---|---|
| Sürüm | D243 4.0.0 |
| Git etiketi | `D243-V4.0.0` (açıklamalı etiket nesnesi `4779ff3`) |
| Etiketlenen commit | `aff46e56a4c67f7f7540ed1f6c1ba9cddcb19bec` |
| Derleme tarihi | 2026-12-09 |
| ZIP | `dist\D243_V4_Windows_x64.zip` |
| ZIP boyutu | 71.790.914 bayt |
| ZIP SHA-256 | `AC4A2A51CE2C0216C83AAB6699AE2570E054AF08C6C1E7E57153CBE6E6D308E6` |
| ZIP içeriği (üst düzey) | `D243/D243.exe` (10.941.222 bayt), `D243/Kullanim_Kilavuzu.docx`, `D243/Gelistirici_Kilavuzu.docx`, `D243/_internal/` (toplam 1439 girdi) |
| Derleme | `build\build_exe.ps1 -SkipTests`, Python 3.14 (`.venv314`), Tcl/Tk 9.0.4 |
| Paket probe | 22/22 PASS (donmuş exe, ana pencere 5,82 sn'de kuruldu) |
| Dondurulmuş exe açılışı | Geçici kullanıcı verisiyle açıldı; `frozen=True`, hata satırı yok |

## Doğrulama

```powershell
Get-FileHash .\dist\D243_V4_Windows_x64.zip -Algorithm SHA256
```

Çıktı yukarıdaki SHA-256 ile aynı olmalıdır. Aynı commit'ten yapılan derlemeler bayt bayt aynı çıkmaz
(dosya zaman damgaları farklıdır); bu özet yalnızca bu ZIP için geçerlidir.

## Bilinenler

- Derleme testsiz yapıldı (`-SkipTests`); sürüm adayı kaynak kodu ayrıca test edilmişti.
- Exe imzasızdır; Windows SmartScreen uyarı verebilir.
- Başka bir bilgisayarda deneme (2026-12-10, sürüm sahibi): indirilen dosya uyarısı (SmartScreen) çıktı; "Daha fazla bilgi → Yine de çalıştır" ile açıldı, uygulama çalıştı ve düzgün çalışıyor gibi göründü. Ayrıntılı işlev kabulü yapılmadı; bu yalnızca açılış ve genel çalışma gözlemidir.
- Yeni kurulumda kütüphaneler boş açılır. Önceki bir kurulumdan kalan `libraries.db` şema sürümü 16'dan eskiyse yedekler klasörüne taşınır ve yeni kütüphane oluşturulur; 16 ve üstü korunur (güncel şema 17).
