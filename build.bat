pip install -r requirements.txt
pyinstaller --noconsole --onefile --name Raphplay --icon icon.ico --add-data "icon.png;." player.py
