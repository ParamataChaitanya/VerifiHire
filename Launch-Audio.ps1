Set-Location $PSScriptRoot
$env:VERIFIHIRE_WHISPER=(Resolve-Path "../../work/whisper-base-en").Path
& "../../work/audioenv/Scripts/python.exe" -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8504
