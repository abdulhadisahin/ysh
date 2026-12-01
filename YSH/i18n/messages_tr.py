"""Turkish translations for the approved Phase 1 YSH interface surfaces."""

from i18n.terminology import terminology_messages

MESSAGES = {
    'hydro.manual_source_note': 'Manuel işletme değeri. Önceki spesifikasyon bağlantısı işletme özelliğini doğrulamaz.',
    "hydro.fluid.temperature": "İşletme sıcaklığı [°C]",
    "hydro.fluid.salinity": "Tuzluluk [g/kg]",
    "hydro.fluid.pressure": "Özellik referans basıncı [MPa mutlak]",
    "hydro.fluid.apply": "Akışkanı Uygula",
    "hydro.fluid.atmosphere": "Atmosfer basıncını seç",
    "hydro.fluid.notice": "Tam eşleşme yoksa yoğunluk ve viskoziteyi manuel girin. Girdiler korunur; kaynak değişikliklerini Güncelle / Mevcut Değeri Koru ile inceleyin.",
    "hydro.fluid.density_reference": "Yoğunluk [kg/m³]",
    "hydro.condition.temperature_c": "İşletme sıcaklığı [°C]",
    "hydro.condition.salinity_g_kg": "Tuzluluk [g/kg]",
    "hydro.condition.pressure_mpa": "Özellik referans basıncı [MPa mutlak]",
    "hydro.reference_only": "Yoğunluk, hidrolik yük kaybı denkleminde kullanılmaz",
    "engineering.method.PUBLISHED_POINT": "Yayımlanmış özellik noktası",
    'library2.field.data_role': 'Veri Türü',
    'catalog.kind.operating': 'Koşula bağlı yayımlanmış özellik noktası; otomatik hesap varsayılanı değildir.',
    'catalog.kind.specification': 'Spesifikasyon / referans kaydı; gerçek işletme özelliği olarak kabul edilmez.',
    'catalog.kind.mechanical': 'Oda sıcaklığında mekanik özellik; izin verilebilir gerilme değildir.',
    "catalog.condition.oil": "Yağ sınıfı, ürün belgesi ve işletme sıcaklığı gerekli.",
    "catalog.condition.waste": "Bileşim, su/katı içeriği ve sıcaklık belirlenmeli; sabit fiziksel özellik atanmadı.",
    "catalog.condition.seawater": "Sıcaklık, tuzluluk [g/kg] ve mutlak basınç birlikte belirtilmeli.",
    "catalog.condition.water": "Yayımlanmış S=0 saf su yaklaşımı; gerçek çözünmüş madde içeriği ayrıca değerlendirilir.",
    "catalog.condition.fuel": "Spesifikasyon sınırları, gerçek işletme sıcaklığındaki özellikler değildir.",
    "catalog.condition.foam": "Ürün, su tipi, hacimsel konsantrasyon ve sıcaklık gerekli; karışım viskozitesi atanmadı.",
    "catalog.condition.wastewater": "Bileşim ve sıcaklık gerekli; saf su özellikleri otomatik uygulanmaz.",
    "catalog.condition.hvac": "Sıcaklık, mutlak basınç ve nem gerekli; basınçlı hava ile eşdeğer kabul edilmez.",
    "catalog.condition.compressed": "Mutlak basınç, sıcaklık, nem ve bileşim gerekli; HVAC yoğunluğu otomatik uygulanmaz.",
    "catalog.point_scope": "Yalnızca kayıtlı sıcaklık/tuzlulukta, 0,101325 MPa mutlak basınçta yayımlanmış nokta. Enterpolasyon yok; yakıt limiti veya evrensel varsayılan değildir.",
    "catalog.grade_scope": "EN 10216-1:2013, Tablo 5; oda sıcaklığında dikişsiz TR2 boru, uygun teslim durumu. t > 60 mm için anlaşma gerekir. İzin verilebilir gerilme veya pürüzlülük değildir.",
    "catalog.volume_percent": "Hacimce yüzde",
    "library2.field.material_number": "Malzeme Numarası",
    "library2.field.national_adoption_status": "TS Baskısı / Kabul Doğrulaması",
    "library2.field.requested_standard": "İstenen Ulusal Standart",
    "library2.field.reference_pressure_mpa": "Referans Mutlak Basınç [MPa]",
    "library2.field.minimum_value": "Asgari Değer",
    "library2.field.maximum_value": "Azami Değer",
    "library2.field.thickness_above_mm": "Alt Et Kalınlığı (hariç) [mm]",
    "library2.field.thickness_up_to_mm": "Üst Et Kalınlığı (dahil) [mm]",
    "library2.field.canonical_code": "Kanonik Akışkan Kodu",
    "library2.field.classification": "Akışkan Sınıfı",
    "library2.field.operating_requirements": "İşletme Koşulları",
    "library2.field.concentration_percent": "Konsantrasyon [%]",
    "library2.field.concentration_basis": "Konsantrasyon Esası",
    "library2.field.aliases": "Diğer Adlar",
    "library2.field.revision_date": "Belge Revizyon Tarihi",
    "catalog.classification.LUBE_OIL": "Yağlama Yağı",
    "catalog.classification.WASTE_OIL": "Atık / Kirli Yağ",
    "catalog.classification.SEA_WATER": "Deniz Suyu",
    "catalog.classification.FRESH_WATER": "Tatlı Su",
    "catalog.classification.AVIATION_FUEL": "Havacılık Yakıtı",
    "catalog.classification.DIESEL_FUEL": "Dizel Yakıt",
    "catalog.classification.FOAM_SOLUTION": "Köpük Çözeltisi",
    "catalog.classification.BLACK_WATER": "Siyah Su",
    "catalog.classification.GREY_WATER": "Gri Su",
    "catalog.classification.HVAC_AIR": "HVAC Havası",
    "catalog.classification.COMPRESSED_AIR": "Basınçlı Hava",
    'sourceaudit.publication_date': 'Yayın tarihi',
    'sourceaudit.adoption_date': 'Kabul tarihi',
    'sourceaudit.amendments': 'Değişiklikler',
    'library2.field.amendments': 'Değişiklikler',
    'sourceaudit.document_number': 'Belge / standart',
    'sourceaudit.edition': 'Baskı / revizyon',
    'sourceaudit.applicability': 'Uygulanabilirlik',
    'sourceaudit.verification_date': 'Kaynak doğrulama tarihi',
    'sourceaudit.revision_date': 'Belge revizyon tarihi',
    'sourceaudit.effective_date': 'Yürürlük tarihi',
    'sourceaudit.clause': 'Madde / tablo',
    'sourceaudit.url': 'Resmî kaynak bağlantısı',
    'sourceaudit.scope': 'Doğrulama kapsamı',
    'sourceaudit.unknown': 'Belirtilmemiş / doğrulanamadı',
    'sourceaudit.dpo': 'DPO Standardı',
    'sourceaudit.scope.NUMERIC_RANGE': 'Belirtilen özellik aralığı; türetilmiş varsayılan kaynak nominali değildir',
    'sourceaudit.scope.LIMITED_VALUE_SCOPE': 'Yalnızca belirtilen klas / sistem kapsamı',
    'sourceaudit.scope.BIBLIOGRAPHY_ONLY': 'Yalnızca belge künyesi; sayısal değer doğrulaması değildir',
    'sourceaudit.scope.CORROBORATION_ONLY': 'Destekleyici belge; özgün kayıt kaynağı ve proje uygulanabilirliği doğrulanmadı',
    'sourceaudit.scope.EQUATION_UNITS_ONLY': 'Yalnızca denklem ve birimler; deniz suyu uygulanabilirliği değildir',
    'sourceaudit.scope.METHOD_CONTEXT_ONLY': 'Yöntem bağlamı; kayıtlı değerleri veya deniz uygulamasını doğrulamaz',
    'sourceaudit.scope.VALUE_ONLY': 'Yalnızca belirtilen fiziksel sabit',
    'sourceaudit.scope.HISTORICAL_INSTRUMENT': 'Tarihsel metin; güncel konsolide uygunluk onayı değildir',
    'sourceaudit.scope.PRODUCT_ONLY': 'Yalnızca ilgili üretici ürünü',
    'sourceaudit.scope.NOT_ACCESSIBLE': 'Belge tanımlandı; tam metin doğrulanamadı',
    'sourceaudit.scope.DRAFT_ONLY': 'Komite taslağı; yayımlanmış standart değildir',
    'library2.field.publication_date': 'Yayın Tarihi',
    'library2.field.verification_date': 'Kaynak Doğrulama Tarihi',
    'library2.field.source_url': 'Resmî Kaynak Bağlantısı',
    'library2.field.audit_scope': 'Doğrulama Kapsamı',
    'pipe.project_context': 'Sistem / Devre',
    'project.family.seawater': 'Yardımcı Deniz Suyu',
    'engineering.fluid.seawater': 'Deniz Suyu',
    'engineering.select.fluid_temperature_c': 'Akışkan Sıcaklığı [°C] (isteğe bağlı)',
    'engineering.select.fluid_salinity_g_kg': 'Tuzluluk [g/kg] (isteğe bağlı)',
    'engineering.select.strength_material': 'Dayanım Malzemesi',
    'library2.field.reference_salinity_g_kg': 'Referans Tuzluluk [g/kg]',
    'word.family.seawater': 'Yardımcı Deniz Suyu',
    'seawater.fluid_required': 'Deniz suyu akışkan kaydı gerekli. Kütüphaneyi kontrol edin.',
    'seawater.conditions_required': 'Deniz suyu özellikleri için sıcaklık, tuzluluk ve doğrulanmış kaynak gerekli.',
    'seawater.material_required': 'Malzeme dayanımı ve korozyon artımı için malzeme/servis kapsamına uygun doğrulanmış kaynak gerekli.',
    'seawater.hw_blocked': 'Deniz suyu için Hazen–Williams uygulanabilirliği doğrulanmadı. Kaynak gerekli.',
    'library2.group.settings': 'Görünüm Ayarları',
    'library2.category.presentation_settings': 'Sayı Gösterimi',
    'library2.manual_user': 'Kullanıcı',
    'engineering.property.yield_strength_mpa': 'Akma Dayanımı',
    'constant.corrosion_allowance': 'Korozyon Artımı',
    'constant.weld_factor': 'Kaynak Birleşim Katsayısı',
    'engineering.property.ReH': 'Akma Dayanımı ReH',
    'engineering.property.Rm': 'Çekme Dayanımı Rm',
    'engineering.property.Rp0.2': 'Akma Dayanımı Rp0,2',
    'engineering.property.roughness': 'Mutlak Pürüzlülük',
    'engineering.property.allowable_stress': 'İzin Verilen Gerilme',
    'engineering.property.vapor_pressure': 'Buharlaşma Basıncı',
    'fire.ui.percent_help': 'Köpük konsantrasyonunu yüzde olarak giriniz.',
    'fire.ui.recommended_percent': 'Önerilen (%)',
    'fire.ui.percent_low': "Bu alan yüzde bekler. %3 için 3 giriniz.",
    "app.title": "D243",
    "app.subtitle": "Boru ve Tulumba Boyutlandırma Programı",
    "app.workspace": "Mühendislik Hesaplama Çalışma Alanı",
    "app.language": "Dil",
    "language.english": "İngilizce",
    "language.turkish": "Türkçe",
    "menu.file": "Dosya",
    "menu.library": "Kütüphane",
    "menu.project": "Proje",
    "menu.help": "Yardım",
    "menu.file.new_project": "Yeni Proje...",
    "menu.file.open_project": "Proje Aç...",
    "menu.file.save_project": "Projeyi Kaydet",
    "menu.file.save_project_as": "Farklı Kaydet...",
    "menu.file.close_project": "Projeyi Kapat",
    "menu.file.delete_project": "Projeyi Sil...",
    "menu.file.exit": "Çıkış",
    "menu.library.materials": "Malzemeler...",
    "menu.library.pipe_sizes": "Boru Ölçüleri...",
    "menu.library.engineering_constants": "Mühendislik Sabitleri...",
    "menu.library.corrosion_allowance_circuits": "Devre / Korozyon Artımı...",
    "menu.project.refresh": "Yenile",
    "menu.help.about": "Hakkında",
    "ribbon.project": "PROJE",
    "ribbon.data_library": "VERİ KÜTÜPHANESİ",
    "ribbon.view": "GÖRÜNÜM",
    "ribbon.help": "YARDIM",
    "project.search": "Projelerde ara",
    "page.pipe.tab": "Boru Tasarımı",
    "page.transfer.tab": "Yakıt Transfer Tulumbası",
    "page.discharge.tab": "Tulumba Basma Yük Kaybı",
    "page.suction.tab": "Tulumba Emme Yük Kaybı ve ENPY",
    "page.pipe.title": "BORU TASARIMI",
    "page.pipe.description": "Boru çapı, anma çapı önerisi ve et kalınlığı hesabı",
    "page.transfer.title": "YAKIT TRANSFER TULUMBASI",
    "page.transfer.description": "Referans gemi regresyonu ve tulumba kapasitesi tahmini",
    "page.discharge.title": "TULUMBA BASMA YÜK KAYBI",
    "page.discharge.description": "Basma hattı hidrolik kaybı ve sistem yüksekliği",
    "page.suction.title": "EMME HATTI ENPY",
    "page.suction.description": "Emme hattı hidrolik kaybı ve mevcut ENPY",
    "project.projects": "PROJELER",
    "project.active": "AKTİF PROJE",
    "project.none_active": "Aktif proje yok",
    "project.name": "Proje Adı",
    "project.description": "Açıklama",
    "project.notes": "Notlar",
    "project.created": "Oluşturulma",
    "project.modified": "Değiştirilme",
    "action.new": "Yeni",
    "action.open": "Aç",
    "action.save": "Kaydet",
    "action.delete": "Sil",
    "action.refresh": "Yenile",
    "action.save_as": "Farklı Kaydet",
    "action.use_recommended_pipe": "Önerilen Boruyu Kullan",
    "calculation.calculate": "Hesapla",
    "calculation.calculate_diameter": "Çapı Hesapla",
    "calculation.calculate_wall_thickness": "Et Kalınlığını Hesapla",
    "common.clear": "Temizle",
    "common.add": "Ekle",
    "common.edit": "Düzenle",
    "common.delete": "Sil",
    "common.close": "Kapat",
    "common.cancel": "İptal",
    "common.save": "Kaydet",
    "common.show_formula": "Formülü Göster",
    "common.hide_formula": "Formülü Gizle",
    "common.inputs": "GİRDİLER",
    "common.calculations": "HESAPLAMALAR",
    "common.results": "SONUÇLAR",
    "formula.reference": "Mühendislik Formül Referansı",
    "formula.view_title": "Formula View 2.0 — Hesap Açıklaması",
    "formula.formula": "FORMÜL",
    "formula.variables": "DEĞİŞKENLER",
    "formula.current_substitution": "MEVCUT DEĞERLERİN YERİNE KONMASI",
    "formula.result": "SONUÇ",
    "formula.note": "NOT",
    "formula.stage.pipe_diameter": "1. BORU ÇAPI",
    "formula.stage.allowable_stress": "2. MÜSAADE EDİLEN GERİLME",
    "formula.stage.base_wall_thickness": "3. TEMEL ET KALINLIĞI",
    "formula.stage.bend_allowance": "4. BÜKME İLAVESİ",
    "formula.stage.required_wall_thickness": "5. GEREKLİ ET KALINLIĞI",
    "formula.stage.pipe_size_recommendation": "BORU ÖLÇÜSÜ ÖNERİSİ",
    "formula.stage.regression_model": "1. DOĞRUSAL REGRESYON MODELİ",
    "formula.stage.predicted_pump_capacity": "2. ÖNGÖRÜLEN TULUMBA KAPASİTESİ",
    "formula.stage.emptying_time": "3. BOŞALTMA SÜRESİ",
    "formula.stage.fuel_conversion": "YAKIT HACMİ DÖNÜŞÜMÜ",
    "formula.stage.required_capacity_12h": "12 SAAT GEREKLİ KAPASİTE",
    "formula.stage.suction_hydraulics": "1. EMME HATTI HİDROLİĞİ",
    "formula.stage.enpy_available": "2. ENPY / NPSH MEVCUT",
    "formula.model_information": "MODEL BİLGİLERİ",
    "formula.mathematical_constant": "Matematiksel sabit",
    "formula.approved_ysh_moody_result": "Moody hesaplama sonucu",
    "formula.total_local_loss_coefficient": "Toplam Yerel Kayıp Katsayısı",
    "formula.standard_gravity": "Standart yerçekimi",
    "formula.regression_slope": "Regresyon Eğimi",
    "formula.regression_intercept": "Regresyon Kesişimi",
    "formula.regression_slope_unit": "m³/h / m³",
    "formula.regression_model_note": "m ve b, referans gemilerden elde edilen yetkili doğrusal regresyon modelinden gelir. R², kapasite denkleminin bir parçası değil, model kalitesi bilgisidir.",
    "formula.pipe_size_recommendation_note": "Mevcut Boru Ölçüleri Kütüphanesinden ilk uygun farklı anma DN değeri seçilir.",
    "formula.weld_factor_reference_note": 'Kaynak faktörü v, hesapta kullanılan girdidir; üretim kaynağı doğrulaması gereklidir.',
    "formula.bend_radius_convention_note": "D243 ürün yaklaşımında D, boru dış çapı da olarak alınır; 3D varsayılanı Türk Loydu zorunluluğu değildir.",
    "pipe.bend_radius_convention": "D243'te D, boru dış çapı da olarak alınır.",
    "pipe.bend_mode.D1": "1D",
    "pipe.bend_mode.D1_5": "1.5D",
    "pipe.bend_ratio": "R/D = {ratio}",
    "pipe.nominal_secondary_source": "Kaynak: üretici kataloğu (EEMUA 234/1); standardın kendisi doğrulanmadı. Belirtilen et kalınlığıdır; boru toleransı uygulanmadı.",
    "pipe.bend_ratio_tight": "R, 1D değerinin altında; olağandışı sıkı bükme. Üreticiyle doğrulayın.",
    "pipe.bend_mode.D2": "2D",
    "pipe.bend_mode.D3": "3D",
    "pipe.bend_mode.D5": "5D",
    "pipe.bend_mode.D10": "10D",
    "pipe.bend_mode.MANUAL": "Manuel",
    "formula.safety_factor_reference_note": 'Emniyet katsayısı B, kullanılan kullanıcı girdisidir. Eski A/B referans notları için kaynak doğrulaması gereklidir.',
    "formula.stage.pipe_diameter": "1. BORU ÇAPI",
    "formula.stage.allowable_stress": "2. MÜSAADE EDİLEN GERİLME",
    "formula.stage.base_wall_thickness": "3. TEMEL ET KALINLIĞI",
    "formula.stage.bend_allowance": "4. BÜKME İLAVESİ",
    "formula.stage.required_wall_thickness": "5. GEREKLİ ET KALINLIĞI",
    "formula.stage.pipe_size_recommendation": "BORU ÖLÇÜSÜ ÖNERİSİ",
    "formula.stage.regression_model": "1. DOĞRUSAL REGRESYON MODELİ",
    "formula.stage.predicted_pump_capacity": "2. TAHMİNİ TULUMBA KAPASİTESİ",
    "formula.stage.emptying_time": "3. BOŞALTMA SÜRESİ",
    "formula.stage.flow_and_friction": "1. AKIŞ VE SÜRTÜNME",
    "formula.stage.hydraulic_losses": "2. HİDROLİK KAYIPLAR",
    "formula.stage.system_manometric_head": "3. TOPLAM BASMA YÜKSEKLİĞİ",
    "formula.stage.suction_hydraulics": "1. EMME HATTI HİDROLİĞİ",
    "formula.stage.available_npsh": "2. MEVCUT ENPY",
    "field.project_name": "Proje Adı",
    "field.pipe_length": "Boru Uzunluğu",
    "field.design_pressure": "Dizayn Basıncı",
    "field.yield_strength": "Akma Dayanımı Rp0,2",
    "field.safety_factor": "Emniyet Katsayısı",
    "field.circuit": "Devre",
    "field.line_role": "Hat Görevi",
    "field.system_fluid": "Sistem / Akışkan",
    "field.circuit_code": "Kod",
    "field.default_corrosion_allowance": "Varsayılan Korozyon Artımı",
    "field.bend_radius_value": "R",
    "field.bend_type": "Bükme tipi",
    "field.fuel_capacity": "Yakıt Kapasitesi",
    "field.fuel_capacity_mass": "Yakıt Kütlesi [ton]",
    "field.capacity_input_mode": "Yakıt Kapasitesi Giriş Türü",
    "field.pump_capacity": "Tulumba Kapasitesi",
    "section.pipe_diameter_inputs": "BORU ÇAPI GİRDİLERİ",
    "pipe.stage.diameter": "BÖLÜM 1 · BORU ÇAPI VE DN ÖNERİSİ",
    "pipe.stage.wall": "BÖLÜM 2 · MİNİMUM ET KALINLIĞI",
    "section.wall_thickness_inputs": "ET KALINLIĞI GİRDİLERİ",
    "pipe.group.material_pipe": "MALZEME VE BORU",
    "pipe.group.design_conditions": "DİZAYN KOŞULLARI",
    "pipe.group.allowances_bend": "İLAVELER / BÜKÜM",
    "section.reference_ships": "REFERANS GEMİLER",
    "section.reference_vessels": "REFERANS GEMİ VERİLERİ",
    "section.new_ship_estimate": "YENİ GEMİ TAHMİNİ",
    "section.new_vessel": "YENİ GEMİ / GİRDİ",
    "section.regression_chart": "REGRESYON GRAFİĞİ",
    "transfer.entered_fuel_mass": "Girilen Yakıt Kütlesi",
    "section.regression_model": "REGRESYON MODELİ",
    "section.regression_summary": "REGRESYON ÖZETİ",
    "section.estimate_results": "TAHMİN SONUÇLARI",
    "section.pipe_flow": "BORU / AKIŞ",
    "section.hydraulic_inputs": "HİDROLİK GİRDİLER",
    "section.calculation_results": "HESAPLAMA SONUÇLARI",
    "section.local_losses": "LOKAL KAYIPLAR",
    "section.roughness": "PÜRÜZLÜLÜK",
    "section.suction_hydraulics": "EMME HATTI HİDROLİĞİ",
    "section.suction_inputs": "EMME HATTI GİRDİLERİ",
    "section.suction_results": "EMME SONUÇLARI",
    "section.enpy_calculation": "ENPY / NPSH HESABI",
    "section.enpy_inputs": "ENPY GİRDİLERİ",
    "result.recommended_nominal_size": "Önerilen Anma Çapı",
    "result.default_corrosion_allowance": "Varsayılan c",
    "result.used_corrosion_allowance": "Kullanılan c",
    "result.estimated_pump_capacity": "Tahmini Tulumba Kapasitesi",
    "result.estimated_emptying_time": "Tahmini Boşaltma Süresi",
    "result.predicted_pump_capacity": "Öngörülen Tulumba Kapasitesi",
    "result.full_tank_discharge_time": "Tam Depo Boşaltma Süresi",
    "result.converted_fuel_volume": "Dönüştürülmüş Yakıt Hacmi",
    "result.required_capacity_12h": "Tankın 12 saatte boşaltılması için gerekli tulumba kapasitesi",
    "result.suction_pressure_head": "Emiş Basınç Yükü",
    "result.vapour_pressure_head": "Buharlaşma Basınç Yükü",
    "section.calculation_details": "Hesap Ayrıntıları",
    "chart.fuel_capacity": "Yakıt Kapasitesi (m³)",
    "chart.pump_capacity": "Tulumba Kapasitesi (m³/h)",
    "chart.reference_ships": "Referans Gemiler",
    "chart.linear_regression": "Doğrusal Regresyon",
    "chart.new_ship_prediction": "Yeni Gemi Tahmini",
    "validation.required": "{field_name} gereklidir.",
    "validation.valid_number": "{field_name} geçerli bir sayı olmalıdır.",
    "validation.capacity_input_mode_invalid": "Yakıt kapasitesi giriş türü geçersizdir.",
    "validation.zero_or_greater": "{field_name} sıfır veya daha büyük olmalıdır.",
    "validation.whole_number": "{field_name} sıfır veya daha büyük bir tam sayı olmalıdır.",
    "validation.selection_required": "{field_name} seçin.",
    "validation.greater_than_zero": "{field_name} sıfırdan büyük olmalıdır.",
    "validation.material_required": "Malzeme Kütüphanesi pürüzlülüğünü kullanmak için bir malzeme seçin.",
    "validation.material_roughness_missing": "Seçili malzemede pürüzlülük değeri yok.",
    "validation.material_yield_missing": "Seçili malzemede Rp0.2 / akma dayanımı değeri yok.",
    "validation.suction_loss_required": "ENPY hesabından önce Emme Hattı Yük Kaybını hesaplayın.",
    "validation.insufficient_reference_ships": "Regresyon modelini hesaplamak için en az iki referans gemi gereklidir.",
    "validation.invalid_reference_ship_data": "Referans gemi kapasiteleri sonlu ve sıfırdan büyük olmalıdır.",
    "validation.identical_reference_capacities": "Referans yakıt kapasitelerinin tümü aynı olmamalıdır.",
    "validation.non_positive_predicted_pump_capacity": "Tahmini tulumba kapasitesi sıfırdan büyük olmalıdır.",
    "validation.estimate_extrapolation": "Tahmin, referans aralığının dışında ekstrapolasyon kullanıyor.",
    "validation.unexpected_error": "Beklenmeyen bir hata oluştu. Ayrıntılar için uygulama günlüğüne bakın.",
    "common.discard": "Değişiklikleri At",
    "validation.friction_factor_unavailable": "Verilen hidrolik girdilerden sürtünme faktörü hesaplanamadı.",
    "validation.transitional_flow_regime": "Geçiş akış rejimi; sürtünme faktörü enterpolasyonla hesaplandı.",
    "validation.excel_local_loss_unresolved": "Excel yerel kayıp değeri hâlâ çözülmemiştir; D⁵ yerel-kayıp formülü kullanılmaz.",
    "validation.suction_loss_required_for_enpy": "ENPY hesabından önce Emme Hattı Yük Kaybını hesaplayın.",
    "validation.unsupported_pressure_unit": "Desteklenen bir basınç birimi seçin.",
    "validation.duplicate_ship_name": "Bu ada sahip bir referans gemi zaten var.",
    "validation.project_selection_required": "Kaydetmeden önce bir proje oluşturun veya açın.",
    "validation.project_not_found": "Seçili proje bulunamadı.",
    "validation.project_duplicate_name": "Bu ada sahip bir proje zaten var.",
    "validation.project_state_unsupported": "Bu proje durumu desteklenmeyen bir D243 sürümüyle kaydedildi.",
    "transfer.status.model_ready": "Adet: {reference_count} | Eğim: {slope} | Kesişim: {intercept} | R²: {r_squared} | Aralık: {minimum_capacity}–{maximum_capacity} m³ | Q_pump = a × Yakıt Kapasitesi + b",
    "transfer.status.estimate_ready": "Adet: {reference_count} | Eğim: {slope} | Kesişim: {intercept} | R²: {r_squared} | Tahmini Tulumba Kapasitesi: {predicted_capacity} m³/h | Tahmini Boşaltma Süresi: {emptying_time} h",
    "transfer.formula.model_unavailable": "Yetkili regresyon modeli en az iki geçerli referans gemiyle oluşturulduktan sonra kullanılabilir.",
    "chart.insufficient_reference_ships": "Regresyon grafiğini görüntülemek için en az iki referans gemi gereklidir.",
    "chart.model_unavailable": "Regresyon Modeli: kullanılamıyor",
    "chart.model_summary": "m (Eğim): {slope}  |  b (Kesişim): {intercept}  |  R²: {r_squared}\nQpump = m × Vfuel + b",
    "message.ready": "Hazır",
    "message.no_current_calculation": "Geçerli hesaplama yok.",
    "message.no_current_wall_calculation": "Geçerli et kalınlığı hesabı yok.",
    "message.no_current_estimate": "Geçerli tahmin yok.",
    "message.references_required": "En az iki referans gemi ekleyin.",
    "message.no_suitable_dn": "Mevcut Boru Ölçüleri Kütüphanesinde uygun DN bulunamadı.",
    "pipe.warning.no_suitable_dn": "Mevcut Boru Ölçüleri Kütüphanesinde uygun DN bulunamadı.",
    "pipe.warning.pipe_size_library_empty": "Boru ölçüleri kütüphanesi boş; çap değerlerini manuel girin.",
    "pipe.warning.selected_standard_empty": "Seçili boru standardı için boru ölçüsü bulunamadı.",
    "pipe.standard.no_available": "Kullanılabilir boru standardı bulunamadı.",
    "pipe.standard.no_geometry": "Seçili boru standardında boru ölçüsü bulunamadı.",
    "pipe.warning.recommendation_unavailable": "DN önerisi kullanılamıyor.",
    "message.available_after_calculation": "Hesaplamadan sonra kullanılabilir.",
    "message.available_after_wall_thickness_calculation": "Et kalınlığı hesabından sonra kullanılabilir.",
    "message.available_after_suction_calculation": "Emme hattı yük kaybı hesabından sonra kullanılabilir.",
    "message.available_after_enpy_calculation": "ENPY hesabından sonra kullanılabilir.",
    "message.material_source": "Malzeme Kütüphanesi",
    "message.manual_source": "Manuel",
    "message.select": "Seçiniz",
    "warning.title.engineering": "Mühendislik Uyarısı",
    "warning.title.critical": "Kritik Mühendislik Uyarısı",
    "warning.velocity.message": "Akış hızı, {fluid} {role} hatları için kullanılan referans aralığın {relation}.",
    "warning.relation.below": "altındadır",
    "warning.relation.above": "üzerindedir",
    "warning.calculated": "Hesaplanan",
    "warning.reference_range": "Referans aralık",
    "warning.source": "Kaynak",
    "transfer.capacity_mode.volume": "Hacim [m³]",
    "transfer.capacity_mode.mass": "Kütle [ton]",
    "transfer.conversion_basis": "D243 dönüşüm katsayısı: 0,83 t/m³",
    "transfer.q12_note": "Q12, 12 saatte boşaltma için matematiksel ortalama kapasitedir; regresyon tahmini değildir.",
    "field.material": "Malzeme",
    "field.roughness_source": "Pürüzlülük Kaynağı",
    "field.rp_source": "Rp0,2 Kaynağı",
    "field.search_references": "Referanslarda ara:",
    "field.ship_name": "Gemi Adı",
    "field.component": "Bileşen",
    "field.quantity": "Yerel Kayıp Adedi",
    "field.source": "Kaynak",
    "table.component": "Eleman",
    "table.quantity": "Adet",
    "table.quantity_times_k": "Adet × K",
    "action.clear_all": "Tümünü Temizle",
    "action.calculate_enpy": "ENPY Hesapla",
    "dialog.error": "Hata",
    "dialog.local_loss_item": "Yerel Kayıp Elemanı",
    "dialog.pump_reference": "Pompa Referansı",
    "dialog.save_project_as": "Projeyi Farklı Kaydet",
    "dialog.unsaved_changes": "Kaydedilmemiş Değişiklikler",
    "confirm.unsaved_changes": "Devam etmeden önce değişiklikler kaydedilsin mi?\nEvet: Kaydet   Hayır: Değişiklikleri At   İptal: Kal",
    "message.no_projects_available": "Kaydedilmiş proje bulunamadı.",
    "message.select_project_to_open": "Açmak için kaydedilmiş bir proje seçin.",
    "message.project_closed": "Proje kapatıldı",
    "message.project_saved": "Proje başarıyla kaydedildi",
    "message.project_deleted": "Proje başarıyla silindi",
    "message.project_created": "Proje başarıyla oluşturuldu",
    "message.project_opened": "Proje başarıyla açıldı",
    "dialog.warning": "Uyarı",
    "dialog.information": "Bilgi",
    "dialog.confirm_delete": "Silmeyi Onayla",
    "dialog.delete_project": "Projeyi Sil",
    "dialog.delete_local_loss": "Yerel Kaybı Sil",
    "dialog.clear_local_losses": "Yerel Kayıpları Temizle",
    "dialog.delete_pump_reference": "Tulumba Referansını Sil",
    "dialog.delete_library_record": "Kütüphane Kaydını Sil",
    "confirm.delete_project": "Seçili projeyi silmek istediğinize emin misiniz?",
    "confirm.delete_local_loss": "Seçili elemanı silmek istiyor musunuz?",
    "confirm.clear_local_losses": "Tüm yerel kayıp elemanlarını temizlemek istiyor musunuz?",
    "confirm.delete_pump_reference": "Seçili referansı silmek istiyor musunuz?",
    "result.flow_regime": "Akış Rejimi",
    "result.local_loss_coefficient": "Toplam K",
    "library.search": "Ara:",
    "library.no_records": "Kayıt bulunamadı.",
    "library.record_count": "kayıt",
    "library.materials": "Malzeme Kütüphanesi",
    "library.pipe_sizes": "Boru Ölçüleri Kütüphanesi",
    "library.constants": "Mühendislik Sabitleri",
    "library.corrosion_allowance_circuits": "Devre / Korozyon Artımı Kütüphanesi",
    "library.name": "Ad",
    "library.designation": "Tanım",
    "library.standard": "Standart",
    "library.average_roughness": "Ortalama Pürüzlülük",
    "library.not_verified": "Doğrulanmadı",
    "library.value": "Değer",
    "library.unit": "Birim",
    "library.active": "Aktif",
    "library.engineering_constant": "Mühendislik Sabiti",
    "library.description.pipe_sizes": "Anma çapı seçimi için kullanılan yerel standart boru ölçüleri.",
    "library.description.materials": "Hesaplamalarda kullanılan yerel malzeme özellikleri.",
    "library.description.constants": "Hesaplama motorunda kullanılan onaylı sabitler.",
    "constant.design_pressure": "Tasarım Basıncı",
    "constant.display_decimal_places": "Ondalık Basamak Sayısı",
    "constant.safety_factor": "Emniyet Katsayısı",
    "field.dn": "DN",
    "field.inch_equivalent": "İnç Karşılığı",
    "field.standard": "Standart",
    "field.pipe_standard": "Boru Standardı",
    "field.material_name": "Ad",
    "field.designation": "Tanım",
    "field.yield_strength_rp02": "Akma Dayanımı Rp0,2",
    "field.average_roughness": "Ortalama Pürüzlülük",
    "field.constant_key": "Mühendislik Sabiti",
    "field.constant_display_name": "Mühendislik Sabiti",
    "field.constant_value": "Değer",
    "dialog.library_record_add": "Kütüphane Kaydı Ekle",
    "dialog.library_record_edit": "Kütüphane Kaydını Düzenle",
    "dialog.about_ysh": "D243 Hakkında",
    "message.about_ysh": "D243 Boru ve Tulumba Boyutlandırma Programı\nÇevrimdışı Windows masaüstü uygulaması.",
    "suction.pressure_note": "PE ve Pb mutlak basınç olmalıdır. Pozitif HEgeo, tulumbanın sıvı seviyesinin üzerinde olduğunu ifade eder.",
    "confirm.delete_library_record": "'{label}' kaydı silinsin mi?",
    "validation.pipe_size_duplicate": "Bu boyutlar ve standartla bir boru ölçüsü zaten var.",
    "validation.pipe_size_not_found": "Seçili boru ölçüsü bulunamadı.",
    "validation.pipe_size_invalid_geometry": "İç çap, dış çaptan et kalınlığının iki katı çıkarılarak elde edilmelidir.",
    "validation.pipe_standard_required": "Bir boru standardı gereklidir.",
    "validation.pipe_standard_not_found": "Seçili boru standardı bulunamadı.",
    "validation.pipe_standard_duplicate": "Bu kodla bir boru standardı zaten var.",
    "validation.circuit_not_found": "Seçili devre bulunamadı veya etkin değil.",
    "validation.circuit_duplicate": "Bu kodla bir devre zaten var.",
    "validation.material_duplicate": "Bu tanıma sahip bir malzeme zaten var.",
    "validation.material_not_found": "Seçili malzeme bulunamadı.",
    "validation.material_property_missing": "Gerekli bir malzeme özelliği eksik.",
    "validation.constant_duplicate": "Bu anahtara sahip bir mühendislik sabiti zaten var.",
    "validation.constant_not_found": "Seçili mühendislik sabiti bulunamadı.",
    "validation.constant_value_invalid": "Değer 0 ile 12 arasında bir tam sayı olmalıdır.",
}


