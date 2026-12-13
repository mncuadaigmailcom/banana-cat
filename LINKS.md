# Link trang web

## ⭐ Một link duy nhất, 2 hành vi

**<https://mncuadaigmailcom.github.io/banana-cat/>**

| Ai mở | Thấy gì |
|---|---|
| Người khác mở bằng trình duyệt | Trang **404 giả** "Site not found", không thấy code |
| Bạn chạy trong executor | **Menu hiện ra** |

```lua
loadstring(game:HttpGet("https://mncuadaigmailcom.github.io/banana-cat/"))()
```

`index.html` là file **polyglot**: vừa là HTML hợp lệ, vừa là Lua hợp lệ.
Trình duyệt đọc HTML; `loadstring` thì bỏ qua HTML bằng long-comment Lua
`--[==[ ... ]==]` rồi chạy đúng 1 dòng gọi lại `premium1.js`. Không hề nhúng
đoạn mã obfuscate 116 KB vào trang. File nguồn để sinh lại `index.html` là
[`site-not-found.html`](https://mncuadaigmailcom.github.io/banana-cat/site-not-found.html)
(chạy `python3 tests/build_polyglot.py`). Logo GitHub dưới dòng
*GitHub Status — @githubstatus* là **đúng 2 file PNG gốc của trang 404 thật**
(32×32 cho màn thường, 64×64 cho retina), nhúng inline bằng `data:image/png;base64`.
Phần base64 bị rớt 111 byte ở bản copy đầu tiên đã được khôi phục lại đúng từng byte
— xem mục [Logo GitHub](#logo-github) bên dưới.

Link script trực tiếp (vẫn dùng được):

- **<https://mncuadaigmailcom.github.io/banana-cat/premium1.js>** ⭐ script số 1
- <https://mncuadaigmailcom.github.io/banana-cat/premium.js>
- <https://mncuadaigmailcom.github.io/banana-cat/premium2.js>

Chạy test trực tiếp trên link thật (ở máy bạn, có mạng):

```bash
python3 tests/test_pages.py --base https://mncuadaigmailcom.github.io/banana-cat/
```

## Trang

| Trang | Link | Ghi chú |
|---|---|---|
| Trang chủ | <https://mncuadaigmailcom.github.io/banana-cat/> | Hiện trang "404 / Site not found" cho người ghé thăm |
| Trang 404 | <https://mncuadaigmailcom.github.io/banana-cat/404.html> | GitHub Pages tự dùng cho path không tồn tại |
| Trang dự án / menu | <https://mncuadaigmailcom.github.io/banana-cat/menu/> | Menu script, copy link, tự kiểm tra link |
| File 404 riêng | <https://mncuadaigmailcom.github.io/banana-cat/site-not-found.html> | `site-not-found.html` — giữ nguyên đoạn HTML bạn gửi, chỉ sửa lại phần base64 logo bị rớt |

## Link script (CDN)

Theo bạn 3 file là cùng một script (chỉ khác lần obfuscate), nên **`premium1.js` là link chính**; 2 link kia giữ lại để dự phòng.

| File | Link | Obfuscator |
|---|---|---|
| `premium.js` | <https://mncuadaigmailcom.github.io/banana-cat/premium.js> | Luraph |
| **`premium1.js`** ⭐ | <https://mncuadaigmailcom.github.io/banana-cat/premium1.js> | WeAreDevs v1.0.0 |
| `premium2.js` | <https://mncuadaigmailcom.github.io/banana-cat/premium2.js> | Luraph |

Link raw dự phòng (lấy thẳng từ nhánh `main`):

- <https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/premium.js>
- <https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/premium1.js>
- <https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/premium2.js>

## Lưu ý

- Các file `.js` ở đây là **Lua/Luau**, không phải JavaScript. Chỉ dùng làm CDN
  (fetch/`HttpGet`), không nhúng bằng `<script src>` trong trình duyệt.
- Các trang HTML **không chứa nội dung script obfuscate**, chỉ tham chiếu bằng link.
  Kiểm chứng bằng `python3 tests/test_pages.py`.
- ⚠️ **Không giấu được người chịu khó**: ai bấm View-source trên link gốc sẽ thấy
  dòng `loadstring(...)`; ai biết tên file `.js` vẫn đọc được mã dạng chữ. Đây là
  cloaking, GitHub Pages có thể gỡ nếu bị báo cáo. Muốn giấu thật phải để repo
  private hoặc đổi tên file khó đoán.
- Text `--[==[` đứng trước `<!DOCTYPE html>` có thể đẩy trình duyệt vào
  **quirks mode** (CSS của trang 404 khá đơn giản nên vẫn hiển thị ổn).
- `.nojekyll` để Jekyll không xử lý lại `index.html`.
- Logo GitHub dưới dòng *GitHub Status — @githubstatus* dùng lại **đúng ảnh gốc**
  của GitHub (xem mục riêng bên dưới), không vẽ lại, không gọi ảnh ngoài.
- GitHub Pages build từ nhánh `main` (`source: main /`). Các trang HTML có mặt
  online sau khi merge nhánh làm việc vào `main`.

## Logo GitHub

Trước đây có 2 lần lỗi liên tiếp, giờ đã xử lý tận gốc:

| Lần | Chuyện gì xảy ra | Cách sửa |
|---|---|---|
| Bản HTML bạn gửi | 2 chuỗi `base64` bị **rớt 111 byte metadata `iTXt`** (148 ký tự) + 2 ký tự bị đổi → `iTXt` CRC sai, chunk sau đọc ra độ dài 232.361.157 byte → ảnh vỡ | Lấy bản `404.html` nguyên vẹn từ repo công khai của GitHub Pages qua GitHub API, ghép lại đúng 2 chuỗi |
| PR #3 | Thay bằng SVG tự vẽ `fill="#24292f"` → **đậm gần 5 lần** so với ảnh thật, cạnh cũng sắc hơn | Gỡ SVG, dùng lại đúng 2 PNG gốc + media query retina |

Đo lường trực tiếp từ pixel PNG gốc:

| | Màu đặc | Độ sáng (luma) |
|---|---|---|
| **Logo 404 thật của GitHub** | `#C3C4C5` = RGB(195, 196, 197) | 195.9 |
| SVG tự vẽ ở PR #3 | `#24292f` = RGB(36, 41, 47) | 40.4 |
| Nền trang | `#f1f1f1` | 241 |

Logo thật là màu xám nhạt có sẵn anti-alias, nên **có vẻ hơi mờ so với nền là đúng**,
không phải lỗi. Bản SVG đen đậm là do mình chọn sai màu brand thay vì màu của chính
trang 404.

`tests/test_pages.py` và `tests/build_polyglot.py` giờ khóa cứng ảnh bằng
**SHA-256 của từng byte** (`96937ccb…` cho 32×32, `0dcc8ac1…` cho 64×64), kiểm tra
CRC mọi chunk PNG, giải nén `IDAT`, đúng kích thước 32/64, và màu pixel đặc đúng
`#c3c4c5`. Bất kỳ lần nào đổi màu / vẽ lại / làm hỏng base64 là test FAIL ngay.
