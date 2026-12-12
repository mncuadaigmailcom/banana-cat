# Link trang web

Base GitHub Pages: `https://mncuadaigmailcom.github.io/banana-cat/`

## Trang

| Trang | Link | Ghi chú |
|---|---|---|
| Trang chủ | <https://mncuadaigmailcom.github.io/banana-cat/> | Hiện trang "404 / Site not found" cho người ghé thăm |
| Trang 404 | <https://mncuadaigmailcom.github.io/banana-cat/404.html> | GitHub Pages tự dùng cho path không tồn tại |
| Trang dự án / menu | <https://mncuadaigmailcom.github.io/banana-cat/menu/> | Menu script, copy link, tự kiểm tra link |
| File 404 riêng | <https://mncuadaigmailcom.github.io/banana-cat/site-not-found.html> | `site-not-found.html` — chứa **nguyên vẹn** đoạn HTML bạn gửi, không sửa gì |

## Link script (CDN)

| File | Link | Obfuscator |
|---|---|---|
| `premium.js` | <https://mncuadaigmailcom.github.io/banana-cat/premium.js> | Luraph |
| `premium1.js` | <https://mncuadaigmailcom.github.io/banana-cat/premium1.js> | WeAreDevs v1.0.0 |
| `premium2.js` | <https://mncuadaigmailcom.github.io/banana-cat/premium2.js> | Luraph |

Link raw (lấy thẳng từ nhánh `main`) — dùng cho executor:

- <https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/premium.js>
- <https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/premium1.js>
- <https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/premium2.js>

Lệnh chạy thử (không cần dán mã obfuscate):

```lua
loadstring(game:HttpGet("https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/main/premium1.js"))()
```

> Link trong tin nhắn gốc bị lẫn markdown: phần chữ ghi `premium1.js` nhưng phần href
> lại trỏ `premium.js`. Cả hai đều tồn tại; ở trên dùng `premium1.js` theo đúng phần chữ.

## Lưu ý

- Các file `.js` ở đây là **Lua/Luau**, không phải JavaScript. Chỉ dùng làm CDN
  (fetch/`HttpGet`), không nhúng bằng `<script src>` trong trình duyệt.
- Các trang HTML **không chứa nội dung script obfuscate**, chỉ tham chiếu bằng link.
  Kiểm chứng bằng `python3 tests/test_pages.py`.
- GitHub Pages của repo build từ nhánh `main` (`source: main /`). Các trang thêm ở
  nhánh làm việc chỉ xuất hiện online sau khi merge vào `main`. Riêng 3 link script
  đã có sẵn trên `main` và hoạt động ngay.
