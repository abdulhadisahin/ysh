# Basarisiz 28 testin her biri icin TEK SATIR neden yazar.
# Kullanim (repo kokunden):  powershell -File YSH\tools\test_hatalari.ps1
Push-Location YSH
python -m pytest `
  tests/test_compact_numeric_inputs.py tests/test_discharge_pressure_ui.py tests/test_fire_phase5_live_ui.py `
  tests/test_hydraulic_fluid_selection_ui.py tests/test_pipe_semantic_localization_corrective.py `
  tests/test_project_catalog_selection.py tests/test_startup_button_contract_phase16.py `
  tests/test_suction_v2_phase9.py tests/test_transfer_pump_v2_phase10.py tests/test_ui_polish_phase15.py `
  -q -p no:cacheprovider --tb=line -o faulthandler_timeout=120 2>&1 | Tee-Object -FilePath ..\test_hatalari_sonuc.txt | Out-Null
Pop-Location
Get-Content test_hatalari_sonuc.txt | Where-Object { $_ -match '^(/|[A-Za-z]:).*(Error|assert)|passed|failed' } | Select-Object -First 60
