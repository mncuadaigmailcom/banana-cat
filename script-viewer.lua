-- Script Viewer: tải và xem nội dung, KHÔNG thực thi script đã tải.
-- Dùng cho link raw HTTP(S); chỉ giải Base64 khi bạn bấm nút tương ứng.
local MAX_BYTES = 2 * 1024 * 1024
local PREVIEW_BYTES = 24000

local function trim(s)
    return (s:gsub("^%s+", ""):gsub("%s+$", ""))
end

local function decodeBase64(input)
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

local function fetch(url)
    if not url:match("^https?://[^/%s?#]+") or url:find("%s") then
        return nil, "Hãy nhập link raw bắt đầu bằng http:// hoặc https://."
    end
    local httpRequest = (type(request) == "function" and request)
        or (type(http_request) == "function" and http_request)
        or (type(syn) == "table" and type(syn.request) == "function" and syn.request)
        or (type(http) == "table" and type(http.request) == "function" and http.request)
    local ok, response
    if httpRequest then
        ok, response = pcall(httpRequest, {Url = url, Method = "GET"})
        if not ok or type(response) ~= "table" then return nil, "Không thể tải link bằng request." end
        local code = tonumber(response.StatusCode or response.Status)
        if response.Success == false or (code and (code < 200 or code >= 300)) then
            return nil, "Tải thất bại (HTTP " .. tostring(code or "lỗi") .. ")."
        end
        response = response.Body or response.body
    else
        ok, response = pcall(function() return game:HttpGet(url) end)
        if not ok then return nil, "Không thể tải link bằng HttpGet." end
    end
    if type(response) ~= "string" then return nil, "Máy chủ không trả về nội dung dạng chữ." end
    if #response > MAX_BYTES then return nil, "Nội dung vượt giới hạn 2 MB." end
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
local frame = create("Frame", {
    Name = "Window", Size = UDim2.new(0.92, 0, 0.82, 0), Position = UDim2.new(0.04, 0, 0.09, 0),
    BackgroundColor3 = Color3.fromRGB(23, 27, 38), BorderSizePixel = 0,
}, gui)
create("UISizeConstraint", {MaxSize = Vector2.new(800, 620), MinSize = Vector2.new(280, 300)}, frame)
round(frame, 10)
local function label(text, position, size, fontSize)
    return create("TextLabel", {BackgroundTransparency = 1, Text = text, Position = position, Size = size,
        TextColor3 = Color3.fromRGB(225, 232, 244), Font = Enum.Font.Gotham,
        TextSize = fontSize or 14, TextXAlignment = Enum.TextXAlignment.Left, TextTruncate = Enum.TextTruncate.AtEnd}, frame)
end
label("SCRIPT VIEWER", UDim2.new(0, 14, 0, 8), UDim2.new(1, -65, 0, 30), 18)
local function button(name, text, position, size)
    local b = create("TextButton", {Name = name, Text = text, Position = position, Size = size,
        BackgroundColor3 = Color3.fromRGB(56, 88, 153), BorderSizePixel = 0,
        TextColor3 = Color3.fromRGB(255, 255, 255), Font = Enum.Font.Gotham, TextSize = 13}, frame)
    round(b, 6)
    return b
end
local close = button("Close", "X", UDim2.new(1, -42, 0, 8), UDim2.new(0, 30, 0, 30))
local urlBox = create("TextBox", {Name = "Url", Position = UDim2.new(0, 14, 0, 47), Size = UDim2.new(1, -28, 0, 36),
    Text = "", PlaceholderText = "Dán link raw http(s) vào đây...", ClearTextOnFocus = false,
    TextColor3 = Color3.fromRGB(240, 244, 250), PlaceholderColor3 = Color3.fromRGB(155, 165, 185),
    BackgroundColor3 = Color3.fromRGB(37, 43, 58), BorderSizePixel = 0,
    Font = Enum.Font.Code, TextSize = 14, TextXAlignment = Enum.TextXAlignment.Left}, frame)
round(urlBox, 6)
local load = button("Load", "Tải code", UDim2.new(0, 14, 0, 91), UDim2.new(0.24, -7, 0, 34))
local decode = button("Decode", "Base64", UDim2.new(0.25, 7, 0, 91), UDim2.new(0.24, -7, 0, 34))
local copy = button("Copy", "Sao chép", UDim2.new(0.5, 0, 0, 91), UDim2.new(0.24, -7, 0, 34))
local save = button("Save", "Lưu file", UDim2.new(0.75, -7, 0, 91), UDim2.new(0.25, -7, 0, 34))
local status = label("Nhập link rồi bấm Tải code. Không tự chạy nội dung.", UDim2.new(0, 14, 0, 131), UDim2.new(1, -28, 0, 24), 12)
status.Name = "Status"
local scroll = create("ScrollingFrame", {Name = "Scroll", Position = UDim2.new(0, 14, 0, 160),
    Size = UDim2.new(1, -28, 1, -174), BackgroundColor3 = Color3.fromRGB(15, 19, 28),
    BorderSizePixel = 0, ScrollBarThickness = 8, CanvasSize = UDim2.new(0, 0, 0, 0)}, frame)
round(scroll, 6)
local preview = create("TextBox", {Name = "Preview", Position = UDim2.new(0, 6, 0, 6), Size = UDim2.new(1, -12, 1, -12),
    BackgroundTransparency = 1, Text = "", ClearTextOnFocus = false, MultiLine = true,
    TextEditable = false, TextWrapped = false, TextColor3 = Color3.fromRGB(211, 225, 209),
    Font = Enum.Font.Code, TextSize = 14, TextXAlignment = Enum.TextXAlignment.Left,
    TextYAlignment = Enum.TextYAlignment.Top}, scroll)

local content, busy, revision = nil, false, 0
local function show(text, prefix)
    content = text
    local snippet = text:sub(1, PREVIEW_BYTES)
    -- Không đưa byte điều khiển vào giao diện; bản sao và file vẫn giữ nguyên.
    snippet = snippet:gsub("[%z\1-\8\11\12\14-\31\127]", "?")
    if utf8 and utf8.len then
        local valid, length = pcall(utf8.len, snippet)
        if not valid or not length then snippet = snippet:gsub("[\128-\255]", "?") end
    end
    preview.Text = snippet
    local bounds = preview.TextBounds
    local width = math.max(scroll.AbsoluteSize.X - 12, bounds.X + 12)
    local height = math.max(scroll.AbsoluteSize.Y - 12, bounds.Y + 12)
    preview.Size = UDim2.new(0, width, 0, height)
    scroll.CanvasSize = UDim2.new(0, width + 12, 0, height + 12)
    status.Text = prefix .. " " .. #text .. " byte" .. (#text > PREVIEW_BYTES and " (xem trước 24.000 byte; sao chép/lưu đầy đủ)" or "")
end
urlBox:GetPropertyChangedSignal("Text"):Connect(function()
    revision = revision + 1
    content = nil
    preview.Text = ""
    status.Text = "Link đã đổi; bấm Tải code."
end)
load.MouseButton1Click:Connect(function()
    if busy then return end
    busy = true
    local currentRevision = revision
    content = nil
    preview.Text = ""
    status.Text = "Đang tải..."
    local data, err = fetch(trim(urlBox.Text))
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
