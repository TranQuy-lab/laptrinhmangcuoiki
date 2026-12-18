from __future__ import annotations

import asyncio
import hashlib
import hmac
import inspect
import ipaddress
from pathlib import Path
import socket
import sys
import time

import iroh

# ==========================================
# CẤU HÌNH (KHỚP VỚI MẬT KHẨU TRÊN MÁY 1)
# ==========================================
SECRET = "MatKhauRiengCuaToi2026!#@"

APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
LOG_FILE = APP_DIR / "server.log"
CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")


def log(msg: str):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    try:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# Làm mới file log mỗi lần khởi động để tránh phình dung lượng
try:
    LOG_FILE.write_text("", encoding="utf-8")
except Exception:
    pass


# ==========================================
# 1. SINH KHÓA CỐ ĐỊNH TỪ SECRET (KHÔNG CẦN TICKET)
# ==========================================
def ed25519_public_key(seed: bytes) -> bytes:
    """Tính khóa công khai Ed25519 (32 byte) từ seed 32 byte theo chuẩn RFC 8032."""
    p = (1 << 255) - 19
    d = (-121665 * pow(121666, p - 2, p)) % p
    by = (4 * pow(5, p - 2, p)) % p
    u = (by * by - 1) % p
    v = (d * by * by + 1) % p
    w = (u * pow(v, p - 2, p)) % p
    bx = pow(w, (p + 3) // 8, p)
    if (bx * bx - w) % p != 0:
        bx = (bx * pow(2, (p - 1) // 4, p)) % p
    if bx & 1:
        bx = p - bx

    def add(P, Q):
        x1, y1 = P
        x2, y2 = Q
        t = (d * x1 * x2 * y1 * y2) % p
        x3 = ((x1 * y2 + y1 * x2) * pow((1 + t) % p, p - 2, p)) % p
        y3 = ((y1 * y2 + x1 * x2) * pow((1 - t) % p, p - 2, p)) % p
        return (x3, y3)

    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254

    R = (0, 1)
    Q = (bx, by)
    while a > 0:
        if a & 1:
            R = add(R, Q)
        Q = add(Q, Q)
        a >>= 1

    rx, ry = R
    return (ry | ((rx & 1) << 255)).to_bytes(32, "little")


def derive_credentials(secret: str):
    server_seed = hashlib.sha256(f"p2p-proxy-server:{secret}".encode("utf-8")).digest()
    client_seed = hashlib.sha256(f"p2p-proxy-client:{secret}".encode("utf-8")).digest()
    alpn_hash = hashlib.sha256(f"p2p-proxy-alpn:{secret}".encode("utf-8")).hexdigest()[:16]
    alpn = f"p2p-socks5/{alpn_hash}".encode("ascii")
    expected_client_pub = ed25519_public_key(client_seed)
    return server_seed, expected_client_pub, alpn


async def maybe_await(val):
    return await val if inspect.isawaitable(val) else val


async def bind_endpoint_with_seed(seed_bytes: bytes, alpns: list[bytes]):
    preset = iroh.preset_n0()
    candidates = [seed_bytes]
    if hasattr(iroh, "SecretKey"):
        try:
            candidates.insert(0, iroh.SecretKey.from_bytes(seed_bytes))
        except Exception:
            pass

    last_err = None
    for sk in candidates:
        try:
            opts = iroh.EndpointOptions(preset=preset, alpns=alpns, secret_key=sk)
            return await iroh.Endpoint.bind(opts)
        except TypeError as err:
            last_err = err
    raise RuntimeError(f"Phiên bản iroh hiện tại không hỗ trợ secret_key cố định: {last_err}")


def is_allowed_remote(remote_id_obj, expected_pub_bytes: bytes) -> bool:
    if hasattr(remote_id_obj, "to_bytes"):
        try:
            return hmac.compare_digest(bytes(remote_id_obj.to_bytes()), expected_pub_bytes)
        except Exception:
            pass
    return hmac.compare_digest(str(remote_id_obj).strip().lower(), expected_pub_bytes.hex().lower())


# ==========================================
# 2. BỘ LỌC CHẶN MẠNG NỘI BỘ (ANTI-LAN / ANTI-SSRF)
# ==========================================
def is_public_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if isinstance(ip, ipaddress.IPv4Address) and ip in CGNAT_NET:
            return False
        return (
            ip.is_global
            and not ip.is_private
            and not ip.is_loopback
            and not ip.is_link_local
            and not ip.is_multicast
            and not ip.is_reserved
            and not ip.is_unspecified
        )
    except ValueError:
        return False


async def resolve_public_target(host: str, port: int) -> str:
    try:
        ipaddress.ip_address(host)
        if not is_public_ip(host):
            raise PermissionError("BLOCKED_PRIVATE")
        return host
    except ValueError:
        pass

    loop = asyncio.get_running_loop()
    infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not infos:
        raise OSError("ENOTFOUND")

    ips = [info[4][0] for info in infos]
    if any(not is_public_ip(ip) for ip in ips):
        raise PermissionError("BLOCKED_PRIVATE")

    for info in infos:
        if info[0] == socket.AF_INET:
            return info[4][0]
    return ips[0]


# ==========================================
# 3. XỬ LÝ SOCKS5 QUA ĐƯỜNG HẦM P2P
# ==========================================
class IrohBufReader:
    def __init__(self, recv_stream):
        self.recv = recv_stream
        self.buf = bytearray()

    async def read_exact(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = await self.recv.read(4096)
            if not chunk:
                raise EOFError("Stream đóng sớm")
            self.buf.extend(chunk)
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out

    def drain(self) -> bytes:
        out = bytes(self.buf)
        self.buf.clear()
        return out


async def send_socks_reply(send, rep_code: int):
    try:
        await send.write_all(bytes([0x05, rep_code, 0x00, 0x01, 0, 0, 0, 0, 0, 0]))
    except Exception:
        pass


async def handle_socks5_stream(bi):
    recv = bi.recv()
    send = bi.send()
    reader = IrohBufReader(recv)
    target_writer = None

    try:
        # Bước 1: Bắt tay SOCKS5
        head = await asyncio.wait_for(reader.read_exact(2), timeout=10)
        if head[0] != 0x05:
            return
        await asyncio.wait_for(reader.read_exact(head[1]), timeout=10)
        await send.write_all(b"\x05\x00")

        # Bước 2: Đọc địa chỉ trang web đích
        req = await asyncio.wait_for(reader.read_exact(4), timeout=10)
        if req[0] != 0x05:
            return
        if req[1] != 0x01:
            await send_socks_reply(send, 0x07)
            return

        atyp = req[3]
        if atyp == 0x01:
            host = socket.inet_ntoa(await reader.read_exact(4))
        elif atyp == 0x03:
            dlen = (await reader.read_exact(1))[0]
            host = (await reader.read_exact(dlen)).decode("utf-8", errors="strict")
        elif atyp == 0x04:
            host = socket.inet_ntop(socket.AF_INET6, await reader.read_exact(16))
        else:
            await send_socks_reply(send, 0x08)
            return

        port = int.from_bytes(await reader.read_exact(2), "big")
        if not host or port == 0:
            await send_socks_reply(send, 0x04)
            return

        # Bước 3: Lọc Anti-LAN trước khi mở socket ra ngoài
        try:
            safe_ip = await asyncio.wait_for(resolve_public_target(host, port), timeout=10)
        except PermissionError:
            log(f"[CHẶN LAN] {host}:{port}")
            await send_socks_reply(send, 0x02)
            return
        except Exception:
            await send_socks_reply(send, 0x04)
            return

        # Bước 4: Mở kết nối thật ra Internet bằng IP Máy 2
        try:
            target_reader, target_writer = await asyncio.wait_for(
                asyncio.open_connection(safe_ip, port), timeout=15
            )
        except ConnectionRefusedError:
            await send_socks_reply(send, 0x05)
            return
        except Exception:
            await send_socks_reply(send, 0x04)
            return

        await send_socks_reply(send, 0x00)
        extra = reader.drain()
        if extra:
            target_writer.write(extra)
            await target_writer.drain()

        async def iroh_to_tcp():
            try:
                while True:
                    chunk = await recv.read(32768)
                    if not chunk:
                        break
                    target_writer.write(chunk)
                    await target_writer.drain()
            except Exception:
                pass
            finally:
                try:
                    if target_writer.can_write_eof():
                        target_writer.write_eof()
                except Exception:
                    pass

        async def tcp_to_iroh():
            try:
                while True:
                    chunk = await target_reader.read(32768)
                    if not chunk:
                        break
                    await send.write_all(chunk)
            except Exception:
                pass
            finally:
                try:
                    await maybe_await(send.finish())
                except Exception:
                    pass

        await asyncio.gather(iroh_to_tcp(), tcp_to_iroh(), return_exceptions=True)

    except (asyncio.CancelledError, EOFError, Exception):
        pass
    finally:
        if target_writer is not None:
            try:
                target_writer.close()
                await target_writer.wait_closed()
            except Exception:
                pass
        try:
            await maybe_await(send.finish())
        except Exception:
            pass


async def handle_incoming(incoming, expected_client_pub: bytes, tasks: set[asyncio.Task]):
    conn = None
    try:
        connecting = await maybe_await(incoming.accept())
        conn = await maybe_await(connecting.connect())
        remote_id = await maybe_await(conn.remote_id())

        # Tường lửa khóa công khai: chỉ cho phép đúng Máy 1 có cùng SECRET
        if not is_allowed_remote(remote_id, expected_client_pub):
            log(f"[TƯỜNG LỬA] Đã chặn thiết bị lạ: {str(remote_id)[:16]}...")
            if hasattr(conn, "close"):
                await maybe_await(conn.close(1, b"unauthorized"))
            return

        log(f"[KẾT NỐI] Máy 1 đã kết nối thành công ({str(remote_id)[:12]}...)")

        while True:
            bi = await conn.accept_bi()
            t = asyncio.create_task(handle_socks5_stream(bi))
            tasks.add(t)
            t.add_done_callback(tasks.discard)
    except asyncio.CancelledError:
        pass
    except Exception:
        log("[NGẮT KẾT NỐI] Máy 1 đã ngắt kết nối.")
    finally:
        if conn is not None and hasattr(conn, "close"):
            try:
                await maybe_await(conn.close(0, b"done"))
            except Exception:
                pass


# ==========================================
# 4. VÒNG LẶP TỰ HỒI PHỤC KHI MẤT MẠNG / MỞ MÁY
# ==========================================
async def main():
    iroh.iroh_ffi.uniffi_set_event_loop(asyncio.get_running_loop())
    server_seed, expected_client_pub, alpn = derive_credentials(SECRET)
    tasks: set[asyncio.Task] = set()

    while True:
        ep = None
        try:
            log("Đang khởi tạo đường hầm P2P (Máy 2)...")
            ep = await bind_endpoint_with_seed(server_seed, [alpn])
            if hasattr(ep, "online"):
                try:
                    await asyncio.wait_for(maybe_await(ep.online()), timeout=12)
                except Exception:
                    pass

            log("SẴN SÀNG! Máy 2 đang chạy ngầm và chờ kết nối từ Máy 1.")
            while True:
                incoming = await ep.accept_next()
                if incoming is None:
                    break
                t = asyncio.create_task(handle_incoming(incoming, expected_client_pub, tasks))
                tasks.add(t)
                t.add_done_callback(tasks.discard)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            log(f"Mất mạng hoặc lỗi khởi tạo ({exc}). Tự thử lại sau 10 giây...")
            await asyncio.sleep(10)
        finally:
            for t in list(tasks):
                t.cancel()
            tasks.clear()
            if ep is not None:
                try:
                    await maybe_await(ep.close())
                except Exception:
                    pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
