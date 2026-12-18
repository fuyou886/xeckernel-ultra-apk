#!/usr/bin/env python3
"""
32/128-thread HTTP Range downloader for XECKernel Ultra APK (GitHub Release).
- Supports redirects (GitHub release -> objects.githubusercontent.com)
- Splits file into N equal ranges, downloads concurrently with N threads
- Writes each chunk at its offset via os.pwrite (thread-safe)
"""
import os
import sys
import time
import threading
import urllib.request
import urllib.error
import hashlib
from concurrent.futures import ThreadPoolExecutor

URLS = [
    "https://github.com/byBOOK10086/XECKernelPro/releases/download/v31472-cf8ff4ed/XECKernel_Ultra_v31472-cf8ff4ed_31472-release.apk",
]
OUT = sys.argv[1] if len(sys.argv) > 1 else "/sdcard/Download/XECKernel_Ultra_v31472-cf8ff4ed_31472-release.apk"
THREADS = int(sys.argv[2]) if len(sys.argv) > 2 else 32
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"

final_url = None
lock = threading.Lock()
done_bytes = 0
start_ts = time.time()


def probe(url):
    """Return (final_url, size) if Range is supported."""
    req = urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        fu = r.geturl()
        size = None
        if r.status == 206:
            cr = r.headers.get("Content-Range", "")
            if "/" in cr:
                size = int(cr.rsplit("/", 1)[1])
        elif r.status == 200:
            size = int(r.headers.get("Content-Length", "0"))
        return fu, size


def pick_source():
    for u in URLS:
        for attempt in range(3):
            try:
                fu, size = probe(u)
                if size and size > 0:
                    print("[probe] OK final_url=%s size=%d" % (fu[:120], size), flush=True)
                    return fu, size
            except Exception as e:
                print("[probe] fail (%s) retry %d" % (e, attempt + 1), flush=True)
                time.sleep(1)
    raise SystemExit("no working url")


def download_chunk(url, start, end, fd):
    global done_bytes
    pos = start
    attempt = 0
    while pos <= end:
        attempt += 1
        try:
            req = urllib.request.Request(url, headers={
                "Range": "bytes=%d-%d" % (pos, end),
                "User-Agent": UA,
            })
            with urllib.request.urlopen(req, timeout=30) as r:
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
            if attempt > 10:
                raise
            time.sleep(min(0.5 * attempt, 3))


def reporter(size):
    while True:
        time.sleep(1)
        with lock:
            d = done_bytes
        if d >= size:
            break
        el = time.time() - start_ts
        print("progress %.1f%%  %.2f/%.2f MB  %.2f MB/s" % (
            d * 100.0 / size, d / 1048576, size / 1048576, d / el / 1048576 if el else 0), flush=True)


def main():
    global final_url
    final_url, size = pick_source()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)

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
    print("[start] threads=%d chunks=%d size=%d out=%s" % (n, len(ranges), size, OUT), flush=True)

    threading.Thread(target=reporter, args=(size,), daemon=True).start()

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=n) as ex:
        list(ex.map(lambda se: download_chunk(final_url, se[0], se[1], fd), ranges))
    os.close(fd)
    dt = time.time() - t0

    got = os.path.getsize(OUT)
    print("[done] size=%d ok=%s time=%.1fs avg=%.2f MB/s" % (
        got, got == size, dt, size / dt / 1048576 if dt else 0), flush=True)

    h = hashlib.sha256()
    with open(OUT, "rb") as f:
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
    print("[sha256] " + h.hexdigest(), flush=True)
    if got != size:
        raise SystemExit(1)


if __name__ == "__main__":
    main()