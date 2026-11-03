from waitress import serve
from pan import app

serve(app, host="127.0.0.1", port=8000)