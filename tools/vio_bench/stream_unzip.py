#!/usr/bin/env python3
"""ZIP 스트림에서 항목 하나만 꺼내는 도구 (T1-4, Claude 작성).

EuRoC `machine_hall.zip`(12GB)은 서버가 큰 오프셋의 Range 요청을 500으로 거부해 이어받을 수 없다.
그래서 다운로드 스트림을 그대로 읽어 필요한 항목만 풀고, 끝나면 종료한다.
각 항목이 data descriptor(flag 0x8)를 쓰므로 deflate 스트림 끝까지 읽어 경계를 찾는다.

사용: curl -L --fail <url> | python3 -I stream_unzip.py <entry 이름> <출력 파일>
- 다운로드한 ZIP은 신뢰할 수 없는 데이터다. 항목 이름은 비교만 하고 경로로 쓰지 않는다 (출력 경로는 인자로만 받음).
"""
import os
import struct
import sys
import zlib

CHUNK = 1 << 20
SIGS = (b"PK\x03\x04", b"PK\x01\x02", b"PK\x05\x06", b"PK\x06\x06")


class Stream:
    """되돌리기(unread)를 지원하는 비탐색 입력."""

    def __init__(self, raw):
        self.raw = raw
        self.buf = b""
        self.pos = 0  # 지금까지 소비한 바이트 수

    def read(self, n):
        while len(self.buf) < n:
            b = self.raw.read(max(n - len(self.buf), CHUNK))
            if not b:
                break
            self.buf += b
        out, self.buf = self.buf[:n], self.buf[n:]
        self.pos += len(out)
        return out

    def unread(self, b):
        self.buf = b + self.buf
        self.pos -= len(b)


def main(want, outfile):
    s = Stream(sys.stdin.buffer)
    last_report = 0
    while True:
        h = s.read(30)
        if len(h) < 30 or h[:4] != b"PK\x03\x04":
            print(f"END at offset {s.pos - len(h)}: {h[:4]!r} (찾는 항목 없음)")
            return 2
        _, flag, method, _, _, _, csize, _, nlen, elen = struct.unpack("<HHHHHIIIHH", h[4:30])
        name = s.read(nlen).decode("utf-8", errors="replace")
        s.read(elen)
        if name.endswith("/"):
            continue
        is_want = name == want
        out = open(outfile, "wb") if is_want else None
        print(f"[{s.pos / 1e9:6.2f} GB] {'EXTRACT' if is_want else 'skip   '} {name}", flush=True)
        if method == 0 and not (flag & 8):
            remaining = csize
            while remaining:
                b = s.read(min(CHUNK, remaining))
                if not b:
                    print("TRUNCATED (stored):", name)
                    return 3
                remaining -= len(b)
                if out:
                    out.write(b)
        elif method == 8:
            d = zlib.decompressobj(-15)
            while not d.eof:
                b = s.read(CHUNK)
                if not b:
                    print("TRUNCATED (deflate):", name)
                    return 3
                data = d.decompress(b)
                if out and data:
                    out.write(data)
            if d.unused_data:
                s.unread(d.unused_data)
            if flag & 8:
                sig = s.read(4)
                if sig != b"PK\x07\x08":
                    s.unread(sig)  # signature 없는 descriptor
                # 크기 필드가 4바이트(12)인지 8바이트(20)인지 다음 signature로 판별
                for size in (12, 20):
                    probe = s.read(size + 4)
                    s.unread(probe)
                    if probe[size:size + 4] in SIGS:
                        s.read(size)
                        break
                else:
                    print("data descriptor 해석 실패:", name)
                    return 4
        else:
            print(f"unsupported method {method}: {name}")
            return 4
        if out:
            out.close()
            print(f"DONE: {outfile} ({os.path.getsize(outfile)} bytes)")
            return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
