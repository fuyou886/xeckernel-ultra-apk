#!/usr/bin/env python3
"""
128-thread HTTP Range downloader for XECKernel Ultra APK.
Splits the remote file into N equal byte ranges, downloads them
concurrently with N threads (default 128), each writing directly
to its own offset via os.pwrite (thread-safe).
"""
import os
import sys
import time
import threading
import http.client
import urllib.parse
import hashlib
from concurrent.futures import ThreadPoolExecutor

URLS = [
    "http://42.193.123.248:5244/d/apk/XECKernel_Ultra_v31472-cf8ff4ed_31472-release.apk",
    "http://42.193.123.248:5248/d/apk/XECKernel_Ultra_v31472-cf8ff4ed_31472-release.apk",
]
OUT = sys.argv[1] if len(sys.argv) > 1 else "/sdcard/Download/XECKernel_Ultra_v31472-cf8ff4ed_31472-release.apk"
THREADS = int(sys.argv[2]) if len(sys.argv) > 2 else 128
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"


def parse_url(u):
    p = urllib.parse.urlsplit(u)
    return p.hostname, p.port or 80, p.path + ("?" + p.query if p.query else "")


def probe(url):
    """Return file size if server supports Range requests."""
    host, port, path = parse_url(url)
    conn = http.client.HTTPConnection(host, port, timeout=15)
    try:
        conn.request("GET", path, headers={
            "Range": "bytes=0-0",
            "User-Agent": UA,
            "Referer": "http://%s:%d/" % (host, port),
        })
        r = conn.getresponse()
        size = None
        if r.status == 206:
            cr = r.getheader("Content-Range", "")
            if "/" in cr:
                size = int(cr.rsplit("/", 1)[1])
        elif r.status == 200:
            size = int(r.getheader("Content-Length", "0"))
        r.read()
        return size
    finally:
        conn.close()


def pick_url():
    for u in URLS:
        for attempt in range(3):
            try:
                s = probe(u)
                if s and s > 0:
                    print("[probe] OK %s size=%d" % (u, s), flush=True)
                    return u, s
            except Exception as e:
                print("[probe] fail %s (%s) retry %d" % (u, e, attempt + 1), flush=True)
                time.sleep(1)
    raise SystemExit("no working url")


done_bytes = 0
lock = threading.Lock()
start_ts = time.time()


def download_chunk(url, start, end, fd):
    """Download bytes [start, end] inclusive with retries, writing at offset."""
    global done_bytes
    host, port, path = parse_url(url)
    pos = start
    attempt = 0
    while pos <= end:
        attempt += 1
        conn = None
        try:
            conn = http.client.HTTPConnection(host, port, timeout=30)
            conn.request("GET", path, headers={
                "Range": "bytes=%d-%d" % (pos, end),
                "User-Agent": UA,
                "Referer": "http://%s:%d/" % (host, port),
                "Connection": "close",
            })
            r = conn.getresponse()
            if r.status not in (200, 206):
                raise RuntimeError("HTTP %d" % r.status)
            while True:
                data = r.read(65536)
                if not data:
                    break
                os.pwrite(fd, data, pos)
                pos += len(data)
                with lock:
                    done_bytes += len(data)
        except Exception as e:
            if attempt > 12:
                raise
            time.sleep(min(0.5 * attempt, 3))
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass


def reporter(size):
    while True:
        time.sleep(1)
        with lock:
            d = done_bytes
        if d >= size:
            break
        el = time.time() - start_ts
        speed = d / el / 1024 / 1024 if el > 0 else 0
        print("progress %.1f%%  %.2f/%.2f MB  %.2f MB/s" % (
            d * 100.0 / size, d / 1048576, size / 1048576, speed), flush=True)


def main():
    url, size = pick_url()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    # pre-allocate sparse file
    with open(OUT, "wb") as f:
        f.truncate(size)
    fd = os.open(OUT, os.O_RDWR)

    n = THREADS
    chunk = (size + n - 1) // n
    ranges = []
    for i in range(n):
        s = i * chunk
        e = min(s + chunk, size) - 1
        if s <= e:
            ranges.append((s, e))
    print("[start] threads=%d chunks=%d file=%s" % (n, len(ranges), OUT), flush=True)

    rep = threading.Thread(target=reporter, args=(size,), daemon=True)
    rep.start()

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=n) as ex:
        list(ex.map(lambda se: download_chunk(url, se[0], se[1], fd), ranges))
    os.close(fd)
    dt = time.time() - t0

    got = os.path.getsize(OUT)
    print("[done] size=%d expected=%d ok=%s time=%.1fs avg=%.2f MB/s" % (
        got, size, got == size, dt, size / dt / 1048576 if dt else 0), flush=True)

    h = hashlib.sha256()
    with open(OUT, "rb") as f:
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
    print("[sha256] " + h.hexdigest(), flush=True)

    if got != size:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
