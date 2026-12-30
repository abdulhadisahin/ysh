# Changelog

## D243 V5.0.0 — calculation assumptions, hand-typed intermediate values, audits, calmer pages (2026-12-25)

- Window resize on Windows, root cause (the figures below did not carry over: the user's PC still took 0,34 s per step): Tk registers its window
  classes with CS_HREDRAW / CS_VREDRAW, so every size change repaints every widget. `ui/windows_redraw.py` clears the two flags. Tried with the
  Windows Python under Wine: 970-1300 -> 135-245 ms per step, 270-440 -> 26-29 repaints, screens pixel-identical to a forced full repaint
  (four pages, material, pipe size and history windows). To be confirmed on the user's PC.
- First formula: Matplotlib read every font of the computer, in the exe at every start (PyInstaller gives it an empty settings folder each time).
  `use_bundled_fonts` limits it to its own fonts and keeps the list in the program's data folder; the drawings are byte-identical. Loading
  0,86 -> 0,35 s here, longest piece 0,52 -> 0,07 s, so the idle-time loading no longer holds up a click.
- `performans_olc.py --teshis` let the window grow until the screen stopped it, so its hide-and-time figures were wrong; fixed.
- Speed before the V5 build, old and new code measured under equal conditions with `performans_olc.py` (Linux, real Tk 9; text measuring is dear
  there, so Windows may gain less): window resize 44 -> 14 ms per step (tab titles measured once), opening a project 130-240 -> 60-90 ms (`edited`
  no longer refreshes the labels while a project loads), calculation history 700 -> 170 ms (records decoded once, repeated words measured once),
  library 260 -> 170 ms. First formula window: 0,8 -> 0,6-0,75 s, and 3,6 s on a cold disk, which `ui/formula_preload.py` now spends in pieces
  while mouse and keyboard rest (a thread was tried and dropped: it slowed every Tk call).
- Package: `build/ysh.spec` leaves out `tools/`, test libraries, the AVIF / WebP decoders, Matplotlib samples and PDF fonts, one unused picture.
- Rule warnings (velocity limits and other source rules) read as a sentence: "...: değer referans aralığının üstünde." (or "biraz üstünde",
  "çok üstünde", "altında") instead of a status with a colour word ("Aralık Dışı / Kırmızı"; the colour stays in the badge). Numbers use the
  decimal comma and no trailing zeros ("7,1 m/s", not "7.1"); the reference is one phrase ("1 – 6 m/s", "en çok 7 m/s", "en az 1 m/s") instead of
  " … 7.0 m/s" with an empty side; the source line no longer repeats itself ("D243 · D243"); the raw rule code HARD_LIMIT is gone from the Turkish note.
  The same text is used in the panel, the history and the Word report. The "Referans Aralığı" label replaces "Kaynak Aralığı / Referans".
- Library lists and fluid pickers show only the Turkish name: the program key (BLACK_WATER, COMPRESSED_AIR, ASME_B36_19_SCH10S, EN_10220 ...) is no longer
  printed next to a readable name. Short product codes (F76, DMA, 316L) stay, and two fluids with the same name are still told apart by their key.
- The history and the Word report name the calculation model in Turkish ("Emme hattı hidroliği", "ENPY (tek kaynaklı hesap)" ...) instead of the internal key
  (SUCTION_HYDRAULICS_1, ENPY_SINGLE_SOURCE_1 ...); the stored value is unchanged. Pipe-size library rows show "ASME B36.19M SCH 10S" instead of ASME_B36_19_SCH10S.
- Word report (29.12.2026): the reference ships of the empirical transfer estimate are one row each (ship, fuel capacity, pump capacity, with units) and
  are printed once instead of three times. The scope table of the combined report and every "source required" / "out of date" line are gone; rules that
  were not applied are still named. The export message lists the calculations left out. Tests: `test_word_report_trim.py`.
- Hand check of 29.12.2026. CuNi10Fe results never reached Basma / Emme (the hand-over asked for an Rp0.2 that CuNi does not have, and the error was
  swallowed): a finished wall calculation is now handed over for every material, with the calculated minimum when no standard wall reaches it, and the page
  says why when it cannot. CuNi10Fe sizes are a pipe standard (library step 23, DN10-DN900; DN250 is 267 mm), the 20 bar walls are offered when the
  16 bar series is not enough, and a steel outside diameter gets a one-click CuNi size. In Pipe Design the typed step is s0 (b and s follow), not s.
  The reason asked for a changed value is removed everywhere (pages, fire inputs, history, Word report, stored data; old records still open). The
  "Tasarım Kabulleri" rows of the formula window show Turkish catalogue names. The wall card has no empty band when there is no standard wall.
  No calculated number changed (golden file: only the removed / renamed fields). Tests: `test_user_findings_29122026.py`.
- Problems seen in the V5 screenshots: the CuNi wall source reads "KME / Wieland kataloğu" (was English); rule sets are listed by name instead of
  ENG_TL_FFS etc.; "Yarıçap R" replaces "R R"; the start panel text, the "CuNi10Fe1Mn (CW352H)" box, the history headings and the library category
  names are no longer cut (the history list takes 62 % of the window, the library navigation the width of its longest name); a code equal to the
  designation is written once. Tests: `test_screenshot_findings_v5.py`.
- Pipe Design: the identity line ("Yakıt · Devre") names the circuit through the catalog translation and the language, like the circuit picker.
- Version 5.0.0 (`YSH/product.py`, `pyproject.toml` x2, `build/version_info.txt`, `build/installer/ysh.iss`); release record `docs/SURUM_KAYDI_V5.md`.
  The screenshot tool now also saves the Hesap Kabulleri window (`32_hesap_kabulleri`), which the user manual links. Developer guide: library
  schema 22 (the 18 factory reference ships) is documented.
- Calculation assumptions (Hesap Kabulleri), second step: two more rows in the window. "Wanted safety margin (ENPYm - NPSHr)" (default 0 m,
  0-20 m): ENPYm itself is never changed; with a wanted margin above 0 a margin between 0 and that value raises a new warning
  (`npsh_margin_insufficient`, panel finding `npsh.margin_below_wanted`) and the formula check compares ENPYm with NPSHr + margin; a margin
  below 0 keeps the existing `npsh_below_required`. "CuNi10Fe allowable stress" (default 68 MPa, 20-200 MPa) replaces the fixed 68 in the
  Pipe Design wall calculation; a changed value is labelled as the user's assumption (source "Hesap Kabulleri"), not as the DPO standard, and the
  stress formula text is now symbolic (`sigma_allow = sigma_CuNi`, with the value as a variable) so it can never contradict the number. The
  CuNi standard wall series (EEMUA 234/1, 16 bar, valid to 38 C) is a read-only info line: only that table exists. The "Excel workbook
  values" button still sets only g and the method. Each row has its own reset. The project file keeps four keys (an old two-key file opens
  with the defaults for the new ones); the Word report lists the margin (suction report) and the CuNi stress (pipe wall report) only when
  they differ from the default. Pipe Design recalculates its shown stress when the assumption changes.
- Calculation assumptions window (Project > Calculation assumptions...): shows and edits g (default 9,80665 m/s², 9-10 accepted, dot or
  comma) and the head-loss coefficient method (exact SI, derived from g, or the rounded "approximate values" of the Excel workbook, Cl 6400 / Cf 6.4 x 10^6, each
  row showing its current Cl and Cf). One button loads the workbook values (g 9,81; Cl 6400), another returns everything to the defaults;
  nothing applies before OK, and an unusable g is explained and keeps OK closed. The Word report gets a "Hesap Kabulleri" table when an
  assumption differs from the default (only the differing rows, with the default they replace), read from the facts frozen with the
  calculation. The Word audit no longer exempts g, Cl and Cf: it looks for those numbers in the opened window.
- Calculation assumptions (Hesap Kabulleri), calculation layer: the head-loss coefficients and g are now the project's assumptions
  (`engineering/assumptions.py`). Default: exact SI, g = 9.80665, Cl = 6377.7 and Cf = 6.3777 x 10^6 (derived from g and pi), which
  lowers every discharge and suction head loss by about 0.35 % against the Excel workbook (6400 and 6.4 x 10^6); the method "EXCEL"
  keeps the workbook values. The pressure equivalent (bar) now uses the same g (9.80665 instead of 9.81, about 0.03 % lower).
  Formula steps, the page formula panels and the Word report name the coefficients (Cl, Cf) and show their values instead of the fixed
  numbers; the `hf` formula picture (fixed 6.4 x 10^6) is no longer shown. `assumptions=` travels the same way as `manual=`. The
  assumptions belong to the project: they are saved in the project file (`assumptions`), restored when it opens (a project without
  them opens with the default set; a damaged entry is refused before any page is loaded), reset by a new project, and handed to the
  Discharge and Suction pages, which drop a result the new assumptions have made stale. Tests: `test_assumptions.py`, `test_assumptions_project.py`, `test_assumptions_realtk.py`; the golden file moved
  by the 0.35 % (and gained the four new metadata keys); tests that pin the old numbers now say which method they pin.
