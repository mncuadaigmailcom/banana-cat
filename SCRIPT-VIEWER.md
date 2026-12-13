# Script Viewer

File mới: [`script-viewer.lua`](script-viewer.lua). Đây là script Lua/Luau có giao diện để xem **nội dung máy chủ trả về**, không tự thực thi nội dung đó.

## Sử dụng

1. Dán toàn bộ nội dung `script-viewer.lua` vào executor rồi chạy trong Roblox. Script thử `request`, `http_request`, `syn.request`, `http.request`, sau đó `game:HttpGet` nếu không có hàm request. Delta và executor khác chỉ dùng được nếu phiên bản đang dùng cung cấp API tương ứng; chưa kiểm thử trên thiết bị thật.
2. Dán **link raw** HTTP/HTTPS (không phải trang HTML hiển thị code), bấm **Tải code**. Nội dung tự xuống dòng trong khung: vuốt lên để xem phía dưới. Với code dài hơn 24.000 byte, bấm **>** / **<** để chuyển trang; chạm số trang, nhập số và xác nhận để đến trang bất kỳ. Dùng nút **–** để thu nhỏ thành nút nổi và bấm nút đó để mở lại; **×** đóng hẳn giao diện.
3. Tùy chọn: bấm **UA** bên phải ô link để nhập User-Agent (tối đa 512 ký tự ASCII, không có ký tự điều khiển); bấm **LINK** để trở lại ô link. Nhãn **UA \*** nghĩa là giá trị vẫn đang được sử dụng, kể cả khi ô bị ẩn; xóa ô User-Agent để trở về mặc định. Giá trị chỉ lưu trong giao diện hiện tại.
4. **Sao chép** hoặc **Lưu file** (tên `script-viewer-output.txt` trong workspace của executor) nếu executor hỗ trợ. Khung xem chia thành các trang 24.000 byte; hai nút sao chép và lưu luôn dùng toàn bộ nội dung, không chỉ trang đang xem. Ký tự không hợp lệ có thể được thay bằng dấu hỏi chỉ trong khung xem. Giới hạn kích thước được phép là **2 GiB** (2.147.483.648 byte), kiểm tra sau khi executor tải xong. Đây không phải tải theo luồng: nội dung phải nằm trong RAM, nên file lớn có thể thất bại hoặc làm treo Roblox/executor trước khi kiểm tra; không đảm bảo tải được 2 GiB trên Delta hay thiết bị cụ thể.
5. **Base64** chỉ giải khi *toàn bộ nội dung tải về* là Base64 chuẩn và không vượt **2 MiB** (để hạn chế dùng RAM); có thể bấm lại nếu có nhiều lớp Base64. Nếu không hợp lệ, nội dung cũ vẫn giữ nguyên. Không tự giải mã URL hay tự theo các link bên trong script.

Link hiện tại trên nhánh làm việc:

```lua
loadstring(game:HttpGet("https://raw.githubusercontent.com/mncuadaigmailcom/banana-cat/arena/a85faf2a-banana-cat/script-viewer.lua"))()
```

## Giới hạn và an toàn

- User-Agent tùy chỉnh yêu cầu executor hỗ trợ `request` và header `User-Agent`; `game:HttpGet` không được dùng thay thế nếu đã nhập UA. Executor có thể chặn hoặc ghi đè header, và server có thể kiểm tra thêm IP, cookie, khóa hoặc các điều kiện khác. Không đảm bảo tải được link Anti-Browser.
- Nếu server trả code đã obfuscate/mã hóa, kết quả vẫn là code đã obfuscate/mã hóa. Base64 là mã hóa biểu diễn, không phải giải mật mã; không có công cụ chung bảo đảm lấy được mã gốc, tên biến hoặc nội dung được bảo vệ bằng khóa. Không vượt qua đăng nhập hay quyền truy cập.
- Khi executor trả mã HTTP 206 (nội dung một phần), công cụ báo lỗi thay vì coi đó là code đầy đủ. Với `HttpGet` hoặc phản hồi thiếu mã trạng thái, không thể xác định chắc chắn nội dung đã đầy đủ hay chưa.
- HTML, loader, bytecode hay phản hồi lỗi giả (HTTP 200) cũng chỉ được hiển thị như nội dung nhận được; công cụ không tự tìm và thực thi script khác. Nhập link riêng tư có thể gửi token trong link đến máy chủ đó hoặc qua chuyển hướng; chỉ dùng link đáng tin cậy. Executor có thể tự thêm header hoặc theo redirect.
- Tự xuống dòng chỉ thay đổi cách hiển thị; dữ liệu sao chép/lưu vẫn giữ nguyên, kể cả xuống dòng gốc. Cuộn và phân trang cần được kiểm tra trên Roblox/Delta thật; bộ test chỉ mô phỏng giao diện.
- Clipboard và `writefile` của executor cũng có thể áp dụng giới hạn riêng hoặc cần thêm RAM/dung lượng đĩa. Với file lớn, nên tải bằng công cụ hỗ trợ streaming trên máy tính thay vì Roblox.
- Nút **Lưu file** ghi đè `script-viewer-output.txt` nếu file đã tồn tại. Không chạy code lạ chỉ vì đã xem được nội dung.
- Test giả lập: `PYTHONPATH=/path/to/lupa python3 tests/test_script_viewer.py` (cần Python package `lupa`). Test mô phỏng Roblox/executor, không thay thế kiểm thử Delta/Roblox thật.
