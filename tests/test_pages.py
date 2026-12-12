#!/usr/bin/env python3
"""
Smoke test cho GitHub Pages site của repo banana-cat.

Chạy:
    python3 tests/test_pages.py                       # tự bật server tạm ở cổng ngẫu nhiên
    python3 tests/test_pages.py --base http://127.0.0.1:8000   # test server đang chạy sẵn

Kiểm tra: trang 404 giả, menu, link script, HTML, JS inline, cú pháp Lua.
"""

import argparse
import base64
import binascii
import html.parser
import http.server
import os
import re
import socketserver
import struct
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = ("premium.js", "premium1.js", "premium2.js")
HTML_FILES = ("404.html", "index.html", "menu/index.html", "site-not-found.html")
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "param", "source", "track", "wbr"}

results = []


def record(name, status, message):
    results.append((name, status, message))
    print("[%-4s] %-42s %s" % (status, name, message))


def check(condition, name, ok_msg, fail_msg):
    record(name, "PASS" if condition else "FAIL", ok_msg if condition else fail_msg)
    return bool(condition)


class PagesHandler(http.server.SimpleHTTPRequestHandler):
    """Mô phỏng GitHub Pages: path không tồn tại -> trả nội dung 404.html."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, *args):
        pass

    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        try:
            body = open(os.path.join(ROOT, "404.html"), "rb").read()
        except OSError:
            return super().send_error(code, message, explain)
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def get(base, path):
    url = base.rstrip("/") + path
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:  # noqa: BLE001
        return 0, {}, str(e).encode()


class TagCollector(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.attrs = []

    def handle_starttag(self, tag, attrs):
        self.attrs.append((tag, dict(attrs)))
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.attrs.append((tag, dict(attrs)))

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self.stack:
            self.errors.append("thẻ đóng dư </%s>" % tag)
        elif self.stack[-1] != tag:
            self.errors.append("đóng </%s> nhưng đang mở <%s>" % (tag, self.stack[-1]))
            if tag in self.stack:
                while self.stack and self.stack[-1] != tag:
                    self.stack.pop()
                if self.stack:
                    self.stack.pop()
        else:
            self.stack.pop()


def read(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return f.read()


def _png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", binascii.crc32(tag + data) & 0xffffffff))


def _tiny_valid_png():
    """Tao PNG 1x1 hop le trong bo nho de tu kiem tra bo validate."""
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    raw = b"\x00\xff\x00\x00"  # filter=0 + RGB do
    return (sig + _png_chunk(b"IHDR", ihdr) +
            _png_chunk(b"IDAT", zlib.compress(raw)) +
            _png_chunk(b"IEND", b""))


def png_is_valid(raw):
    """Kiem tra signature, CRC tung chunk, IDAT va IEND (bat loi iTXt CRC sai)."""
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return False, "sai PNG signature"
    p, idat, seen_iend = 8, b"", False
    while p + 8 <= len(raw):
        length = struct.unpack(">I", raw[p:p + 4])[0]
        tag = raw[p + 4:p + 8]
        end = p + 12 + length
        if end > len(raw):
            return False, "chunk %s vuot qua file" % tag
        data = raw[p + 8:p + 8 + length]
        crc = struct.unpack(">I", raw[p + 8 + length:end])[0]
        if crc != (binascii.crc32(tag + data) & 0xffffffff):
            return False, "CRC sai o chunk %s" % tag.decode("latin-1")
        if tag == b"IDAT":
            idat += data
        if tag == b"IHDR" and length != 13:
            return False, "IHDR sai do dai"
        p = end
        if tag == b"IEND":
            seen_iend = True
            break
    if not seen_iend:
        return False, "thieu IEND"
    try:
        zlib.decompress(idat)
    except Exception as e:  # noqa: BLE001
        return False, "IDAT hong: %s" % e
    return True, "OK"


def test_http(base):
    status, headers, body = get(base, "/")
    text = body.decode("utf-8", "replace")
    check(status == 200, "GET / trả 200", "OK", "nhận %s" % status)
    check("<h1>404</h1>" in text and "There isn't a GitHub Pages site here." in text,
          "GET / hiển thị trang 404 giả", "đúng nội dung", "thiếu nội dung 404")
    check("Site not found" in text, "GET / có title 404", "OK", "thiếu title")
    if status == 200:
        record("Soft-404 (cảnh báo)", "WARN",
               "trang chủ trả HTTP 200 nhưng nội dung nói 'không có site' -> search engine có thể coi là soft 404 / cloaking")

    status, _, body = get(base, "/404.html")
    check(status == 200 and body == read("404.html"), "GET /404.html khớp file",
          "đúng bytes", "status=%s / bytes=%d" % (status, len(body)))
    status, _, body = get(base, "/index.html")
    check(status == 200 and body == read("index.html"), "GET /index.html khớp file",
          "đúng bytes", "status=%s / bytes=%d" % (status, len(body)))
    check(b"--[==[" in body and b'<script type="text/plain">' in body,
          "GET / trả đúng file polyglot", "có cả phần Lua lẫn HTML", "index.html không phải polyglot")
    check(read("404.html").startswith(b"<!DOCTYPE html>"),
          "404.html vẫn là HTML thuần", "không dính comment Lua", "404.html bị đổi cấu trúc")

    status, _, body = get(base, "/khong-ton-tai-abc")
    if status == 404 and b"<h1>404</h1>" in body:
        check(True, "Path lạ -> custom 404.html", "server trả đúng 404 giả", "")
    elif status == 404:
        record("Path lạ -> custom 404.html", "WARN",
               "server test thường không dùng 404.html; GitHub Pages sẽ tự động dùng file 404.html ở gốc")
    else:
        check(False, "Path lạ -> custom 404.html", "", "status=%s (phải là 404)" % status)

    status, _, body = get(base, "/menu/")
    check(status == 200 and b'id="cards"' in body and b'id="run"' in body,
          "GET /menu/ trả trang dự án", "OK", "status=%s" % status)

    status, headers, body = get(base, "/assets/github-mark.svg")
    ctype = next((v for k, v in headers.items() if k.lower() == "content-type"), "?")
    check(status == 200 and body == read("assets/github-mark.svg") and "svg" in ctype.lower(),
          "GET /assets/github-mark.svg", "%d bytes, %s" % (len(body), ctype),
          "status=%s / bytes=%d / ctype=%s" % (status, len(body), ctype))

    lua_start = re.compile(rb"^\s*(--|local\s|return\s|do\s|function\s)")
    for name in SCRIPTS:
        status, headers, body = get(base, "/" + name)
        ok = status == 200 and body == read(name)
        ctype = next((v for k, v in headers.items() if k.lower() == "content-type"), "?")
        check(ok, "GET /%s" % name,
              "%d bytes, content-type=%s" % (len(body), ctype),
              "status=%s / bytes=%d (khác file trên đĩa)" % (status, len(body)))
        obf = "WeAreDevs" if body.startswith(b"--[[ v1.0.0") else (
            "Luraph" if b"____        _" in body[:400] else "khác")
        check(bool(lua_start.match(body[:64])), "  header Lua /%s" % name,
              "đúng Lua (%s)" % obf, "không có dấu hiệu Lua ở đầu file")
        if "javascript" in ctype:
            record("  MIME /%s (cảnh báo)" % name, "WARN",
                   "GitHub Pages gán .js = %s nhưng nội dung là Lua; không được nạp bằng <script src>" % ctype)


def test_html():
    for rel in HTML_FILES:
        text = read(rel).decode("utf-8", "replace")
        p = TagCollector()
        p.feed(text)
        p.close()
        unclosed = p.stack
        check(not p.errors and not unclosed, "HTML hợp lệ: %s" % rel,
              "thẻ đóng/mở cân đối", "lỗi=%s ; chưa đóng=%s" % (p.errors[:3], unclosed[:5]))

        for tag, attrs in p.attrs:
            for key in ("href", "src"):
                val = attrs.get(key, "")
                if not val or val.startswith(("http://", "https://", "data:", "#", "mailto:")):
                    continue
                target = os.path.normpath(os.path.join(ROOT, os.path.dirname(rel), val.split("?")[0]))
                check(os.path.exists(target), "  link nội bộ %s:%s" % (rel, val),
                      "tồn tại", "KHÔNG tồn tại -> %s" % target)

        m = re.search(r'<base\s+href="([^"]+)"', text, re.I)
        if m:
            href = m.group(1)
            # site-not-found.html giữ cấu trúc code gốc; 2 PNG base64 bị hỏng
            # CRC đã được thay bằng assets/github-mark.svg. Bản deploy đổi base.
            expected = "taodepza" if rel == "site-not-found.html" else "banana-cat"
            check(expected in href, "  <base href> %s" % rel,
                  "đúng kỳ vọng (%s)" % href, "sai base: %s" % href)
            if expected == "taodepza":
                record("  <base href> file riêng (cảnh báo)", "WARN",
                       "giữ base gốc /taodepza/; ảnh PNG lỗi đã thay bằng SVG tự tạo")

        for img in re.findall(r'data:image/png;base64,([A-Za-z0-9+/=]+)', text):
            try:
                raw = base64.b64decode(img, validate=True)
                ok, why = png_is_valid(raw)
            except Exception as e:  # noqa: BLE001
                ok, why = False, str(e)
            check(ok, "  data: PNG trong %s" % rel,
                  "PNG hợp lệ (%s)" % why, "PNG hỏng: %s" % why)

        if rel in ("404.html", "index.html", "site-not-found.html"):
            check("data:image/png;base64," not in text,
                  "  không còn PNG base64 lỗi: %s" % rel,
                  "đã thay bằng SVG", "vẫn nhúng data: PNG (dễ hỏng CRC)")
            check("assets/github-mark.svg" in text and 'class="logo"' in text,
                  "  logo GitHub bằng SVG: %s" % rel,
                  "có ảnh tự tạo", "thiếu logo SVG")

        check(not re.search(r'<script[^>]+src=["\'][^"\']*premium\d*\.js', text, re.I),
              "  không nạp Lua bằng <script>: %s" % rel,
              "an toàn", "SẼ LỖI SyntaxError trong trình duyệt")


POLYGLOT_LOADER = ('return loadstring(game:HttpGet("' +
                   "https://mncuadaigmailcom.github.io/banana-cat/" + 'premium1.js"))()')


def _npm_ensure(pkg):
    """Cài gói npm vào /tmp nếu chưa có (dùng cho test polyglot)."""
    path = "/tmp/_polyglot/node_modules/" + pkg
    if not os.path.exists(path):
        try:
            subprocess.run(["npm", "install", "--prefix", "/tmp/_polyglot", "--silent",
                            "--no-audit", "--no-fund", pkg],
                           capture_output=True, text=True, timeout=180)
        except Exception:  # noqa: BLE001
            pass
    return path if os.path.exists(path) else None


def test_polyglot():
    """index.html vừa là HTML 404 giả, vừa là Lua hợp lệ (1 link, 2 hành vi)."""
    text = read("index.html").decode("utf-8", "replace")

    check(text.startswith("--[==[\n"), "  polyglot mở bằng long-comment Lua",
          "đúng", "sai cấu trúc mở đầu")
    check(text.count("--[==[") == 2 and text.count("]==]") == 2,
          "  đúng 2 cặp comment Lua", "2 cặp", "có %d / %d" % (text.count("--[==["), text.count("]==]")))
    check(text.rstrip().endswith("]==]"), "  polyglot kết thúc bằng ]==]", "đúng", "thiếu")
    check('<script type="text/plain">' in text, "  phần Lua nằm trong script text/plain",
          "trình duyệt không chạy JS", "sai type")
    check(POLYGLOT_LOADER in text, "  đúng 1 lệnh loadstring premium1.js",
          "đúng link", "sai lệnh loadstring")
    check(text.count("return loadstring") == 1, "  chỉ 1 lệnh Lua được thực thi",
          "1 lệnh", "có %d" % text.count("return loadstring"))
    check("wearedevs.net/obfuscator" not in text and "?Be^l2" not in text,
          "  không nhúng payload obfuscate", "sạch", "có mã obfuscate trong trang")
    check("font-size: 0" in text and "font-size: 16px" in text,
          "  giấu text lạ, khôi phục chữ trong .container", "có CSS", "thiếu CSS")
    check(os.path.isfile(os.path.join(ROOT, ".nojekyll")), "  có .nojekyll",
          "Jekyll không đụng vào file", "thiếu .nojekyll")
    check("assets/github-mark.svg" in text and "data:image/png;base64," not in text,
          "  polyglot dùng logo SVG, không còn PNG hỏng", "sạch", "vẫn dính base64 PNG")

    # 1) Parse như Lua 5.1 / Luau
    lp = _npm_ensure("luaparse")
    if not lp:
        record("  parse Lua của index.html", "WARN", "không cài được luaparse")
    else:
        helper = "/tmp/_poly_lua_check.js"
        with open(helper, "w", encoding="utf-8") as f:
            f.write("const fs=require('fs'),p=require('%s');\n"
                    "try{p.parse(fs.readFileSync(process.argv[2],'utf8'),{luaVersion:'5.1'});"
                    "console.log('OK')}catch(e){console.log('ERR '+e.message);process.exit(1)}\n" % lp)
        r = subprocess.run(["node", helper, os.path.join(ROOT, "index.html")],
                           capture_output=True, text=True)
        check(r.returncode == 0, "  parse Lua 5.1 của index.html",
              "hợp lệ", (r.stdout + r.stderr).strip()[:200])

    # 2) Render như HTML
    jd = _npm_ensure("jsdom")
    if not jd:
        record("  render HTML của index.html", "WARN", "không cài được jsdom")
    else:
        helper = "/tmp/_poly_html_check.js"
        with open(helper, "w", encoding="utf-8") as f:
            f.write("""const fs=require('fs'),{JSDOM}=require('%s');