- Pipe design: the minimum wall thickness s (= s0 + c + b) can be typed over by hand. The box "Minimum et kalınlığı s" sits above the
  "Et Kalınlığı Hesapla" button (calculated value shown in it, chip Hesaplanan/Manuel, one Gerekçe when typed); the typed s replaces the
  calculated one before the Türk Loydu minimum, the standard-wall list, the wall selection and the transfer to Basma/Emme, so all of them continue
  from it; σ, s0, b and c stay calculated. A typed s may be below the calculated one (no rule check; the Türk Loydu minimum still applies to the
  standard walls). Formül window, the Word table "Elle Değiştirilen Değerler" and the project file carry it like the Basma/Emme values.
  `WallThicknessResult` gained `calculated_wall_thickness_mm` and `manual_reason` (written only when typed; the golden file got the two fields as
  null). Tests: `test_manual_wall.py` and the real-Tk checks in `test_manual_value_block_realtk.py`.
- Intermediate results can be typed over by hand (Basma and Emme pages): V, Re, k/Di, f, hf, hL and, in the ENPY stage, PE/(ρg) and
  Pb/(ρg) are boxes; typing in one makes it *Manuel* from the first key (chip, grey note "hesaplanan …", banner "N değer elle değiştirildi",
  "↺ Hesaplanan"), later steps continue from the typed value and earlier ones stay calculated. One **Gerekçe** is required for hand-entered
  values (suggestions: Moody diyagramından okundu / Proje belgesindeki değer / Üretici verisi). The Formül window shows value/calculated/reason,
  the Word report gets the table **Elle Değiştirilen Değerler**, the project file keeps what was typed (`"manual"` key). Without hand-entered
  values every result is identical to before (compared with the old calculator on 20 000 random inputs). Engine: `engineering/manual_values.py`;
  Tk-free behaviour: `ui/manual_entry.py`; widget: `ui/widgets/manual_value_block.py`. The supporting-metric labels V/Re/ε-D/f of the Basma
  page became these boxes (ΣK stays in the toolbar); the Emme "calculation details" card holds them too. Tests: `test_manual_values.py`,
  `test_manual_entry.py`, `test_manual_value_block_realtk.py` (real Tk, user's PC only).
- The roughness box no longer needs the Standart/Manuel choice: typing in the box that shows the standard ε (Basma and Emme) switches the source to
  Manuel on the first digit, sign, BackSpace, Delete, paste or cut and keeps the standard number to be edited in place; "Standart Değeri Kullan" goes
  back. The box is always editable (it was read-only while the standard value was shown). Choosing Manuel in the list still empties the box.
- Fixed with it: the Basma page's abbreviation hint looked up a result widget that the new boxes replaced (it would have stopped the page from opening);
  the hint for ΣK stays on the toolbar label.
- The factory reference ships of the empirical (Ampirik) transfer calculation are now 18: the nine of the project document's Table 5 and the nine the
  user added on 18.12.2026 (TEPE SINIFI HSHM, TCG UFUK, TCG AKAR, TCG YB.K.G., TCG DERYA, TCG Ü.A.E., TCG YZB. G.D., TCG ALB.H.B., TCG YZB.İ.T.; source
  `D243 gemi listesi`, no design pressure note). TVEG is the same ship as TCG UFUK (233,8 m³ / 20 m³/h) and left the list. The fit of the factory list is
  y = 0,0390x + 31,754, R² = 0,9359 (the ten ships of the document gave y = 0,0582x + 5,9436, R² = 0,7743). Library step 22 (`update_factory_ships`)
  updates an existing library: a ship the user typed under one of these names becomes that factory ship and keeps its values, a missing one is inserted,
  an unchanged TVEG is removed (a changed one stays as the user's own); the library is backed up before the upgrade as for every step. Tests:
  `test_factory_lists.py`.
- Friction factor and relative roughness are no longer rounded to two decimals on the screen: f 0,02508 showed as 0,03 and k/Di 7,09 × 10⁻⁵ as
  0,00. They now show three significant digits (`0,0251`), and below 0,001 as `7,09 × 10⁻⁵` (also ν in the suction formula panel, the formula
  steps and the Word reports, which wrote `7,09e-05`). Other results keep two decimals. Display only: calculations and saved values are unchanged.
  `format_small_number` / `format_scientific` in `engineering/precision.py`; the Word audit reads the new written form as one number.
  Test: `test_small_number_format.py`.
- New tool `tools/belge_projeleri.py`: puts the two systems of the project calculation document (purifier feed pump, transfer pump) into the real
  program as two fuel projects (Basma and Emme typed by hand, F-76, 3 cSt, 316L, factory loss components), compares the pages with the engines
  and the document's printed numbers, saves and reopens. `--veri` works on a copy of the data folder; `--gercek --yedek` first copies `projects.db`,
  then deletes every other project. Where the printed document contradicts itself the values that reproduce its own totals are typed. Tests:
  `test_belge_projeleri.py`, `test_belge_projeleri_realtk.py` (real window).
- CuNi10Fe1Mn (CuNiFe) can be chosen in a fuel project. It was hidden there on purpose ("CuNi only for seawater") and its 68 MPa direct
  allowable stress and the EEMUA 16 bar wall series were written for the seawater family only. One set, `wall_standards.CUNI_FAMILIES`
  (seawater, fuel; fire-water projects still do not offer it), now drives the material list, the stress, the nominal wall and Pipe Design's
  material list. Fuel takes the same 68 MPa (DPO Standard) as seawater: that is the project's assumption, the source note says so and the
  engineer verifies temperature and pressure. Cu-Ni 70/30 stays out of fuel. A fuel Word report cites TL Tables 8.6/8.7 and 8.8, EEMUA and
  TS EN 12449 only when its pipe is CuNi10Fe (`Reference.cuni_only`); steel fuel reports do not change. Tests: `test_scoped_pipe_corrections.py`,
  `test_report_references.py`, `test_material_relevance.py` (three old tests that pinned "invisible to fuel" were rewritten) and, in the
  real window, `test_cuni_formula_note.py::test_cuni_can_be_chosen_and_calculated_in_a_fuel_project`.
- Word reports: velocity and Suction (NPSH) warnings were printed with the bare message key ("warning.velocity.outside_recommended_range",
  "warning.npsh.available_not_above_required") and the engineering sources with their English notes. Found by the first run of
  `tools/word_denetimi.py` on the real window. The two keys now have texts in both catalogues, the report names the fluid and the line
  role as the screen does ("Dizel Yakıt Basma", not "DIESEL_FUEL DELIVERY"), and the notes of the engineering sources are translated
  (`i18n/catalog_text.py`). `tests/test_word_report_numbers.py` checks both warnings in a real Word file, that every message key a
  warning rule can carry has a text, and that every engineering source is shown in Turkish. The audit tool accepts a pressure in Pa that
  the page shows in bar or kPa and treats the standard gravity as the program's constant (neither is a report error).
- Word report tests, layer 3 of the test plan (no Tk): `tests/test_word_report_numbers.py` recomputes the numbers of the Discharge, Suction,
  Pipe Design and Transfer reports from the report's own inputs with the independent references of `test_calculation_accuracy` and checks that
  each number stands in the Word table with its label and unit, rounded only to the digits it prints; every module's and the fire reports'
  text is judged Turkish. Findings fixed: the foam formula source cell showed the English document and section names ("D243 Fire Phase 0 —
  Source Decisions", "Nominal volumetric mixing contract"; now in `i18n/catalog_text.py`), and a linked pipe selection's stored UUID
  ("Bağlı boru seçimi 03e96ad1-… · Revizyon 1") was printed in the report's selection table (the renderer now drops rows that hold a stored
  identity). New tool `tools/word_denetimi.py` presses every tab's real Word button in the real window and compares the report with that
  tab's screen (sections F, T, N, G, B); its helpers are tested in `tests/test_word_denetimi.py`. Shared window helpers moved to
  `tools/pencere_ortak.py` (used by `kaydet_ac_denetimi.py` too).
- Example project: it was saved with Pipe Design, Discharge and Suction marked "Mühendislik bağlamı değişti; yeniden hesaplayın". The
  material chosen on the tabs is adopted as the project's material after the calculations, and that marked every page with a result.
  Adopting a page's own choice no longer changes the marks: a page is marked only if it already was or if its material was changed
  by the adoption (`adopt_page_material`). `tests/test_adopt_page_material_keeps_marks.py` (no Tk); the real-Tk reopen test of
  `test_save_open_realtk.py` found it. First fully clean run of `tools/kaydet_ac_denetimi.py` (all sections 0).
- Engineering context: Pipe Design and Transfer Pump said "Mühendislik bağlamı değişti; yeniden hesaplayın" when a calculated project was
  opened unchanged, and Pipe Design said it right after a Basma/Emme "Hesapla" in a seawater project. `rules_changed` compared the
  velocity rules now in force with the rules frozen at the last calculation, but a calculation without a flow velocity (wall
  thickness, pump design) freezes no rule at all, so any existing rule looked like a change. It now compares only calculations that
  had a velocity (`snapshot_velocity`, shared with `freeze`). Also, opening a project clears the previous project's report
  snapshots before its pages are loaded (they were cleared afterwards, so the check ran against the old project's calculations).
  `tests/test_rules_changed_without_velocity.py` (no Tk) and a real-Tk test in `test_save_open_realtk.py`. Audit tool: only the tabs
  of the project's family are read and pressed (the Transfer Pump tab is hidden in a seawater project and refuses to report there,
  which was the remaining "tarihsel kayıt saklanamadı").
- Second real run of the save / open audit (differences fell from 640 to 6). Test fixes: the fake pages of `test_suction_v2_phase9.py` and
  `test_discharge_v2_phase8.py` had no `_standard_roughness_button` (added with "Standarda dön") so 7 tests failed; `reopen()` of
  `test_save_open_realtk.py` called `update_idletasks` on the window object instead of its Tk root. Audit tool: in a fire project it
  now reads, fills and presses only the fire page (it had pressed the hidden fuel tabs, whose calculations the program correctly
  refuses in a fire project: "Report system family does not match the calculation module", 27 "tarihsel kayıt saklanamadı" boxes),
  and it prints which code marks a page "engineering context changed" while a project is calculated or opened.
- Fixes found by the first real run of the save / open audit. (1) Suction & NPSH: opening a project did not restore "Sistem akışkanı"
  (a `#` comment on a long `;`-joined line of `load_state` swallowed the `_set_warning_fluid` call; it now runs as its own statement).
  `tests/test_no_code_hidden_in_comments.py` (no Tk) scans the program for any comment that hides code and checks by syntax tree that
  both pages call `_set_warning_fluid` in `load_state`; `tests/test_save_open_realtk.py` (real Tk) checks the round trip on the
  real pages. (2) The suction page no longer saves `hydraulic_valid` / `enpy_valid` (nothing read them and they said "a result exists"
  although results are cleared on open). (3) Context band: the fluid box falls back to the same display text as its list
  (`NATO F-76`) instead of the stored English name (`NATO F-76 Naval Distillate`), and follows the list when it is rebuilt with the
  context unchanged (a new process builds it before the language and the project are in place). (4) `tools/kaydet_ac_denetimi.py`
  pressed "Tüm Hesaplar (Word)" because its text contains "hesapla" (36 real save dialogs): only buttons that end in the verb are
  pressed now, every `tkinter.filedialog` call is answered "cancel" and listed (section W), the program's logged errors are copied
  into the report (section L, e.g. why "tarihsel kayıt saklanamadı" appeared), message boxes are listed once with a count, only
  the pages of the open project's family are read, table search boxes are neither typed into nor compared, and a page that says
  "engineering context changed" right after opening is explained in the report header. The 200 000-character case of
  `test_save_open_integrity.py` has a short test id (a long id broke the test on Windows: `PYTEST_CURRENT_TEST` is limited to 32 767
  characters).
- Save / open checks. `tests/test_save_open_integrity.py` (37 tests, no Tk): a saved workspace comes back exactly after close and
  reopen (Turkish letters, extreme numbers, a 200 000-character text, 12 save-open cycles), each namespace is read by its own decoder
  (transfer, system context, fire workspace, navigation) for all three families, an old project without the newer namespaces opens
  with safe defaults, a newer or damaged file is refused and the open project stays open. New tool `tools/kaydet_ac_denetimi.py`:
  runs the real program twice on a temporary data folder (second time as a new process), fills every input of a fuel, a seawater
  and a fire project plus the example project, presses every "Hesapla", saves, closes, reopens, and compares the inputs, the state
  the pages would save and the results of "Hesapla" with what was saved; its comparison helpers are tested without a window.
- New `tests/test_calculation_accuracy.py` (85 tests, 0.4 s, no Tk): the calculation engines are compared with references that do not
  use the program's own arithmetic — a separate Colebrook-White solver (143 Re × e/D points, worst difference 7e-12), the Moody chart,
  exact SI Darcy-Weisbach and Hagen-Poiseuille, `statistics` regression, closed-form algebra and hand-worked cases. It covers the
  laminar / transitional / turbulent limits (2300 and 4000, continuity), local losses, system head and pressure equivalent, ENPY and
  its boundaries, pipe diameter and DN choice, wall thickness (inverse check, bend allowance), transfer-pump regression and design
  sizing, foam and Hazen-Williams, unit conversions, the velocity and NPSH warning bounds, and the factory roughness / strength data.
  No calculation error was found. 20 deliberate one-line mutations of the calculation code were all caught. The YSH coefficients
  6.4×10⁶ (straight pipe) and 6400 (local loss) are pinned as 0.35 % above the exact SI constants, as in the Excel method.
- Turkish audit tool: section G listed 122 false alarms ("PY_VAR21" …). An entry or combobox has no `text` option; Tk answers
  `cget("text")` with the name of its variable. The collector no longer reads `text` from `TEntry`, `TCombobox` and `TSpinbox`
  (their shown value is still read through the variable); a caption that really shows a variable name is still reported.
- Two outdated tests updated (the surface table now shows the Turkish material and status names; the Basma page test lacked the
  head-distribution bar added in 0b849d3). A material label no longer repeats its name when the designation already contains it
  ("HDPE (PE100 (HDPE))" → "PE100 (HDPE)").

- Calculation history: selecting a record whose recorded findings carry a message with placeholders (a value issue "{property}:
  {status}", a rule finding "{name}: {status}", the D243 velocity limit) failed with `KeyError: 'property'` and the window showed
  "Beklenmeyen hata". The window now builds the text the way the warning panel and the report do (`history_presentation.finding_message`)
  and falls back to the plain recorded-warning text when a value was not recorded. The Turkish audit found it (it selects every
  record); it now reports any exception that reaches the window's callback handler as section H and counts it as a problem.
- Turkish audit, second round: the pipe-material lists of the Basma and Emme pages show the Turkish names too. These pages save
  the label of the chosen material in the project file, so a project saved with the old English label still finds its material
  (`saved_material_label`). The rule line under the page context shows the Turkish source document, and the frozen rule
  finding shows the Turkish rule name and note.
- Turkish version: the first run of the Turkish audit found factory library text still in English, now Turkish on the screen (the stored
  record is unchanged, a record the user edited is left alone). The rule list and the surface list showed the stored English names
  ("Galvanized Steel / New", "D243 Seawater Velocity Criterion", "DIESEL FUEL / Delivery") because their rows skipped the display
  mapping; the source list, the designation column and the old library windows skipped it as well. New Turkish texts
  (`i18n/catalog_text_library.py`): rule names, notes, source clauses and documents, surface names, the hydraulic reference materials
  and the steel/stainless descriptions, the ISO 8217 notes, the pipe standard descriptions, "Aluminium Brass" and the profile names
  (TL_FFS, TL_LT500, EVERLLENCE, WARTSILA, CUNI_REFERENCE). Material pickers no longer repeat a name ("Cast Iron (Cast Iron (asphalt
  dipped))" is now "Dökme Demir (asfalt kaplı)") and show Turkish names; the (hidden) project-context panel lists "Tatlı Su" instead of
  "Fresh Water [WATER]" and no longer shows codes in brackets. The audit tool now also scans every factory record of a fresh library
  database (`--statik` too) and, in the full run, selects rows in each library list to read the detail panes; identifiers such as
  `FRESH_WATER` are listed apart as information. `tests/test_turkish_library_labels.py` and a test that every factory record reads
  Turkish keep this from coming back.
- Turkish audit tool: `YSH/tools/turkce_denetimi.py` opens the program on a temporary data folder and collects every text it shows
  (all pages of fuel/fire/seawater projects, the calculated example, the validation messages after pressing each "Hesapla", every
  library window and category, project settings, history, new-project window, tooltips, message boxes) and reports English words,
  shown translation keys and unfilled `{placeholders}`; `--statik` checks the catalogues and factory records alone. The classifier
  (`tools/turkce_siniflandirma.py`, no Tk) and its tests (`tests/test_turkce_denetimi.py`) run anywhere.
- Boxes of the top band and of the project-settings selection form are as wide as their longest choice (24-52 characters, new
  `ui/widgets/choice_width.py`) instead of stretching over the whole row; the note "Aşağıdaki düğmelerle değiştirilir" now sits beside
  the material box.
- Project settings no longer ask for "Servis / Sistem" (fuel delivery / fuel suction / seawater cooling / fresh water cooling). No library
  rule is tied to a service, the Basma and Emme tabs already fix the line, and a fuel project offering seawater cooling contradicted the
  system chosen at project creation. Removed: the row in `EngineeringSelectionForm` (and its dead temperature/salinity branches), the
  "Servis / Sistem" line in the page header, the `engineering.select.service` / `engineering.service*` texts, the `service` entry of the
  frozen basis and its report row. A project file that still carries a service keeps it untouched (old files load as before); nothing
  shows or changes it. The manual's "Servis / Sistem" row is gone.
- Pipe strip: the amber "Güncel" tag and the note "kural kontrolü tamamlanmadı" were on for every project, because the app configures
  neither the manufacturing-tolerance nor the minimum-wall rule, so every Pipe Design result has the status "rule not configured". The
  strip now stays quiet for that status (`QUIET_RULE_STATUSES`, `rule_check_open` in `ui/pages/discharge_pipe_source.py`) and shows the
  note and the amber tag only for a really open check (source required, no standard wall, no candidate). The report still names the
  unset rules (tolerance allowance not applied, minimum limit not applied).
- Top context band of Pipe Design, Discharge and Suction (the "Akışkan · Boru · Kaynak" line): the opening button now reads
  *Seçimi değiştir ▸ / Seçimi gizle ▾* (it was *Değiştir ▸ / Gizle ▾*); the three ways of changing the choice sit on one row
  under both boxes and are named by what they do: *Proje ayarlarını düzenle*, *Yalnızca bu hesap için değiştir*, *Projedeki seçime dön*
  (was "Proje ayarları" / "Bu hesap için değiştir" / "Proje ayarlarını kullan", the first and last reading almost alike). The read-only
  material box gets a short note *Aşağıdaki düğmelerle değiştirilir*. *Projedeki seçime dön* now lives in that row, so while an update/keep
  decision is pending and the choices are folded only the explanation and the *Güncelle / Mevcut değeri koru* buttons stay in view.
  Keys: `disclosure.change_open/close`, `engineering.edit_project/edit_module/use_project` (also the title and button of the
  per-calculation dialog), new `engineering.material_hint`; the dead second definitions of `engineering.use_project` were removed.
- Four small clarity fixes from the hand check. (1) A project search without a match no longer says "Henüz proje yok" (with a
  picture that says so too): it shows the "Sonuç bulunamadı" picture, "Eşleşen proje yok" and a *Clear search* button
  (`EmptyState.set_image`, `set_content(..., helper)`). (2) The Discharge/Suction context line says *Kaynak: seçilmedi* when nothing is
  chosen yet instead of *elle girilmiş* (key `context.line.manual` removed). (3) Discharge and Suction: a *Standarda dön* button next to
  the typed roughness (enabled while the source is Manual) returns to the standard value of the selected pipe material. (4) The pipe
  strip's "Güncel" tag is amber, not green, while the Pipe Design result's rule check is open (the note says so); "Güncel değil" is
  written one way everywhere (`engineering.status.STALE` was "Güncel Değil").
- The project list in the left panel is now a list of two-line cards (new `ProjectCardList` in `ui/widgets/project_card_list.py`, replacing
  the two-column table): the name over the day and time it was last changed (*17.12.2026 · 13:20*). Before, the date column was cut
  (*2026-12-…*) and long names did not fit. A name that is too long ends in "…" and the tooltip has all of it; the open project's card has a
  turquoise bar and the selected card is dark. Enter or a double click opens, Delete deletes, the arrow keys, Home and End move, the wheel
  scrolls the list first. The scrollbar shows only when the cards do not fit. The list's selection, drawing and hint logic has no Tk in
  it and is tested without a window. `Tooltip` can now show at a given point and restart for a part of a widget; the `Project.Treeview`
  styles and `configure_project_tree` are gone.
- Fixed an endless layout loop on the Discharge page (also guarded on Suction and Transfer): at some window widths the page chose "wide", the
  cards then asked for more room, it chose "two columns", they asked for less, and so on about every 40 ms, so the window never settled. A
  layout change that only undoes the previous one, at the same width and within a quarter of a second, is now ignored (`ReflowDamper`).
- Fixed the pipe source strip crashing on every window resize with an "unexpected error" dialog (it read `wraplength` back from the label,
  which Tk answers with an empty string until it is set).
- The pipe source strip is now always one line high: the summary no longer wraps on a narrow window (its end is cut and the tooltip has the
  whole text). Its height used to follow the page width, and on the Suction page that took part in an endless relayout (about every 50 ms) in
  `test_fuel_link_current_stale_keep_update_wording[tr]`. Test fixes: the Table 8.9 window test looked for the Close button among the labels;
  the strip image tool now starts each page without the other page's Pipe Design results.
- Pipe source strip, after the first hand check: at the narrowest window the summary showed only "DN125" and cut the new size ("→ DN150"). The
  result list is narrower and starts with the size and revision (*1. DN150 · Revizyon 2 · EN 10220 / ISO 4200*), the Update / Keep actions and
  "Go to Pipe Design" are as high as an entry (new `Compact.<Module>Secondary.TButton` styles), so the line has the same height with or without
  them. The "Current" tag text was 3.4:1 on its tint and is now 6.1:1 (every tag is checked to be at least 4.5:1).
- New tool `YSH/tools/yerlesim_denetimi.py`: shows the Discharge, Suction and Transfer pages at five window widths and in three pipe source
  states (35 scenarios, one process each), counts the `<Configure>` events and stops a page that does not settle, writing the event log of the
  cycle. It runs at the program's own (not DPI aware) size, as the loops seen so far did.

- Discharge and Suction pages: the four-line "Boru Bilgileri" card is now one line, "Boru". Left to right: a Manual / Pipe Design switch
  (new `SegmentedControl`), the result to use (shown only while one is chosen or in use), a short summary of the values (*Di 206,50 mm · Q 25,00 m³/h*),
  a status tag (Current / Result changed / Manual / ...) and, only when the result changed, Update and Keep current values. A changed result
  shows the new size (*DN200 → DN250*). Without a Pipe Design result the line says so and offers "Go to Pipe Design". Nothing about linking,
  updating or keeping changed; the long texts (revision, full status) moved to tooltips. New tool `YSH/tools/boru_seridi_goruntuleri.py` saves
  a PNG of every state.

- Left panel and D243 logo another 10 % larger (panel 242 → 266 px, logo 194 → 213 px, project list columns with them). The window is 24 px wider
  (1446 × 900, minimum 1246) so the pages on the right keep their width.

- Safety factor table (Pipe Design, Emniyet katsayısı tablosu): redrawn as a quiet table. Türk Loydu Table 8.9 (Chapter 107, January 2022, p. 8-18) was
  checked cell by cell against TL's published rules, so the "legacy notes, verification required" warnings are gone: the window warning, the yellow
  A/B line on the Pipe Design page and the note in the formula panel (which now cites the table). The window explains A and B (clause 2.3.1: lowest of
  Rm / A and Rp0,2 / B; D243 uses only B), points to Table 8.1 for the pipe class, highlights the row of the project's material (stainless steel,
  carbon steel, steel above 400 N/mm²) and boxes the B cell equal to the B in use. A hand-typed B, a material the table does not cover (CuNi, copper,
  plastics) and a material that cannot be placed are said in one plain sentence; nothing is guessed. The report reference list now marks the entry primary.

- Scrolling: wheel and touchpad deltas smaller than one detent (a precision touchpad sends many) used to be rounded to zero and dropped, so touchpad
  scrolling stalled and then jumped. The page now moves in pixels (one 120-detent is still a tenth of the viewport) and carries the sub-pixel rest to
  the next event; tables inside a page collect small deltas into whole lines and hand them to the page at their boundary.
- Scrolling: every scroll step moves the content frame, which fired the scroll-region update and a full walk of the page's widgets (two Tk calls per
  widget). The region is now reconfigured only when its size changes, a widget's class is asked of Tk once, and widgets that cannot have children
  are not listed again.
