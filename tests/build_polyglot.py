#!/usr/bin/env python3
"""
Sinh index.html "polyglot" tu site-not-found.html.

Cung mot file, cung mot URL:
  - Trinh duyet : doc HTML -> hien trang 404 gia cua GitHub Pages.
  - Executor    : loadstring(game:HttpGet(url))() -> bo qua HTML (long comment Lua)
                  -> chay 1 dong goi lai premium1.js -> hien menu.

KHONG nhet ma obfuscate 116 KB vao trang; chi co 1 dong loadstring.
Logo GitHub la DUNG 2 PNG goc cua trang 404 that (32x32 / 64x64 retina),
da khoi phuc lai phan base64 bi mat 111 byte metadata o ban copy dau tien.

Chay:  python3 tests/build_polyglot.py
Ket qua phai deterministic (chay lai ra dung y het).
"""

import base64
import binascii
import hashlib
import os
import re
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "site-not-found.html")
TARGET = os.path.join(ROOT, "index.html")

ORIGINAL_BASE = "https://mncuadaigmailcom.github.io/taodepza/"
PAGES_BASE = "https://mncuadaigmailcom.github.io/banana-cat/"

FONT_FAMILY = '        font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;'
FONT_FAMILY_HIDDEN = FONT_FAMILY + "\n        font-size: 0;"
CONTAINER = ".container { margin: 50px auto 40px auto; width: 600px; text-align: center; }"
CONTAINER_FIXED = ".container { margin: 50px auto 40px auto; width: 600px; text-align: center; font-size: 16px; }"

LOADER = 'return loadstring(game:HttpGet("' + PAGES_BASE + 'premium1.js"))()'

OPEN = "--[==["
CLOSE = "]==]"

# SHA-256 cua 2 file PNG nguyen ven lay tu trang 404 goc cua GitHub Pages.
# Neu ai do sua/lam hong base64, generator phai tu choi ngay lap tuc.
LOGO_SHA256 = (
    "96937ccb0471a83a845aaea1aac9b2ffef5cb758a1490120072c9e533a5d4b23",  # 32x32 (1x)
    "0dcc8ac11af1ceaac65474436ecd474827fe643dbf82133ef41922a7012dcc9a",  # 64x64 (2x)
)
LOGO_SIZES = ((32, 32), (64, 64))


def logo_pngs(src):
    """Tra ve 2 chuoi base64 PNG trong HTML (1x roi 2x)."""
    return re.findall(r"data:image/png;base64,([A-Za-z0-9+/=]+)", src)


def png_is_intact(raw, want_wh):
    """Kiem tra signature, CRC TUNG chunk, kich thuoc, IDAT giai nen duoc, IEND."""
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    p, idat, iend = 8, b"", False
    while p + 12 <= len(raw):
        ln = struct.unpack(">I", raw[p:p + 4])[0]
        tag = raw[p + 4:p + 8]
        end = p + 12 + ln
        if end > len(raw):
            return False
        data = raw[p + 8:p + 8 + ln]
        crc = struct.unpack(">I", raw[p + 8 + ln:end])[0]
        if crc != (binascii.crc32(tag + data) & 0xffffffff):
            return False
        if tag == b"IHDR" and struct.unpack(">II", data[:8]) != want_wh:
            return False
        if tag == b"IDAT":
            idat += data
        p = end
        if tag == b"IEND":
            iend = True
            break
    if not iend:
        return False
    try:
        zlib.decompress(idat)
    except zlib.error:
        return False
    return True


def build(src):
    """Nhan noi dung HTML goc, tra ve noi dung polyglot."""
    html = src.replace(ORIGINAL_BASE, PAGES_BASE)
    if html == src:
        raise RuntimeError("khong tim thay <base href> goc de doi thanh /banana-cat/")

    fixed = html.replace(FONT_FAMILY, FONT_FAMILY_HIDDEN)
    if fixed == html:
        raise RuntimeError("khong tim thay dong font-family trong CSS")
    html = fixed

    fixed = html.replace(CONTAINER, CONTAINER_FIXED)
    if fixed == html:
        raise RuntimeError("khong tim thay rule .container trong CSS")
    html = fixed

    # Phan Lua nam trong <script type="text/plain">: trinh duyet khong hien,
    # khong thuc thi (khong phai JS), con Lua van doc duoc vi no chi la chu.
    script_block = (
        '<script type="text/plain">\n'
        + CLOSE + "\n"          # dong long-comment A (da mo o dau file)
        + LOADER + "\n"         # cau lenh Lua duy nhat duoc thuc thi
        + OPEN + "\n"           # mo long-comment B: nuot toan bo HTML con lai
        + "</script>\n"
    )
    if html.count("</body>") != 1:
        raise RuntimeError("ky vong dung 1 the </body>")
    html = html.replace("</body>", script_block + "\n</body>")

    return OPEN + "\n" + html.rstrip() + "\n" + CLOSE + "\n"


def main():
    with open(SOURCE, "r", encoding="utf-8") as f:
        src = f.read()
    out = build(src)

    # Kiem tra nhanh tinh toan ven cua cau truc truoc khi ghi.
    assert out.startswith(OPEN + "\n"), "thieu mo comment Lua o dau file"
    assert out.count(OPEN) == 2, "phai co dung 2 lan --[==["
    assert out.count(CLOSE) == 2, "phai co dung 2 lan ]==]"
    assert LOADER in out, "thieu dong loadstring"
    assert '<script type="text/plain">' in out, "thieu script an"
    assert "<h1>404</h1>" in out, "mat noi dung trang 404"
    assert "wearedevs.net/obfuscator" not in out, "khong duoc nhet payload"
    assert "github-mark.svg" not in out, "con tham chieu SVG tu ve (khong giong ban goc)"

    # 2 logo phai DUNG byte cua anh 404 that cua GitHub, khong phai anh ve lai.
    logos = logo_pngs(out)
    assert len(logos) == 2, "can dung 2 PNG base64 (1x 32px + 2x 64px), co %d" % len(logos)
    for i, (b64, size, sha) in enumerate(zip(logos, LOGO_SIZES, LOGO_SHA256)):
        raw = base64.b64decode(b64, validate=True)
        assert hashlib.sha256(raw).hexdigest() == sha, \
            "logo %d (%dx%d) khac byte anh goc cua GitHub" % (i + 1, size[0], size[1])
        assert png_is_intact(raw, size), "logo %d hong CRC / IDAT / IEND" % (i + 1)
        assert not any(x in b64 for x in ("]==]", "-->", "</script", "<", '"')), \
            "base64 logo %d co ky tu co the pha comment Lua / the HTML" % (i + 1)
    assert ".logo-img-1x" in out and ".logo-img-2x" in out, "thieu media query retina"

    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("Da ghi %s (%d bytes, +%d so voi ban goc)" %
          (TARGET, len(out.encode()), len(out.encode()) - len(src.encode())))


if __name__ == "__main__":
    main()