# Shared engineering terms also serve future report-facing consumers.

MESSAGES.update(terminology_messages("tr"))

MESSAGES.update({
    "formula.suction_enpy_note": (
        "PE ve Pb mutlak basınç olmalıdır. Pozitif HEgeo, tulumbanın sıvı seviyesinin "
        "üzerinde olduğunu gösterir. " + MESSAGES["field.npsh_required"]
        + " girildiğinde " + MESSAGES["result.npsh_margin"] + " gösterilir."
    ),
    "discharge.status.result_ready": (
        MESSAGES["result.pipe_friction_loss"] + " hf: {pipe_loss} m | "
        + MESSAGES["result.local_loss"] + " hL: {local_loss} m | "
        + MESSAGES["result.total_hydraulic_loss"] + " hhat: {total_loss} m | "
        + MESSAGES["result.system_manometric_head"] + " Hs: {system_head} m"
    ),
    "validation.negative_available_npsh": MESSAGES["result.available_npsh"] + " negatiftir.",
    "validation.npsh_below_required": MESSAGES["result.available_npsh"] + ", "
        + MESSAGES["field.npsh_required"] + " değerinin altındadır.",
    "warning.npsh.message": MESSAGES["result.available_npsh"] + ", "
        + MESSAGES["field.npsh_required"] + " değerini karşılamamaktadır.",
})