- `performans_olc.py`: the scroll measurements go through the page's own wheel handler; in manual mode the wheel/touchpad events that reach a page are
  logged (delta values, gaps, handler time, time until the screen followed). `tk_karsilastirma.py`: the scroll cases now use content taller than the
  window and say when the measurement was invalid (the first version scrolled nothing, so its 0-5 ms figures meant nothing).

- Speed: a calculation snapshot decodes its frozen steps and context once (not on every Word-button/formula-panel refresh) and the typed-class
  hints are resolved once; the project's system family (locked at creation) is read from the database once per project, not on every label
  refresh; rounded buttons measure each text once instead of on every hover/focus/press event. Measured hot spots: Hesapla spent 0,5–0,8 s in
  snapshot decoding and project creation 1–2 s in family reads.
- New `YSH\tools\tk_karsilastirma.py` (standard library only): the same small timing test on Tk 9.0 (Python 3.14) and Tk 8.6 (3.13), themes and DPI
  modes, to separate Tk's own cost from the application's.

- Speed (measured on a Ryzen 5 3500U laptop on battery): the rounded button surfaces were drawn pixel by pixel in Python (621 512 calls, 3,6 s of
  the 6,5 s start). They now come from per-row intervals (`ui/widgets/rounded_geometry.py`, proven pixel-identical to the old rule for many
  sizes and radii in `tests/test_rounded_geometry.py`; about 50x faster in Python).
