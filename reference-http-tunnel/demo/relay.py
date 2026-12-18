# demo/relay.py — giả lập "IP công khai của server": chuyển tiếp host:28081→server:18081, host:28443→server:18443
# Dùng: python3 relay.py <SERVER_CONTAINER_IP> [listen:forward ...]
import socket
import sys
import threading


def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for x in (a, b):
            try:
                x.close()
            except OSError:
                pass


def serve(lport, host, dport):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", lport))
    s.listen(64)
    while True:
        c, _ = s.accept()
        try:
            u = socket.create_connection((host, dport), timeout=5)
        except OSError:
            c.close()
            continue
        threading.Thread(target=pipe, args=(c, u), daemon=True).start()
        threading.Thread(target=pipe, args=(u, c), daemon=True).start()


if __name__ == "__main__":
    host = sys.argv[1]
    pairs = [tuple(map(int, a.split(":"))) for a in sys.argv[2:]] or [(28081, 18081), (28443, 18443)]
    for lp, dp in pairs:
        threading.Thread(target=serve, args=(lp, host, dp), daemon=True).start()
    print(f"relay {pairs} -> {host}", flush=True)
    threading.Event().wait()