# Phase 8 discharge pipe source controls; stable keys, localized presentation.
MESSAGES.update({
    "discharge.pipe.section": 'Boru Kaynağı',
    "discharge.pipe.manual": 'Manuel değer gir',
    "discharge.pipe.linked": 'Boru Tasarımı sonucunu kullan',
    "discharge.pipe.link": 'Seçili kaynağa bağla',
    "discharge.pipe.publish": 'Kaynak oluştur / yenile',
    "discharge.pipe.update": 'Güncelle',
    "discharge.pipe.keep": 'Mevcut değeri koru',
    "discharge.pipe.kept": 'Mevcut değerler korundu',
    "discharge.pipe.revision": 'Revizyon',
    "discharge.pipe.help": 'Boru Tasarımı girdilerini tamamlayın, kaynağı açıkça oluşturun veya yenileyin; ardından seçip bağlayın. Basma hesabı yalnızca Hesapla ile çalışır.',
    "discharge.pipe.select_source": 'Önce kullanılacak Boru Tasarımı kaynağını seçin.',
    "discharge.pipe.unavailable": 'Seçili kaynakta uygulanabilir bir boru bulunamadı.',
    "discharge.pipe.provisional": 'Kaynak mühendislik kural doğrulaması tamamlanmamıştır.',
    "discharge.pipe.status.MANUAL": 'Manuel',
    "discharge.pipe.status.LINKED_SYNCED": 'Bağlı · Güncel',
    "discharge.pipe.status.LINKED_STALE": 'Bağlı · Boru Tasarımı sonucu değişti',
    "discharge.pipe.status.LINKED_SOURCE_MISSING": 'Bağlı Boru Tasarımı sonucu bulunamadı',
    "discharge.pipe.status.LINKED_SOURCE_DIFFERENT": 'Bağlı kaynak kimliği farklı',
    "discharge.pipe.status.LINKED_SOURCE_UNAVAILABLE": 'Bağlı kaynakta uygulanabilir boru bulunamadı',
})

# Phase 9 automatic discovery; no technical registry steps in normal UI.
MESSAGES.update({
    "discharge.pipe.help": 'Boru Tasarımı hesabını tamamlayın. Kullanılabilir sonuçlar otomatik listelenir; kullanmak için Boru Tasarımı modunu seçin.',
    "discharge.pipe.no_available": 'Henüz kullanılabilir Boru Tasarımı sonucu yok.',
    "discharge.pipe.select_source": 'Kullanılacak Boru Tasarımı sonucunu seçin.',
})

# Phase 10: real sizing and reference estimation are distinct engineering concepts.
MESSAGES.update({
    'transfer.mode.DESIGN': 'Tasarım Kapasitesi',
    'transfer.mode.EMPIRICAL': 'Ampirik Kapasite Tahmini',
    'transfer.mode.help.DESIGN': 'Transfer hacmi ve hedef süreye göre gerekli kapasite. Varsayılan tasarım marjı uygulanmaz.',
    'transfer.mode.help.EMPIRICAL': 'Referans gemi verilerine göre tahmini kapasite; tasarım gereksinimi, klas onayı veya üretici seçimi değildir.',
    'transfer.design.inputs': 'Tasarım Girdileri',
    'transfer.design.results': 'Tasarım Sonuçları',
    'transfer.design.volume': 'Transfer hacmi Vtransfer (m³)',
    'transfer.design.target_time': 'Hedef transfer süresi tdef (h)',
    'transfer.design.pump_capacity': 'Seçili tulumba kapasitesi Qtulumba (m³/h, isteğe bağlı)',
    'transfer.design.required_flow': 'Gerekli transfer kapasitesi Qgerekli',
    'transfer.design.transfer_time': 'Transfer süresi ttransfer',
    'transfer.design.status.NO_SELECTED_PUMP': 'Gerekli kapasite hesaplandı; gerçek tulumba kapasitesi girilmedi.',
    'transfer.design.status.ADEQUATE': 'Girilen tulumba kapasitesi gerekli kapasiteyi karşılıyor.',
    'transfer.design.status.PUMP_CAPACITY_BELOW_REQUIRED': 'Girilen tulumba kapasitesi gerekli kapasitenin altında.',
    'page.transfer.description': 'Tasarım kapasitesi hesabı ve ayrı ampirik kapasite tahmini',
    'section.new_vessel': 'AMPİRİK TAHMİN / GEMİ GİRDİSİ',
    'section.estimate_results': 'AMPİRİK TAHMİN SONUÇLARI',
    'result.required_capacity_12h': '12 saatlik karşılaştırma kapasitesi Q12',
    'transfer.q12_note': 'Q12 yalnızca 12 saatlik matematiksel karşılaştırmadır; regresyon tahmini değildir ve zorunlu hedef süre veya klas şartı oluşturmaz.',
    'formula.regression_model_note': 'Model, kayıtlı referans gemi verilerinden türetilen ampirik tahmindir; Türk Loydu formülü veya zorunlu tasarım kapasitesi değildir.',
})