- Speed: formula cards (UI and Word report) cache their equation images, notes, fonts, the helm wheel and the finished card PNG
  (`reporting/formula_card.py`), so the same card is drawn once instead of on every refresh.
- `performans_olc.py --teshis`: control windows, `<Configure>` event counts and a hide-and-time bisection that locates the cost of a window
  resize inside Tk; also compares Hesapla with and without the head-distribution bar; measures mouse-wheel scrolling (as is, without the
  content `<Configure>` handler, with the button/other pictures switched off, and in an empty window as a control). `--senaryo` times
  scrolling on Basma and Boru Tasarımı too.

- New measuring tool `YSH\tools\performans_olc.py` (no change to the app itself): finds where the app stalls. A 16 ms heartbeat on the Tk loop plus a
  sampler thread record what the main thread was doing whenever the loop is silent for more than 50 ms; `--senaryo` drives tabs, Basma, the formula
  panel, keystrokes and window resizing and times each step; `--profil` gives a cProfile dump. Runs on a throw-away or copied data folder only.

- Yardım → Hakkında: "Abdulhadi Şahin tarafından yapılmıştır." (EN: "Made by Abdulhadi Şahin.") and the product version line.
- Basma: "Sistem yüksekliğinin dağılımı" — one stacked bar under the Hs relation line shows how much of the pump discharge head is static
  height (Hgeo), pipe friction (hf) and local losses (hL), with value and percent written in a legend (never colour alone). It appears only for a
  current result and disappears when an input changes. Presentation only: `core/head_breakdown.py` (pure shares), `ui/widgets/head_breakdown_bar.py`.

