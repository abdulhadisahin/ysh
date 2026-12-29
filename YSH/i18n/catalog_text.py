"""Turkish display text for factory library records stored in English.

Seed records keep their stored (English) text so that existing databases, project
snapshots and source fingerprints stay untouched. Presentation code asks for a
display value instead: ``catalog_text(translate, stored_text)`` returns the
translation for the active language and falls back to the stored text when no
translation is registered (or the user edited the record).
"""
from __future__ import annotations

import hashlib
from collections.abc import Callable

from i18n.catalog_text_library import PAIRS as LIBRARY_PAIRS

# Factory fluid identities whose stored ``name_tr`` is English (code -> (stored, Turkish)).
FLUID_DISPLAY_NAMES: dict[str, tuple[str, str]] = {
    "F76": ("NATO F-76 Naval Distillate", "NATO F-76"),
    "WATER": ("Fresh Water", "Tatlı Su"),
    "SEAWATER": ("Seawater", "Deniz Suyu"),
    "CONTROL_AIR": ("Control Air", "Kontrol Havası"),
    "STARTING_AIR": ("Starting Air", "Marş Havası"),
}

# (stored English text, Turkish). Matching is exact; user-edited text is never touched.
PAIRS: tuple[tuple[str, str], ...] = (
    # Fluid names
    ("NATO F-76 Naval Distillate", "NATO F-76"),
    ("Fresh Water", "Tatlı Su"), ("Seawater", "Deniz Suyu"),
    ("Control Air", "Kontrol Havası"), ("Starting Air", "Marş Havası"),
    # Surface profiles, materials and conditions
    ("Carbon Steel / New Commercial", "Karbon Çelik / Yeni Ticari"),
    ("Stainless Steel / New Clean", "Paslanmaz Çelik / Yeni Temiz"),
    ("Galvanized Steel / New", "Galvanizli Çelik / Yeni"),
    ("Cu-Ni 90/10 / New Drawn", "Cu-Ni 90/10 / Yeni Çekme"),
    ("Copper / Drawn", "Bakır / Çekme"), ("PVC / Smooth", "PVC / Pürüzsüz"),
    ("Cast Iron / New", "Dökme Demir / Yeni"), ("Carbon Steel / Corroded", "Karbon Çelik / Korozyona Uğramış"),
    ("Carbon Steel", "Karbon Çelik"), ("Stainless Steel", "Paslanmaz Çelik"),
    ("Galvanized Steel", "Galvanizli Çelik"), ("Copper", "Bakır"), ("Cast Iron", "Dökme Demir"),
    ("NEW_COMMERCIAL", "Yeni, ticari"), ("NEW_CLEAN", "Yeni, temiz"), ("NEW", "Yeni"),
    ("NEW_DRAWN", "Yeni, çekme"), ("DRAWN", "Çekme"), ("SMOOTH", "Pürüzsüz"), ("CORRODED", "Korozyona uğramış"),
    # Rule names
    ("D243 Fuel Velocity Criterion", "D243 Yakıt Hız Kriteri"),
    ("DIESEL FUEL / Suction", "Dizel Yakıt / Emme"), ("DIESEL FUEL / Delivery", "Dizel Yakıt / Basma"),
   
        ("FRESH WATER / Suction", "Tatlı Su / Emme"), ("FRESH WATER / Delivery", "Tatlı Su / Basma"),
    ("SEA WATER / Suction", "Deniz Suyu / Emme"), ("SEA WATER / Delivery", "Deniz Suyu / Basma"),
    ("CONTROL AIR", "Kontrol Havası"), ("STARTING AIR", "Marş Havası"),
    ("TL Fire Fighting Ships / Suction", "TL Yangın Söndürme Gemileri / Emme"),
    ("TL Fire Fighting Ships / Delivery", "TL Yangın Söndürme Gemileri / Basma"),
    ("TL Fire Fighting Ships / NPSH Margin", "TL Yangın Söndürme Gemileri / ENPY marjı"),
    ("TL <500 GT / Galvanized Steel", "TL <500 GT / Galvanizli Çelik"), ("TL <500 GT / Copper", "TL <500 GT / Bakır"),
    ("Ballast", "Balast"), ("Bilge", "Sintine"),
    ("90/10 Cu-Ni source-specific maximum", "90/10 Cu-Ni kaynağa özgü azami değer"),
    ("70/30 Cu-Ni source-specific maximum", "70/30 Cu-Ni kaynağa özgü azami değer"),
    ("Wärtsilä applicable profile", "Wärtsilä geçerli profil"),
    # Calculation-record notes shown in reports
    ("Existing Rp0.2 / B compatibility calculation; not a verified current TL rule.",
     "Mevcut Rp0,2 / B uyumluluk hesabı; doğrulanmış güncel bir TL kuralı değildir."),
    ("D243 V2 project fuel design maximum; not a TL rule.",
     "D243 V2 proje yakıt tasarım azami değeri; bir TL kuralı değildir."),
    ("Phase 0 S03 practical units; limited water straight-pipe scope; not a C-value source or compliance approval.",
     "Faz 0 S03 pratik birimler; sınırlı su düz boru kapsamı; C değeri kaynağı veya uygunluk onayı değildir."),
    ("D243 Fire Phase 0 — Source Decisions", "D243 Yangın Faz 0 — Kaynak Kararları"),
    ("Recommended flow-rate guidance; not a hard mathematical validity limit.",
     "Önerilen debi/hız aralığı; matematiksel geçerlilik sınırı değildir."),
    ("Available NPSH must exceed pump-required NPSH when NPSHr is supplied.",
     "NPSHr verilmişse mevcut NPSH, pompanın gerektirdiği NPSH değerini aşmalıdır."),
    ("Wärtsilä material-specific flow guidance", "Wärtsilä malzemeye özgü akış kılavuzu"),
    ("Future material-specific seawater guidance; inactive until material identity is unambiguous.",
     "Malzemeye özgü deniz suyu kılavuzu (ileride); malzeme kimliği belirsiz olmadığı sürece devre dışıdır."),
    ("4 — Nominal volumetric mixing contract", "4 — Anma hacimsel karışım esası"),
    ("Derived relation under explicit mixture basis; not a source for input defaults or compliance.",
     "Açık karışım esasına göre türetilmiş bağıntı; girdi varsayılanları veya uygunluk için kaynak değildir."),
    ("Stored library dimensions; verification is not inferred.",
     "Kayıtlı kütüphane ölçüleri; doğrulama varsayılmaz."),
    ("Applied PipeSelection geometry; source verification not supplied.",
     "Uygulanan boru seçimi geometrisi; kaynak doğrulaması sağlanmadı."),
    ("Pipe Design recommended nominal wall and entered outside diameter.",
     "Boru Tasarımı'nın önerdiği anma et kalınlığı ve girilen dış çap."),
    ("Pipe Design calculated minimum wall and entered outside diameter.",
     "Boru Tasarımı'nda hesaplanan minimum et kalınlığı ve girilen dış çap."),
    ("Pipe Design", "Boru Tasarımı"),
    ("Pipe Design wall chosen by the user and entered outside diameter.",
     "Kullanıcının Boru Tasarımı'nda seçtiği et kalınlığı ve girilen dış çap."),
    # Sources, documents and clauses
    ("US Department of Defense", "ABD Savunma Bakanlığı"),
    ("D243 user-approved engineering reference", "D243 kullanıcı onaylı mühendislik referansı"),
    ("Project Guide reference profile", "Proje kılavuzu referans profili"),
    ("Chapter 11 - Fire Fighting Ships", "Kısım 11 – Yangın Söndürme Gemileri"),
    ("User-approved ships less than 500 GT profile", "Kullanıcı onaylı 500 GT altı gemiler profili"),
    ("July 2019", "Temmuz 2019"), ("Section 1, C.5.3.3", "Bölüm 1, C.5.3.3"), ("Section 1, C.5.1", "Bölüm 1, C.5.1"),
    # Record notes
    ("User-approved specification range. Midpoint is a D243 derived default, not a source nominal.",
     "Kullanıcı onaylı şartname aralığı. Orta değer, D243’ten türetilmiş varsayılan değerdir; kaynak nominal değeri değildir."),
    ("Exact applicable property and reference temperature require source verification.",
     "Geçerli özellik ve referans sıcaklığı için kaynak doğrulaması gerekir."),
    ("Absolute roughness epsilon, not Darcy f. Exact surface condition applies; source edition not supplied.",
     "Mutlak pürüzlülük ε’dur, Darcy f değildir. Yüzey durumu tam olarak eşleşmelidir; kaynak baskısı sağlanmadı."),
    ("Internal criterion; not a classification HARD_LIMIT. Does not prevent calculation.",
     "Dahili kriter; klas kuruluşunun sert sınırı değildir. Hesabı engellemez."),
    ("User-approved starting profile. Engine/project guide edition must be selected before claiming applicability. Other editions may differ.",
     "Kullanıcı onaylı başlangıç profili. Uygulanabilirlik iddia edilmeden önce motor/proje kılavuzu baskısı seçilmelidir. Diğer baskılar farklı olabilir."),
    ("Line length and pressure drop can require different design values. Exact edition/profile not supplied.",
     "Hat uzunluğu ve basınç düşümü farklı tasarım değerleri gerektirebilir. Kesin baskı/profil sağlanmadı."),
    ("Explicit Fire Fighting Ships applicability required; not universal to every vessel.",
     "Yangın Söndürme Gemileri kapsamı açıkça belirtilmelidir; her gemi için geçerli değildir."),
    ("Only explicit <500 GT scope. Exact document edition/clause requires confirmation; never universal TL.",
     "Yalnızca açıkça belirtilen <500 GT kapsamı. Kesin doküman baskısı/maddesi doğrulanmalıdır; genel bir TL kuralı değildir."),
    ("Exact applicable source/profile required; no invented numeric rule.",
     "Kesin geçerli kaynak/profil gerekir; sayısal kural uydurulmamıştır."),
    # Source registry applicability notes
    ("Published correlation tables, not measured batch properties. Stored subset: T=10/20/40°C, S=0 or 30/35/40 g/kg, P=0.101325 MPa. No interpolation. S=0 is pure-water approximation.",
     "Yayımlanmış korelasyon tabloları; ölçülmüş parti özellikleri değildir. Saklanan alt küme: T=10/20/40°C, S=0 veya 30/35/40 g/kg, P=0,101325 MPa. İnterpolasyon yapılmaz. S=0, saf su yaklaşımıdır."),
    ("P235TR2 / 1.0255 seamless non-alloy TR2 tubes; room-temperature properties, specified delivery condition. T>60 mm by agreement. Not allowable stress or roughness. TS national adoption/date not verified.",
     "P235TR2 / 1.0255 dikişsiz alaşımsız TR2 borular; oda sıcaklığı özellikleri, belirtilen teslim durumu. T>60 mm için anlaşmaya göre. İzin verilen gerilme veya pürüzlülük değildir. TS ulusal kabulü/tarihi doğrulanmadı."),
    ("F-76: density at 15°C; viscosity at 40°C. Midpoints are D243-derived, not source nominals.",
     "F-76: yoğunluk 15°C’de; viskozite 40°C’de. Orta değerler D243’ten türetilmiştir, kaynak nominal değerleri değildir."),
    ("JP-5/F-44: density at 15°C; viscosity maximum at -20°C. No viscosity default verified.",
     "JP-5/F-44: yoğunluk 15°C’de; viskozite azami değeri −20°C’de. Doğrulanmış varsayılan viskozite değeri yoktur."),
    ("Document identity/date only; normative grade/property tables not obtained.",
     "Yalnızca doküman kimliği/tarihi; normatif kalite/özellik tabloları elde edilemedi."),
    ("TL_FFS only. Retrieved PDF includes RCS 03/2021 and 02/2022; not a universal vessel rule.",
     "Yalnızca TL_FFS. Alınan PDF, RCS 03/2021 ve 02/2022 değişikliklerini içerir; her gemi için geçerli genel bir kural değildir."),
    ("Galvanised steel/copper seawater piping in this explicit scope. Original edition of generic D243 profile is unspecified.",
     "Bu açık kapsamdaki galvanizli çelik/bakır deniz suyu boruları. Genel D243 profilinin özgün baskısı belirtilmemiştir."),
    ("Engine-specific non-binding recommendations. Do not assign this variant/edition to generic profiles. Air ranges are delivery-side only.",
     "Motora özgü, bağlayıcı olmayan tavsiyeler. Bu varyant/baskı genel profillere atanmamalıdır. Hava aralıkları yalnızca basma tarafı içindir."),
    ("Bibliography verified via CEN-member preview; all 148 local dimensions not reverified against licensed tables. Not an allowable-stress standard.",
     "Kaynakça, CEN üyesi önizlemesi üzerinden doğrulandı; 148 yerel ölçünün tamamı lisanslı tablolara karşı yeniden doğrulanmadı. İzin verilen gerilme standardı değildir."),
    ("National adoption date; must not replace the EN publication date.",
     "Ulusal kabul tarihi; EN yayım tarihinin yerine kullanılmamalıdır."),
    ("Edition identified; full margin tables/applicability not obtained. ANSI approval 2024-07-29 is not established as publication date.",
     "Baskı belirlendi; tam marj tabloları/uygulanabilirlik elde edilemedi. ANSI onayı (2024-07-29) yayım tarihi olarak doğrulanmamıştır."),
    ("Hazen-Williams equation/unit package only. Does not authorize seawater applicability or a universal C value.",
     "Yalnızca Hazen-Williams denklemi/birim paketi. Deniz suyu için uygulanabilirliği veya genel geçer bir C değerini onaylamaz."),
    ("Water-distribution method context; not marine approval or verification of D243 loss coefficients.",
     "Su dağıtım yöntemi bağlamı; denizcilik onayı veya D243 kayıp katsayılarının doğrulaması değildir."),
    ("Conventional standard gravity; not a measured local acceleration.",
     "Geleneksel standart yerçekimi ivmesi; ölçülmüş yerel ivme değildir."),
    ("Adopted 2000-12-05; effective 2002-07-01. Historical instrument, not current consolidated compliance.",
     "Kabul: 2000-12-05; yürürlük: 2002-07-01. Tarihsel belgedir; güncel konsolide uygunluk değildir."),
    ("Edition listed; full consolidated normative text not reviewed.",
     "Baskı listelendi; tam konsolide normatif metin incelenmedi."),
    ("Product-specific volumetric concentration example; no D243 default or product recommendation.",
     "Ürüne özgü hacimsel konsantrasyon örneği; D243 varsayılanı veya ürün tavsiyesi değildir."),
    ("Product-specific application/concentration; revision date is not established as publication date.",
     "Ürüne özgü uygulama/konsantrasyon; revizyon tarihi yayım tarihi olarak doğrulanmamıştır."),
    ("Product-specific examples; no dated revision supplied.",
     "Ürüne özgü örnekler; tarihli revizyon sağlanmadı."),
    ("Full standard unavailable to this audit; no C-table verification from edition number.",
     "Standardın tamamı bu denetimde mevcut değildi; baskı numarasından C tablosu doğrulaması yapılmadı."),
    ("Committee draft is not an issued normative standard.",
     "Komite taslağı, yayımlanmış normatif bir standart değildir."),
    ("Thermodynamic framework identified. Does not verify stored seawater values, viscosity defaults or Hazen-Williams applicability.",
     "Termodinamik çerçeve belirlendi. Saklanan deniz suyu değerlerini, varsayılan viskoziteleri veya Hazen-Williams uygulanabilirliğini doğrulamaz."),
    # Vapour-pressure reference records (library notes; the same strings are the seeds in engineering/catalog_seeds.py)
    ("D243 project calculation document", "D243 proje hesap belgesi"),
    # Hydraulic Institute roughness table (library step 21): the notes of the records it adds or completes
    ('Absolute roughness epsilon. 0.005 mm is the table value for fiberglass (0.0000164 ft). Confirm with the pipe maker for the actual GRE/GRP pipe.',
     'Mutlak pürüzlülük ε. 0,005 mm, tablodaki cam elyafı (fiberglass) değeridir (0,0000164 ft). Gerçek GRE/GRP boru için boru üreticisiyle doğrulayın.'),
    ('Absolute roughness epsilon. The table has no aluminium brass row; 0.0015 mm is its value for brass or copper tubing. Confirm for the actual pipe.',
     'Mutlak pürüzlülük ε. Tabloda alüminyum pirinç satırı yoktur; 0,0015 mm, tablodaki pirinç veya bakır boru değeridir. Gerçek boru için doğrulayın.'),
    ('Absolute roughness epsilon. The table has no Cu-Ni row; 0.0015 mm is its value for brass or copper tubing (the value D243 also uses for Cu-Ni 90/10). Confirm for the actual pipe.',
     'Mutlak pürüzlülük ε. Tabloda Cu-Ni satırı yoktur; 0,0015 mm, tablodaki pirinç veya bakır boru değeridir (D243’ün Cu-Ni 90/10 için de kullandığı değer). Gerçek boru için doğrulayın.'),
    ('Absolute roughness epsilon, not Darcy f. Exact surface condition applies; source edition not supplied. Cross-check: Hydraulic Institute Data Tool, Table 3.A.1 (updated 2024-07-19), commercial steel or wrought iron: 0.0457 mm (D243 uses 0.045 mm). The table says to add 15 % for commercial installations.',
     'Mutlak pürüzlülük ε’dur, Darcy f değildir. Yüzey durumu tam olarak eşleşmelidir; kaynak baskısı sağlanmadı. Çapraz kontrol: Hydraulic Institute Data Tool, Tablo 3.A.1 (güncelleme 2024-07-19), ticari çelik veya dövme demir: 0,0457 mm (D243 0,045 mm kullanır). Tablo, ticari tesisatlar için değerlere %15 eklenmesini söyler.'),
    ('Absolute roughness epsilon, not Darcy f. Exact surface condition applies; source edition not supplied. Cross-check: Hydraulic Institute Data Tool, Table 3.A.1 (updated 2024-07-19), stainless steel: 0.015 mm (the same).',
     'Mutlak pürüzlülük ε’dur, Darcy f değildir. Yüzey durumu tam olarak eşleşmelidir; kaynak baskısı sağlanmadı. Çapraz kontrol: Hydraulic Institute Data Tool, Tablo 3.A.1 (güncelleme 2024-07-19), paslanmaz çelik: 0,015 mm (aynı).'),
    ('Absolute roughness epsilon, not Darcy f. Exact surface condition applies; source edition not supplied. Cross-check: Hydraulic Institute Data Tool, Table 3.A.1 (updated 2024-07-19), galvanized iron: 0.152 mm (D243 uses 0.15 mm).',
     'Mutlak pürüzlülük ε’dur, Darcy f değildir. Yüzey durumu tam olarak eşleşmelidir; kaynak baskısı sağlanmadı. Çapraz kontrol: Hydraulic Institute Data Tool, Tablo 3.A.1 (güncelleme 2024-07-19), galvanizli demir: 0,152 mm (D243 0,15 mm kullanır).'),
    ('Absolute roughness epsilon, not Darcy f. Exact surface condition applies; source edition not supplied. Cross-check: Hydraulic Institute Data Tool, Table 3.A.1 (updated 2024-07-19) has no Cu-Ni row; its value for brass or copper tubing is 0.0015 mm (the same).',
     'Mutlak pürüzlülük ε’dur, Darcy f değildir. Yüzey durumu tam olarak eşleşmelidir; kaynak baskısı sağlanmadı. Çapraz kontrol: Hydraulic Institute Data Tool, Tablo 3.A.1 (güncelleme 2024-07-19) içinde Cu-Ni satırı yoktur; pirinç veya bakır boru değeri 0,0015 mm’dir (aynı).'),
    ('Absolute roughness epsilon, not Darcy f. Exact surface condition applies; source edition not supplied. Cross-check: Hydraulic Institute Data Tool, Table 3.A.1 (updated 2024-07-19), brass or copper (tubing): 0.0015 mm (the same).',
     'Mutlak pürüzlülük ε’dur, Darcy f değildir. Yüzey durumu tam olarak eşleşmelidir; kaynak baskısı sağlanmadı. Çapraz kontrol: Hydraulic Institute Data Tool, Tablo 3.A.1 (güncelleme 2024-07-19), pirinç veya bakır (boru): 0,0015 mm (aynı).'),
    ('Absolute roughness epsilon, not Darcy f. Exact surface condition applies; source edition not supplied. Cross-check: Hydraulic Institute Data Tool, Table 3.A.1 (updated 2024-07-19) has no polyethylene row; its value for drawn tubing (glass, brass, plastic) is 0.00152 mm (the same).',
     'Mutlak pürüzlülük ε’dur, Darcy f değildir. Yüzey durumu tam olarak eşleşmelidir; kaynak baskısı sağlanmadı. Çapraz kontrol: Hydraulic Institute Data Tool, Tablo 3.A.1 (güncelleme 2024-07-19) içinde polietilen satırı yoktur; çekme boru (cam, pirinç, plastik) değeri 0,00152 mm’dir (aynı).'),
    ('Value from the project calculation document, confirmed by the user: 100 Pa at 20 °C. Cross-checks: BP Marine Naval Fuel F76 safety data sheet (v3.01, 2026) gives < 0.1 kPa without a temperature; EPA AP-42 (Sept 2025) Table 7.1-2 constants for No. 2 fuel oil (Barnett and Hibbard) give about 58 Pa at 20 °C, so 100 Pa is on the safe side (a higher Pb lowers the available NPSH). Information only: Pb is never filled in from the library; enter the supplier or laboratory value.',
     'Projenin hesap belgesindeki ve kullanıcı tarafından onaylanan değer: 20 °C’de 100 Pa. Karşılaştırma: BP Marine Naval Fuel F76 güvenlik bilgi formu (v3.01, 2026) sıcaklık belirtmeden < 0,1 kPa verir; EPA AP-42 (Eylül 2025) Tablo 7.1-2’deki No. 2 akaryakıt sabitleri (Barnett ve Hibbard) 20 °C’de yaklaşık 58 Pa verir; dolayısıyla 100 Pa güvenli taraftadır (Pb büyüdükçe mevcut ENPY düşer). Yalnızca bilgi: Pb kütüphaneden otomatik doldurulmaz; tedarikçi veya laboratuvar değerini girin.'),
    ('Range at 20 °C from two sources, not a measured value of this fuel. Low value, 74 Pa: EPA AP-42 (Sept 2025) Table 7.1-2 constants for Jet Kerosene (Jet A), A = 12.390, B = 8933 °R (Barnett and Hibbard), evaluated at 20 °C. High value, 138 Pa: National Academies Press (book 9133, chapter 2, Physical and Chemical Properties of Military Fuels) JP-5 entry, 0.52 mm Hg at 10 °C and 1.8 mm Hg at 28 °C, interpolated logarithmically to 20 °C. The two differ by about a factor of two. Information only: Pb is never filled in from the library; enter the supplier or laboratory value.',
     'İki kaynaktan 20 °C için aralık; bu yakıtın ölçülmüş değeri değildir. Alt değer, 74 Pa: EPA AP-42 (Eylül 2025) Tablo 7.1-2’deki Jet Kerosene (Jet A) sabitleri, A = 12,390, B = 8933 °R (Barnett ve Hibbard), 20 °C’de hesaplanmıştır. Üst değer, 138 Pa: National Academies Press (kitap 9133, bölüm 2, Physical and Chemical Properties of Military Fuels) JP-5 girdisi, 10 °C’de 0,52 mm Hg ve 28 °C’de 1,8 mm Hg değerlerinin 20 °C’ye logaritmik interpolasyonu. İkisi arasında yaklaşık iki kat fark vardır. Yalnızca bilgi: Pb kütüphaneden otomatik doldurulmaz; tedarikçi veya laboratuvar değerini girin.'),
    ('Fresh water at 20 °C: 2.3393 kPa (ITTC procedure 7.5-02-01-03, Appendix A, taken from the NIST/ASME steam code); the IAPWS-IF97 saturation-pressure equation gives the same 2339.2 Pa. It rises quickly with temperature: 1.23 kPa at 10 °C, 4.25 kPa at 30 °C (IAPWS-IF97). Information only: the program asks for no fluid temperature; enter the value for the actual temperature.',
     '20 °C’de tatlı su: 2,3393 kPa (ITTC prosedürü 7.5-02-01-03, Ek A; değer NIST/ASME buhar kodundan alınmıştır); IAPWS-IF97 doyma basıncı denklemi de aynı değeri, 2339,2 Pa verir. Sıcaklıkla hızla artar: 10 °C’de 1,23 kPa, 30 °C’de 4,25 kPa (IAPWS-IF97). Yalnızca bilgi: program akışkan sıcaklığı sormaz; gerçek sıcaklık için değeri kendiniz girin.'),
    ('Standard seawater (salinity 35.16504 g/kg) at 20 °C: 2.2914 kPa (ITTC procedure 7.5-02-01-03, Table 3; seawater vapour pressure after Sharqawy, Lienhard and Zubair 2010, which lowers the fresh water value for salinity), about 2 % below fresh water. Information only: the program asks for no fluid temperature or salinity; enter the value for the actual conditions.',
     '20 °C’de standart deniz suyu (tuzluluk 35,16504 g/kg): 2,2914 kPa (ITTC prosedürü 7.5-02-01-03, Tablo 3; deniz suyu buhar basıncı Sharqawy, Lienhard ve Zubair 2010’a göre, tatlı su değerini tuzluluğa göre düşürür), tatlı sudan yaklaşık %2 düşük. Yalnızca bilgi: program akışkan sıcaklığı veya tuzluluğu sormaz; gerçek koşullar için değeri kendiniz girin.'),
)