# Formula View 2.0 display-only vocabulary.
MESSAGES["formula2.overridden"] = "Değiştirildi"
MESSAGES["formula2.reference_data"] = "Regresyonda kullanılan referans gemiler"
MESSAGES.update(
{'formula2.formula': 'Formül',
 'formula2.variables': 'Değişkenler',
 'formula2.used_values': 'Kullanılan Katsayılar / Değerler',
 'formula2.reason': 'Bu değer neden seçildi?',
 'formula2.source': 'Kaynak',
 'formula2.substitution': 'Yerine Koyma',
 'formula2.result': 'Sonuç',
 'formula2.check': 'Uygunluk Kontrolü',
 'formula2.symbol': 'Sembol',
 'formula2.description': 'Açıklama',
 'formula2.value': 'Değer',
 'formula2.unit': 'Birim',
 'formula2.used': 'Kullanılan değer',
 'formula2.recommended': 'Önerilen değer',
 'formula2.source_type': 'Kaynak türü',
 'formula2.override': 'Değer politikası',
 'formula2.override_reason': 'Değiştirme gerekçesi',
 'formula2.technical_details': 'Teknik kaynak ayrıntıları',
 'formula2.details': 'Ayrıntıları aç / kapat',
 'formula2.f_equation': 'Laminer: f = 64/Re; geçiş: mevcut harmanlama; türbülanslı: Colebrook',
 'formula2.standard_selection': 'Seçilen standarttaki uygun boru kaydı',
 'formula2.configured_stress': 'Uygulanan yapılandırılmış gerilme kuralı',
 'formula2.configured_rule': 'Uygulanan yapılandırılmış kural',
 'formula2.required_wall': 's = max(s0 + c + b + uygulanan tolerans, yapılandırılmış minimum)',
 'formula2.tolerance': 'Uygulanan imalat ilavesi',
 'formula2.minimum': 'Yapılandırılmış minimum et',
 'formula2.npsh_check': 'Mevcut ENPY, girilen NPSHr ile karşılaştırılır; ek marj uygulanmaz.',
 'formula2.capacity_check': 'Seçilen tulumba kapasitesi ≥ gerekli debi',
 'formula2.velocity_check': 'Gerçek hız ≤ tasarım hızı',
 'formula2.no_pump': 'Tulumba kapasitesi girilmedi',
 'formula2.r_squared': 'Belirlilik katsayısı',
 'formula2.classification.ENGINEERING_CALCULATION': 'Mühendislik Hesabı',
 'formula2.classification.TL_RULE_CALCULATION': 'TL Kural Hesabı',
 'formula2.classification.ENGINEERING_WITH_TL_CHECK': 'Mühendislik Hesabı + TL Kontrolü',
 'formula2.classification.D243_DESIGN_CRITERION': 'D243 Tasarım Kriteri',
 'formula2.classification.EMPIRICAL_REFERENCE_ESTIMATE': 'Ampirik / Referans Gemi Tahmini',
 'formula2.reason.USER_INPUT': 'Kullanıcı tarafından girildi',
 'formula2.reason.PIPE_STANDARD': 'Seçilen boru standardından alındı',
 'formula2.reason.LINKED_PIPE_SELECTION': 'Boru Tasarımı sonucundan aktarıldı',
 'formula2.reason.D243_CRITERION': 'D243 tasarım kriteri',
 'formula2.reason.MATERIAL_LIBRARY': 'Malzeme kütüphanesinden alındı',
 'formula2.reason.REFERENCE_VESSEL_DATA': 'Referans gemi verilerinden türetildi',
 'formula2.reason.CALCULATED': 'Hesaplama sonucu elde edildi',
 'formula2.reason.CONFIGURED': 'Yapılandırılmış değer',
 'formula2.check.PASS': 'Yeterli',
 'formula2.check.WARNING': 'Uyarı',
 'formula2.check.FAIL': 'Yetersiz',
 'formula2.check.NOT_APPLICABLE': 'Uygulanamaz',
 'formula2.check.NOT_CONFIGURED': 'Kural yapılandırılmadı',
 'formula2.override.LOCKED': 'Kilitli',
 'formula2.override.SUGGESTED': 'Önerilen / değiştirilebilir',
 'formula2.override.USER_INPUT': 'Kullanıcı girdisi',
 'formula2.verification_status.VERIFIED': 'Doğrulandı',
 'formula2.verification_status.PARTIALLY_VERIFIED': 'Kısmen doğrulandı',
 'formula2.verification_status.USER_SUPPLIED': 'Kullanıcı tarafından sağlandı',
 'formula2.verification_status.UNVERIFIED': 'Doğrulanmadı',
 'formula2.verification_status.DEPRECATED': 'Kullanım dışı',
 'formula2.source.source_type': 'Kaynak türü',
 'formula2.source.source_organization': 'Kurum',
 'formula2.source.document': 'Doküman',
 'formula2.source.part': 'Kısım',
 'formula2.source.section': 'Bölüm',
 'formula2.source.article': 'Madde',
 'formula2.source.table': 'Tablo',
 'formula2.source.formula': 'Formül',
 'formula2.source.revision': 'Revizyon',
 'formula2.source.effective_date': 'Yürürlük tarihi',
 'formula2.source.verification_date': 'Doğrulama tarihi',
 'formula2.source.verification_status': 'Doğrulama durumu',
 'formula2.source.notes': 'Notlar',
 'formula2.source_type.USER_INPUT': 'Kullanıcı',
 'formula2.source_type.PROJECT_CRITERION': 'Proje kriteri',
 'formula2.source_type.D243_CRITERION': 'D243 kriteri',
 'formula2.source_type.TL_RULE': 'TL kuralı',
 'formula2.source_type.MATERIAL_STANDARD': 'Malzeme standardı',
 'formula2.source_type.PIPE_STANDARD': 'Boru standardı',
 'formula2.source_type.FLUID_LIBRARY': 'Akışkan kütüphanesi',
 'formula2.source_type.ENGINEERING_REFERENCE': 'Mühendislik referansı',
 'formula2.source_type.MANUFACTURER_DATA': 'Üretici verisi',
 'formula2.source_type.CALCULATED': 'D243 Hesabı',
 'formula2.source_type.REFERENCE_VESSEL_DATA': 'Referans gemi verisi',
 'engineering.L': 'Boru uzunluğu',
 'engineering.Ktotal': 'Toplam lokal kayıp katsayısı',
 'engineering.g': 'Yerçekimi ivmesi',
 'engineering.Rp0.2': 'Akma dayanımı',
 'engineering.B': 'Emniyet katsayısı',
 'engineering.Qgerekli': 'Gerekli transfer debisi',
 'engineering.ttransfer': 'Transfer süresi',
 'engineering.Qpump': 'Tahmini tulumba kapasitesi',
 'engineering.pc': 'Tasarım basıncı',
 'formula2.precomputed': 'Kaydedilmiş hesap sonucu'}
)

# Optional project context and application module scope.
MESSAGES.update(
{'context.title': 'Sistem Tanımı (isteğe bağlı)',
 'context.system': 'Sistem',
 'context.circuit': 'Devre',
 'context.fluid': 'Akışkan',
 'context.none.system': 'Sistem seçilmedi',
 'context.none.circuit': 'Devre seçilmedi (isteğe bağlı)',
 'context.none.fluid': 'Akışkan seçilmedi (isteğe bağlı)',
 'context.source_missing': 'Kaynak bulunamadı / kullanılamıyor',
 'context.inactive': 'Kaynak etkin değil',
 'context.invalid_circuit': 'Devre seçili sisteme ait değil',
 'context.invalid_selection': 'Geçerli bir bağlam seçin veya bulunamayan seçimi temizleyin.',
 'context.legacy': 'Sistem tanımsız: mevcut tüm modüller kullanılabilir.',
 'context.module.fuel_only': 'Bu modül Yakıt sistemi için kullanılabilir. Bu bir uygulama kapsamı '
                             'kararıdır.'}
)

# Read-first engineering libraries.
MESSAGES["library2.saved_refresh_required"] = "Kayıt kaydedildi; liste yenilenemedi. Yenile ile tekrar deneyin."
MESSAGES.update({"library2.yes": "Evet", "library2.no": "Hayır"})
MESSAGES.update(
{'library2.title': 'Mühendislik Veri Kütüphaneleri',
 'library2.search': 'Ara',
 'library2.all': 'Tümü',
 'library2.active': 'Aktif',
 'library2.inactive': 'Pasif',
 'library2.name': 'Kayıt',
 'library2.value': 'Değer',
 'library2.ownership': 'Kayıt sahipliği',
 'library2.new': 'Yeni',
 'library2.edit': 'Düzenle',
 'library2.save': 'Kaydet',
 'library2.cancel': 'İptal',
 'library2.refresh': 'Yenile',
 'library2.choose_parent': 'İlgili kaydı seçin (filtre)',
 'library2.read_first': 'Ayrıntıları görmek için bir kayıt seçin. Düzenleme açık bir işlemle '
                        'başlatılır.',
 'library2.protected': 'Fabrika/referans kaydı: bu alanda salt okunur.',
 'library2.source_details': 'Kaynak ayrıntılarını aç / kapat',
 'library2.missing_reference': 'Bulunamayan/eski başvuru:',
 'library2.edit_notice': 'Değerler yalnızca Kaydet ile yazılır. Tarihler: YYYY-MM-DD. Sayısal '
                         'hassasiyet korunur.',
 'library2.saved': 'Kayıt kaydedildi. Mevcut proje hesapları değiştirilmedi.',
 'library2.ownership.factory': 'Fabrika Kaydı',
 'library2.ownership.user': 'Kullanıcı Kaydı',
 'library2.ownership.reference': 'Korunan Referans Kaydı',
 'library2.ownership.application': 'Uygulama Varsayılanı (DB kaydı değil)',
 'library2.error.protected': 'Bu kayıt/alan salt okunur; fabrika ve referans verileri korunur.',
 'library2.error.missing': 'Kayıt artık bulunamıyor. Listeyi yenileyin.',
 'library2.error.duplicate': 'Aynı kod/ad veya benzersiz anahtar zaten mevcut.',
 'library2.error.reference': 'Geçerli, aktif bir ilgili kayıt seçin; devre seçili sisteme ait '
                             'olmalıdır.',
 'library2.error.validation': 'Zorunlu alanları, sayıları, birimleri, tarihleri ve tür seçimlerini '
                              'kontrol edin.',
 'library2.error.storage': 'Kütüphane okunamadı/kaydedilemedi. Formunuz korundu; yeniden deneyin.',
 'library2.error.finish_edit': 'Önce değişiklikleri kaydedin veya İptal ile vazgeçin.',
 'library2.group.systems': 'Sistemler ve Devreler',
 'library2.group.fluids': 'Akışkanlar',
 'library2.group.materials': 'Malzemeler',
 'library2.group.pipes': 'Boru Standartları ve Ölçüler',
 'library2.group.constants': 'Mühendislik Sabitleri / Kriterleri',
 'library2.group.corrosion': 'Korozyon Verileri',
 'library2.group.pumps': 'Pompa Referansları',
 'library2.group.sources': 'Kaynaklar ve Kural Setleri',
 'library2.category.systems': 'Sistemler',
 'library2.category.circuits': 'Devreler',
 'library2.category.fluids': 'Akışkanlar',
 'library2.category.fluid_properties': 'Akışkan Özellikleri',
 'library2.category.materials': 'Malzemeler',
 'library2.category.material_properties': 'Malzeme Özellikleri',
 'library2.category.pipe_standards': 'Boru Standartları',
 'library2.category.pipe_sizes': 'Boru Ölçüleri',
 'library2.category.pipe_standard_metadata': 'Boru Standardı Kaynak Bilgisi',
 'library2.category.pipe_size_metadata': 'Boru Ölçüsü Ek Bilgileri',
 'library2.category.constants': 'Mühendislik Sabitleri',
 'library2.category.constant_metadata': 'Sabit Kaynak / Bağlam Bilgisi',
 'library2.category.corrosion': 'Korozyon Verileri',
 'library2.category.corrosion_sources': 'Korozyon Kaynak Bağlantıları',
 'library2.category.pump_references': 'Referans Gemi / Pompa Verileri',
 'library2.category.sources': 'Kaynaklar',
 'library2.category.rule_sets': 'Kural Setleri',
 'library2.field.id': 'Kayıt Kimliği',
 'library2.field.code': 'Kod',
 'library2.field.name_tr': 'Türkçe Ad',
 'library2.field.name_en': 'İngilizce Ad',
 'library2.field.is_active': 'Aktif',
 'library2.field.is_factory': 'Fabrika Kaydı',
 'library2.field.is_system': 'Fabrika / Sistem Kaydı',
 'library2.field.system_id': 'Sistem',
 'library2.field.circuit_id': 'Devre',
 'library2.field.fluid_id': 'Akışkan',
 'library2.field.material_id': 'Malzeme',
 'library2.field.property_name': 'Özellik Türü',
 'library2.field.value': 'Değer',
 'library2.field.unit': 'Birim',
 'library2.field.reference_temperature_c': 'Referans Sıcaklığı (°C)',
 'library2.field.source_id': 'Kaynak',
 'library2.field.verification_status': 'Doğrulama Durumu',
 'library2.field.rule_set_id': 'Kural Seti',
 'library2.field.name': 'Ad',
 'library2.field.designation': 'Malzeme Tanımı',
 'library2.field.standard': 'Standart',
 'library2.field.yield_strength_mpa': 'Akma Dayanımı Rp0,2 (MPa)',
 'library2.field.roughness_mm': 'Mutlak Pürüzlülük (mm)',
 'library2.field.description': 'Açıklama',
 'library2.field.source': 'Kaynak Notu',
 'library2.field.key': 'Anahtar',
 'library2.field.display_name': 'Görünen Ad',
 'library2.field.constant_id': 'Mühendislik Sabiti',
 'library2.field.selection_reason': 'Seçim Gerekçesi',
 'library2.field.ship_name': 'Referans Gemi',
 'library2.field.fuel_capacity_m3': 'Yakıt Hacmi (m³)',
 'library2.field.pump_capacity_m3h': 'Referans Pompa Kapasitesi (m³/h)',
 'library2.field.organization': 'Kurum',
 'library2.field.revision': 'Revizyon',
 'library2.field.effective_date': 'Yürürlük Tarihi',
 'library2.field.created_at': 'Oluşturulma Zamanı',
 'library2.field.modified_at': 'Değiştirilme Zamanı',
 'library2.field.nominal_diameter': 'Nominal Çap (DN)',
 'library2.field.outside_diameter_mm': 'Boru Dış Çapı (mm)',
 'library2.field.inside_diameter_mm': 'Boru İç Çapı (mm)',
 'library2.field.wall_thickness_mm': 'Et Kalınlığı (mm)',
 'library2.field.standard_id': 'Boru Standardı',
 'library2.field.pipe_size_id': 'Boru Ölçüsü',
 'library2.field.standard_family': 'Boyut Standardı Ailesi',
 'library2.field.nps': 'NPS',
 'library2.field.schedule': 'Et kalınlığı serisi',
 'library2.field.manufacturing_tolerance': 'Kayıtlı İmalat Toleransı',
 'library2.field.tolerance_unit': 'Tolerans Birimi',
 'library2.field.corrosion_circuit_id': 'Korozyon Devresi',
 'library2.field.default_corrosion_allowance_mm': 'Korozyon Artımı (mm)'}
)

