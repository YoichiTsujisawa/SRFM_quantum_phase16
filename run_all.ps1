Write-Host "======================================="
Write-Host "SRFM Quantum Phase16 Pipeline"
Write-Host "======================================="

python .\scripts\01_import_phase15_diagnostic_landscape.py
python .\scripts\02_select_phase16_hardware_cases.py
python .\scripts\03_build_phase16_validation_circuits.py
python .\scripts\04_run_ideal_and_noisy_simulation.py

Write-Host ""
Write-Host "======================================="
Write-Host "MANUAL STEP REQUIRED"
Write-Host "Run IBM hardware scripts manually:"
Write-Host ""
Write-Host "05_prepare_ibm_runtime_jobs.py"
Write-Host "06_collect_ibm_hardware_results.py"
Write-Host "06b_repeat_ibm_hardware_results.py"
Write-Host "======================================="
Write-Host ""

Pause

python .\scripts\07_compute_hardware_diagnostic_drift.py
python .\scripts\08_analyze_basis_sensitivity.py
python .\scripts\09_make_phase16_figures.py
python .\scripts\10_build_phase16_summary.py

Write-Host ""
Write-Host "======================================="
Write-Host "Phase16 pipeline complete."
Write-Host "======================================="