## D243 V4.5.0 — material chosen once, usability slices, library steps 18–21 (2026-12-16)

- Left panel (Projeler) is 10 % wider: 220 → 242 px, logo 176 → 194 px, project list columns 142/86 → 156/95 px; the window default/minimum width grew by the
  same 22 px (1400/1200 → 1422/1222) so the work area on the right keeps its size.
- Basma / Emme: saving only the fluid in Proje Ayarları no longer turns the roughness source to "Manuel" (a project without a roughness record leaves
  the pages in "Standart"; the material chosen later then fills ε without a second selection).
- A project with a saved Boru Tasarımı state no longer opens "changed" (no save question on closing): helpers nested in `load_state` used to
  switch the load's own dirty suppression off; they now restore the previous state.
- Library: values are shown as recorded, not rounded to two decimals (the GRE roughness 0,005 mm read "0,01", 0,015 read "0,02") in the detail
  panel, the fluid property cards and the roughness column (`exact_number`).
  The library visibility test now expects the recorded form (1,7 · 4,3 · 3 cSt) instead of the old two-decimal padding.
- The pipe material is asked **once**. A material picked on Boru Tasarımı, Basma or Emme becomes the project's material (Proje Ayarları, its
  roughness record, the seawater rules) and appears on the other pages, so the user no longer picks it again for ε; Proje Ayarları reach the pages
  the same way. A project whose material was chosen on the tabs (Proje Ayarları still *Seçilmedi*) takes it when opened; the example project
  does the same. The Basma and Emme material lists are scoped by project family like the other lists (`material_chosen`, `show_material`,
  `adopt_page_material`, `ProjectPersistenceService.mark_clean`; `tests/test_material_follows_everywhere.py`).
- Basma / Emme: the pipe card is now titled **Boru Bilgileri** and its Manual / Linked choice and source list are always visible; the
  `Değiştir ▸ / Gizle ▾` button is gone (linking no longer needs two steps).
- Basma / Emme: a gray line beside the kinematic viscosity shows the recorded range of the chosen fluid (F-76 1,7–4,3 cSt at 40 °C), like the
  density and Pb lines. Information only: the viscosity is typed by the user (it depends on the working temperature, which is not asked).
- Emme: a saved project with an empty Pb opens with the Pa unit (a saved unit is kept only beside a typed Pb).
- Project settings: changing the pipe material now moves the roughness (ε) on the Suction and Delivery pages. Before, ε stayed at the old
  metal's value (ST37 -> AISI 304L left 0.045 and showed "Güncel Değil", with no button to accept the new one). A value that is empty or
  still the library value follows the new material; a value the user typed is kept and marked outdated; a record without a value or a
  material without a record leaves the library ε empty instead of carrying the old metal's (`EngineeringContextController`,
  `tests/test_roughness_follows_project_material.py`).
- Library list: a property row without an approved default shows the source's own nominal or range (for example `100,0 Pa @ 20,0 °C`,
  `74,0 … 138,0 Pa`) instead of "Kaynak Gerekli"; only a record with no number still says so (`property_value_text`).
- Project material: one example of each other kind of pipe is now in the factory library (Galvanized Steel, Copper, Aluminium Brass, GRE, HDPE,
  PVC, Cast Iron), so the roughness record and the seawater velocity rule follow from the single material choice for them too. They are hydraulic
  examples (no strength value): they are not offered in Pipe Design, and a fuel project still lists only the steels (a fire project lists all but
  Cu-Ni, a seawater project all). The Hydraulic Institute roughness table (Table 3.A.1, updated 2024-07-19) is written into the library with its
  reference: GRE takes the fiberglass value 0.005 mm (it had none), Cu-Ni 70/30 and aluminium brass get records (the table's brass or copper tubing
  value), and the table is added as a cross-check note to the records it confirms (their values and sources are unchanged). Library schema 21
  (`add_roughness_table`; changed values/notes and deleted records are left alone).
- Suction (Emme) tab: the Pb unit box now opens with Pa (PE stays bar); the vapour pressures it is typed from are 100 Pa ... 2.3 kPa.
- Suction (Emme) tab: a gray information line beside **Pb** shows the vapour pressure recorded for the chosen fluid, in Pa and bar with
  its temperature and source (F-76 about 100 Pa = the project's own calculation document; F-44 / JP-5 74-138 Pa from EPA AP-42 and the National
  Academies Press; fresh water 2339 Pa and seawater 2291 Pa from ITTC 7.5-02-01-03, all at 20 °C). Information only: Pb is never filled in, the
  user types the value. DMA/DMZ/DMB show nothing (their safety data sheets give only upper bounds). The four values are library records
  (`vapor_pressure`, no default, kept out of `references()`), with the sources and cross-checks in their notes (Turkish in the library);
  an existing library gets them once through library step 20 (`add_vapor_pressure`, `INSERT OR IGNORE`; a deleted fluid is not
  recreated, an edited or deleted record does not return). Library schema version 20; `engineering.vapour_hint_*` texts (TR/EN).