# Immutable calculation history.
MESSAGES.update(
{'history.title': 'Hesap Geçmişi',
 'history.date': 'Hesap Tarihi',
 'history.module': 'Modül',
 'history.stage': 'Hesap / Mod',
 'history.summary': 'Sonuç Özeti',
 'history.state': 'Kayıt',
 'history.readonly': 'Tarihsel hesap — salt okunurdur. Güncel girdileri değiştirmez.',
 'history.frozen': 'Bu hesapta kullanılan değerler ve kaynak bilgisi hesap anında dondurulmuştur.',
 'history.session': 'Proje seçilmedi: bu kayıtlar yalnızca bu oturumda saklanır; kalıcı proje '
                    'geçmişi değildir.',
 'history.latest': 'Modüldeki son kayıt',
 'history.historical': 'Tarihsel kayıt',
 'history.legacy': 'Eski kayıt',
 'history.incomplete': 'Eksik tarihsel veri: yalnızca eski kayıtta bulunan bilgiler gösterilir. '
                       'Güncel kütüphaneden tamamlanmaz.',
 'history.evidence': 'Bu hesapta kullanılan dondurulmuş veriler',
 'history.details': 'Ham verileri aç / kapat',
 'history.persistence_failed': 'Hesap başarılı; tarihsel kayıt saklanamadı. Güncel hesap sonucu '
                               'korunmuştur.',
 'history.invalid_record': 'Tarihsel kayıt okunamadı veya snapshot sürümü desteklenmiyor. Güncel '
                           'verilerle yeniden oluşturulmadı.',
 'history.unavailable': 'Tarihçe servisi bu oturumda kullanılamıyor.',
 'history.stage.diameter': 'Boru çapı',
 'history.stage.wall': 'Et kalınlığı',
 'history.stage.selection': 'Boru V2 seçimi',
 'history.stage.hydraulics': 'Hidrolik hesap',
 'history.stage.enpy': 'Emme + ENPY',
 'history.stage.design': 'Transfer tasarımı',
 'history.stage.empirical': 'Ampirik referans tahmini'}
)

MESSAGES.update({"pipe.bend_mode.NO_BEND": 'Bükme yok', "formula2.no_bend": 'b = 0 — Bükme yok; bükme ilavesi uygulanmaz'})


# Formula / Library corrective presentation; no engineering data changes.
MESSAGES.update({'formula2.asset_unverified': 'Hazır görsel denklemle uyuşmadığı için hesapta kullanılan denklem '
                              'gösteriliyor.',
 'library2.filters': 'Filtreler ▾',
 'library2.relationship': 'İlişkili kayıt',
 'library2.no_records': 'Bu görünümde kayıt yok. Arama ve filtreleri kontrol edin.',
 'library2.record_count': 'kayıt',
 'library2.editable': 'Düzenlenebilir',
 'library2.read_only': 'Salt okunur',
 'library2.section.basic': 'Temel bilgiler',
 'library2.section.engineering': 'Mühendislik verisi',
 'library2.section.ownership': 'Sahiplik / durum',
 'library2.section.verification': 'Doğrulama',
 'library2.section.relationships': 'İlişkiler',
 'library2.section.technical': 'Teknik ayrıntılar',
 'library2.section.source': 'Kaynak / açıklama',
 'pipe.source_notes': 'Emniyet katsayısı tablosu',
 'pipe.source_notes_title': 'Emniyet katsayısı tablosu',
 'pipe.source_notes_warning': 'Bu eski referans notlarının belge, sürüm ve tablo doğrulaması '
                              'yoktur. Doğrulanmış üretim kuralı değildir; hesap girdilerini '
                              'değiştirmez.'})

# Pipe semantic grouping presentation labels.
MESSAGES.update({
    'pipe.group.pipe_data': 'Boru / Tasarım Verileri',
    'pipe.group.strength': 'Malzeme / Dayanım',
    'pipe.group.safety': 'Emniyet / Gerilme',
    'pipe.group.corrosion': 'Korozyon Artımı',
    'pipe.group.bend': 'Bükme',
    'pipe.ab_source_required': 'TL A/B kaynak doğrulaması gerekli. Mevcut katsayılar doğrulanmış TL kuralı olarak sunulmaz.',
    'pipe.corrosion_source_note': 'Varsayılan: seçili devre. Kullanılan: bu hesaba ait c girdisi.',
    'pipe.no_bend_note': 'Bükme yok seçildiğinde b = 0.',
})

MESSAGES["pipe.wall_calculated"] = 'Et kalınlığı: {value} mm'

# Headless Fire Foam FormulaStep contracts; no visible Fire entry point.
MESSAGES.update({
    'fire.foam.area': 'Korunan alan',
    'fire.foam.density': 'Köpük çözeltisi uygulama yoğunluğu',
    'fire.foam.duration': 'Uygulama süresi',
    'fire.foam.fraction': 'Konsantrenin çözelti hacmine oranı',
    'fire.foam.solution_flow': 'Gerekli Köpük Çözeltisi Debisi',
    'fire.foam.concentrate_flow': 'Gerekli Köpük Konsantresi Debisi',
    'fire.foam.water_flow': 'Gerekli Su Debisi',
    'fire.foam.concentrate_volume': 'Gerekli Köpük Konsantresi Hacmi',
    'fire.foam.source.SOURCE_VERIFIED_CONTEXT_DEPENDENT': 'Kaynağın bu uygulamaya uygunluğu ayrıca doğrulanmalıdır.',
    'fire.foam.source.USER_PROJECT_ASSUMPTION': 'Kullanıcı/proje varsayımı kaydedildi.',
    'fire.foam.source.WORKBOOK_REFERENCE_ONLY': 'Değer yalnızca referans çalışma kitabına dayanıyor.',
    'fire.foam.source.SOURCE_REQUIRED': 'Girdi için kaynak doğrulaması gerekli.',
    'fire.foam.source.SOURCE_CONFLICT': 'Girdinin kaynakları arasında çözülmemiş çelişki var.',
    'fire.foam.source.SOURCE_IDENTIFIED_BUT_NOT_ACCESSIBLE': 'Tanımlanan kaynağın tam metnine erişilemedi.',
    'fire.foam.source.NOT_CONFIGURED': 'Girdinin kaynak bağlamı yapılandırılmamış.',
    'fire.foam.source.OUT_OF_SCOPE': 'Girdinin kaynak kapsamı bu uygulamayı karşılamıyor.',
})

# Calculation-page visual field captions; engineering keys remain unchanged.
MESSAGES.update({'transfer.design.volume.label': 'Transfer hacmi Vtransfer', 'transfer.design.target_time.label': 'Hedef transfer süresi tdef', 'transfer.design.pump_capacity.label': 'Seçili tulumba kapasitesi Qtulumba (isteğe bağlı)', 'field.npsh_required_optional': 'Gerekli ENPY NPSHr (isteğe bağlı)'})

# Formula View presentation chrome.
MESSAGES.update({'formula.view_title': 'Formül Görünümü', 'formula.visual.historical': 'Geçmiş Kayıt · Salt Okunur', 'formula.visual.previous': 'Önceki', 'formula.visual.next': 'Sonraki'})

# Engineering Library presentation chrome.
MESSAGES.update({'library.visual.title': 'Kütüphaneler', 'library.visual.subtitle': 'Mühendislik verileri ve referans kaynakları', 'library.visual.no_matches': 'Arama ve filtrelere uygun kayıt bulunamadı.', 'library.visual.edit_mode': 'Düzenleme Modu', 'library.visual.create_mode': 'Yeni Kayıt', 'library2.verification': 'Doğrulama'})

# Calculation History presentation chrome.
MESSAGES.update({'history.visual.subtitle': 'Kaydedilmiş mühendislik hesapları', 'history.visual.search': 'Geçmiş kayıtlarda ara', 'history.visual.all': 'Tüm modüller', 'history.visual.system': 'Sistem', 'history.visual.circuit': 'Devre', 'history.visual.fluid': 'Akışkan', 'history.visual.records': 'kayıt', 'history.visual.empty': 'Henüz kayıtlı hesap bulunmuyor.\nBir hesap kaydedildiğinde burada görüntülenir.', 'history.visual.no_results': 'Arama veya filtrelerle eşleşen kayıt bulunamadı.', 'history.visual.select': 'İncelemek için bir geçmiş kayıt seçin.', 'history.visual.readonly': 'Geçmiş Kayıt · Salt Okunur', 'history.visual.results': 'Ana ve destekleyici sonuçlar', 'history.visual.context': 'Sistem bağlamı', 'history.visual.status': 'Kaydedilmiş uyarılar / uygunluk', 'history.visual.sources': 'Kaynak / doğrulama', 'history.visual.sources_hint': 'Hesap anında kaydedilmiş kaynak özeti', 'history.visual.record': 'Kayıt bilgisi', 'history.visual.record_id': 'Kayıt kimliği', 'history.visual.pdf': 'PDF Raporu', 'history.visual.no_status': 'Uygunluk durumu kaydedilmemiş.', 'history.visual.stored_warning': 'Bu hesapta uyarı kaydedilmiş.', 'history.visual.velocity_warning': 'Hız için hesap anında uyarı kaydedilmiş.', 'history.visual.actual': 'Kaydedilmiş değer', 'history.visual.lower': 'Alt referans', 'history.visual.upper': 'Üst referans', 'history.visual.pipe_mode': 'Boru seçimi', 'history.visual.pipe_status': 'Hesap anındaki boru durumu', 'history.visual.pipe_revision': 'Kaydedilmiş boru revizyonu'})

# Fire HW headless FormulaStep vocabulary.
MESSAGES.update({'fire.hw.flow': 'Debi', 'fire.hw.diameter': 'İç Çap', 'fire.hw.length': 'Düz Boru Uzunluğu', 'fire.hw.c': 'Hazen-Williams Katsayısı', 'fire.hw.unit_loss': 'Birim Uzunluk Başına Basınç Kaybı', 'fire.hw.total_loss': 'Toplam Basınç Kaybı', 'fire.hw.pipe_review': 'Uygulanmış boru bağlantısı gözden geçirilmeli; mevcut değerler korundu.', 'fire.hw.source.SOURCE_VERIFIED_CONTEXT_DEPENDENT': 'Kaynağın bu uygulamaya uygunluğu ayrıca doğrulanmalıdır.', 'fire.hw.source.USER_PROJECT_ASSUMPTION': 'Kullanıcı/proje varsayımı kaydedildi.', 'fire.hw.source.WORKBOOK_REFERENCE_ONLY': 'Değer yalnızca referans çalışma kitabına dayanıyor.', 'fire.hw.source.SOURCE_REQUIRED': 'Girdi için kaynak doğrulaması gerekli.', 'fire.hw.source.SOURCE_CONFLICT': 'Girdinin kaynakları arasında çözülmemiş çelişki var.', 'fire.hw.source.SOURCE_IDENTIFIED_BUT_NOT_ACCESSIBLE': 'Tanımlanan kaynağın tam metnine erişilemedi.', 'fire.hw.source.NOT_CONFIGURED': 'Girdinin kaynak bağlamı yapılandırılmamış.', 'fire.hw.source.OUT_OF_SCOPE': 'Girdinin kaynak kapsamı bu uygulamayı karşılamıyor.'})

# Fire historical records and snapshot-only reports.
MESSAGES.update({
    'fire.history.foam': 'Yangın — Köpük Sistemi',
    'fire.history.hw': 'Yangın — Hazen-Williams',
    'fire.system': 'Yangın Söndürme',
    'fire.calculation.fire_foam_system': 'Köpük Sistemi',
    'fire.calculation.fire_hazen_williams': 'Hazen-Williams Basınç Kaybı',
    'fire.foam.required_volume': 'Gerekli Köpük Konsantresi Hacmi',
    'fire.record.system': 'Sistem ailesi',
    'fire.record.calculation': 'Hesap',
    'fire.record.mixture_basis': 'Karışım temeli',
    'fire.record.service': 'Akışkan servisi',
    'fire.record.applicability': 'Uygulanabilirlik',
    'fire.record.source_readiness': 'Kaynak hazırlığı',
    'fire.record.status': 'Hesap durumu',
    'fire.record.source_status': 'Kayıtlı kaynak durumu',
    'fire.record.workflow_version': 'İş akışı sürümü',
    'fire.record.case_id': 'Vaka kimliği',
    'fire.record.revision': 'Vaka revizyonu',
    'fire.record.rule_ids': 'Kural kimlikleri',
    'fire.pipe.mode': 'Boru girdi modu',
    'fire.pipe.status': 'Kayıtlı bağlantı durumu',
    'fire.pipe.source_selection_id': 'Kaynak boru seçimi kimliği',
    'fire.pipe.source_revision': 'Uygulanan boru revizyonu',
    'fire.pipe.observed_revision': 'Gözlenen boru revizyonu',
    'fire.pipe.kept_current': 'Mevcut değerler korundu',
    'fire.pipe.pipe_id': 'Boru kimliği',
    'fire.value.WATER': 'Su',
    'fire.value.SEAWATER': 'Deniz suyu',
    'fire.value.FUEL': 'Yakıt',
    'fire.value.UNKNOWN': 'Tanımsız',
    'fire.value.WATER_ONLY': 'Yalnız su / düz hat',
    'fire.value.CONCENTRATE_VOLUME_PER_SOLUTION_VOLUME': 'Konsantre hacmi / çözelti hacmi',
    'fire.value.READY': 'Hazır',
    'fire.value.CONTEXT_REQUIRED': 'Uygulama bağlamı doğrulanmalı',
    'fire.value.REVIEW_REQUIRED': 'Kaynak incelemesi gerekli',
    'fire.value.CALCULATED': 'Hesaplandı',
    'fire.value.CALCULATED_WITH_SOURCE_WARNING': 'Kaynak uyarısıyla hesaplandı',
    'fire.value.MANUAL': 'Manuel',
    'fire.value.LINKED': 'Bağlı',
    'fire.value.LINKED_SYNCED': 'Uygulanan revizyon güncel',
    'fire.value.LINKED_STALE': 'Uygulanan revizyon eski',
    'fire.value.LINKED_SOURCE_MISSING': 'Kaynak bulunamadı',
    'fire.value.LINKED_SOURCE_DIFFERENT': 'Kaynak farklı',
    'fire.value.LINKED_SOURCE_UNAVAILABLE': 'Kaynak kullanılamıyor',
})

