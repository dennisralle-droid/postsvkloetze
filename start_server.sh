#!/bin/bash
# Post SV Klötze - Web App starten
cd "$(dirname "$0")"
echo "🏓 Post SV Klötze App wird gestartet..."
echo "Öffne im Browser: http://localhost:8501"
python3 -m streamlit run app_web.py \
    --server.port 8501 \
    --server.address 0.0.0.0 \
    --server.headless true \
    --browser.gatherUsageStats false \
    --theme.primaryColor "#0050A0" \
    --theme.backgroundColor "#ffffff" \
    --theme.secondaryBackgroundColor "#f0f4f8"