- Project settings ask for the pipe material **once**: "Boru Malzemesi" is now a library material (AISI 304L, ST37,
  CuNi10Fe1Mn, ...). The separate "Yüzey Durumu" and "Mekanik Malzeme" questions are gone. The kind of metal is recognised from
  name and designation (`engineering/pipe_material_family.py`: stainless, carbon steel, Cu-Ni 90/10 and 70/30, galvanized, copper,
  aluminium brass) and gives the Hydraulic Institute roughness record (`EngineeringCatalogService.surface_for_material`) and, in
  seawater projects, the material the velocity rules are written for - before, a chosen CuNi10Fe1Mn never matched the Cu-Ni
  rules. A material that is not recognised links no roughness record and no material-specific rule (nothing is guessed; ε is typed
  on the page); the page band says so. A project saved with only a roughness record keeps it until a material is chosen. The
  unused `engineering.select.strength_material`, `.select.mechanical` and `.mechanical_material` texts were removed, and the
  `engineering.material_notice` / `engineering.no_roughness_record` texts added (TR/EN).
- Material library: **AISI 316 (EN 1.4401, X5CrNiMo17-12-2, UNS S31600)**, Rp0,2 205 MPa (EN 10216-5 / EN 10217-7), roughness
  0,015 mm like the other stainless entries. A new library seeds it on first use; an existing library gets it once through
  library step 19 (`add_aisi_316`, `INSERT OR IGNORE`; a material the user stored under the same designation is kept and a deleted
  one does not return). EN 1.4307 (X2CrNi18-9, 304L, 180 MPa) was already in the library as AISI 304L and is not duplicated; the
  list shows "AISI 316 (1.4401)". Wall thickness: TL Table 8.6 is titled for austenitic stainless steel pipes in general, so
  AISI 316 / 1.4401 takes the same minimum wall and ISO 4200 rows as 316L/304L (`wall_standards.STAINLESS_CODES`).
  Library schema version 19 at that step.
- Tab marks: the "done" mark is now "●" instead of "✓" (it came from another font and looked thin and small next to "○");
  the open mark stays "○".
- Example project: **Dosya → Örnek Projeyi Aç** (and a button in the empty project list) creates "Örnek proje" - an F-76 fuel
  project whose four tabs are filled and calculated: Boru Tasarımı (AISI 316L, 120 m³/h, 168,3 mm, 16 bar, 3D bend),
  Transfer (480 m³ in 4 h = 120 m³/h; %115 block 138 m³/h), Basma (85 m, 12 m, 6 × 90° elbow, 2 × butterfly valve, 1 × tee)
  and Emme (12 m, 1,5 m, PE 1,013 bar, Pb 100 Pa, 2 × elbow, 1 × butterfly valve); Basma and Emme take diameter and flow
  from the Pipe Design result, and F-76 density 838 kg/m³ and 3,0 cSt are typed (the program never fills them from the library). Description: "Gösterim amaçlı değerler; gerçek gemi verisi değildir." Each tab is filled on
  its own and a tab that fails is named in a warning. A second example becomes "Örnek proje (2)". Nothing in a formula or
  a library changes (`ui/example_project.py`; `EmptyState.set_action`).
- Abbreviation hints: the symbols that were not spelled out on screen now explain themselves on hover - ΣK (Basma and Emme
  toolbars and result lists), "ENPY marjı" (Emme details), ENPYg (Emme, text now expands it) and Rp0,2 (Boru Tasarımı value
  and source labels), TR and EN, each ≤ 120 characters. Labels that already carry their name (hf, Vtransfer, tdef, Re, DN) get
  none. Same `guidance.*` mechanism as the existing hints (`localize_guidance`), so values and calculations are unchanged.
- Inline input validation: an entry whose text the calculation would reject turns red (border and pale fill) and, once
  typing rests for 600 ms, a hint beside the caret gives Hesapla's own reason (e.g. "Hacimsel debi sıfırdan büyük olmalıdır.");
  correcting the number clears the mark at once. Untouched empty fields stay neutral, values set by the program (project
  load, clear) reset the mark, and the bend radius is checked only for a manual radius. Applies to Boru Tasarımı, Basma,
  Emme (loss and ENPY), the Transfer design and empirical capacity inputs and the %115 block. It is presentation only: the
  rules (`INPUT_RULES`) use the same parser and limits as the calculations and a test compares each table with the real
  validators, so Hesapla, saving, Word output and unsaved-change tracking are untouched
  (`ui/widgets/inline_validation.py`; `Tooltip` accepts a callable text and `show_now()`/`hide()`).
- Pipe Design, wall thickness: safety factor, weld factor, corrosion allowance and bend sit behind one "Gelişmiş ▸" line
  below the always-visible pipe and material inputs. While folded it shows their values on one line (*Emniyet 1,8 · Kaynak 1,0 ·
  Korozyon 1 mm · Bükme 3D*); a validation error in one of them opens the fold (`AdvancedGroup.expand`). The "TL A/B
  kaynak doğrulaması gerekli" warning stays visible. The two folded groups sit side by side below the bar and stack on a
  narrow card. Values and calculations are unchanged.
- Ribbon: **Sil** sits apart from the other project commands behind a divider line, and its confirmation names the
  project ("“…” projesi silinsin mi?"), shows a warning icon and defaults to *Hayır*, so Enter no longer deletes. Sil still
  acts on the project selected in the list, which the question now makes visible.
- Calmer pages (first slice of the usability plan): tab titles carry a mark - "✓" once the tab holds a current result,
  "○" while it has none (`MainWindow._tab_mark`, refreshed 300 ms after edits and calculations); the fluid/material band
  of Pipe Design, Basma and Emme is one summary line (Akışkan · Boru · Kaynak) with "Değiştir ▸" opening the choices,
  while a pending Update/Keep decision stays in view; the Boru Kaynağı card shows its status and applied values, folds
  the mode/source choices behind "Değiştir ▸" and, without a Pipe Design result, offers "Boru Tasarımı'na git"; the
  roughness source, pipe material, roughness and service fluid of Basma and Emme sit behind "Gelişmiş ▸" with a one-line
  summary (`ui/widgets/advanced_group.py`). Labels, boxes and units stay on one line. Values and calculations are unchanged.
- Yakıt Transfer Tulumbası page: the dropdown and its help paragraph are replaced by two selectable cards
  (*Tasarım kapasitesi*, chosen by default, and *Ampirik kapasite tahmini*; `ui/widgets/mode_cards.py`, they stack instead
  of wrapping text on a narrow window). What each estimate is not now sits in its result card (*Varsayılan tasarım marjı
  uygulanmaz.* / *Bu bir tahmindir…*); the reference ships and the regression chart are folded behind
  "Referans gemiler ve regresyon ▸" (empirical mode only, with a one-line summary: count and factory/customised list);
  the %115 block uses the same card as the other inputs and carries its assumption in its result card. Calculations,
  saved states and snapshots are unchanged; the Transfer result is still not passed to any other tab.
- Basma / Emme: **Hesapla** no longer stops with "İşlem kullanılamıyor…" when the project's fluid is not among the
  fluids the page can offer (removed, inactive or without density data, typically in an older project). The page then
  uses the typed density and viscosity as entered, and the context line marks the fluid "(listede yok)". A real
  refusal now names its cause (fluid required, or the technical reason).
- Pipe Design: an "EN 10220 / ISO 4200 (PDF)" button in the page header opens the bundled
  `resources/standards/EN_10220_ISO_4200.pdf` in the system PDF viewer (new `ui/standard_documents.py`,
  `SectionHeader.set_action`). The folder is packaged with the exe; a missing file or viewer gives a message with the
  expected path. The PDF itself is a licensed document: `.gitignore` keeps `resources/standards/*.pdf` out of git, so it
  is copied into that folder by hand (README.txt there) and is bundled when the exe is built.
- Hand-test findings (dcb51cf): a manual wall is labelled "Manuel et kalınlığı" on the Pipe Design card, the selection
  card and in the Word report (a recommended wall stays "Tavsiye edilen et kalınlığı"); the report's source line no
  longer shows the English "Pipe Design"; the Word report writes the TL table minimum that the screen applies
  ("TL Kısım 107 (Ocak 2022), Tablo 8.6: minimum 2,00 mm.") instead of "rule not configured"; a manual wall that is
  not in the standard list no longer sits next to "Standart listede bulundu". Library lists: columns keep their
  headings whole and give way by slack (never leave the window), the plan is redone on every resize, and the list
  pane takes the free room of a larger window (navigation 196–250 px, details 320–400 px).
