# SmartLoan starter - run with:  python run_smartloan.py
# Fixes the Windows "blank white page" problem, then starts the app.
import mimetypes
import sys

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/json", ".json")

print("Starting SmartLoan...")
print("Open this in your browser:  http://127.0.0.1:8502")
print("To stop: press Ctrl + C here")

from streamlit.web import cli as stcli

sys.argv = ["streamlit", "run", "src/streamlit_app.py",
            "--server.address", "127.0.0.1",
            "--server.port", "8502",
            "--server.headless", "true"]
sys.exit(stcli.main())
