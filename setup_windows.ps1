py -3.12 -m venv .venv
.\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
Write-Host "Готово. Для запуска интерфейса используйте: python run_app.py"
