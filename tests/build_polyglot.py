#!/usr/bin/env python3
"""
Sinh index.html "polyglot" tu site-not-found.html.

Cung mot file, cung mot URL:
  - Trinh duyet : doc HTML -> hien trang 404 gia cua GitHub Pages.
  - Executor    : loadstring(game:HttpGet(url))() -> bo qua HTML (long comment Lua)
                  -> chay 1 dong goi lai premium1.js -> hien menu.

KHONG nhet ma obfuscate 116 KB vao trang; chi co 1 dong loadstring.
Logo GitHub la SVG tu ve (assets/github-mark.svg), thay 2 PNG base64 bi hong CRC.

Chay:  python3 tests/build_polyglot.py
Ket qua phai deterministic (chay lai ra dung y het).
"""

import os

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
    assert "assets/github-mark.svg" in out, "thieu logo SVG"
    assert "data:image/png;base64," not in out, "van con PNG base64 hong"
    assert os.path.isfile(os.path.join(ROOT, "assets", "github-mark.svg")), "thieu file SVG"

    with open(TARGET, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("Da ghi %s (%d bytes, +%d so voi ban goc)" %
          (TARGET, len(out.encode()), len(out.encode()) - len(src.encode())))


if __name__ == "__main__":
    main()