- Combined Word report: a new "Tüm Hesaplar (Word)" button in the post-calculation row of the four fuel tabs and a
  Project-menu item write the current results of Pipe Design (diameter, wall), Transfer (design, empirical),
  Discharge and Suction (hydraulics, ENPY) into one `.docx` with a scope table; stages that are not calculated or
  whose result changed are listed as gaps and never written. `render_word` was split into reusable parts (single-report
  output is byte-identical); `render_combined_word`, `export_combined_word`, `save_combined_word`,
  `MainWindow._stage_snapshots`.
- Factory lists (library version 18, `add_factory_lists`): every installation has the ten reference ships of the
  project's Table 5 (the regression y = 0,0582x + 5,9436, R² = 0,7743 of the document is reproduced) and the four
  local-loss components with their K (Kelebek Valf 2,15; 90° Dirsek 0,50; 45° Dirsek 0,27; T Bağlantı 0,70). The user
  can change, add and delete them; "Fabrika Ayarlarına Dön" (ship list on the Transfer page, "Listeyi Düzenle" in the
  local-loss item dialog of the Discharge and Suction pages) restores the factory values and keeps the user's own
  records. Data: `core/factory_defaults.py`; `pump_references.factory_key`; new table `local_loss_components`
  (`LocalLossComponentRepository`, `LocalLossComponentService`, `LocalLossComponentsDialog`). The item dialog gained a
  "Listeden seç" picker; the quantity stays the user's.
- Formula view: the Formül button after a calculation (Pipe Design) shows only that calculation's formulas (the wall
  card: σ, s0, c, b, s); the page's bottom button opens one scrollable window with every formula of the tab. The
  Previous/Next/selector navigation is removed (`FormulaReferencePanel.open_steps`, `_focus_step_ids`).
- Wall thickness card: "Et kalınlığı" is now "Minimum et kalınlığı" and "Seçilen et kalınlığı" is "Tavsiye edilen
  et kalınlığı" (also in the Word report row and the selection panel).
- Word reports: the "Kaynaklar ve Doğrulama" table no longer prints "Doğrulanmadı" (a source that is not verified
  simply shows no status; verified statuses are still written).
