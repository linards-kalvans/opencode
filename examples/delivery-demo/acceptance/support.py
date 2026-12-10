import contextlib
import json
from pathlib import Path
import threading
from browser.app import make_server

FIXTURES = json.loads((Path(__file__).resolve().parents[1] / "fixtures/data.json").read_text())

@contextlib.contextmanager
def server(clock):
    httpd = make_server(clock)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{httpd.server_port}'
    finally:
        httpd.shutdown()
        thread.join()
        httpd.server_close()
