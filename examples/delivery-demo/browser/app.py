"""Disposable localhost list service and UI; all state is per server instance."""
import json
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = '''<!doctype html><html><head><title>Synthetic list</title></head><body>
<h1>Synthetic list</h1><p>Today: <time id="today"></time></p>
<form><label>Item <input name="item"></label><button>Add item</button></form>
<p role="status"></p><ul aria-label="Items"></ul>
<script>
async function refresh(){let r=await fetch('/items');let data=await r.json();
 document.querySelector('#today').textContent=data.date;
 let list=document.querySelector('ul');list.replaceChildren();
 data.items.forEach(x=>{let li=document.createElement('li');li.textContent=x;list.appendChild(li)});}
document.querySelector('form').addEventListener('submit',async e=>{e.preventDefault();
 let input=document.querySelector('input');let r=await fetch('/items',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:input.value})});
 let body=await r.json();document.querySelector('[role=status]').textContent=body.message;
 if(r.ok)input.value='';await refresh();});refresh();
</script></body></html>'''


def make_server(clock=date.today):
    items = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def respond(self, status, value, content_type='application/json'):
            data = value.encode() if isinstance(value, str) else json.dumps(value).encode()
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.path == '/':
                self.respond(200, PAGE, 'text/html; charset=utf-8')
            elif self.path == '/items':
                self.respond(200, {'items': items, 'date': clock().isoformat()})
            else:
                self.respond(404, {'message': 'Not found'})
        def do_POST(self):
            if self.path != '/items':
                self.respond(404, {'message': 'Not found'})
                return
            try:
                name = json.loads(self.rfile.read(int(self.headers.get('Content-Length', '0'))))['name']
            except (ValueError, KeyError, TypeError):
                self.respond(400, {'message': 'Invalid item'})
                return
            if not isinstance(name, str) or not name.strip():
                self.respond(400, {'message': 'Invalid item'})
                return
            name = name.strip()
            if name in items:
                self.respond(409, {'message': 'Duplicate item'})
                return
            items.append(name)
            self.respond(201, {'message': 'Item added'})
    return ThreadingHTTPServer(('127.0.0.1', 0), Handler)
