"""Our own test page: the order form of a supplier, in three versions. It runs only on this computer."""
import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# (id, label, type, what the supplier understands)
FIELDS = {
    "old": [("company", "Company", "text", "company"), ("contact", "Contact person", "text", "contact"),
            ("mail", "Email", "email", "mail"), ("article", "Article number", "text", "article"),
            ("amount", "Number of pieces", "number", "amount"), ("street", "Delivery street", "text", "street"),
            ("city", "Delivery city", "text", "city"), ("day", "Delivery date", "date", "day")],
}
# Break 1: two fields have new names and new places.
FIELDS["renamed"] = [("qty", "Quantity", "number", "amount"), *[field for field in FIELDS["old"] if field[0] not in ("amount", "contact")],
                     ("person", "Your name", "text", "contact")]
# Break 2: the old names are still there, but they mean something else now.
FIELDS["moved"] = [*FIELDS["old"][:5], ("street", "Invoice street", "text", "invoice_street"), ("city", "Invoice city", "text", "invoice_city"),
                   ("street2", "Delivery street", "text", "street"), ("city2", "Delivery city", "text", "city"), FIELDS["old"][7]]
STYLE = ("body{font:18px sans-serif;margin:40px;max-width:520px}label{display:block;margin-top:14px}"
         "input{width:100%;font:inherit;padding:6px}button{margin-top:20px;font:inherit;padding:8px 20px}")


def html(version):
    rows = "".join(f'<label for="{name}">{label}</label><input id="{name}" type="{kind}">' for name, label, kind, _ in FIELDS[version])
    return f"""<!doctype html><meta charset="utf-8"><title>Supplier order form</title><style>{STYLE}</style>
<h1>New order</h1><form>{rows}<button id="send" type="button">Send order</button></form><p id="result"></p>
<script>document.querySelector("#send").onclick = async () => {{
  const values = Object.fromEntries([...document.querySelectorAll("input")].map(field => [field.id, field.value]));
  const reply = await fetch(location.pathname, {{method: "POST", body: JSON.stringify(values)}});
  document.querySelector("#result").textContent = await reply.text(); }}</script>"""


@contextmanager
def serve():
    """Start the page. Return its address and the list of orders that the supplier has received."""
    received = []

    class Page(BaseHTTPRequestHandler):
        def _answer(self, text):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(text.encode())

        def do_GET(self):
            version = self.path.strip("/")
            self._answer(html(version) if version in FIELDS else "")

        def do_POST(self):
            values = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            meaning = {name: what for name, _, _, what in FIELDS[self.path.strip("/")]}
            received.append({meaning[name]: value for name, value in values.items() if value})
            self._answer("Thank you for your order.")

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", received
    finally:
        server.shutdown()
        server.server_close()
