# D243 — Boru ve Tulumba Boyutlandırma Programı

**Sürüm 5.0.0** · Windows masaüstü uygulaması · Python 3.14, Tkinter, SQLite · İnternet gerektirmez

D243; yakıt, deniz suyu ve yangın söndürme sistemlerinin boru çapı, et kalınlığı, tulumba ve
yük kaybı hesaplarını yerel olarak yürütür. Her hesap kaynağıyla birlikte saklanır; sonuçlar
Word (.docx) raporu olarak alınır.

## Kılavuzlar

- [Kullanım Kılavuzu](docs/KULLANIM_KILAVUZU.md) — kurulum, modüller, kütüphane, yedekler, sorun giderme
- [Geliştirici Kılavuzu](docs/GELISTIRICI_KILAVUZU.md) — mimari, test, geçişler, paketleme ve yayın

Windows dağıtımı `D243_V4_Windows_x64.zip` dosyasındadır. ZIP'in tamamını çıkarın ve `D243`
klasöründeki `D243.exe` dosyasını açın; EXE'yi `_internal` klasöründen ayırmayın.

## Diğer belgeler

- [Mimari](ARCHITECTURE.md) · [Geliştirme kuralları](RULES.md)
- [Paketleme](build/README_BUILD.md) · [Değişiklik kaydı](YSH/docs/CHANGELOG.md)
- [V4.0.0 yayın kaydı](docs/SURUM_KAYDI_V4.md) (etiket, ZIP sağlama toplamı, bilinen sınırlar)
- [V4.5.0 sürüm kaydı](docs/SURUM_KAYDI_V4_5.md) (kaynak sürümü; etiket ve commit)
- [V5.0.0 sürüm kaydı](docs/SURUM_KAYDI_V5.md) (kaynak sürümü; etiket, commit ve doğrulama durumu)
- [V2 Final release özeti](docs/arsiv/V2_FINAL_RELEASE.md) (tarihsel kayıt)

İç Python paketinin ve veri dizininin `YSH` adı uyumluluk için korunur; kullanıcıya sunulan
ürün adı **D243**'tür.
