import asyncio, json, os, socket
from datetime import datetime

LOG_PATH = os.path.join("media", "bronepoezd_proxy.jsonl")

def get_host_ipv4() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"

def _log_event(client_ip: str, target: str, status: str, bytes_relayed: int = 0):
    os.makedirs("media", exist_ok=True)
    rec = {"ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "host_ipv4": get_host_ipv4(), "client": client_ip, "target": target, "status": status, "bytes": bytes_relayed}
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

async def _pipe(reader, writer):
    total = 0
    try:
        while data := await reader.read(8192):
            total += len(data)
            writer.write(data)
            await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass
    return total

async def handle_proxy_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    peer = writer.get_extra_info("peername")
    client_ip = peer[0] if peer else "unknown"
    try:
        req_line = await asyncio.wait_for(reader.readline(), timeout=10)
        if not req_line:
            writer.close()
            return
        parts = req_line.decode("latin1").strip().split()
        if len(parts) < 2:
            writer.close()
            return
        method, target = parts[0], parts[1]
        while (hdr := await reader.readline()) not in (b"\r\n", b"\n", b""):
            pass
        host, port = (target.split(":") + ["443"])[:2] if method == "CONNECT" else (target.replace("http://", "").split("/")[0].split(":") + ["80"])[:2]
        remote_r, remote_w = await asyncio.wait_for(asyncio.open_connection(host, int(port)), timeout=10)
        if method == "CONNECT":
            writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            await writer.drain()
        _log_event(client_ip, f"{host}:{port}", "CONNECTED")
        b1, b2 = await asyncio.gather(_pipe(reader, remote_w), _pipe(remote_r, writer))
        _log_event(client_ip, f"{host}:{port}", "CLOSED", b1 + b2)
    except Exception as e:
        _log_event(client_ip, "error", f"ERR:{type(e).__name__}")
        try:
            writer.close()
        except Exception:
            pass

async def run_bronepoezd_proxy(port: int = 8888):
    ip = get_host_ipv4()
    srv = await asyncio.start_server(handle_proxy_client, "0.0.0.0", port)
    _log_event("127.0.0.1", f"{ip}:{port}", "PROXY_ONLINE")
    print(f">>> BRONEPOEZD IPv4 PROXY ONLINE: http://{ip}:{port} (and http://127.0.0.1:{port})")
    async with srv:
        await srv.serve_forever()

if __name__ == "__main__":
    asyncio.run(run_bronepoezd_proxy(8888))
