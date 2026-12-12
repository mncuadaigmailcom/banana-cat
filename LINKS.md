# Link trang web

## ⭐ Hai link chính (chỉ cần nhớ 2 cái này)

| Mục | Link |
|---|---|
| **Link giả 404** — người khác vào thấy "Site not found", không thấy code | <https://mncuadaigmailcom.github.io/banana-cat/> |
| **Link script số 1** — lấy chạy `loadstring` thì hiện menu | <https://mncuadaigmailcom.github.io/banana-cat/premium1.js> |

```lua
loadstring(game:HttpGet("https://mncuadaigmailcom.github.io/banana-cat/premium1.js"))()
```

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
| File 404 riêng | <https://mncuadaigmailcom.github.io/banana-cat/site-not-found.html> | `site-not-found.html` — chứa **nguyên vẹn** đoạn HTML bạn gửi, không sửa gì |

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
- Trang 404 chỉ giấu mặt tiền: ai có link `.js` vẫn mở ra thấy mã dạng chữ.
  Muốn giấu thật thì phải để repo private hoặc đổi tên file.
- GitHub Pages build từ nhánh `main` (`source: main /`). Các trang HTML có mặt
  online sau khi merge nhánh làm việc vào `main`.
