# Hizli test: yalniz kabuk/duzen/ekran testleri. Takilan testi 60 sn sonra gosterir.
# Kullanim (repo kokunden):  powershell -File YSH\tools\hizli_test.ps1
$ErrorActionPreference = "Continue"
$filtre = "toolbar or sidebar or header or engineering or suction or transfer or pipe_design or project_engineering or seawater or localization"
python -m pytest YSH\tests -v -p no:cacheprovider -o faulthandler_timeout=60 -k $filtre 2>&1 |
    Tee-Object -FilePath hizli_test_sonuc.txt
Write-Host "`n--- Son 25 satir ---"
Get-Content hizli_test_sonuc.txt -Tail 25
