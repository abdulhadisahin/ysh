# D243 V4.5.0 — Sürüm kaydı (kaynak sürümü)

V4.0.0'dan bu yana yapılan her şeyin sürüm adıdır. **Exe derlenmedi**; ZIP, boyut ve SHA-256 yoktur. V5, görsel
iyileştirmeler ve daha anlaşılır arayüz tamamlandığında kapatılacaktır.

| Alan | Değer |
|---|---|
| Sürüm | D243 4.5.0 (`YSH/product.py`, `pyproject.toml` ×2, `build/version_info.txt`, `build/installer/ysh.iss`) |
| Git etiketi | `D243-V4.5.0` (açıklamalı etiket; aşağıdaki commit'e konur) |
| Sürüm commit'i | `f35aa1d3c16561fea32d91fb1ed14384b3b56c39` |
| Tarih | 2026-12-16 |
| Kütüphane şeması | 21 |
| Önceki sürüm | `D243-V4.0.0` (etiket nesnesi `4779ff3`, commit `aff46e5`) |

## Doğrulama durumu

- **Tam test paketi bu commit'te çalıştırılmadı** (Windows'ta 25–30 dk). Sandbox'ta tam pakette yalnızca Tk gerektiren
  arayüz testleri çalışamaz; bunların dışında temel çizgiye göre yeni hata yoktur.
- Windows'ta son dar test turu (`968c3cb`): kütüphane ve arayüz testlerinden 111 test geçti, 0 kaldı; daha önceki tur
  (`aa097b2`) 624 geçti. `2b65a76` (sol panel +%10) ve sürüm yükseltmesi sonrasında Windows'ta test koşulmadı.
- Elle deneme (yalnızca gerçek verinin kopyasında, `968c3cb`): malzemesiz projede Standart kaynak, malzeme seçince ε
  doldurma, kayıtlı projelerin temiz açılması, kütüphane değerlerinin yuvarlanmadan gösterilmesi geçti. Gerçek
  `libraries.db` değişmedi.
- Ekran görüntüleri `be8ebf1` ile yenilendi; sol panel genişletmesinden (`2b65a76`) önce alındıkları için panel 220 px'tir.

## Bilinenler

- Boş projede Basma ve Emme bağlam bandı "Kaynak: elle girilmiş" yazar; yanlış izlenim verebilir (V5 işi).
- Elle yazılan ve "Güncel Değil" işaretlenen ε'yu temizleyen bir düğme yoktur (V5).
- Üst bantta akışkan seçimi için "Değiştir ▸ / Gizle ▾" düğmesi durur.
- Viskozite ve yoğunluk kütüphaneden doldurulmaz, yalnızca gri bilgi satırı gösterilir (bilinçli karar).
- Exe imzasızdır (SmartScreen uyarısı verebilir); bu sürümde exe üretilmemiştir.
