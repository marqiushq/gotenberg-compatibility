#!/usr/bin/env python3
"""What a program was asked and what it answered, from a capture of its port (tcpdump -i any -y
LINUX_SLL -w FILE 'tcp port 3000'): each HTTP request with its route, its form's fields (values cut
short) and files (by field name and file name), and the answer's status and, when it is text, its
body. Standard library only; it runs on the machine.

    python3 exchanges.py CAPTURE > exchanges.jsonl
    python3 exchanges.py CAPTURE --summary          the answers other than 2xx, counted

A capture on every interface sees a packet once per interface it crosses: the streams are put back
together by sequence number, so a packet seen twice is written twice at the same place.
"""
import json
import re
import struct
import sys
from collections import Counter

PORT = 3000


def packets(path):
    """(time, src, sport, dst, dport, flags, seq, payload) for each TCP packet of a pcap file."""
    with open(path, "rb") as f:
        head = f.read(24)
        if len(head) < 24:
            return
        magic = head[:4]
        if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"):
            e = "<"
        elif magic in (b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
            e = ">"
        else:
            raise SystemExit(f"{path}: not a pcap file")
        nano = magic in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d")
        link = struct.unpack(e + "I", head[20:24])[0]
        while True:
            rec = f.read(16)
            if len(rec) < 16:
                return
            sec, frac, incl, _ = struct.unpack(e + "IIII", rec)
            data = f.read(incl)
            t = sec + frac / (1e9 if nano else 1e6)
            if link == 113:  # Linux cooked (SLL): 16 bytes, the protocol in the last two
                proto, off = struct.unpack(">H", data[14:16])[0], 16
            elif link == 276:  # SLL2: 20 bytes, the protocol first
                proto, off = struct.unpack(">H", data[0:2])[0], 20
            elif link == 1:  # Ethernet
                proto, off = struct.unpack(">H", data[12:14])[0], 14
            elif link == 0:  # loopback (BSD)
                proto, off = (0x0800 if data[0] == 2 or data[3] == 2 else 0x86DD), 4
            else:
                continue
            if proto == 0x0800:
                ihl = (data[off] & 0x0F) * 4
                if data[off + 9] != 6:
                    continue
                total = struct.unpack(">H", data[off + 2:off + 4])[0]
                src, dst = data[off + 12:off + 16], data[off + 16:off + 20]
                tcp, end = off + ihl, off + total
            elif proto == 0x86DD:
                if data[off + 6] != 6:
                    continue
                plen = struct.unpack(">H", data[off + 4:off + 6])[0]
                src, dst = data[off + 8:off + 24], data[off + 24:off + 40]
                tcp, end = off + 40, off + 40 + plen
            else:
                continue
            sport, dport, seq = struct.unpack(">HHI", data[tcp:tcp + 8])
            doff = (data[tcp + 12] >> 4) * 4
            flags = data[tcp + 13]
            yield t, src, sport, dst, dport, flags, seq, data[tcp + doff:end]


def streams(path):
    """{connection: [first time, bytes to the server, bytes from it]}, put back together."""
    conns = {}
    for t, src, sport, dst, dport, flags, seq, payload in packets(path):
        if dport == PORT:
            key, side = (src, sport, dst, dport), 0
        elif sport == PORT:
            key, side = (dst, dport, src, sport), 1
        else:
            continue
        c = conns.setdefault(key, {"t": t, "isn": [None, None], "segs": [{}, {}]})
        if flags & 0x02:  # SYN: the stream starts after it
            c["isn"][side] = (seq + 1) & 0xFFFFFFFF
        if payload:
            c["segs"][side].setdefault(seq, payload)
    out = {}
    for key, c in conns.items():
        both = []
        for side in (0, 1):
            segs = c["segs"][side]
            if not segs:
                both.append(b"")
                continue
            base = c["isn"][side] if c["isn"][side] is not None else min(segs)
            buf = bytearray()
            for seq, p in sorted(segs.items(), key=lambda kv: (kv[0] - base) & 0xFFFFFFFF):
                at = (seq - base) & 0xFFFFFFFF
                if at > 1 << 31:  # before the start (a retransmitted SYN's data): left out
                    continue
                if at > len(buf):
                    buf.extend(b"\0" * (at - len(buf)))  # (a gap: a packet the capture lost)
                buf[at:at + len(p)] = p
            both.append(bytes(buf))
        out[key] = [c["t"], both[0], both[1]]
    return out


def messages(data, responses=False):
    """The HTTP messages of one direction of a connection: (start line, headers, body)."""
    i, n = 0, len(data)
    while i < n:
        j = data.find(b"\r\n\r\n", i)
        if j < 0:
            return
        head = data[i:j].decode("latin-1").split("\r\n")
        start, hdr = head[0], {}
        for line in head[1:]:
            k, _, v = line.partition(":")
            hdr[k.strip().lower()] = v.strip()
        i = j + 4
        if "chunked" in hdr.get("transfer-encoding", "").lower():
            body = bytearray()
            while i < n:
                k = data.find(b"\r\n", i)
                if k < 0:
                    break
                size = int(data[i:k].split(b";")[0] or b"0", 16)
                i = k + 2
                if size == 0:
                    e = data.find(b"\r\n\r\n", i - 2)
                    i = e + 4 if e >= 0 else n
                    break
                body += data[i:i + size]
                i += size + 2
            body = bytes(body)
        else:
            size = int(hdr.get("content-length", "0") or 0)
            body, i = data[i:i + size], i + size
        if responses and re.match(r"HTTP/\S+ 1\d\d", start):
            continue  # 100 Continue: the answer comes after
        yield start, hdr, body


def form(hdr, body):
    """(fields {name: value}, files [(field, file name, size)]) of a multipart/form-data body."""
    m = re.search(r'boundary="?([^";]+)"?', hdr.get("content-type", ""))
    fields, files = {}, []
    if not m:
        return fields, files
    sep = b"--" + m.group(1).encode("latin-1")
    for part in body.split(sep)[1:]:
        if part.startswith(b"--"):
            break
        h, _, data = part.partition(b"\r\n\r\n")
        if data.endswith(b"\r\n"):
            data = data[:-2]
        disp = re.search(rb'content-disposition:[^\r\n]*', h, re.I)
        disp = disp.group(0).decode("utf-8", "replace") if disp else ""
        name = re.search(r'\bname="([^"]*)"', disp)
        fn = re.search(r'filename="([^"]*)"', disp)
        if fn:
            files.append((name.group(1) if name else "", fn.group(1), len(data)))
        elif name:
            fields[name.group(1)] = data.decode("utf-8", "replace")[:200]
    return fields, files


def exchanges(path):
    for key, (t, up, down) in sorted(streams(path).items(), key=lambda kv: kv[1][0]):
        answers = list(messages(down, responses=True))
        for k, (start, hdr, body) in enumerate(messages(up)):
            parts = start.split(" ")
            x = {"t": round(t, 3), "method": parts[0], "path": parts[1] if len(parts) > 1 else "",
                 "headers": {h: v for h, v in hdr.items() if h.startswith("gotenberg-")}}
            if "multipart/form-data" in hdr.get("content-type", ""):
                x["fields"], files = form(hdr, body)
                x["files"] = [list(f) for f in files]
            if k < len(answers):
                a_start, a_hdr, a_body = answers[k]
                m = re.match(r"HTTP/\S+ (\d+)", a_start)
                x["status"] = int(m.group(1)) if m else None
                x["type"] = a_hdr.get("content-type", "")
                x["bytes"] = len(a_body)
                if not re.search(r"pdf|zip|image|octet", x["type"]):
                    x["answer"] = a_body.decode("utf-8", "replace")[:600]
            yield x


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    rows = list(exchanges(sys.argv[1]))
    if "--summary" in sys.argv:
        health = sum(1 for x in rows if x["path"] in ("/health", "/favicon.ico"))
        rows = [x for x in rows if x["path"] not in ("/health", "/favicon.ico")]
        c = Counter((x["path"].split("?")[0], x.get("status"), (x.get("answer") or "").strip()[:200])
                    for x in rows if not (200 <= (x.get("status") or 0) < 300))
        print(f"{len(rows)} requests, {sum(c.values())} answered other than 2xx (and {health} to /health)")
        for (path, status, answer), n in c.most_common():
            print(f"{n}\t{status}\t{path}\t{answer}")
        return
    for x in rows:
        print(json.dumps(x, ensure_ascii=False))


if __name__ == "__main__":
    main()
