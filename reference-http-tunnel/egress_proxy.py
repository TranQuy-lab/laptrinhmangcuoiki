# egress_proxy.py — HTTP/HTTPS forward proxy chạy trên máy "server".
# Client trỏ proxy về máy này (export http_proxy=http://IP:3128) thì traffic đi ra Internet bằng IP máy này.
# Dùng: python3 egress_proxy.py [port]   (mặc định 3128, nghe 0.0.0.0)
import socket
import socketserver
import sys
import threading
from urllib.parse import urlsplit

BUF = 65536


def pipe(a, b):
    try:
        while True:
            d = a.recv(BUF)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        try:
            a.close()
        except OSError:
            pass
        try:
            b.close()
        except OSError:
            pass


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        s = self.request
        f = s.makefile("rb")
        line = f.readline()
        if not line:
            return
        try:
            method, target, _ = line.decode("latin1").split()
        except ValueError:
            return
        head = [line]
        while True:
            h = f.readline()
            if h in (b"\r\n", b"\n", b""):
                head.append(b"\r\n")
                break
            head.append(h)

        if method == "CONNECT":
            host, _, p = target.partition(":")
            port = int(p or 443)
        else:
            u = urlsplit(target)
            host = u.hostname
            port = u.port or 80

        try:
            up = socket.create_connection((host, port), timeout=10)
        except OSError:
            s.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
            return

        if method == "CONNECT":
            s.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        else:
            up.sendall(b"".join(head))

        threading.Thread(target=pipe, args=(s, up), daemon=True).start()
        pipe(up, s)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 3128
    print(f"egress proxy nghe 0.0.0.0:{port} — client: curl -x http://<IP>:{port} http://example.com/")
    Server(("0.0.0.0", port), Handler).serve_forever()
