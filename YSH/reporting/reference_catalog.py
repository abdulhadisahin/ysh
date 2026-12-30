"""Curated normative references printed in Word reports (presentation only; no engineering effect).

Each entry names the document, the table/clause the application actually uses and how far it was
verified. Entries marked 'supplier' or 'secondary' were taken from a quotation of the standard,
not from the licensed text itself.
"""
from __future__ import annotations
from dataclasses import dataclass

ALL = ('fuel', 'seawater', 'fire')
TL = 'https://www.turkloydu.org/pdf-files/turk-loydu-kurallari/cilt-e/chapter-107-naval-ship-technology-ship-operation-installations-and-auxiliary-systems-2022-JAN.pdf'


@dataclass(frozen=True)
class Reference:
    modules: tuple[str, ...]
    families: tuple[str, ...]
    document: str
    table: str
    use_tr: str
    use_en: str
    basis: str  # 'primary' | 'secondary'
    url: str = ''
    cuni_only: bool = False  # in a fuel report: printed only when the report's pipe is CuNi10Fe (a fuel project also uses steels)
    p235_only: bool = False  # printed only when the report's pipe is P235 / S235 carbon steel, not for a stainless one


REFERENCES = (
    Reference(('pipe_design',), ('seawater',), 'Türk Loydu Part 107 Ch.8 (Jan 2022)', 'Tables 8.6, 8.7',
        'Boru minimum et kalınlığı (bakır alaşımı sütunu; proje deniz suyu dokümanındaki DN250/DN300 = 4 mm değeri TL metninden farklıdır, TL esas alınır)',
        'Minimum pipe wall thickness (copper-alloy column; the 4 mm for DN250/DN300 in the project seawater document differs from the TL text, TL is used)', 'primary', TL),
    Reference(('pipe_design',), ('fuel',), 'Türk Loydu Part 107 Ch.8 (Jan 2022)', 'Tables 8.6, 8.7',
        'Boru minimum et kalınlığı (bakır alaşımı sütunu)',
        'Minimum pipe wall thickness (copper-alloy column)', 'primary', TL, True),
    Reference(('pipe_design',), ('seawater', 'fuel'), 'Türk Loydu Part 107 Ch.8 (Jan 2022)', 'Table 8.8',
        'CuNi10Fe izin verilen gerilme (68 N/mm²)', 'CuNi10Fe allowable stress (68 N/mm²)', 'primary', TL, True),
    Reference(('pipe_design',), ('seawater', 'fuel'), 'EEMUA 144 / KME OSNA-10, Wieland offshore brochure', 'Standard wall series (16 / 20 bar)',
        'CuNi10Fe standart et kalınlığı serileri', 'CuNi10Fe standard wall series', 'secondary',
        'https://www.wieland.com/en/Media/Files/brochures/offshore.pdf', True),
    Reference(('pipe_design',), ALL, 'ISO 4200:1991', 'Table 1 (series A/B/C/E/F/G)',
        'Paslanmaz çelik standart et kalınlıkları', 'Stainless steel standard wall thicknesses', 'primary'),
    Reference(('pipe_design',), ALL, 'EN 10220:2002 / DIN EN 10220:2003-03', 'Dimension tables',
        'Dikişsiz/kaynaklı boru boyutları', 'Seamless/welded tube dimensions', 'secondary'),
    Reference(('pipe_design',), ('fuel',), 'EN 10216-1:2013', 'Table 1, Table 5',
        'P235TR2 mekanik özellikleri', 'P235TR2 mechanical properties', 'secondary', p235_only=True),
    Reference(('discharge_head_loss', 'suction_npsh'), ALL, 'Hydraulic Institute Data Tool, Pipe Frictional Losses', 'Table 3.A.1 (2024-07-19)',
        'Mutlak pürüzlülük değerleri', 'Absolute roughness values', 'primary'),
    Reference(('discharge_head_loss', 'suction_npsh', 'transfer_pump'), ('fuel',), 'ISO 8217:2017 (DMA/DMZ/DMB)', 'Table 1 (distillates)',
        'Kinematik viskozite (40 °C) ve yoğunluk aralıkları; lisanslı metin okunmadı, tedarikçi tablosundan alındı',
        'Kinematic viscosity (40 °C) and density ranges; licensed text not read, taken from a supplier table', 'secondary'),
    Reference(('discharge_head_loss', 'suction_npsh', 'transfer_pump'), ('fuel',), 'MIL-DTL-16884R (F-76)', 'Table I',
        'F-76 yoğunluk (15 °C) ve viskozite (40 °C)', 'F-76 density (15 °C) and viscosity (40 °C)', 'primary',
        'https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=12122'),
    Reference(('discharge_head_loss', 'suction_npsh', 'transfer_pump'), ('fuel',), 'MIL-DTL-5624X (JP-5 / F-44)', 'Table I',
        'JP-5 yoğunluk ve viskozite', 'JP-5 density and viscosity', 'primary',
        'https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=5558'),
    Reference(('discharge_head_loss', 'suction_npsh'), ('seawater',), 'MIT Seawater Thermophysical Properties Library', 'Tables 3 and 21',
        'Deniz suyu yoğunluk/viskozite', 'Seawater density/viscosity', 'primary',
        'https://web.mit.edu/seawater/2017_MIT_Seawater_Property_Tables_r2b_2023c.pdf'),
    Reference(('discharge_head_loss', 'suction_npsh'), ('seawater',), 'Copper Development Association, Cu-Ni seawater system design (cites BS MA 18, DIN 85004-2)', 'Typical maximum velocity table',
        'Cu-Ni 90/10 (3,5 m/s) ve 70/30 (4,0 m/s) tipik azami hız', 'Cu-Ni 90/10 (3.5 m/s) and 70/30 (4.0 m/s) typical maximum velocity', 'secondary',
        'https://www.copper.org/applications/marine/cuni/applications/seawater_system_design/seawater_system_design.php'),
    Reference(('discharge_head_loss', 'suction_npsh'), ('seawater',), 'Wärtsilä 31 Product Guide (a1, 18 Oct 2016)', 'Table 5-1',
        'Basma tarafı deniz suyu boru azami hızları (galvaniz 2,5; 90/10 CuNiFe 3,0; 70/30 CuNi 4,5 m/s)', 'Sea water delivery-side maximum velocities (galvanized 2.5; 90/10 CuNiFe 3.0; 70/30 CuNi 4.5 m/s)', 'secondary',
        'https://manualshive.com/en/manual/wartsila-0/31/3459283?page=38'),
    Reference(('discharge_head_loss', 'suction_npsh'), ('seawater', 'fire'), 'Sharqawy, Lienhard, Zubair, Desalination and Water Treatment 16 (2010) 354-380', 'Density Eqs. 8-9; viscosity Eqs. 22-23',
        'Su/deniz suyu yoğunluk ve viskozitesi (sıcaklık ve tuzluluktan hesaplanır)', 'Water / seawater density and viscosity (computed from temperature and salinity)', 'primary',
        'https://dspace.mit.edu/handle/1721.1/69157'),
    Reference(('suction_npsh',), ALL, 'ANSI/HI 9.6.1-2024', 'NPSH margin',
        'ENPY marjı (yalnızca kaynak tanımı; tablolar alınmadı)', 'NPSH margin (edition identified only; tables not obtained)', 'secondary'),
    Reference(('fire_foam_system', 'fire_hazen_williams'), ('fire',), 'Türk Loydu Chapter 11 - Fire Fighting Ships (2019)', 'Section 1 C.5.1, C.5.3.3',
        'Yangın söndürme gemisi gereksinimleri', 'Fire fighting ship requirements', 'primary',
        'https://www.turkloydu.org/pdf-files/turk-loydu-kurallari/cilt-c/chapter-11-fire-fighting-ships-2019-JULY.pdf'),
    # --- Sources cited by the project calculation documents (fuel, auxiliary seawater, foam). ---
    # Taken from the documents' reference lists; the licensed texts were not read ('secondary').
    Reference(('pipe_design',), ALL, 'Türk Loydu Askeri Gemi Kuralları 2022, Cilt E Kısım 107 Bölüm 8', 'C.2.1-C.2.6 (s0, b, c formülü)',
        'Boru et kalınlığı formülü (proje hesap dokümanlarındaki atıf)', 'Pipe wall formula (as cited by the project calculation documents)', 'secondary', TL),
    Reference(('pipe_design',), ('fuel',), 'Türk Loydu Part 107 Ch.8 (Jan 2022)', 'Table 8.9 (s. 8-18), madde 2.3.1 (s. 8-17)',
        'Çelik boru emniyet gerilmesi katsayıları A ve B (tablo penceresinde gösterilir; hesapta yalnızca B kullanılır: σ = Rp0,2 / B)',
        'Steel pipe stress coefficients A and B (shown in the table window; the calculation uses only B: σ = Rp0.2 / B)', 'primary', TL),
    Reference(('pipe_design',), ('seawater',), 'TS EN 12449 (CuNi10Fe1Mn, CW352H)', 'Malzeme tanımı',
        'Yardımcı deniz suyu borusu malzemesi (proje dokümanındaki atıf; güncel baskı EN 12449:2023)', 'Auxiliary seawater tube material (project document citation; current edition EN 12449:2023)', 'secondary'),
    Reference(('pipe_design',), ('fuel',), 'TS EN 12449 (CuNi10Fe1Mn, CW352H)', 'Malzeme tanımı',
        'Yakıt hattında seçilen CuNi10Fe1Mn boru malzemesi (güncel baskı EN 12449:2023)', 'CuNi10Fe1Mn tube material chosen for the fuel line (current edition EN 12449:2023)',
        'secondary', '', True),
    Reference(('pipe_design',), ('fuel',), 'TS EN 10216-1:2014 (EN 10216-1:2013)', 'P235TR2 (1.0255), P235TR1 (1.0254)',
        'Yakıt borusu malzeme standardı (Rm = 360 N/mm²)', 'Fuel pipe material standard (Rm = 360 N/mm²)', 'secondary', p235_only=True),
    Reference(('pipe_design',), ('fuel',), 'TS EN 10025-2 (S235JR, 1.0038)', 'Malzeme tanımı',
        'P235TR2 bulunamazsa alternatif yapı çeliği (proje dokümanındaki atıf; dokümanda 2006 baskısı, yürürlükteki EN 10025-2:2019)',
        'Alternative structural steel when P235TR2 is unavailable (project document citation; the cited 2006 edition is superseded, EN 10025-2:2019)', 'secondary', p235_only=True),
    Reference(('pipe_design', 'discharge_head_loss'), ('seawater',), 'Proje yardımcı deniz suyu sistemi hesap dokümanı', 'Tablo 4',
        'Deniz suyu azami akış hızı 3 m/s (D243 ölçütü; CDA 3,5 ve Wärtsilä 4,5 m/s değerlerinden küçük olduğu için belge değeri esas alınır)',
        'Seawater maximum velocity 3 m/s (D243 criterion; the document value is used because it is lower than the CDA 3.5 and Wärtsilä 4.5 m/s figures)', 'secondary'),
    Reference(('pipe_design', 'discharge_head_loss'), ('fuel',), 'STANAG 1310 (dokümanda 2010; güncel baskı 2017)', 'Elektrostatik yük birikimi için akış hızı sınırı',
        'Yakıt hattı azami akış hızı 7 m/s (D243 ölçütü, proje dokümanı bu kaynağa dayandırıyor)', 'Fuel line maximum velocity 7 m/s (D243 criterion; the project document bases it on this source)', 'secondary'),
    Reference(('discharge_head_loss', 'suction_npsh', 'transfer_pump'), ('fuel',), 'STANAG 1385 (dokümanda 1996; güncel baskı Ed. 8:2020)', 'F-75 / F-76 kalite şartnamesi',
        'NATO F-76 yakıt tanımı; yoğunluk ve viskozite uygulamada MIL-DTL-16884R değerlerinden alınır', 'NATO F-76 fuel definition; density and viscosity are taken from MIL-DTL-16884R in the application', 'secondary'),
    Reference(('discharge_head_loss', 'suction_npsh'), ALL, 'Colebrook-White denklemi / Moody diyagramı', 'Sürtünme katsayısı f',
        'Sürtünme katsayısı Colebrook-White ile hesaplanır; proje dokümanları f değerini Moody diyagramından okur (küçük fark olabilir)',
        'Friction factor is computed with Colebrook-White; the project documents read f from the Moody diagram (small differences are possible)', 'secondary'),
    Reference(('fire_foam_system',), ('fire',), 'Türk Loydu Askeri Gemi Kuralları, Bölüm 9', 'Köpük tankı hacmi = konsantre ihtiyacının %200\'ü',
        'Köpük konsantresi miktarı ve tank hacmi (proje dokümanındaki atıf)', 'Foam concentrate quantity and tank volume (project document citation)', 'secondary'),
    Reference(('fire_foam_system',), ('fire',), 'NFPA 11 (dokümanda baskı yok; güncel 2024)', 'Madde 9.7',
        'Köpük sistemi tasarımı; hidrolik hesabın NFPA 15\'e göre yapılması (proje dokümanındaki atıf)', 'Foam system design; hydraulics per NFPA 15 (project document citation)', 'secondary'),
    Reference(('fire_hazen_williams',), ('fire',), 'NFPA 15 (dokümanda baskı yok; 2022 baskısı kaynaklarda geçiyor)', 'Madde 8.5.1.1',
        'Hazen-Williams sürtünme kaybı formülü (proje dokümanındaki atıf)', 'Hazen-Williams friction loss formula (project document citation)', 'secondary'),
    Reference(('fire_hazen_williams',), ('fire',), 'NFPA 16 (dokümanda baskı yok; 2020 döngüsünde geri çekildi, NFPA 11\'e birleştirildi)', 'Tablo 7.4.1.5',
        'Hazen-Williams C katsayıları tablosu (proje dokümanındaki atıf; uygulamada C değeri kullanıcı girişidir)', 'Hazen-Williams C-value table (project document citation; C is a user input in the application)', 'secondary'),
)


def references_for(module: str, family: str | None, uses_cuni: bool = False, uses_p235: bool = False) -> tuple[Reference, ...]:
    """The references of a module in a project family; those of one pipe material only when the report's pipe is that material."""
    return tuple(r for r in REFERENCES if module in r.modules and (family is None or family in r.families)
                 and (not r.cuni_only or family != 'fuel' or uses_cuni) and (not r.p235_only or uses_p235))