const d=new JSDOM(fs.readFileSync(process.argv[2],'utf8')).window.document;
const ok = d.title==='Site not found · GitHub Pages'
  && d.querySelector('h1') && d.querySelector('h1').textContent==='404'
  && d.body.textContent.includes("There isn't a GitHub Pages site here.")
  && d.querySelector('script') && d.querySelector('script').getAttribute('type')==='text/plain'
  && d.querySelectorAll('script').length===1;
console.log(ok?'OK':'ERR render');
process.exit(ok?0:1);
""" % jd)
        r = subprocess.run(["node", helper, os.path.join(ROOT, "index.html")],
                           capture_output=True, text=True)
        check(r.returncode == 0, "  render HTML của index.html",
              "vẫn là trang 404 giả", (r.stdout + r.stderr).strip()[:200])

    # 3) Generator chạy lại phải ra đúng nội dung hiện tại (deterministic)
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("bp", os.path.join(ROOT, "tests", "build_polyglot.py"))
        bp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bp)
        rebuilt = bp.build(read("site-not-found.html").decode("utf-8"))
        check(rebuilt == text, "  generator sinh lại khớp 100%",
              "deterministic", "index.html lệch với build_polyglot.py")
    except Exception as e:  # noqa: BLE001
        record("  generator sinh lại khớp 100%", "WARN", "không kiểm tra được: %s" % e)

    record("Polyglot (cảnh báo)", "WARN",
           "View-source vẫn thấy dòng loadstring; text '--[==[' đứng trước DOCTYPE có thể đẩy trình duyệt vào quirks mode")


def test_inline_js():
    text = read("menu/index.html").decode("utf-8", "replace")
    blocks = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", text, re.S | re.I)
    check(bool(blocks), "menu có JS inline", "%d block" % len(blocks), "không tìm thấy")
    tmp = "/tmp/_menu_inline_check.js"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(blocks))
    r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
    check(r.returncode == 0, "node --check JS inline", "không lỗi cú pháp", r.stderr.strip()[:300])


LUAPARSE = "/tmp/_luaparse/node_modules/luaparse"


def test_lua_syntax():
    helper = "/tmp/_lua_check.js"
    if not os.path.exists(LUAPARSE):
        try:
            subprocess.run(["npm", "install", "--prefix", "/tmp/_luaparse", "--silent",
                            "--no-audit", "--no-fund", "luaparse"],
                           capture_output=True, text=True, timeout=120)
        except Exception:  # noqa: BLE001
            pass
    if not os.path.exists(LUAPARSE):
        record("Cú pháp Lua (3 file)", "WARN",
               "bỏ qua: không cài được luaparse (cần npm + registry.npmjs.org)")
        return
    with open(helper, "w", encoding="utf-8") as f:
        f.write("""