- Pipe design formula view: the two table look-up steps ("Pipe inside diameter", selected standard "Wall
  thickness") that had no formula are removed; the pipe record's dimension source moves to the actual velocity
  step. Saved snapshots keep their frozen steps.
- Fluid names: the Turkish display name of NATO F-76 is "NATO F-76" (stored name unchanged).
- Pipe design formula view, second pass: the corrosion allowance (c), the no-bend note and the separate
  tolerance / minimum steps are gone. The bend step appears only when a bend allowance is used; c, b, the applied
  tolerance and the configured minimum are variables of the wall thickness step, which also carries their sources.
  The wall thickness equation with a configured rule (s = max(...)) is now a designed card in the formula view.
- Word reports: every formula is a designed navy/gold picture (the supplied artwork or a card from
  `reporting/formula_card.py`); the grey text banner and the black Matplotlib picture are removed (`_formula_paragraph`,
  `_math_png`, `WORD_MATHTEXT`, `MATH_WORDS`). Colebrook, fire foam, Hazen-Williams, transfer and the configured
  wall equations were added to `reporting/equations.py::MATHTEXT_LINES`. Steps without a value (saved bare "c", "no bend") are
  not written. The artwork is trimmed to its content and drawn at the same scale as the cards.
- Word reports: the symbol columns and substitution lines use the shared subscript words, so σallow, Ktotal,
  Cfoam, Qsolution, Qwater, Vfoam show as σmüs, Ktoplam, Cköpük, Qçözelti, Qsu, Vköpük; s0, da, pc, Di, hf ... get real
  subscripts and the numbers in substitution lines are rounded like the tables.
- Batch pipe diameter table: numbers are centred and a wall thickness column (catalog wall of the recommended DN)
  is added.
- Library, Pipe sizes list: columns are Standart, DN, Dış Çap, Et, İç Çap (instead of Kayıt / Değer / Kayıt
  sahipliği / Doğrulama / Aktif), sorted by standard and size; ownership and status stay in the detail pane.

- Turkish display: NPSH is written ENPY everywhere it is shown (Turkish only; the English interface keeps NPSH and the
  engineering symbol ids are unchanged). The required value is shown as ENPYg (symbol `NPSHr`), the available one as
  ENPYm.
- Library lists: no list has a Doğrulama or Aktif column any more (`displaycolumns` per category; filters and the detail
  pane keep both). The corrosion-allowance circuit list lost its Aktif column too.
- Pipe design, wall thickness selection: after the minimum wall is calculated, a new "Et Kalınlığı Seçimi" card lists
  the three nearest standard walls that are not below it (material table first - EEMUA 234/1 16 bar for CuNi, ISO 4200
  for 316L/304L - otherwise the selected pipe standard's rows for the entered outside diameter; the Turk Loydu minimum
  raises the governing minimum). The user keeps the recommended wall or types a manual one (validated against the
  minimum and the bore; a non-standard value is accepted with a warning). The final wall is published to the hydraulic
  pages (`apply_recommended_wall` prefers it over the table nominal), recorded in a new `wall` snapshot and shown in the
  Word report with the selection method. New: `engineering/pipe_design/wall_selection.py`,
  `PipeDesignService.wall_options`, `ui/pages/pipe_wall_choice.py`, `ui/widgets/wall_selection_panel.py`; saved page
  state gains `wall_options`, `wall_choice`, `wall_choice_mode`, `wall_manual_mm`.
- Word report review (findings from the report of the previous version): "Kaynak Gerekli" / "Kural yapılandırılmadı"
  warnings now name the item and the reason ("Üretim toleransı kuralı için doğrulanmış kaynak gerekli; tolerans
  payı hesaba katılmadı.", context "Boru Tasarımı · Üretim toleransı"; same for minimum wall, allowable stress and the
  standard nominal wall) from the frozen rule `detail` code (`report.rule.*` keys, TR/EN); the nameless "Kural kontrol
  durumu" row is replaced by one row per rule. The Referanslar table no longer prints the long Türk Loydu address: the
  document cell carries a short clickable host link (`turkloydu.org`, full address as link target). The English
  library notes "Stored library dimensions; verification is not inferred." and the hydraulic wall notes now show Turkish
  text (`i18n/catalog_text.py`; `WALL_NOTES` in `discharge_source_adapter.py` are fixed strings). The library material
  standard is listed once in Kaynaklar ve Doğrulama (the second producer in `engineering/formula/pipe.py` is deleted;
  `pipe_material_source_steps` is the single source). σallow shows as σmüs everywhere (already fixed earlier).
- Hand-test findings on the wall thickness commit: the Boru Tasarımı Word report no longer lists the replaced library pipe
  next to the chosen wall (one "Seçilen et kalınlığı", one "Anma çapı"); a chosen wall on the same outside diameter keeps
  the library DN (`apply_recommended_wall`), otherwise the synthetic name is "OD 88,9" (decimal comma in Turkish);
  "Boru standardı" shows the library name ("EN 10220 / ISO 4200", `engineering/pipe_design/standard_names.py`, also on the
  Basma pipe-source line); "Boru seçimi revizyonu" is a whole number; the standard wall check is one row "Standart et
  kalınlığı | Standart listede bulundu" instead of a raw "Hesap durumu | MATCH". Emme: the required-value field reads
  "Gerekli ENPY ENPYg (isteğe bağlı)". Notebook tabs narrow their padding on small windows so titles are not cut
  (`tab_padding`); library list columns widen to their headings and cell texts (`ui/widgets/tree_columns.py`) and text
  columns share the free room. `tests/test_batch_pipe_diameter_ui.py` compares `str(column anchor)` (Tk 9 returns Tcl_Obj).

## D243 V4.0.0 — clean-up before release

- Lubricating oil removed (fluid, its two velocity rules, service option, system-context option);
  the unreproducible default "Servis / Sistem = Yağlama Yağı" is gone with it. Libraries created
  before this change keep the rows; delete `libraries.db` (or let a v15 file be retired) to drop them.
- Library migration chain (v5–v16) replaced by a single baseline: `database/library_schema.py`
  creates the final schema and all factory data in one atomic step. A library file older than
  version 16 is moved (not deleted) to the `backups` folder and a new one is created, so
  edits made in an older library are not carried over. Removed `database/library_v5…v16.py`,
  the historic pipe-size copy/transform, `PipeSizeService.LEGACY_STANDARD_NAMES` and
  `tools/catalog_completeness_audit.py`; the material seed values moved to
  `services/material_seed.py`.
- Library v16: the four residual-fuel grades without density data (RMA 20, RME 180,
  RMG 380, RMK 500) and their heavy-fuel Everllence rules are removed (factory rows
  only; user fluids are untouched). A copy of the record is in `docs/arsiv/`.
- Removed unfinished or unused code: the nozzle request/calculation stub and its source
  record, the permanent "seawater Hazen-Williams unverified" warning, the old
  calculation-history ("legacy record") path, `CalculationService`, `ProjectWorkspaceService`,
  `SettingsDatabase`, `DeleteProjectDialog`, `EngineeringResult` and several unused helpers.
- Project settings: the rule-scope panel is shown only for fire and seawater projects.
- Library v17: the factory D243 seawater velocity criterion (3 m/s, `D243_SEAWATER_MAX`) is added by
  numbered step 17 (idempotent; a v16 library is upgraded in place, baseline stays 16).
- Toolbar: nine icons regenerated at one size with readable labels (`resources/icons/toolbar/`,
  `tools/toolbar_ikonlari_uret.py`); the labels "Malzemeler" and "Sabitler" are shorter, the full names stay
  in the tooltips.
- Formulas: every equation is drawn as a designed card (`reporting/formula_card.py`, moved from `ui/widgets`); the English subscript
  words (allow, pump, fuel, total, quantity) are shown in Turkish in the Turkish UI and reports
  (`reporting/equations.py::localized_mathtext`, `localize_symbols`); symbol identifiers stay neutral.
- Documentation: user and developer guides corrected (schema 17, branch names, formula and icon notes, the
  missing TL Tables 8.4/8.5 for steel minimum wall).

## D243 V2 — library v13–v15 and formula sources

- Library v13: ASME B36.19M SCH 10S and SCH 5S pipe standards (DN10–DN600).
- Library v14: 316L Rp0,2 190 MPa (EN 10216-5 / EN 10217-7); standards renamed
  "EN 10220 / ISO 4200", "ASME B36.19M SCH 10S", "ASME B36.19M SCH 5S".
- Library v15: 304L Rp0,2 180 MPa (EN 10216-5, ASTM A312 gives 170); ASME DN125
  outside diameter 141.3 mm. Migrations touch untouched factory rows only.
- Formula view shows the material strength source and the readable pipe standard
  name; the Di step now follows D.

## D243 V2 — Phase 8A

- Added an immutable, source-backed engineering-warning rule architecture with
  ERROR, ENGINEERING_WARNING, and CRITICAL_WARNING taxonomy.
- Added MAN / Everllence recommended velocity ranges and the ANSI/HI NPSH
  comparison rule as domain definitions only; no warning UI is included.

## D243 V2 — Phase 7

- Added direct `Hacim [m³]` and `Kütle [ton]` new-ship input modes to Transfer
  Pump. Ton input uses the fixed D243 V2 basis `0.83 t/m³` and preserves full
  precision before entering the existing regression path.
- Added the separate reference output `Q12 = V / 12`; it does not replace the
  regression prediction or existing emptying-time calculation.

## D243 V2 — Phase 6

- Added persisted D243 bend-radius modes (`1.5D`, `2D`, `3D`, `5D`, `10D`, and
  Manual) with a default of `3D`.
- Automatic modes now derive `R = multiplier × da`; Manual keeps a user-entered
  positive radius. The established bend-allowance formula is unchanged.
- Added Formula View audit context and an explicit D243-only convention note;
  no Türk Loydu 3D requirement is claimed.

## D243 V2 - Phase 5 Safety Factor B

- Safety factor `B` visibly defaults to 1,80 and remains manually authoritative.
- Added an informational Türk Loydu Bölüm 8, Tablo 8.9 reference dialog and
  formula note; no automatic B/material/pipe-class selection was introduced.

## D243 V2 - Phase 4 Weld Factor v

- Weld factor `v` defaults to 1,00, remains manually editable, and the entered
  value remains authoritative in the existing wall-thickness calculation.
- Added an informational Türk Loydu note to Formula View. No pipe-type logic,
  lookup table, or automatic update based on pipe standard or circuit exists.

## D243 V2 - Phase 3 Circuit Corrosion-Allowance Defaults

- Added the editable `Devre / Korozyon Artımı Kütüphanesi` with D243 product
  defaults: Yakıt Devresi 1,00 mm, Deniz Suyu Devresi 3,00 mm, and Kazan Blöf
  Devresi 1,50 mm.
- Pipe Design now persists a circuit selection, displays default and used `c`
  separately, and keeps manual `c` overrides local to the calculation.
- These are editable D243 defaults, not claims of mandatory external-standard
  requirements. The visual redesign remains deferred.

## D243 V2 - Phase 2B Visible Pipe Standard Selection

- Added a Turkish `Boru Standardı` selector to Pipe Design and to the Pipe Size
  Library dialog, both populated from active standard entities.
- Pipe recommendations now query only the explicitly selected standard; the
  selected standard is shown with the recommendation and is saved in project
  page state. Legacy V1 state with no standard still defaults to EN 10220.
- Pipe-library rows are filtered by the selected standard and new geometry is
  explicitly attached to that standard. ISO 1127 production geometry remains
  intentionally absent.

## D243 V2 - Phase 2A Standard-Based Pipe Library Architecture

- Added standard-owned pipe-library schema version 3 with `pipe_standards` and
  standard-scoped pipe geometry natural keys.
- Migrated legacy free-text EN 10220 rows to the canonical `EN_10220` standard;
  preserved unknown historic labels as explicit legacy metadata instead of
  assigning an unverified standard.
- Kept EN 10220 as the invisible compatibility default for the existing Pipe
  Design workflow. No ISO 1127 production data or standard-selector UI was
  added; both are deferred to Phase 2B.

## D243 V2 - Phase 1 Product Foundation

- Introduced D243 visible product identity without renaming the YSH package.
- Fixed the visible interface to Turkish and removed the language selector.
- Added centralized two-decimal, Turkish-comma display formatting while
  preserving internal calculation and database precision.

## Epic 7 - Pipe Diameter and Wall Thickness

- Added approved pipe diameter, DN recommendation, and wall thickness formulas.
- Added a service-backed Pipe Diameter and Wall Thickness workspace page.

## Epic 6 - Material and Engineering Data Library

- Added local versioned SQLite storage for materials, pipe sizes, and editable
  engineering constants.
- Added validated domain models, repositories, service layers, initial
  material/constant seed data, and Library menu dialogs.
- Added isolated automated tests for the new engineering data library.

## Epic 5 - Engineering Core Foundation

- Added explicit Version 1 unit conversions using SI internal units.
- Added reusable engineering validation and six-decimal display precision tools.
- Added reusable engineering result and traceability-message structures.
- Added deterministic engineering-core pytest coverage.

## Epic 4 - GUI Foundation and Open Project Workflow

- Added reusable ttk status-bar and project-summary widgets.
- Added the service-backed Open Project dialog with keyboard navigation.
- Added active-project opening and closing workflows in the main window.
- Added display-independent tests for opening, ordering, empty lists, and
  closing active projects.

## Python 3.14 Migration

- Set Python 3.14 as the official YSH runtime.
- Removed Python 3.12 as a supported project target.
- Updated the test command to `py -3.14 -m pytest`.

## Epic 11 - First Windows Test EXE Packaging

- Added central per-user runtime paths for SQLite databases, logs, and backups.
- Added local startup-error logging and packaged-resource path resolution.
- Added reproducible PyInstaller onedir specification and build documentation.

## Epic 12 - Input and Usability Improvements

- Added central point/comma engineering-number parsing for all numeric UI inputs.
- Split Pipe Design into independent diameter and wall-thickness calculation actions.
- Added an offline translation registry with English messages and Turkish registration support.

## Epic 12 Final Completion

- Split suction-line loss from ENPY evaluation without changing engineering formulas.
- Added scoped, non-global mouse-wheel ownership for pages and editable Treeviews.

## Epic 3 - Project Management and Test Foundation

- Added complete ProjectService CRUD and validation workflows.
- Added duplicate project-name prevention with case-insensitive matching.
- Connected New Project creation from the File menu through SQLite persistence.
- Updated the active-project title and status message after project creation.
- Added isolated pytest coverage for project models, repositories, and services.
- Added the test command: `py -3.14 -m pytest` (requires pytest in the active
  Python 3.14 environment).
## D243 V2 — Phase 8B

- Added stable fluid and line-role context for the enabled engineering warning
  rules, with persisted Pipe, Discharge, and Suction selections.
- Added reusable result-preserving presentation for source-backed engineering
  and critical warnings, including simultaneous suction velocity and ENPY/NPSH
  findings.
- Kept formulas, database schema, material-specific rules, and Transfer Pump
  warning behavior unchanged.