PAIRS = (*PAIRS, *LIBRARY_PAIRS)

# Stored English names of the engineering constants -> the key of their Turkish name (the library list translates them by key).
CONSTANT_DISPLAY_KEYS = {'Corrosion Allowance': 'corrosion_allowance', 'Design Pressure': 'design_pressure',
                         'Safety Factor': 'safety_factor', 'Weld Factor': 'weld_factor',
                         'Display Decimal Places': 'display_decimal_places'}

# Classification / code labels the library showed as raw keys or codes.
EXTRA_TR = {
    "catalog.classification.CONTROL_AIR": "Kontrol Havası",
    "catalog.classification.STARTING_AIR": "Marş Havası",
    "engineering.property.flow_velocity": "Akış hızı",
    "engineering.property.npsh_margin": "ENPY marjı",
}
EXTRA_EN = {
    "catalog.classification.CONTROL_AIR": "Control Air",
    "catalog.classification.STARTING_AIR": "Starting Air",
    "engineering.property.flow_velocity": "Flow velocity",
    "engineering.property.npsh_margin": "NPSH margin",
}


_KNOWN = frozenset(en for en, _ in PAIRS)


def text_key(text: str) -> str:
    """Stable message key for one stored text."""
    return "catalogtext." + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def turkish_messages() -> dict[str, str]:
    return {**{text_key(en): tr for en, tr in PAIRS}, **EXTRA_TR}


def english_messages() -> dict[str, str]:
    return {**{text_key(en): en for en, _ in PAIRS}, **EXTRA_EN}


def catalog_text(translate: Callable[[str], str] | None, text: object) -> object:
    """Display text for a stored factory string; anything unknown is returned unchanged."""
    if not isinstance(text, str) or not text or translate is None:
        return text
    if text not in _KNOWN:
        return text
    key = text_key(text)
    try:
        shown = translate(key)
    except KeyError:
        return text
    return text if shown == key else shown


def fluid_display_name(code: str | None, stored_name: str | None) -> str | None:
    """Turkish name for an unedited factory fluid; edited or unknown names are kept."""
    entry = FLUID_DISPLAY_NAMES.get(code or "")
    if entry is not None and stored_name == entry[0]:
        return entry[1]
    return stored_name