# Live Fire workspace; no engineering defaults.
MESSAGES.update({
    'fire.ui.foam': 'Köpük Sistemi',
    'fire.ui.hw': 'Hazen-Williams',
    'fire.ui.inputs': 'Tasarım Girdileri',
    'fire.ui.concentration': 'Köpük Konsantrasyonu',
    'fire.ui.mixture': 'Karışım temeli: konsantre hacmi / çözelti hacmi.',
    'fire.ui.water_scope': 'Yalnız su / düz boru kapsamı. Deniz suyu ve yakıt için bu hesap kullanılamaz.',
    'fire.ui.provenance': 'Kaynak / Seçim Bilgisi',
    'fire.ui.provenance_hint': 'Kaynak, önerilen değer ve varsa değişiklik gerekçesi',
    'fire.ui.status': 'Kaynak durumu',
    'fire.ui.document': 'Kaynak / belge',
    'fire.ui.recommended': 'Önerilen (girdi birimi)',
    'fire.ui.reason': 'Değişiklik gerekçesi',
    'fire.ui.calculate': 'Hesapla',
    'fire.ui.clear': 'Temizle',
    'fire.ui.pdf': 'PDF Oluştur',
    'fire.ui.empty': 'Henüz hesap yapılmadı. Gerekli girdileri doldurun.',
    'fire.ui.changed': 'Girdiler değişti — yeniden hesaplayın.',
    'fire.ui.invalid': 'Girdiyi kontrol edin; değer ve birim koşullarını sağlayın.',
    'fire.ui.blocked': 'Bu hesap yalnız su / düz boru kapsamındadır. Seçilen servis için kaynak doğrulaması gerekli.',
    'fire.ui.pipe_missing': 'Bağlı boru seçilmedi veya kaynak kullanılamıyor. Açıkça bir boru bağlayın.',
    'fire.ui.calculated': 'Hesaplandı; kaynak durumu ayrıca değerlendirilmelidir.',
    'fire.ui.service': 'Servis / Akışkan',
    'fire.ui.mode': 'Boru bağlantı modu',
    'fire.ui.pipe': 'Boru kaynağı',
    'fire.ui.link': 'Boruyu Bağla',
    'fire.ui.update': 'Güncelle',
    'fire.ui.keep': 'Mevcut Değeri Koru',
    'fire.ui.revision': 'Revizyon',
    'fire.ui.source.USER_PROJECT_ASSUMPTION': 'Kullanıcı / proje varsayımı',
    'fire.ui.source.SOURCE_REQUIRED': 'Kaynak Doğrulaması Gerekli',
    'fire.ui.source.WORKBOOK_REFERENCE_ONLY': 'Referans Çalışma Kitabı Değeri',
    'fire.ui.source.SOURCE_VERIFIED_CONTEXT_DEPENDENT': 'Bağlama Bağlı Doğrulanmış Değer',
    'fire.ui.source.SOURCE_CONFLICT': 'Kaynak çelişkisi',
    'fire.ui.source.SOURCE_IDENTIFIED_BUT_NOT_ACCESSIBLE': 'Kaynağa erişilemedi',
    'fire.ui.source.NOT_CONFIGURED': 'Yapılandırılmamış',
    'fire.ui.source.OUT_OF_SCOPE': 'Kapsam dışında',
    'fire.ui.source.SOURCE_VERIFIED': 'Kaynak doğrulanmış',
    'fire.ui.source.DERIVED_FROM_VERIFIED_RULE': 'Kaynaklı kuraldan türetilmiş',
})

MESSAGES.update({'navigation.system': 'Sistem', 'navigation.fuel': 'Yakıt Sistemi', 'context.profile': 'Mühendislik profili', 'navigation.incompatible': 'Seçilen aile mühendislik profiliyle uyumlu değil. Profil korunmuştur.'})


# Source-aware Fire Library; stable IDs remain untranslated.
MESSAGES.update({'library2.group.fire': 'Yangın Söndürme',
 'library2.category.fire_foam_rate': 'Köpük · Uygulama oranı',
 'library2.category.fire_foam_duration': 'Köpük · Uygulama süresi',
 'library2.category.fire_foam_concentration': 'Köpük · Konsantrasyon',
 'library2.category.fire_hw': 'Hazen-Williams · C',
 'library2.field.context': 'Uygulanabilirlik / Alt sistem (isteğe bağlı)',
 'library2.field.applicability': 'Kaynak kapsamı (isteğe bağlı)',
 'library2.field.service': 'Akışkan / hizmet',
 'library2.field.source_status': 'Kaynak durumu',
 'library2.field.parameter_type': 'Parametre',
 'library2.field.system_family': 'Sistem ailesi (kategoriden)',
 'library2.field.revision': 'Revizyon',
 'fire.library.canonical_value': 'Kanonik değer (Cfoam için 0–1 kesri)',
 'fire.library.title': 'Kütüphane önerileri ve gerekçe',
 'fire.library.context': 'Uygulanabilirlik / Alt sistem (isteğe bağlı)',
 'fire.library.refresh': 'Önerileri yenile',
 'fire.library.use': 'Kullan',
 'fire.library.update': 'Güncelle',
 'fire.library.keep': 'Mevcutu koru',
 'fire.library.manual': 'Manuel',
 'fire.library.recommended': 'Önerilen',
 'fire.library.used': 'Kullanılan',
 'fire.library.mismatch': 'Bağlam uyuşmuyor',
 'fire.library.stale': 'Öneri değişti',
 'fire.library.kept': 'Mevcut revizyon korundu',
 'fire.library.choose': 'Uygun kaydı açıkça seçiniz; bağlamı ve kaynağı kontrol ediniz.',
 'fire.library.service.foam': 'Köpük sistemi',
 'fire.library.service.water': 'Su',
 'fire.library.service.seawater': 'Deniz suyu (hesap kapalı)',
 'fire.library.service.fuel': 'Yakıt (hesap kapalı)',
 'fire.library.service.unknown': 'Belirsiz (hesap kapalı)',
 'library2.field.notes': 'Not'})

# Phase 6A: presentation only.
MESSAGES['library2.field.parameter_type'] = 'Parametre'
MESSAGES.update({'fire.library.mode.manual': 'Manuel',
 'fire.library.mode.linked': 'Kütüphaneye bağlı',
 'fire.library.mode.override': 'Kullanıcı değişikliği',
 'fire.library.group.foam': 'Köpük Sistemi',
 'fire.library.group.hw': 'Hazen-Williams',
 'fire.library.nav.fire_foam_rate': 'Uygulama oranı',
 'fire.library.nav.fire_foam_duration': 'Uygulama süresi',
 'fire.library.nav.fire_foam_concentration': 'Köpük konsantrasyonu',
 'fire.library.nav.fire_hw': 'C katsayısı'})

# Phase 7: shared current-result export action.
MESSAGES['action.pdf_current_result'] = 'PDF Raporu'
MESSAGES['fire.ui.pdf'] = MESSAGES['action.pdf_current_result']
MESSAGES['history.visual.diagnostics'] = 'Teknik kayıt bilgisi'

MESSAGES['context.open_editor'] = 'Mühendislik bağlamı…'

MESSAGES.update({'result.source_manual': 'Kaynak: Manuel', 'result.source_library': 'Kaynak: Library', 'result.source_linked_pipe': 'Kaynak: Bağlı Boru'})

MESSAGES["result.empty_guidance"] = 'Henüz sonuç yok. Girdileri tamamlayıp Hesapla’yı seçin.'

# Concise field hints and module-specific next actions.
MESSAGES.update({'guidance.velocity': 'Boru içindeki hedef ortalama akış hızıdır.',
 'guidance.bend_radius': 'Bükümün merkez çizgisi yarıçapıdır.',
 'guidance.transfer_time': 'Transferin tamamlanması için hedeflenen süre (saat).',
 'guidance.optional_capacity': 'Boş bırakılabilir; gerçek transfer süresini görmek için kapasiteyi '
                               'girin.',
 'guidance.capacity_unit': 'Yakıt kapasitesini seçili hacim veya kütle biriminde girin.',
 'guidance.discharge_height': 'Kaynak ile tüketici arasındaki kot farkıdır.',
 'guidance.roughness': 'Boru iç yüzeyinin mutlak pürüzlülüğü (mm).',
 'guidance.suction_height': 'Tulumba emişi ile serbest yüzey arasındaki kot farkıdır.',
 'guidance.optional_npshr': 'İsteğe bağlıdır; tulumbanın gerekli ENPY değeriyle karşılaştırma '
                            'içindir.',
 'guidance.foam_density': 'Korunan alan başına gerekli çözelti debisidir.',
 'guidance.hw_c': 'Hazen-Williams katsayısıdır.',
 'guidance.inside_diameter': 'Akışkanın geçtiği gerçek iç çapı mm olarak girin.',
 'guidance.empty.title': 'Henüz sonuç yok',
 'guidance.empty.pipe': 'Debi ve ortalama akış hızını girip Çapı Hesapla’yı seçin.',
 'guidance.empty.pipe_wall': 'Çap, basınç ve malzeme girdilerini tamamlayıp Et Kalınlığını '
                             'Hesapla’yı seçin.',
 'guidance.empty.transfer_design': 'Transfer hacmini ve hedef süreyi girip Hesapla’yı seçin.',
 'guidance.empty.transfer_empirical': 'Yakıt kapasitesini girip referans verileriyle Hesapla’yı '
                                      'seçin.',
 'guidance.empty.discharge': 'Boru ve akışkan girdilerini tamamlayıp Hesapla’yı seçin.',
 'guidance.empty.suction': 'Önce emme kaybını hesaplayın; ardından ENPY girdilerini tamamlayıp '
                           'ENPY Hesapla’yı seçin.',
 'guidance.empty.foam': 'Gerekli girişleri tamamlayıp Hesapla’yı seçerek köpük miktarını bulun.',
 'guidance.empty.hw': 'Debi, iç çap, uzunluk ve C katsayısını girerek hesaplamayı başlatın.',
 'fire.ui.percent_help': 'Köpük yüzdesini giriniz; %3 için 3 yazınız.'})

# Shared source/status vocabulary; stored state codes remain unchanged.
MESSAGES.update({'source.state.manual': 'Manuel',
 'source.state.library': 'Kütüphane',
 'source.state.linked': 'Bağlı',
 'source.state.override': 'Değiştirildi',
 'source.state.stale': 'Güncel değil',
 'source.state.current': 'Güncel',
 'message.manual_source': 'Manuel',
 'message.material_source': 'Kütüphane',
 'fire.library.mode.manual': 'Manuel',
 'fire.library.mode.override': 'Değiştirildi',
 'fire.library.stale': 'Güncel değil',
 'fire.value.MANUAL': 'Manuel',
 'fire.value.LINKED': 'Bağlı',
 'discharge.pipe.status.MANUAL': 'Manuel',
 'fire.library.mode.linked': 'Kütüphane · Bağlı',
 'discharge.pipe.status.LINKED_SYNCED': 'Bağlı · Güncel',
 'discharge.pipe.status.LINKED_STALE': 'Bağlı · Güncel değil',
 'fire.value.LINKED_SYNCED': 'Bağlı · Güncel',
 'fire.value.LINKED_STALE': 'Bağlı · Güncel değil',
 'result.source_manual': 'Kaynak: Manuel',
 'result.source_library': 'Kaynak: Kütüphane',
 'result.source_linked_pipe': 'Kaynak: Bağlı',
 'source.caption': 'Kaynak'})

MESSAGES.update({'discharge.pipe.manual': MESSAGES['source.state.manual'],
                 'discharge.pipe.linked': MESSAGES['source.state.linked']})

MESSAGES.update({'selection.applied': 'Uygulanan kaynak',
 'selection.values': 'Beslediği değerler',
 'selection.candidate': 'Seçili aday',
 'selection.none': 'Yeni aday seçilmedi.',
 'selection.library_preview': 'Seçili aday: {source} → {field}: {value} {unit}. Aktarmak için '
                              '{action} seçin.',
 'selection.library_update': 'Son kaynak revizyonunu alır; mevcut kullanıcı değişikliklerini '
                             'korur.',
 'selection.keep': 'Uygulanan revizyonu ve değerleri korur; güncel değil durumu devam eder.',
 'selection.pipe_update': 'Bağlı çap ve debiyi kaynağın son revizyonundan günceller.',
 'selection.pipe_preview': 'Seçili aday: {source}. Bağlı modunda çap ve debiyi besler.',
 'selection.pipe_apply': 'Seçili adayı uygulamak için Boruyu Bağla seçin.',
 'selection.new_revision': 'Yeni revizyon: {revision}',
 'selection.unavailable': 'Kaynak bu bağlamda listelenmiyor.'})

MESSAGES["selection.library_update"] = 'Son revizyonun önerisini alır; girilmiş değerleri korur.'

