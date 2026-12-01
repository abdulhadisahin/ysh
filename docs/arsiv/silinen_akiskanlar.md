# Programdan çıkarılan akışkanlar (arşiv notu)

Bu dosya yalnızca kayıt amaçlıdır; program tarafından **okunmaz** ve pakete girmez.

Kütüphane şema sürümü 16 ile (`database/library_v16.py`) aşağıdaki fabrika akışkanları
ve onlara bağlı kayıtlar silindi. Neden: yoğunluk ve viskozite için doğrulanmış sayısal
değer yoktu, bu yüzden hidrolik sekmelerde kullanılamıyorlardı.

| Kod | Ad | Sınıf | Kaynak notu |
|---|---|---|---|
| RMA_20 | RMA 20 | Ağır yakıt | ISO 8217:2024, sayısal değer girilmemişti |
| RME_180 | RME 180 | Ağır yakıt | ISO 8217:2024, sayısal değer girilmemişti |
| RMG_380 | RMG 380 | Ağır yakıt | ISO 8217:2024, sayısal değer girilmemişti |
| RMK_500 | RMK 500 | Ağır yakıt | ISO 8217:2024, sayısal değer girilmemişti |

Bu akışkanlarla birlikte `EVERLLENCE_HEAVY_FUEL_SUCTION` ve
`EVERLLENCE_HEAVY_FUEL_DELIVERY` hız kuralları ve `HEAVY_FUEL` sınıfı da kaldırıldı.

Geri getirmek gerekirse: yoğunluğu doğrulanmış kaynaktan alınmış sayısal değerlerle
`engineering/catalog_seeds.py` içindeki `fluid_seeds()` listesine eklemek ve yeni bir
şema adımı yazmak gerekir. Kullanıcı kendi akışkanını kütüphanede **Yeni** ile de ekleyebilir.