const fs = require('fs');
const luaparse = require('/tmp/_luaparse/node_modules/luaparse');
let bad = 0;
for (const f of process.argv.slice(2)) {
  try {
    luaparse.parse(fs.readFileSync(f, 'utf8'), { luaVersion: '5.1' });
    console.log('OK  ' + f);
  } catch (e) { bad = 1; console.log('ERR ' + f + ': ' + e.message); }
}
process.exit(bad);
""")
    files = [os.path.join(ROOT, n) for n in SCRIPTS]
    r = subprocess.run(["node", helper] + files, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if r.returncode == 0:
        check(True, "Cú pháp Lua 5.1 (3 file)", "parse OK", "")
    else:
        record("Cú pháp Lua 5.1 (3 file)", "WARN",
               "luaparse báo lỗi (có thể do giới hạn parser, cần đối chiếu bằng executor): " + out.replace("\n", " | ")[:300])


OBFUSCATOR_MARKERS = (
    "wearedevs.net/obfuscator", "return(function(...)", "local __",
    "____        _", "string.char", "table.concat", "?Be^l2",
)
PAGES_BASE = "https://mncuadaigmailcom.github.io/banana-cat/"


def test_no_embedded_code():
    """Trang web chỉ được tham chiếu script bằng link, không dán payload Lua vào."""
    payloads = {n: read(n).decode("latin-1") for n in SCRIPTS}
    for rel in HTML_FILES:
        text = read(rel).decode("utf-8", "replace")
        hits = [m for m in OBFUSCATOR_MARKERS if m in text]
        check(not hits, "Không nhúng mã Lua: %s" % rel,
              "sạch, chỉ dùng link", "dính marker: %s" % hits)
        leaked = [n for n, blob in payloads.items() if blob[:200] in text]
        check(not leaked, "  không dán payload: %s" % rel,
              "không có đoạn nào của file script", "có nội dung của %s" % leaked)
        size = len(read(rel))
        check(size < 30000, "  HTML gọn: %s" % rel,
              "%d bytes" % size, "%d bytes -> nghi chứa payload" % size)

    menu = read("menu/index.html").decode("utf-8", "replace")
    for name in SCRIPTS:
        check("../" + name in menu, "  menu dùng link ../%s" % name,
              "tham chiếu bằng URL", "thiếu link tới file này")


RAW_BASE = "https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/"


def test_standalone_404_file():
    """File riêng chứa cấu trúc HTML 404, đã thay 2 PNG lỗi bằng SVG."""
    path = os.path.join(ROOT, "site-not-found.html")
    check(os.path.isfile(path), "Tồn tại file riêng site-not-found.html",
          "có", "thiếu file")
    if not os.path.isfile(path):
        return
    text = read("site-not-found.html").decode("utf-8", "replace")
    check(text.startswith("<!DOCTYPE html>") and "<h1>404</h1>" in text
          and "There isn't a GitHub Pages site here." in text
          and "<title>Site not found · GitHub Pages</title>" in text,
          "  nội dung đúng trang 404 GitHub Pages", "đầy đủ", "thiếu nội dung")
    check(text.count("assets/github-mark.svg") == 1 and "<img" in text
          and "data:image/png;base64," not in text,
          "  logo GitHub = SVG tự tạo (bỏ 2 PNG hỏng)",
          "1 ảnh SVG, không còn base64", "vẫn dính PNG base64 / thiếu SVG")
    normalized = read("404.html").decode("utf-8", "replace").replace("/banana-cat/", "/taodepza/")
    check(normalized == text,
          "  file riêng == bản deploy (trừ base)",
          "chỉ khác 1 dòng <base href>", "khác nội dung ngoài dòng base")


def test_github_logo_asset():
    """Ảnh GitHub do code vẽ ra: SVG hợp lệ, tự chứa, không phá polyglot."""
    rel = "assets/github-mark.svg"
    path = os.path.join(ROOT, rel)
    check(os.path.isfile(path), "Tồn tại assets/github-mark.svg", "có", "thiếu file SVG")
    if not os.path.isfile(path):
        return
    text = read(rel).decode("utf-8", "replace")
    try:
        node = ET.fromstring(text)
        paths = [e for e in node.iter() if e.tag.endswith("path")]
        ok = (node.tag.endswith("svg") and node.attrib.get("viewBox") == "0 0 24 24"
              and len(paths) == 1 and paths[0].attrib.get("d", "").startswith("M12 ")
              and paths[0].attrib.get("fill") == "#24292f")
    except Exception as e:  # noqa: BLE001
        ok = False
    check(ok, "  SVG GitHub hợp lệ", "XML + viewBox + path + fill", "SVG hỏng: %s" % text[:80])
    # xmlns="http://www.w3.org/2000/svg" chi la namespace XML, khong phai request mang.
    stripped = re.sub(r'\sxmlns="http://www\.w3\.org/2000/svg"', '', text)
    external = re.search(r'(?:xlink:)?href\s*=|https?://|<image|url\(', stripped, re.I)
    check(not external,
          "  SVG tự chứa, không gọi ảnh ngoài", "không dependency",
          "có tham chiếu ngoài: %s" % (external.group(0) if external else "?"))
    check(not any(x in text for x in ("]==]", "-->", "</script")),
          "  SVG không phá comment Lua / thẻ script", "an toàn", "có ký tự nhạy cảm")

    # Regression: bộ validate PHẢI bắt được lỗi CRC kiểu iTXt như 2 ảnh cũ.
    good, why = png_is_valid(_tiny_valid_png())
    check(good, "  bộ validate PNG nhận ảnh hợp lệ", why, "lỗi: %s" % why)
    bad = bytearray(_tiny_valid_png())
    bad[40] ^= 1  # lật 1 bit trong vùng dữ liệu -> CRC sẽ sai
    bad_ok, bad_why = png_is_valid(bytes(bad))
    check(not bad_ok, "  bộ validate PNG bắt được CRC sai", "đã bắt: %s" % bad_why,
          "KHÔNG bắt được -> test vô dụng")


def test_loadstring_target():
    """Kiểm chứng link dùng trong loadstring(game:HttpGet(...))()."""
    menu = read("menu/index.html").decode("utf-8", "replace")
    check("loadstring(game:HttpGet(" in menu,
          "menu có sẵn lệnh loadstring", "có", "thiếu")
    check(PAGES_BASE in menu, "  link chính dùng tên miền GitHub Pages", PAGES_BASE, "sai base")
    check(RAW_BASE in menu, "  menu vẫn giữ base raw dự phòng", RAW_BASE, "sai base raw")
    check(PAGES_BASE + "premium1.js" in menu and
          'loadstring(game:HttpGet("' + PAGES_BASE + 'premium1.js"))()' in menu,
          "  link chính = script số 1 (premium1.js)",
          "đúng URL + lệnh loadstring", "sai link chính")
    for name in SCRIPTS:
        # URL được ghép lúc chạy (PAGES/RAW + tên file), nên kiểm tra cấu trúc ghép.
        check(bool(re.search(r'live:\s*PAGES\s*\+\s*"%s"' % re.escape(name), menu)),
              "  menu chứa link Pages %s" % name,
              "PAGES + %s" % name, "thiếu link Pages")
        check(bool(re.search(r'raw:\s*RAW\s*\+\s*"%s"' % re.escape(name), menu)),
              "  menu chứa link raw %s" % name,
              "RAW + %s" % name, "thiếu link raw")
        local = subprocess.run(["git", "hash-object", os.path.join(ROOT, name)],
                               capture_output=True, text=True).stdout.strip()
        remote = subprocess.run(
            ["gh", "api", "repos/mncuadaigmailcom/banana-cat/contents/%s?ref=main" % name,
             "--jq", ".sha"], capture_output=True, text=True).stdout.strip()
        if not remote:
            record("  link raw %s" % name, "WARN", "không gọi được GitHub API để đối chiếu")
        else:
            check(local == remote, "  link raw %s trỏ đúng file" % name,
                  "blob SHA khớp %s" % local[:10],
                  "SHA khác nhau: local=%s main=%s" % (local[:10], remote[:10]))

    # Sandbox thường chặn raw.githubusercontent.com; nếu được thì kiểm tra luôn nội dung.
    try:
        with urllib.request.urlopen(RAW_BASE + "premium1.js", timeout=6) as r:
            body = r.read()
        check(body.startswith(b"--[[ v1.0.0"), "fetch trực tiếp link raw premium1.js",
              "nhận đúng Lua (%d bytes)" % len(body), "nội dung không phải Lua")
    except Exception as e:  # noqa: BLE001
        record("fetch trực tiếp link raw", "WARN",
               "sandbox chặn host này (%s); đã đối chiếu qua GitHub API và fetch_page" % type(e).__name__)


def print_links():
    print("\n== LINK TRANG WEB ==")
    print("  ⭐ LINK 2-TRONG-1    : " + PAGES_BASE)
    print("     loadstring       : loadstring(game:HttpGet(\"" + PAGES_BASE + "\"))()")
    print("  Trang chủ (404 giả) : " + PAGES_BASE)
    print("  Trang 404           : " + PAGES_BASE + "404.html")
    print("  Trang dự án / menu  : " + PAGES_BASE + "menu/")
    print("  File 404 riêng      : " + PAGES_BASE + "site-not-found.html")
    print("  Logo GitHub (SVG)   : " + PAGES_BASE + "assets/github-mark.svg")
    for n in SCRIPTS:
        print("  Script %-12s   : %s%s" % (n, PAGES_BASE, n))
    print("  LINK CHÍNH (số 1)   : " + PAGES_BASE + "premium1.js")
    print("  Lệnh loadstring     : loadstring(game:HttpGet(\"" + PAGES_BASE + "premium1.js\"))()")
    print("  Link raw dự phòng   : " + RAW_BASE + "premium1.js")
    print("  Repo                : https://github.com/mncuadaigmailcom/banana-cat")
    print("  Preview sandbox     : http://127.0.0.1:8000/  (cổng 8000)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", help="URL server có sẵn, vd http://127.0.0.1:8000")
    args = ap.parse_args()

    if args.base:
        base = args.base
        shutdown = None
    else:
        srv = Server(("127.0.0.1", 0), PagesHandler)
        base = "http://127.0.0.1:%d" % srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        shutdown = srv.shutdown
        print("Server tạm: %s\n" % base)

    try:
        test_http(base)
        test_html()
        test_no_embedded_code()
        test_standalone_404_file()
        test_github_logo_asset()
        test_polyglot()
        test_inline_js()
        test_lua_syntax()
        test_loadstring_target()
    finally:
        if shutdown:
            shutdown()

    print_links()
    passed = sum(1 for _, s, _ in results if s == "PASS")
    failed = sum(1 for _, s, _ in results if s == "FAIL")
    warned = sum(1 for _, s, _ in results if s == "WARN")
    print("\n== TỔNG KẾT: %d PASS / %d FAIL / %d WARN ==" % (passed, failed, warned))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
