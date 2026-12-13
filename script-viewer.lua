-- Script Viewer: tải và xem nội dung, KHÔNG thực thi script đã tải.
-- Dùng cho link raw HTTP(S); chỉ giải Base64 khi bạn bấm nút tương ứng.
local MAX_BYTES = 2 * 1024 * 1024 * 1024 -- 2 GiB; chỉ kiểm tra sau khi executor đã tải xong
local MAX_BASE64_BYTES = 2 * 1024 * 1024 -- tránh tạo bảng giải mã quá lớn trong RAM
local PAGE_BYTES = 24000 -- chia trang để tránh khung văn bản quá lớn

local function trim(s)
    return (s:gsub("^%s+", ""):gsub("%s+$", ""))
end

local function decodeBase64(input)
    if #input > MAX_BASE64_BYTES then
        return nil, "Base64 chỉ hỗ trợ tối đa 2 MiB để tránh đầy RAM."
    end
    local s = input:gsub("%s", "")
    if #s == 0 or #s % 4 ~= 0 or s:find("[^A-Za-z0-9+/=]") then
        return nil, "Nội dung không phải Base64 chuẩn."
    end
    local alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    local values = {}
    for i = 1, #alphabet do values[alphabet:sub(i, i)] = i - 1 end
    local output = {}
    for i = 1, #s, 4 do
        local a, b, c, d = s:sub(i, i), s:sub(i+1, i+1), s:sub(i+2, i+2), s:sub(i+3, i+3)
        local va, vb, vc, vd = values[a], values[b], values[c], values[d]
        if not va or not vb or (c ~= "=" and not vc) or (d ~= "=" and not vd)
            or (c == "=" and d ~= "=") or ((c == "=" or d == "=") and i + 3 ~= #s)
            or (c == "=" and vb % 16 ~= 0) or (d == "=" and c ~= "=" and vc % 4 ~= 0) then
            return nil, "Base64 sai ký tự hoặc padding."
        end
        vc, vd = vc or 0, vd or 0
        local n = va * 262144 + vb * 4096 + vc * 64 + vd
        output[#output+1] = string.char(math.floor(n / 65536) % 256)
        if c ~= "=" then output[#output+1] = string.char(math.floor(n / 256) % 256) end
        if d ~= "=" then output[#output+1] = string.char(n % 256) end
    end
    return table.concat(output)
end

local function fetch(url, userAgent)
    -- Không cho byte điều khiển vào giá trị HTTP header.
    if #userAgent > 512 or userAgent:find("[%z\1-\31\127-\255]") then
        return nil, "User-Agent không hợp lệ (tối đa 512 ký tự ASCII)."
    end
    userAgent = trim(userAgent)
    if not url:match("^https?://[^/%s?#]+") or url:find("%s") then
        return nil, "Hãy nhập link raw bắt đầu bằng http:// hoặc https://."
    end
    local httpRequest = (type(request) == "function" and request)
        or (type(http_request) == "function" and http_request)
        or (type(syn) == "table" and type(syn.request) == "function" and syn.request)
        or (type(http) == "table" and type(http.request) == "function" and http.request)
    local ok, response
    if httpRequest then
        local options = {Url = url, Method = "GET"}
        if userAgent ~= "" then options.Headers = {["User-Agent"] = userAgent} end
        ok, response = pcall(httpRequest, options)
        if not ok or type(response) ~= "table" then return nil, "Không thể tải link bằng request; kiểm tra executor hoặc User-Agent." end
        local code = tonumber(response.StatusCode or response.Status)
        if response.Success == false or (code and (code < 200 or code >= 300)) then
            return nil, "Tải thất bại (HTTP " .. tostring(code or "lỗi") .. ")."
        end
        response = response.Body or response.body
    else
        if userAgent ~= "" then
            return nil, "Executor không có request để gửi User-Agent tùy chỉnh."
        end
        ok, response = pcall(function() return game:HttpGet(url) end)
        if not ok then return nil, "Không thể tải link bằng HttpGet." end
    end
    if type(response) ~= "string" then return nil, "Máy chủ không trả về nội dung dạng chữ." end
    if #response > MAX_BYTES then return nil, "Nội dung vượt giới hạn 2 GiB." end
    return response
end

local players = game:GetService("Players")
local parent
pcall(function() parent = game:GetService("CoreGui") end)
if not parent then parent = players.LocalPlayer:WaitForChild("PlayerGui") end
local gui = Instance.new("ScreenGui")
gui.Name = "ScriptViewer"
gui.ResetOnSpawn = false
local old = parent:FindFirstChild(gui.Name)
if old then old:Destroy() end
local ok = pcall(function() gui.Parent = parent end)
if not ok then gui.Parent = players.LocalPlayer:WaitForChild("PlayerGui") end

local function create(kind, props, container)
    local obj = Instance.new(kind)
    for key, value in pairs(props) do obj[key] = value end
    obj.Parent = container
    return obj
end
local function round(obj, radius)
    create("UICorner", {CornerRadius = UDim.new(0, radius)}, obj)
end
local function outline(obj, color, transparency)
    create("UIStroke", {Color = color, Transparency = transparency or 0, Thickness = 1,
        ApplyStrokeMode = Enum.ApplyStrokeMode.Border}, obj)
end
local colors = {
    panel = Color3.fromRGB(17, 21, 35), surface = Color3.fromRGB(27, 32, 49),
    input = Color3.fromRGB(12, 16, 29), border = Color3.fromRGB(62, 70, 97),
    white = Color3.fromRGB(242, 244, 255), muted = Color3.fromRGB(145, 157, 184),
    violet = Color3.fromRGB(124, 99, 241), mint = Color3.fromRGB(113, 231, 193),
}

-- Bảng ở giữa màn hình, tự co theo viewport để dùng được cả trên điện thoại.
local frame = create("Frame", {
    Name = "Window", AnchorPoint = Vector2.new(0.5, 0.5),
    Size = UDim2.new(0.94, 0, 0.90, 0), Position = UDim2.new(0.5, 0, 0.5, 0),
    BackgroundColor3 = colors.panel, BorderSizePixel = 0, ClipsDescendants = true,
}, gui)
create("UISizeConstraint", {MaxSize = Vector2.new(760, 620)}, frame)
round(frame, 14)
outline(frame, colors.border, 0.2)
local function label(container, name, text, position, size, fontSize, color, font)
    return create("TextLabel", {Name = name, BackgroundTransparency = 1, Text = text,
        Position = position, Size = size, TextColor3 = color or colors.white,
        Font = font or Enum.Font.Gotham, TextSize = fontSize or 14,
        TextXAlignment = Enum.TextXAlignment.Left, TextTruncate = Enum.TextTruncate.AtEnd}, container)
end
local function button(container, name, text, position, size, background)
    local b = create("TextButton", {Name = name, Text = text, Position = position, Size = size,
        BackgroundColor3 = background or colors.surface, BorderSizePixel = 0, AutoButtonColor = true,
        TextColor3 = colors.white, Font = Enum.Font.GothamSemibold, TextSize = 12,
        TextTruncate = Enum.TextTruncate.AtEnd}, container)
    round(b, 8)
    return b
end

local logo = create("TextLabel", {Name = "Logo", Text = "</>", Position = UDim2.new(0, 14, 0, 11),
    Size = UDim2.new(0, 34, 0, 34), BackgroundColor3 = colors.violet, BorderSizePixel = 0,
    TextColor3 = colors.white, Font = Enum.Font.Code, TextSize = 14}, frame)
round(logo, 10)
local title = label(frame, "Title", "SCRIPT VIEWER", UDim2.new(0, 58, 0, 8), UDim2.new(1, -150, 0, 22), 15, colors.white, Enum.Font.GothamBold)
local subtitle = label(frame, "Subtitle", "XEM CODE  /  KHÔNG TỰ CHẠY", UDim2.new(0, 58, 0, 28), UDim2.new(1, -150, 0, 16), 10, colors.muted)
local minimize = button(frame, "Minimize", "–", UDim2.new(1, -84, 0, 11), UDim2.new(0, 30, 0, 30))
local close = button(frame, "Close", "×", UDim2.new(1, -48, 0, 11), UDim2.new(0, 30, 0, 30))
local separator = create("Frame", {Position = UDim2.new(0, 0, 0, 54), Size = UDim2.new(1, 0, 0, 1),
    BackgroundColor3 = colors.border, BackgroundTransparency = 0.55, BorderSizePixel = 0}, frame)

local urlBox = create("TextBox", {Name = "Url", Position = UDim2.new(0, 14, 0, 65), Size = UDim2.new(1, -91, 0, 38),
    Text = "", PlaceholderText = "Dán link raw https://...", ClearTextOnFocus = false,
    TextColor3 = colors.white, PlaceholderColor3 = colors.muted,
    BackgroundColor3 = colors.input, BorderSizePixel = 0,
    Font = Enum.Font.Code, TextSize = 13, TextXAlignment = Enum.TextXAlignment.Left}, frame)
round(urlBox, 8)
outline(urlBox, colors.border, 0.25)
create("UIPadding", {PaddingLeft = UDim.new(0, 11), PaddingRight = UDim.new(0, 11)}, urlBox)

-- Đổi giữa ô link và ô User-Agent, không chiếm thêm chiều cao trên điện thoại.
local uaBox = create("TextBox", {Name = "UserAgent", Position = UDim2.new(0, 14, 0, 65),
    Size = UDim2.new(1, -91, 0, 38), Text = "", Visible = false,
    PlaceholderText = "User-Agent (để trống = mặc định)", ClearTextOnFocus = false,
    TextColor3 = colors.white, PlaceholderColor3 = colors.muted,
    BackgroundColor3 = colors.input, BorderSizePixel = 0, Font = Enum.Font.Code,
    TextSize = 13, TextXAlignment = Enum.TextXAlignment.Left}, frame)
round(uaBox, 8)
outline(uaBox, colors.border, 0.25)
create("UIPadding", {PaddingLeft = UDim.new(0, 11), PaddingRight = UDim.new(0, 11)}, uaBox)
local uaToggle = button(frame, "UserAgentToggle", "UA", UDim2.new(1, -70, 0, 65), UDim2.new(0, 56, 0, 38))
outline(uaToggle, colors.border, 0.35)
local editingUA = false
local function updateUAToggle()
    uaToggle.Text = editingUA and "LINK" or (trim(uaBox.Text) ~= "" and "UA *" or "UA")
end
uaToggle.MouseButton1Click:Connect(function()
    editingUA = not editingUA
    uaBox.Visible = editingUA
    urlBox.Visible = not editingUA
    updateUAToggle()
end)

-- Bốn nút luôn có cùng chiều rộng, đủ chỗ trên màn hình hẹp.
local load = button(frame, "Load", "Tải code", UDim2.new(0, 14, 0, 112), UDim2.new(0.25, -12, 0, 36), colors.violet)
local decode = button(frame, "Decode", "Base64", UDim2.new(0.25, 8, 0, 112), UDim2.new(0.25, -12, 0, 36))
local copy = button(frame, "Copy", "Sao chép", UDim2.new(0.5, 2, 0, 112), UDim2.new(0.25, -12, 0, 36))
local save = button(frame, "Save", "Lưu file", UDim2.new(0.75, -4, 0, 112), UDim2.new(0.25, -12, 0, 36))
outline(decode, colors.border, 0.35)
outline(copy, colors.border, 0.35)
outline(save, colors.border, 0.35)
local status = label(frame, "Status", "Dán link rồi bấm Tải code.", UDim2.new(0, 16, 0, 153), UDim2.new(1, -32, 0, 20), 11, colors.muted)

local outputHeader = create("Frame", {Name = "OutputHeader", Position = UDim2.new(0, 14, 0, 180),
    Size = UDim2.new(1, -28, 0, 30), BackgroundColor3 = colors.surface, BorderSizePixel = 0}, frame)
round(outputHeader, 8)
label(outputHeader, "OutputTitle", "CODE", UDim2.new(0, 10, 0, 0), UDim2.new(0, 45, 1, 0), 11, colors.mint, Enum.Font.GothamBold)
local previous = button(outputHeader, "PreviousPage", "<", UDim2.new(1, -190, 0, 3), UDim2.new(0, 32, 0, 24))
local pageBox = create("TextBox", {Name = "PageNumber", Text = "0", ClearTextOnFocus = true,
    Position = UDim2.new(1, -153, 0, 3), Size = UDim2.new(0, 50, 0, 24),
    BackgroundColor3 = colors.input, BorderSizePixel = 0, TextColor3 = colors.white,
    Font = Enum.Font.Code, TextSize = 12}, outputHeader)
round(pageBox, 5)
local pageTotal = label(outputHeader, "PageTotal", "/ 0", UDim2.new(1, -98, 0, 0),
    UDim2.new(0, 58, 1, 0), 11, colors.muted)
local nextPage = button(outputHeader, "NextPage", ">", UDim2.new(1, -36, 0, 3), UDim2.new(0, 32, 0, 24))
local scroll = create("ScrollingFrame", {Name = "Scroll", Position = UDim2.new(0, 14, 0, 215),
    Size = UDim2.new(1, -28, 1, -229), BackgroundColor3 = colors.input,
    BorderSizePixel = 0, ScrollBarThickness = 8, ScrollBarImageColor3 = colors.violet,
    Active = true, ScrollingDirection = Enum.ScrollingDirection.Y,
    AutomaticCanvasSize = Enum.AutomaticSize.Y, CanvasSize = UDim2.new(0, 0, 0, 20)}, frame)
round(scroll, 8)
outline(scroll, colors.border, 0.45)
-- TextLabel không nhận focus như TextBox, do đó thao tác vuốt đi tới ScrollingFrame.
-- Tự xuống dòng theo chiều rộng màn hình; không thay đổi nội dung sao chép/lưu.
local preview = create("TextLabel", {Name = "Preview", Position = UDim2.new(0, 10, 0, 10),
    Size = UDim2.new(1, -20, 0, 0), AutomaticSize = Enum.AutomaticSize.Y,
    BackgroundTransparency = 1, Text = "", Active = false, RichText = false,
    TextWrapped = true, TextColor3 = Color3.fromRGB(211, 225, 225),
    Font = Enum.Font.Code, TextSize = 14, TextXAlignment = Enum.TextXAlignment.Left,
    TextYAlignment = Enum.TextYAlignment.Top}, scroll)


-- Trên màn hình ngang thấp, thu gọn phần đầu để chừa chỗ cho vùng cuộn.
local function updateLayout()
    local compact = frame.AbsoluteSize.Y < 300
    logo.Position = UDim2.new(0, 14, 0, compact and 5 or 11)
    logo.Size = UDim2.new(0, compact and 28 or 34, 0, compact and 28 or 34)
    title.Position = UDim2.new(0, compact and 50 or 58, 0, compact and 7 or 8)
    subtitle.Visible = not compact
    minimize.Position = UDim2.new(1, -84, 0, compact and 4 or 11)
    close.Position = UDim2.new(1, -48, 0, compact and 4 or 11)
    separator.Position = UDim2.new(0, 0, 0, compact and 37 or 54)
    local inputY, inputHeight = compact and 42 or 65, compact and 32 or 38
    urlBox.Position = UDim2.new(0, 14, 0, inputY)
    uaBox.Position = UDim2.new(0, 14, 0, inputY)
    urlBox.Size = UDim2.new(1, -91, 0, inputHeight)
    uaBox.Size = UDim2.new(1, -91, 0, inputHeight)
    uaToggle.Position = UDim2.new(1, -70, 0, inputY)
    uaToggle.Size = UDim2.new(0, 56, 0, inputHeight)
    local buttonsY, buttonsHeight = compact and 80 or 112, compact and 30 or 36
    load.Position = UDim2.new(0, 14, 0, buttonsY)
    decode.Position = UDim2.new(0.25, 8, 0, buttonsY)
    copy.Position = UDim2.new(0.5, 2, 0, buttonsY)
    save.Position = UDim2.new(0.75, -4, 0, buttonsY)
    for _, item in ipairs({load, decode, copy, save}) do
        item.Size = UDim2.new(0.25, -12, 0, buttonsHeight)
    end
    status.Position = UDim2.new(0, 16, 0, compact and 111 or 153)
    status.Size = UDim2.new(1, -32, 0, compact and 17 or 20)
    outputHeader.Position = UDim2.new(0, 14, 0, compact and 130 or 180)
    scroll.Position = UDim2.new(0, 14, 0, compact and 165 or 215)
    scroll.Size = UDim2.new(1, -28, 1, compact and -173 or -229)
end
frame:GetPropertyChangedSignal("AbsoluteSize"):Connect(updateLayout)
updateLayout()

-- Thu nhỏ thành nút nổi để có thể mở lại mà không cần chạy lại script.
local reopen = button(gui, "Reopen", "</>  Script Viewer", UDim2.new(0, 14, 0.5, -20), UDim2.new(0, 150, 0, 40), colors.violet)
reopen.Visible = false
minimize.MouseButton1Click:Connect(function()
    frame.Visible = false
    reopen.Visible = true
end)
reopen.MouseButton1Click:Connect(function()
    reopen.Visible = false
    frame.Visible = true
end)

local content, busy, revision = nil, false, 0
local page, pages, resultPrefix = 0, 0, ""
local function clearResult()
    content, page, pages = nil, 0, 0
    preview.Text = ""
    pageBox.Text = "0"
    pageTotal.Text = "/ 0"
    scroll.CanvasPosition = Vector2.new(0, 0)
end
local function isContinuationByte(byte)
    return byte and byte >= 128 and byte <= 191
end
local function renderPage()
    if not content then return end
    -- Đưa ranh giới qua tối đa ba byte UTF-8 tiếp nối để không cắt giữa ký tự.
    local first = (page - 1) * PAGE_BYTES + 1
    local last = math.min(page * PAGE_BYTES, #content)
    for _ = 1, 3 do
        if isContinuationByte(content:byte(first)) then first = first + 1 else break end
    end
    for _ = 1, 3 do
        if isContinuationByte(content:byte(last + 1)) then last = last + 1 else break end
    end
    local snippet = content:sub(first, last)
    -- Ký tự điều khiển/byte không hợp lệ chỉ được thay trong khung xem.
    snippet = snippet:gsub("[%z\1-\8\11\12\14-\31\127]", "?")
    if utf8 and utf8.len then
        local valid, length = pcall(utf8.len, snippet)
        if not valid or not length then snippet = snippet:gsub("[\128-\255]", "?") end
    end
    preview.Text = snippet
    pageBox.Text = tostring(page)
    pageTotal.Text = "/ " .. tostring(pages)
    scroll.CanvasPosition = Vector2.new(0, 0)
    status.Text = resultPrefix .. " " .. #content .. " byte | Trang " .. page .. "/" .. pages
end
local function show(text, prefix)
    content = text
    resultPrefix = prefix
    pages = math.max(1, math.ceil(#text / PAGE_BYTES))
    page = 1
    renderPage()
end
previous.MouseButton1Click:Connect(function()
    if content and page > 1 then page = page - 1; renderPage() end
end)
nextPage.MouseButton1Click:Connect(function()
    if content and page < pages then page = page + 1; renderPage() end
end)
pageBox.FocusLost:Connect(function()
    if not content then pageBox.Text = "0"; return end
    local value = pageBox.Text:match("^%s*(%d+)%s*$")
    local target = value and tonumber(value)
    if not target or target < 1 or target > pages then
        pageBox.Text = tostring(page)
        status.Text = "Nhập số trang từ 1 đến " .. pages .. "."
        return
    end
    page = target
    renderPage()
end)
urlBox:GetPropertyChangedSignal("Text"):Connect(function()
    revision = revision + 1
    clearResult()
    status.Text = "Link đã đổi; bấm Tải code."
end)
uaBox:GetPropertyChangedSignal("Text"):Connect(function()
    revision = revision + 1
    clearResult()
    status.Text = "User-Agent đã đổi; bấm Tải code."
    updateUAToggle()
end)
load.MouseButton1Click:Connect(function()
    if busy then return end
    busy = true
    local currentRevision = revision
    clearResult()
    status.Text = "Đang tải..."
    local data, err = fetch(trim(urlBox.Text), uaBox.Text)
    busy = false
    if currentRevision ~= revision then return end
    if data == nil then status.Text = err else show(data, "Đã tải:") end
end)
decode.MouseButton1Click:Connect(function()
    if not content then status.Text = "Hãy tải nội dung trước."; return end
    local decoded, err = decodeBase64(content)
    if not decoded then status.Text = err; return end
    show(decoded, "Đã giải Base64:")
end)
copy.MouseButton1Click:Connect(function()
    if not content then status.Text = "Không có nội dung để sao chép."; return end
    local clipboard = (type(setclipboard) == "function" and setclipboard)
        or (type(toclipboard) == "function" and toclipboard)
    if not clipboard then status.Text = "Executor không hỗ trợ clipboard."; return end
    local success = pcall(clipboard, content)
    status.Text = success and "Đã sao chép toàn bộ nội dung." or "Không thể sao chép."
end)
save.MouseButton1Click:Connect(function()
    if not content then status.Text = "Không có nội dung để lưu."; return end
    if type(writefile) ~= "function" then status.Text = "Executor không hỗ trợ writefile."; return end
    local success = pcall(writefile, "script-viewer-output.txt", content)
    status.Text = success and "Đã lưu script-viewer-output.txt trong workspace executor." or "Không thể lưu file."
end)
close.MouseButton1Click:Connect(function() gui:Destroy() end)