MESSAGES.update({'post.history': 'Geçmiş', 'post.history.help': 'Önceki hesapları açar; güncel sonuç gerekmez.'})

MESSAGES.update({'project.family': 'Sistem Ailesi', 'project.family.fuel': 'Yakıt Sistemi', 'project.family.fire': 'Yangın Söndürme Sistemi', 'project.family.context': 'Proje: {name} · {family}', 'validation.project_family_required': 'Yeni proje için sistem ailesini seçin.', 'validation.project_family_locked': 'Projenin sistem ailesi değiştirilemez.'})

MESSAGES.update({'center.title': 'Mühendislik Uyarıları', 'center.entry': '{completed} hesap · {count} uyarı/durum', 'center.summary': '{completed} hesap tamamlandı · {info} bilgi · {warning} uyarı · {stale} güncel değil · {source} kaynak gerekli · {error} hata/engelli', 'center.empty': 'Bu projede aktif mühendislik uyarısı bulunmuyor.', 'center.source': 'Kaynak / Bağlam', 'center.module': 'Modül', 'center.status': 'Durum', 'center.message': 'Mesaj', 'center.superseded': 'Girdiler değişti; önceki sonuç güncel değil.', 'center.status.INFO': 'Bilgi', 'center.status.WARNING': 'Uyarı', 'center.status.SOURCE_REQUIRED': 'Kaynak gerekli', 'center.status.STALE': 'Güncel değil', 'center.status.ERROR': 'Hata', 'center.status.BLOCKED': 'Engelli'})

MESSAGES.update({'pipe.warning.d243_velocity_max': 'Akış hızı {limit} m/s D243 kriterini aşıyor.', 'center.review': 'Mühendislik uyarılarını kontrol edin'})

MESSAGES.update({'report.title': 'Mühendislik Hesap Raporu', 'report.context': 'Proje / Hesap Bağlamı', 'report.project': 'Proje', 'report.family': 'Sistem Ailesi', 'report.module': 'Hesap Modülü', 'report.revision': 'Revizyon', 'report.inputs': 'Girdi Verileri', 'report.selections': 'Kullanılan Katsayılar / Seçimler', 'report.primary': 'Ana Sonuç', 'report.supporting': 'Destekleyici Sonuçlar', 'report.steps': 'Hesap Adımları', 'report.warnings': 'Mühendislik Uyarıları', 'report.provenance': 'Kaynaklar ve Doğrulama', 'report.approval': 'Onay / İmza', 'report.metadata': 'Rapor Meta Bilgisi', 'report.parameter': 'Parametre', 'report.value': 'Değer', 'report.unit': 'Birim', 'report.source': 'Kaynak', 'report.status': 'Durum', 'report.message': 'Mesaj', 'report.empty': 'Bu hesap kaydında ek veri bulunmamaktadır.', 'report.no_warnings': 'Bu hesap için kayıtlı aktif mühendislik uyarısı bulunmuyor.', 'report.not_recorded': 'Kayıtlı değil', 'report.source_required': 'SOURCE_REQUIRED - Kaynak gerekli', 'report.substitution': 'Yerine koyma', 'report.result': 'Sonuç', 'report.prepared': 'Hazırlayan', 'report.checked': 'Kontrol Eden', 'report.approved': 'Onay', 'report.name': 'Ad Soyad', 'report.date': 'Tarih', 'report.signature': 'İmza', 'report.page': 'Sayfa {page} / {total}', 'report.frozen': 'Rapor içeriği saklanan D243 hesap snapshot kaydını yansıtır.', 'report.redacted': '[yerel dosya yolu gizlendi]', 'report.recorded_warning': 'Kayıtlı mühendislik bildirimi', 'report.empirical': 'AMPİRİK / REFERANS GEMİ TAHMİNİ - regresyon modeli', 'report.design': 'DESIGN - hacim ve süre temelli tasarım hesabı', 'report.field.date': 'Tarih / saat', 'report.field.snapshot': 'Snapshot kimliği', 'report.field.stage': 'Hesap türü', 'report.field.project_id': 'Proje kimliği', 'report.field.system': 'Sistem', 'report.field.circuit': 'Devre', 'report.field.fluid': 'Akışkan', 'report.field.linked_pipe': 'Bağlı boru seçimi', 'report.field.source_verification': 'Kaynak / doğrulama', 'report.field.used': 'Kullanılan değer', 'report.field.recommended': 'Önerilen değer', 'report.field.selection_reason': 'Seçim gerekçesi', 'report.field.override_reason': 'Override gerekçesi', 'report.field.basis': 'Seçim dayanağı', 'report.field.bend': 'Bükme durumu', 'report.field.bend_radius': 'Bükme yarıçapı', 'report.field.nominal': 'Anma çapı', 'report.field.standard': 'Boru standardı', 'report.field.outside': 'Boru dış çapı', 'report.field.selected_wall': 'Seçilen et kalınlığı', 'report.field.input_mode': 'Boru girdi modu', 'report.field.kept': 'Mevcut değerler korundu', 'report.field.source_uuid': 'Kaynak boru seçimi UUID', 'report.field.source_revision': 'Kaynak boru revizyonu', 'report.field.observed_revision': 'Gözlenen revizyon', 'report.field.selection_uuid': 'Boru seçimi UUID', 'report.field.selection_revision': 'Boru seçimi revizyonu', 'report.field.record_status': 'Kayıt durumu', 'report.field.upstream_status': 'Kaynak boru uygunluk durumu', 'report.field.material_id': 'Malzeme kimliği', 'report.field.material': 'Malzeme', 'report.field.material_standard': 'Malzeme standardı', 'report.field.material_source': 'Malzeme kaynağı', 'report.field.schema': 'Snapshot şeması', 'report.field.model': 'Hesap modeli', 'report.field.context_revision': 'Bağlam revizyonu', 'report.field.document': 'Doküman', 'report.field.notes': 'Notlar', 'report.field.capacity_mode': 'Hesap / kapasite modu', 'report.stage.selection': 'Boru seçimi', 'report.stage.hydraulics': 'Hidrolik', 'report.stage.diameter': 'Çap', 'report.stage.wall': 'Et kalınlığı'})

MESSAGES.update({'report.export_title': 'PDF Raporu Oluştur', 'report.no_snapshot': 'Önce başarılı bir hesap kaydı oluşturun.', 'report.export_error': 'PDF kaydedilemedi. Klasörü, yazma iznini ve disk alanını kontrol edin.', 'report.export_success': 'PDF raporu oluşturuldu:\n{path}'})

MESSAGES.update({'report.yes': 'Evet', 'report.no': 'Hayır'})

MESSAGES.update({'report.bend_on': 'Bükme var', 'report.bend_off': 'Bükme yok', 'report.local_element': 'Lokal eleman', 'report.local_quantity': 'Lokal eleman adedi'})

MESSAGES.update({'engineering.context_title': 'Proje Mühendislik Bağlamı', 'engineering.none': 'Seçilmedi', 'engineering.fluid': 'Akışkan / Yakıt', 'engineering.material': 'Malzeme / Yüzey Koşulu', 'engineering.profile': 'Kural Kaynak Profili', 'engineering.service': 'Servis', 'engineering.line_type': 'Hat Görevi', 'engineering.applicability': 'Uygulanabilirlik Kapsamı', 'engineering.apply': 'Bağlamı Uygula', 'engineering.reload': 'Kütüphaneyi Yenile', 'engineering.module': 'Modül', 'engineering.property': 'Özellik', 'engineering.default': 'D243 / Proje Varsayılanı', 'engineering.library_default': 'Kütüphane Varsayılanı', 'engineering.used': 'Kullanılan Değer', 'engineering.status': 'Durum', 'engineering.reference': 'Kaynak Aralığı / Referans', 'engineering.source': 'Kaynak', 'engineering.method.label': 'Varsayılan Yöntemi', 'engineering.basis': 'Tasarım Kabulleri / Mühendislik Dayanağı', 'engineering.pending': 'Bekleyen yeni referans', 'engineering.context_stale': 'Mühendislik bağlamı değişti; yeniden hesaplayın.', 'engineering.action.update': 'Bağlı Değerleri Güncelle', 'engineering.action.keep': 'Mevcut Değeri Koru', 'engineering.action.reference': 'Seçili Referansı Kullan', 'engineering.action.project': 'Proje Varsayılanı Yap', 'engineering.action_unavailable': 'İşlem kullanılamıyor. Önce referansı güncelleyin ve geçerli bir değer seçin.', 'engineering.scope_notice': 'Manuel değişiklik yalnızca bu hesap içindir. Profil seçimi tüm proje için standart uygunluğu onayı değildir. Kapsamı açıkça seçin.', 'engineering.property.density': 'Yoğunluk', 'engineering.property.kinematic_viscosity': 'Kinematik Viskozite', 'engineering.property.absolute_roughness': 'Mutlak Pürüzlülük ε', 'engineering.rule.finding': '{name}: {status}', 'engineering.method.SOURCE_NOMINAL': 'Kaynak Nominali', 'engineering.method.SOURCE_RECOMMENDED': 'Kaynak Önerisi', 'engineering.method.DERIVED_MIDPOINT': 'İki Taraflı Aralıktan Orta Değer', 'engineering.method.ENGINEERING_DEFAULT': 'Mühendislik Varsayılanı', 'engineering.method.USER_DEFINED': 'Kullanıcı Tanımlı', 'engineering.method.SOURCE_REQUIRED': 'Kaynak Gerekli', 'engineering.status.LINKED': 'Proje / Kütüphane Bağlı', 'engineering.status.MANUAL': 'Manuel', 'engineering.status.OVERRIDE': 'Manuel Override (bu hesap)', 'engineering.status.STALE': 'Güncel Değil', 'engineering.status.SOURCE_REQUIRED': 'Kaynak Gerekli', 'engineering.status.OK': 'Uygun / Yeşil', 'engineering.status.WARNING': 'Uyarı / Sarı', 'engineering.status.OUT_OF_RANGE': 'Aralık Dışı / Kırmızı', 'engineering.status.CRITICAL': 'Kritik / Siyah', 'engineering.verification.VERIFIED': 'Doğrulanmış', 'engineering.verification.LIMITED_APPLICABILITY': 'Sınırlı Uygulanabilirlik', 'engineering.verification.RECOMMENDATION': 'Öneri', 'engineering.verification.SOURCE_REQUIRED': 'Kaynak Gerekli', 'engineering.nature.RECOMMENDED_RANGE': 'Önerilen Aralık', 'engineering.nature.RECOMMENDED_MAX': 'Önerilen Üst Sınır', 'engineering.nature.HARD_LIMIT': 'Kaynak / Kapsama Bağlı Sert Sınır', 'engineering.nature.D243_CRITERION': 'D243 İç Mühendislik Kriteri', 'engineering.nature.SOURCE_REQUIRED': 'Kaynak Gerekli', 'library2.field.source_min': 'Kaynak Alt Sınır', 'library2.field.source_max': 'Kaynak Üst Sınır', 'library2.field.source_nominal': 'Kaynak Nominali', 'library2.field.default_value': 'Varsayılan Değer', 'library2.field.default_method': 'Varsayılan Yöntemi', 'library2.field.source_authority': 'Kaynak Otoritesi', 'library2.field.source_document': 'Kaynak Belgesi', 'library2.field.source_edition': 'Kaynak Baskısı', 'library2.field.source_note': 'Kaynak Notu', 'library2.field.verification': 'Doğrulama / Kapsam', 'library2.field.surface_condition': 'Yüzey Koşulu', 'library2.field.material_name': 'Malzeme', 'library2.field.profile_id': 'Kaynak Profili', 'library2.field.fluid_group': 'Akışkan Grubu', 'library2.field.system_family': 'Sistem Ailesi', 'library2.field.service': 'Servis', 'library2.field.line_type': 'Hat Görevi', 'library2.field.material': 'Malzeme Kapsamı', 'library2.field.parameter': 'Parametre', 'library2.field.rule_nature': 'Kural Niteliği', 'library2.field.recommended_min': 'Önerilen Alt Sınır', 'library2.field.recommended_max': 'Önerilen Üst Sınır', 'library2.field.hard_min': 'Sert Alt Sınır', 'library2.field.hard_max': 'Sert Üst Sınır', 'library2.field.yellow_fraction': 'Sarı Sapma Oranı', 'library2.field.critical_multiplier': 'Kritik Sapma Çarpanı', 'library2.field.source_clause': 'Kaynak Maddesi', 'library2.field.applicability': 'Uygulanabilirlik', 'library2.category.fluid_specifications': 'Akışkan / Yakıt Özellik Referansları', 'library2.category.material_surfaces': 'Malzeme / Yüzey Pürüzlülüğü', 'library2.category.engineering_rules': 'Mühendislik Kuralları', 'formula2.engineering_basis': 'Tasarım Kabulleri / Mühendislik Dayanağı', 'context.open_editor': 'Proje Mühendislik Bağlamı', 'center.status.CRITICAL': 'Kritik / Siyah', 'center.status.OUT_OF_RANGE': 'Aralık Dışı / Kırmızı'})

MESSAGES["engineering.range_unrecorded"] = 'Kaynak aralığı kayıtlı değil'

MESSAGES["engineering.mechanical_material"] = 'Mekanik Malzeme (varsa)'

MESSAGES.update({'engineering.record': 'Referans Kaydı', 'engineering.nominal': 'Kaynak Nominali', 'engineering.verification.label': 'Doğrulama / Kapsam', 'engineering.value_issue': '{property}: {status}'})

MESSAGES.update({'engineering.scope.TL_FFS': 'Yangın Söndürme Gemileri (seçili kapsam)', 'engineering.scope.TL_LT500': '500 GT altındaki gemiler (seçili kapsam)', 'engineering.line.SUCTION': 'Emme', 'engineering.line.DELIVERY': 'Basma', 'engineering.note': 'Kaynak / Uygulanabilirlik Notu'})

MESSAGES.update({'library2.group.fluids': 'Akışkanlar / Yakıtlar', 'library2.category.fluids': 'Akışkanlar / Yakıtlar', 'library2.group.engineering_rules': 'Mühendislik Kuralları', 'library2.catalog.no_properties': 'Bu akışkan için özellik referansı kaydedilmemiştir.'})

