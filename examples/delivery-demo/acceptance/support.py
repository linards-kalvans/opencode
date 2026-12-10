import contextlib
import threading
from browser.app import make_server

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
