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
(chạy `python3 tests/build_polyglot.py`); 2 ảnh PNG base64 bị hỏng CRC trong
đoạn HTML gốc đã được thay bằng SVG tự vẽ ở
[`assets/github-mark.svg`](https://mncuadaigmailcom.github.io/banana-cat/assets/github-mark.svg).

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
| File 404 riêng | <https://mncuadaigmailcom.github.io/banana-cat/site-not-found.html> | `site-not-found.html` — giữ cấu trúc đoạn HTML bạn gửi; đã thay 2 ảnh PNG lỗi bằng SVG |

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
- Logo GitHub dưới dòng *GitHub Status — @githubstatus* được vẽ bằng code trong
  `assets/github-mark.svg` (không base64, không gọi ảnh ngoài), nên không còn lỗi ảnh hỏng.
- GitHub Pages build từ nhánh `main` (`source: main /`). Các trang HTML có mặt
  online sau khi merge nhánh làm việc vào `main`.
