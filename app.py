import json
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST, PORT = "127.0.0.1", 8000

items = {}  # in-memory store: id -> item
next_id = 1


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    _body_read = False

    def _read_body(self):
        if self._body_read:
            return b""
        self._body_read = True
        length = int(self.headers.get("Content-Length", 0) or 0)
        return self.rfile.read(length)

    def _send(self, status, body=None):
        self._read_body()  # drain unread body so keep-alive stays in sync
        data = json.dumps(body).encode() if body is not None else b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        self._body_read = False

    def _json_body(self):
        try:
            body = json.loads(self._read_body() or b"{}")
            return body if isinstance(body, dict) else None
        except ValueError:
            return None

    def _item_id(self):
        parts = self.path.strip("/").split("/")
        if parts[0] != "items":
            return "bad", None
        if len(parts) == 1:
            return "collection", None
        if len(parts) == 2 and parts[1].isdigit():
            return "item", int(parts[1])
        return "bad", None

    def do_GET(self):
        kind, item_id = self._item_id()
        if kind == "collection":
            return self._send(200, list(items.values()))
        if kind == "item":
            if item_id in items:
                return self._send(200, items[item_id])
            return self._send(404, {"error": "Item not found"})
        self._send(404, {"error": "Not found"})

    def do_POST(self):
        global next_id
        kind, _ = self._item_id()
        if kind != "collection":
            return self._send(404, {"error": "Not found"})
        body = self._json_body()
        if body is None:
            return self._send(400, {"error": "Invalid JSON object"})
        item = {**body, "id": next_id}
        items[next_id] = item
        next_id += 1
        self._send(201, item)

    def do_PUT(self):
        kind, item_id = self._item_id()
        if kind != "item":
            return self._send(404, {"error": "Not found"})
        if item_id not in items:
            return self._send(404, {"error": "Item not found"})
        body = self._json_body()
        if body is None:
            return self._send(400, {"error": "Invalid JSON object"})
        items[item_id] = {**body, "id": item_id}
        self._send(200, items[item_id])

    def do_DELETE(self):
        kind, item_id = self._item_id()
        if kind != "item":
            return self._send(404, {"error": "Not found"})
        if items.pop(item_id, None) is None:
            return self._send(404, {"error": "Item not found"})
        self._send(200, {"message": "Item deleted"})


if __name__ == "__main__":
    print(f"Server running at http://{HOST}:{PORT}")
    HTTPServer((HOST, PORT), Handler).serve_forever()