MESSAGES.update({'engineering.select.fluid': 'Akışkan / Yakıt', 'engineering.select.material': 'Boru Malzemesi', 'engineering.select.surface': 'Yüzey Durumu', 'engineering.select.service': 'Servis / Sistem', 'engineering.select.line_type': 'Hat Tipi', 'engineering.select.profile': 'Kural Profili', 'engineering.strength_material': 'Rp0.2 malzemesi', 'engineering.edit_project': 'Proje bağlamı', 'engineering.edit_module': 'Bu hesap için değiştir', 'engineering.use_project': 'Proje bağlamını kullan', 'engineering.module_notice': 'Bu seçim yalnızca bu hesabı etkiler. Proje akışkanı ve varsayılanları değişmez. Manuel değerler korunur.', 'engineering.density_reference': 'Katalog yoğunluğu', 'field.system_fluid': 'Servis / Sistem (hız referansı)', 'engineering.service.DIESEL_FUEL_DELIVERY': 'Yakıt Basma', 'engineering.service.DIESEL_FUEL_SUCTION': 'Yakıt Emme', 'engineering.service.SEA_WATER_COOLING': 'Deniz Suyu Soğutma', 'engineering.service.FRESH_WATER_COOLING': 'Tatlı Su Soğutma', 'engineering.service.LUBE_OIL': 'Yağlama Yağı', 'engineering.service.BALLAST': 'Balast', 'engineering.service.BILGE': 'Sintine'})

MESSAGES["engineering.project_fluid"] = 'Proje akışkanı (değiştirilmedi)'
MESSAGES['project.system'] = 'Sistem'
MESSAGES['project.description_optional'] = 'Açıklama (İsteğe Bağlı)'
MESSAGES['engineering.module_line'] = 'Hat görevi (modülden): {line}'
MESSAGES['engineering.scope_unrecorded'] = 'Uygulanabilirlik kaydedilmemiş'

MESSAGES.update({'word.export_title': 'Word Raporu Oluştur', 'word.export_success': 'Word raporu oluşturuldu:\n{path}', 'word.export_error': 'Word raporu kaydedilemedi. Klasörü, yazma iznini ve disk alanını kontrol edin.', 'action.word_current_result': 'Word Raporu', 'history.visual.word': 'Word Raporu', 'word.manual_override': 'Manuel Değişiklik', 'word.unknown_status': 'Kayıtlı durumun açıklaması mevcut değil', 'word.source_required': 'Kaynak Gerekli', 'word.page': 'Sayfa', 'word.family.fuel': 'Yakıt Sistemi', 'word.family.fire': 'Yangın Söndürme Sistemi', 'word.transfer.design': 'Hacim ve süre temelli tasarım hesabı', 'word.transfer.empirical': 'Ampirik referans gemi tahmini', 'word.volume_mode': 'Hacim girişi', 'word.mass_mode': 'Kütle girişi', 'word.graph.title': 'Referans Gemi Verileri ve Tulumba Kapasitesi İlişkisi', 'word.graph.x': 'Yakıt Kapasitesi (m³)', 'word.graph.y': 'Tulumba Kapasitesi (m³/h)', 'word.graph.references': 'Referans Gemiler', 'word.graph.line': 'Regresyon Doğrusu', 'word.graph.project': 'Hesaplanan Proje Noktası', 'word.reference_vessel': 'Referans Gemi', 'word.transfer.equation': 'Regresyon Denklemi', 'word.transfer.r2': 'Belirlilik Katsayısı (R²)', 'word.transfer.predicted': 'Tahmini Tulumba Kapasitesi', 'word.transfer.average': 'Gerekli Ortalama Kapasite', 'word.transfer.time': 'Tahmini Transfer Süresi', 'word.transfer.no_graph': 'Bu hesap kaydında regresyon grafiği için gerekli donmuş referans verileri bulunmuyor. Güncel kütüphaneden veri eklenmedi.', 'word.transfer.design_note': 'Bu tasarım hesabı hacim ve hedef süreyi kullanır; referans gemi regresyonu uygulanmaz.', 'word.symbol': 'Sembol', 'word.intro': 'Bu rapor {module} hesabının kaydedilmiş girişlerini, sonuçlarını ve mühendislik dayanağını içerir. Ana sonuç aşağıda verilmiştir; uyarı ve kaynak koşullarıyla birlikte değerlendirilmelidir.', 'word.color.yellow': 'SARI', 'word.color.red': 'KIRMIZI', 'word.color.black': 'SİYAH', 'word.explain.range': '{name} için referans {property} aralığı {temperature}{low}–{high} {unit} olarak kaydedilmiştir.', 'word.explain.temperature': '{value} °C sıcaklıkta ', 'word.explain.midpoint': 'Kaynakta ayrı bir nominal değer kaydedilmediğinden D243 varsayılanı, aralığın orta değeri olan {default} {unit} olarak türetilmiştir.', 'word.explain.default': 'Bu referans için kaydedilmiş varsayılan {default} {unit} değeridir.', 'word.explain.used': 'Bu hesapta kullanılan değer {used} {unit} olarak kaydedilmiştir.', 'word.explain.override': 'Bu hesapta kullanıcı tarafından {used} {unit} kullanılmıştır; bu manuel değişiklik proje varsayılanını değiştirmez.', 'word.graph.note': 'Grafik, hesap anında kaydedilmiş referans noktalarını ve regresyon katsayılarını kullanır. Güncel kütüphaneden veri okunmaz.', 'word.filename_project': 'Proje', 'word.frozen': 'Bu belge, hesap anında kaydedilmiş verilerden üretilmiştir. Sonradan yapılan belge düzenlemeleri hesap kaydını değiştirmez.'})
MESSAGES.update({'report.source_required':'Kaynak Gerekli','word.status.warning':'Uyarı','word.status.error':'Hata','word.status.blocked':'Bloke','word.status.critical':'Kritik Sapma','word.status.out_of_range':'Referans Aralığı Dışında','word.transfer.source_capacity':'Kapasite Girişi','word.transfer.resolved_volume':'Hesapta Kullanılan Yakıt Hacmi'})

MESSAGES["selection.standard"] = 'Standart'

MESSAGES.update({'pipe.design_temperature': 'Tasarım sıcaklığı (°C, isteğe bağlı)', 'pipe.standard_wall': 'Önerilen Standart Et Kalınlığı', 'pipe.table': 'Tablo', 'pipe.nominal_unverified': 'Doğrulanmış malzeme / boyut için nominal et eşleşmesi yok.', 'pipe.minimum_basis': 'TL Kısım 107 (Ocak 2022), Tablo {table}: minimum {value} mm.', 'pipe.minimum_unverified': 'Uygulanabilir TL minimumu / montaj grubu doğrulaması gerekli.', 'pipe.cuni_temperature_scope': 'CuNi10Fe için 68 MPa kuralı 75 °C üzerinde uygulanamaz. Sıcaklığa uygun gerilme kuralı gerekli.', 'pipe.cuni_direct_verified': 'σmüs = 68 MPa doğrudan; TL 107 / 8.8, tavlanmış CuNi10Fe, 50 veya 75 °C. B uygulanmaz.', 'pipe.cuni_direct_user': 'σmüs = 68 MPa doğrudan kullanıcı kriteri (DPO Standardı). TL 107 / 8.8 değeri yalnızca 50 ve 75 °C için doğrulandı; tasarım sıcaklığı / tavlanmış durum doğrulanmalı.', 'selection.pipe_material': 'Boru Malzemesi', 'selection.absolute_roughness': 'Mutlak Pürüzlülük ε'})

MESSAGES["validation.pipe.cuni_temperature_scope"] = MESSAGES["pipe.cuni_temperature_scope"]

# Batch pipe diameter table.
MESSAGES.update({
    'batch.title': 'Toplu Boru Çapı Hesabı',
    'batch.name': 'Boru Adı / Hat Adı',
    'batch.flow': 'Debi (m³/h)',
    'batch.velocity': 'Hız (m/s)',
    'batch.diameter': 'Hesaplanan İç Çap (mm)',
    'batch.dn': 'Önerilen DN',
    'batch.calculate': 'Tüm Satırları Hesapla',
    'batch.no_dn': 'Uygun DN bulunamadı',
    'batch.guidance': 'İlk üç sütunu düzenleyin. Tab / Shift+Tab: hücreler; Enter: alt satır. Üstte seçili boru kataloğu kullanılır.',
    'batch.complete': '{count} satır hesaplandı; {errors} satırda giriş hatası var.',
})

# Pressure equivalent of total discharge head.
MESSAGES.update({
    'discharge.pressure.title': 'Toplam Basma Yüksekliğinin Basınç Karşılığı (bar)',
    'discharge.pressure.density': 'Basınç hesabında kullanılan yoğunluk',
    'discharge.pressure.missing': 'Seçili akışkan koşullarında doğrulanmış yoğunluk yok; Manuel yoğunluk girin.',
    'discharge.pressure.recalculate': 'Güncel Hs için Basma hesabını çalıştırın.',
    'discharge.pressure.used': 'Kullanılan ρ: {density} kg/m³ · g: 9,81 m/s²',
})

# Independent constant-flow 115 percent scenario.
MESSAGES.update({
    'transfer.scenario115.title': '%115 Debide Depo Boşaltma Süresi',
    'transfer.scenario115.notice': 'Sabit debi senaryosu: Q₁₁₅ = 1,15 × Qnominal. Boşaltılacak hacmi ve nominal debiyi belirtin.',
    'transfer.scenario115.volume': 'Boşaltılacak Hacim',
    'transfer.scenario115.nominal': 'Nominal Tulumba Debisi',
    'transfer.scenario115.flow': '%115 Senaryo Debisi (m³/h)',
    'transfer.scenario115.time': 'Tahmini Boşaltma Süresi (saat)',
})

MESSAGES.update({'pipe.minimum_wall':'Asgari Et Kalınlığı (TL)'})
MESSAGES.update({'word.status.success':'Başarılı'})
MESSAGES.update({'library2.show_all':'Tümünü göster','library2.show_all_hint':'Seçili sistem dışındaki kayıtları da göster'})
from i18n.catalog_text import turkish_messages as _catalog_text_messages
MESSAGES.update(_catalog_text_messages())
MESSAGES['engineering.use_averages'] = 'Boş viskozite/yoğunluk alanlarını şartname ortalamasıyla doldur (girilen değerlere dokunmaz)'
MESSAGES['engineering.method.CORRELATION'] = 'Yayımlanmış korelasyondan hesaplandı (Sharqawy ve ark., 2010)'
MESSAGES['hydro.salinity_required'] = "Tuzluluk girilmeden yoğunluk ve viskozite hesaplanamaz; tuzluluğu [g/kg] girip 'Akışkanı Uygula'ya basın."
MESSAGES['hydro.temperature_required'] = 'Sıcaklık girilmeden yoğunluk ve viskozite hesaplanamaz.'
MESSAGES['message.cuni_direct_stress'] = 'CuNi10Fe1Mn: Rp0,2 gerekmez; izin verilen gerilme doğrudan 68 N/mm² alınır (TL Kısım 107, Tablo 8.8).'
MESSAGES['engineering.section.fluid_material'] = 'Akışkan ve malzeme'
MESSAGES['engineering.section.rules_scope'] = 'Kural kapsamı ve mekanik malzeme'
MESSAGES['engineering.section.values'] = 'Hesaplara uygulanan değerler'
MESSAGES['engineering.empty'] = 'Boş'
MESSAGES['engineering.detail_hint'] = 'Ayrıntı için tablodan bir satır seçin.'
MESSAGES['word.status.info'] = 'Bilgi'
MESSAGES['word.checks_notes'] = 'Kontroller ve Notlar'
MESSAGES['report.field.record_status'] = 'Hesap durumu'
MESSAGES['report.field.rule_status'] = 'Kural kontrol durumu'
MESSAGES.update({'report.field.calc_mode': 'Hesap modu', 'report.field.capacity_input': 'Kapasite giriş türü'})
MESSAGES['word.source_detail'] = 'Ayrıntı'
# Simpler vocabulary for the project settings dialog.
MESSAGES.update({
    'engineering.context_title': 'Proje Ayarları', 'context.open_editor': 'Proje ayarları…',
    'engineering.apply': 'Kaydet', 'engineering.edit_project': 'Proje ayarları',
    'engineering.use_project': 'Proje ayarlarını kullan',
    'engineering.mechanical_material': 'Mekanik Malzeme', 'engineering.select.mechanical': 'Mekanik Malzeme',
    'engineering.section.rules_scope': 'Kural kapsamı',
})
# Plainer wording for the per-calculation override state.
MESSAGES['engineering.status.OVERRIDE'] = 'Bu hesap için özel ayar'

# Flow-regime and surface-condition display names.
MESSAGES.update({'regime.Laminar': 'Laminer', 'regime.Transitional': 'Geçiş', 'regime.Turbulent': 'Türbülanslı'})
MESSAGES.update({'engineering.details_show': 'Ayrıntıları göster ▸', 'engineering.details_hide': 'Ayrıntıları gizle ▾'})
MESSAGES.update({
    'engineering.density_hint_range': 'Bu akışkanın yoğunluğu {low}–{high} kg/m³ aralığındadır',
    'engineering.density_hint_max': 'Bu akışkanın yoğunluğu en çok {high} kg/m³ olabilir',
    'engineering.density_hint_min': 'Bu akışkanın yoğunluğu en az {low} kg/m³ olabilir',
    'engineering.density_hint_at': '{t} °C’de',
})
MESSAGES.update({
    'engineering.density_hint_seawater': 'Deniz suyunun ortalama yüzey yoğunluğu yaklaşık 1025 kg/m³’tür (tuzluluk yaklaşık 35 g/kg). Kaynak: Subsea Environmental Factors for Fastener Design.',
})

MESSAGES.update({'engineering.fluid_required': 'Bu proje için uyumlu bir akışkan seçin.'})
MESSAGES.update({'action.step_by_step': 'Formül'})
MESSAGES.update({'app.unexpected_error_title': 'Beklenmeyen hata',
    'app.unexpected_error_body': 'Beklenmeyen bir hata oluştu. Çalışmanız açık kalır; yine de projenizi kaydetmeniz önerilir.\n\nAyrıntılar günlük dosyasında:\n{path}'})
MESSAGES.update({'engineering.scope_notice_short': 'Manuel değişiklik yalnızca bu hesap içindir. Profil seçimi tüm proje için standart uygunluğu onayı değildir.'})
