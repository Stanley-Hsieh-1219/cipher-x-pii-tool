@echo off
title CIPHER-X PII De-identification Tool
echo.
echo  ╔═══════════════════════════════════════╗
echo  ║   ⚡ CIPHER-X — PII Redaction Tool    ║  
echo  ║      Powered by Streamlit + PyMuPDF   ║
echo  ╚═══════════════════════════════════════╝
echo.
echo [*] Checking font assets...
python download_font.py
echo.
echo [*] Launching Streamlit app...
echo [*] Open http://localhost:8501 in your browser
echo.
python -m streamlit run app.py --server.port 8501 --server.headless false
pause
