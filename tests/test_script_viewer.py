#!/usr/bin/env python3
"""Integration tests of the standalone Lua script using a mocked Roblox UI.
Requires `pip install lupa`; no real Roblox/executor calls are made.
"""
from pathlib import Path
import base64
import random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import urllib.error
import urllib.request
import unittest
from lupa import LuaRuntime

SOURCE = (Path(__file__).resolve().parents[1] / 'script-viewer.lua').read_text()
MOCK = r'''
objects = {}
local function signal()
    local s = {listeners = {}}
    function s:Connect(f) table.insert(self.listeners, f) end
    function s:Fire(...) for _, f in ipairs(self.listeners) do f(...) end end
    return s
end
Instance = {}
function Instance.new(kind)
    local data = {ClassName=kind, MouseButton1Click=signal(), FocusLost=signal(), TextBounds={X=80,Y=100},
        AbsoluteSize={X=500,Y=300}, changes={}}
    local obj = {}
    function data:GetPropertyChangedSignal(key)
        self.changes[key] = self.changes[key] or signal()
        return self.changes[key]
    end
    function data:FindFirstChild(name) return nil end
    function data:Destroy() self.destroyed = true end
    setmetatable(obj, {
        __index=function(_, k) return data[k] end,
        __newindex=function(_, k, v)
            data[k]=v
            if k=='Name' then objects[v]=obj end
            if data.changes[k] then data.changes[k]:Fire() end
        end
    })
    return obj
end
UDim = {new=function(...) return {...} end}
UDim2 = {new=function(...) return {...} end}
Vector2 = {new=function(x,y) return {X=x,Y=y} end}
Color3 = {fromRGB=function(...) return {...} end}
ColorSequence = {new=function(...) return {...} end}
Enum = setmetatable({}, {__index=function(t,k)
    local e=setmetatable({}, {__index=function(_,x) return x end}); rawset(t,k,e); return e
end})
local core = Instance.new('CoreGui')
local players = {LocalPlayer={WaitForChild=function() return core end}}
local textService = {}
function textService:GetTextSize(text, fontSize, font, bounds)
    if textMeasureError then error('text measurement error') end
    measuredWidth = bounds.X
    measureCalls = (measureCalls or 0) + 1
    local columns = math.max(1, math.floor(bounds.X / 7))
    local lines = 0
    for line in (text .. "\n"):gmatch("(.-)\n") do
        lines = lines + math.max(1, math.ceil(#line / columns))
    end
    return Vector2.new(bounds.X, lines * 16)
end
game = {GetService=function(_, name)
    if name=='Players' then return players elseif name=='TextService' then return textService else return core end
end,
    HttpGet=function(_, url) httpCalls=(httpCalls or 0)+1; if httpError then error('network') end return httpBody end}
function request(opts)
    requested = opts.Url
    requestOptions = opts
    requestCalls = (requestCalls or 0) + 1
    if changeUADuringRequest then objects.UserAgent.Text = "changed-agent" end
    if changeDuringRequest then objects.Url.Text = 'https://changed.test/' end
    if requestError then error('network') end
    return response
end
function setclipboard(value) copied = value end
function writefile(name, value) savedName=name; saved=value end
function click(name) objects[name].MouseButton1Click:Fire() end
'''


class ScriptViewerTest(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(MOCK)
        self.lua.execute(SOURCE)
        self.g = self.lua.globals()
        self.o = self.g.objects

    def load(self, body='print("hello")', status=200):
        self.g.response = self.lua.table_from({'StatusCode': status, 'Body': body})
        self.o.Url.Text = ' https://example.test/raw '
        self.g.click('Load')

    def test_load_copy_save_and_no_execution(self):
        self.load('executed = true')
        self.assertEqual(self.g.requested, 'https://example.test/raw')
        self.assertEqual(self.o.Preview.Text, 'executed = true')
        self.assertIsNone(self.g.executed)
        self.g.click('Copy'); self.g.click('Save')
        self.assertEqual(self.g.copied, 'executed = true')
        self.assertEqual(self.g.savedName, 'script-viewer-output.txt')
        self.assertEqual(self.g.saved, self.g.copied)

    def test_empty_state_and_decorations_do_not_capture_input(self):
        self.assertFalse(self.o.HeaderBand.Active)
        self.assertFalse(self.o.Accent.Active)
        self.assertFalse(self.o.StatusBand.Active)
        self.assertFalse(self.o.EmptyHint.Active)
        self.load('print("hello")')
        self.assertFalse(self.o.EmptyHint.Visible)
        self.o.Url.Text = 'https://example.test/other'
        self.assertTrue(self.o.EmptyHint.Visible)
        self.assertIn('Chưa có nội dung', self.o.EmptyHint.Text)
        self.g.response = self.lua.table_from({'StatusCode': 200, 'Body': ''})
        self.g.click('Load')
        self.assertTrue(self.o.EmptyHint.Visible)
        self.assertIn('trống', self.o.EmptyHint.Text)
        self.g.response = self.lua.table_from({'StatusCode': 200, 'Body': 'print(1)'})
        self.g.click('Load')
        self.assertFalse(self.o.EmptyHint.Visible)

    def test_layout_controls_do_not_overlap_on_mobile(self):
        for height in (220, 400):
            self.o.Window.AbsoluteSize = self.lua.table_from({'X': 300, 'Y': height})
            def bounds(obj):
                return obj.Position[4], obj.Position[4] + obj.Size[4]
            input_top, input_bottom = bounds(self.o.Url)
            button_top, button_bottom = bounds(self.o.Load)
            status_top, status_bottom = bounds(self.o.StatusBand)
            header_top, header_bottom = bounds(self.o.OutputHeader)
            scroll_top = self.o.Scroll.Position[4]
            self.assertLessEqual(input_bottom, button_top)
            self.assertLessEqual(button_bottom, status_top)
            self.assertLessEqual(status_bottom, header_top)
            self.assertLessEqual(header_bottom, scroll_top)
            self.assertGreater(height + self.o.Scroll.Size[4], 0)

    def test_user_agent_controls_and_header(self):
        self.load()
        self.assertIsNone(self.g.requestOptions.Headers)
        self.g.click('UserAgentToggle')
        self.assertTrue(self.o.UserAgent.Visible)
        self.assertFalse(self.o.Url.Visible)
        self.o.UserAgent.Text = '  Mozilla/5.0  '
        self.assertEqual(self.o.Preview.Text, '')
        self.g.click('UserAgentToggle')
        self.assertEqual(self.o.UserAgentToggle.Text, 'UA *')
        self.assertTrue(self.o.Url.Visible)
        self.g.click('Load')
        self.assertEqual(self.g.requestOptions.Headers['User-Agent'], 'Mozilla/5.0')
        self.assertEqual(self.o.Preview.Text, 'print("hello")')
        self.g.click('UserAgentToggle')
        self.o.UserAgent.Text = ''
        self.g.click('Load')
        self.assertIsNone(self.g.requestOptions.Headers)

    def test_user_agent_validation_and_fallback(self):
        self.load()
        for value in ('bad\r\nInjected: value', 'x' * 513, 'é'):
            calls = self.g.requestCalls
            self.o.UserAgent.Text = value
            self.g.click('Load')
            self.assertEqual(self.g.requestCalls, calls)
            self.assertIn('User-Agent', self.o.Status.Text)
            self.assertEqual(self.o.Preview.Text, '')
        self.g.request = None
        self.o.UserAgent.Text = 'Example/1.0'
        self.g.click('Load')
        self.assertIn('request', self.o.Status.Text)
        self.assertIsNone(self.g.httpCalls)
        self.o.UserAgent.Text = ''
        self.g.httpBody = 'fallback'
        self.g.click('Load')
        self.assertEqual(self.g.httpCalls, 1)
        self.assertEqual(self.o.Preview.Text, 'fallback')

    def test_user_agent_against_local_http_server(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                allowed = self.headers.get('User-Agent') == 'ViewerTest/1.0'
                self.send_response(200 if allowed else 403)
                self.end_headers()
                self.wfile.write(b'print("server ok")' if allowed else b'blocked')

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

        def py_request(opts):
            headers = {}
            if opts.Headers is not None:
                headers = dict(opts.Headers.items())
            req = urllib.request.Request(opts.Url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=5) as response:
                    status, body = response.status, response.read().decode()
            except urllib.error.HTTPError as response:
                status, body = response.code, response.read().decode()
            return self.lua.table_from({'StatusCode': status, 'Body': body})

        self.g.py_request = py_request
        self.lua.execute('request = function(opts) return py_request(opts) end')
        self.o.Url.Text = f'http://127.0.0.1:{server.server_port}/script'
        self.g.click('Load')
        self.assertIn('403', self.o.Status.Text)
        self.o.UserAgent.Text = 'ViewerTest/1.0'
        self.g.click('Load')
        self.assertEqual(self.o.Preview.Text, 'print("server ok")')

    def test_user_agent_change_discards_inflight_response(self):
        self.g.changeUADuringRequest = True
        self.load()
        self.assertEqual(self.o.Preview.Text, '')
        self.assertIn('User-Agent', self.o.Status.Text)
        self.g.click('Copy')
        self.assertIsNone(self.g.copied)

    def test_long_content_is_fully_copied(self):
        data = 'a' * 25000
        self.load(data)
        self.assertEqual(len(self.o.Preview.Text), 24000)
        self.g.click('Copy')
        self.assertEqual(self.g.copied, data)

    def test_compact_layout_leaves_scroll_area(self):
        self.o.Window.AbsoluteSize = self.lua.table_from({'X': 500, 'Y': 220})
        self.assertEqual(self.o.Scroll.Position[4], 165)
        self.assertGreater(220 + self.o.Scroll.Size[4], 0)
        self.assertFalse(self.o.Subtitle.Visible)
        self.o.Window.AbsoluteSize = self.lua.table_from({'X': 500, 'Y': 400})
        self.assertEqual(self.o.Scroll.Position[4], 215)
        self.assertTrue(self.o.Subtitle.Visible)

    def test_readonly_preview_is_scrollable_and_wraps(self):
        self.assertEqual(self.o.Preview.ClassName, 'TextLabel')
        self.assertFalse(self.o.Preview.Active)
        self.assertTrue(self.o.Preview.TextWrapped)
        self.assertEqual(self.o.Preview.AutomaticSize, 'None')
        self.assertTrue(self.o.Scroll.Active)
        self.assertEqual(self.o.Scroll.ScrollingDirection, 'Y')
        self.assertTrue(self.o.Scroll.ScrollingEnabled)
        self.assertEqual(self.o.Scroll.AutomaticCanvasSize, 'None')

    def test_canvas_expands_for_multiline_and_reflows_on_resize(self):
        data = '\n'.join('print(%d)' % i for i in range(1000))
        self.load(data)
        self.assertEqual(self.o.Preview.Text, data)
        self.assertGreater(self.o.Scroll.CanvasSize[4], self.o.Scroll.AbsoluteSize.Y)
        self.assertGreaterEqual(self.o.Preview.Size[4], 1000 * 16)
        self.assertEqual(self.g.measuredWidth, 476)
        self.o.Scroll.AbsoluteSize = self.lua.table_from({'X': 150, 'Y': 120})
        self.assertEqual(self.g.measuredWidth, 126)
        self.assertEqual(self.o.Preview.Size[2], 126)
        self.assertGreaterEqual(self.o.Scroll.CanvasSize[4], self.o.Preview.Size[4] + 20)
        self.o.Preview.TextBounds = self.lua.table_from({'X': 126, 'Y': 30000})
        self.assertGreaterEqual(self.o.Scroll.CanvasSize[4], 30030)

    def test_canvas_handles_long_unbroken_line_and_page_change(self):
        self.load('x' * 24000 + 'second page')
        first_canvas_height = self.o.Scroll.CanvasSize[4]
        self.assertGreater(first_canvas_height, self.o.Scroll.AbsoluteSize.Y)
        self.o.Scroll.CanvasPosition = self.lua.table_from({'X': 0, 'Y': 500})
        self.g.click('NextPage')
        self.assertEqual(self.o.Preview.Text, 'second page')
        self.assertEqual(self.o.Scroll.CanvasPosition.Y, 0)
        self.assertLess(self.o.Scroll.CanvasSize[4], first_canvas_height)
        self.g.click('PreviousPage')
        self.assertEqual(self.o.Scroll.CanvasPosition.Y, 0)
        self.assertGreater(self.o.Scroll.CanvasSize[4], self.o.Scroll.AbsoluteSize.Y)

    def test_canvas_fallback_when_text_measurement_fails(self):
        self.g.textMeasureError = True
        self.load('x' * 1000)
        self.assertEqual(self.o.Preview.Text, 'x' * 1000)
        self.assertGreaterEqual(self.o.Scroll.CanvasSize[4], 1000 * 18)
        self.g.click('Copy')
        self.assertEqual(self.g.copied, 'x' * 1000)

    def test_canvas_waits_for_nonzero_viewport(self):
        self.o.Scroll.AbsoluteSize = self.lua.table_from({'X': 0, 'Y': 0})
        self.load('test\n' * 1000)
        calls = self.g.measureCalls
        self.o.Scroll.AbsoluteSize = self.lua.table_from({'X': 300, 'Y': 150})
        self.assertGreater(self.g.measureCalls, calls or 0)
        self.assertGreater(self.o.Scroll.CanvasSize[4], 150)

    def test_pagination_navigation_and_jump(self):
        data = 'a' * 24000 + 'b' * 24000 + 'last page'
        self.load(data)
        self.assertEqual(self.o.PageNumber.Text, '1')
        self.assertEqual(self.o.PageTotal.Text, '/ 3')
        self.assertEqual(self.o.Preview.Text, 'a' * 24000)
        self.g.click('PreviousPage')
        self.assertEqual(self.o.PageNumber.Text, '1')
        self.g.click('NextPage')
        self.assertEqual(self.o.Preview.Text, 'b' * 24000)
        self.g.click('NextPage')
        self.assertEqual(self.o.Preview.Text, 'last page')
        self.g.click('NextPage')
        self.assertEqual(self.o.PageNumber.Text, '3')
        self.g.click('PreviousPage')
        self.assertEqual(self.o.PageNumber.Text, '2')
        self.o.PageNumber.Text = '3'
        self.o.PageNumber.FocusLost.Fire(self.o.PageNumber.FocusLost)
        self.assertEqual(self.o.Preview.Text, 'last page')
        self.o.PageNumber.Text = '99'
        self.o.PageNumber.FocusLost.Fire(self.o.PageNumber.FocusLost)
        self.assertEqual(self.o.PageNumber.Text, '3')
        self.assertEqual(self.o.Preview.Text, 'last page')
        self.g.click('Copy')
        self.assertEqual(self.g.copied, data)
        self.o.Url.Text = 'https://example.test/another'
        self.assertEqual(self.o.PageNumber.Text, '0')
        self.assertEqual(self.o.PageTotal.Text, '/ 0')
        self.assertEqual(self.o.Preview.Text, '')
        self.g.click('NextPage')
        self.assertEqual(self.o.PageNumber.Text, '0')

    def test_unicode_at_page_boundary_is_not_split(self):
        data = 'a' * 23999 + '🐱' + 'b' * 23998 + 'ệ' + 'END'
        self.load(data)
        pieces = [self.o.Preview.Text]
        while self.o.PageNumber.Text != self.o.PageTotal.Text.removeprefix('/ '):
            self.g.click('NextPage')
            pieces.append(self.o.Preview.Text)
        self.assertEqual(''.join(pieces), data)
        self.g.click('Save')
        self.assertEqual(self.g.saved, data)

    def test_empty_and_exact_page_size(self):
        self.load('')
        self.assertEqual(self.o.PageTotal.Text, '/ 1')
        self.assertEqual(self.o.Preview.Text, '')
        self.load('x' * 24000)
        self.assertEqual(self.o.PageTotal.Text, '/ 1')
        self.g.click('NextPage')
        self.assertEqual(self.o.PageNumber.Text, '1')

    def test_base64_matches_python_for_printable_inputs(self):
        rng = random.Random(17)
        alphabet = 'abcXYZ0123 !@#\n'
        for length in range(1, 80):
            original = ''.join(rng.choice(alphabet) for _ in range(length))
            encoded = base64.b64encode(original.encode('ascii')).decode('ascii')
            self.load(encoded)
            self.g.click('Decode')
            self.g.click('Copy')
            self.assertEqual(self.g.copied, original)

    def test_page_boundaries_reconstruct_unicode(self):
        rng = random.Random(27)
        for _ in range(30):
            position = rng.randrange(23995, 24005)
            data = 'a' * position + ''.join(rng.choice(('é', 'ệ', '🐱', 'x')) for _ in range(8))
            self.load(data)
            pieces = [self.o.Preview.Text]
            count = int(self.o.PageTotal.Text[2:])
            for _ in range(count - 1):
                self.g.click('NextPage')
                pieces.append(self.o.Preview.Text)
            self.assertTrue(all(pieces))
            self.assertEqual(''.join(pieces), data)

    def test_base64_and_invalid_preserves_original(self):
        self.load('cHJpbnQoIk9LIik=')
        self.g.click('Decode')
        self.assertEqual(self.o.Preview.Text, 'print("OK")')
        self.g.click('Decode')
        self.assertEqual(self.o.Preview.Text, 'print("OK")')
        self.g.click('Copy')
        self.assertEqual(self.g.copied, 'print("OK")')
        for invalid in ['Y===', 'YQ=A', 'YQ==YQ==', 'YR==', 'YWJ=', 'YWJj!', '']:
            self.load(invalid)
            self.g.click('Decode')
            self.assertEqual(self.o.Preview.Text, invalid)
            self.assertIn('Base64', self.o.Status.Text)

    def test_partial_http_response_is_not_mistaken_for_complete_code(self):
        self.load('print("partial")', 206)
        self.assertEqual(self.o.Preview.Text, '')
        self.assertIn('206', self.o.Status.Text)
        self.g.click('Copy')
        self.assertIsNone(self.g.copied)

    def test_split_unicode_at_end_does_not_create_empty_extra_page(self):
        for character in ('é', 'ệ', '🐱'):
            data = 'a' * 23999 + character
            self.load(data)
            self.assertEqual(self.o.Preview.Text, data)
            self.assertEqual(self.o.PageTotal.Text, '/ 1')
            self.g.click('NextPage')
            self.assertEqual(self.o.PageNumber.Text, '1')

    def test_failure_and_changed_url_clear_old_content(self):
        self.load()
        self.o.Url.Text = 'not a link'
        self.g.click('Load'); self.g.click('Copy')
        self.assertEqual(self.o.Preview.Text, '')
        self.assertIsNone(self.g.copied)
        self.load('error page', 404)
        self.assertIn('404', self.o.Status.Text)
        self.g.requestError = True
        self.load()
        self.assertIn('request', self.o.Status.Text)
        self.g.requestError = False
        self.g.changeDuringRequest = True
        self.load()
        self.assertEqual(self.o.Preview.Text, '')
        self.assertIn('Link', self.o.Status.Text)

    def test_minimize_reopen_preserves_result(self):
        self.load()
        self.g.click('Minimize')
        self.assertFalse(self.o.Window.Visible)
        self.assertTrue(self.o.Reopen.Visible)
        self.g.click('Reopen')
        self.assertTrue(self.o.Window.Visible)
        self.assertFalse(self.o.Reopen.Visible)
        self.assertEqual(self.o.Preview.Text, 'print("hello")')
        self.g.click('Copy')
        self.assertEqual(self.g.copied, 'print("hello")')
        self.g.click('Close')
        self.assertTrue(self.o.ScriptViewer.destroyed)

    def test_button_spacing_on_narrow_and_wide_screens(self):
        for width in (280, 320, 760):
            previous_end = 0
            for name in ('Load', 'Decode', 'Copy', 'Save'):
                button = self.o[name]
                start = button.Position[1] * width + button.Position[2]
                button_width = button.Size[1] * width + button.Size[2]
                self.assertGreaterEqual(start, previous_end)
                self.assertGreater(button_width, 0)
                self.assertLessEqual(start + button_width, width)
                previous_end = start + button_width

    def test_over_old_limit_and_base64_guard(self):
        self.assertIn('local MAX_BYTES = 2 * 1024 * 1024 * 1024', SOURCE)
        data = 'a' * (2 * 1024 * 1024 + 1)
        self.load(data)
        self.assertIn('Đã tải', self.o.Status.Text)
        self.g.click('Decode')
        self.assertIn('2 MiB', self.o.Status.Text)
        self.g.click('Copy')
        self.assertEqual(self.g.copied, data)
        self.g.click('Save')
        self.assertEqual(self.g.saved, data)

    def test_size_boundary_scaled_down(self):
        # Same code path as the 2 GiB limit, but without allocating gigabytes.
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.execute(MOCK)
        source = SOURCE.replace('local MAX_BYTES = 2 * 1024 * 1024 * 1024',
                                'local MAX_BYTES = 8', 1)
        lua.execute(source)
        g = lua.globals()
        g.objects.Url.Text = 'https://example.test/raw'
        g.response = lua.table_from({'StatusCode': 200, 'Body': '12345678'})
        g.click('Load')
        self.assertEqual(g.objects.Preview.Text, '12345678')
        g.response = lua.table_from({'StatusCode': 200, 'Body': '123456789'})
        g.click('Load')
        self.assertEqual(g.objects.Preview.Text, '')
        self.assertIn('2 GiB', g.objects.Status.Text)
        g.click('Copy')
        self.assertIsNone(g.copied)

    def test_clipboard_and_fallback(self):
        self.g.request = None
        self.g.httpBody = 'fallback'
        self.o.Url.Text = 'https://example.test/fallback'
        self.g.click('Load')
        self.assertEqual(self.o.Preview.Text, 'fallback')
        self.g.setclipboard = None; self.g.writefile = None
        self.g.click('Copy'); self.assertIn('clipboard', self.o.Status.Text)
        self.g.click('Save'); self.assertIn('writefile', self.o.Status.Text)
        self.g.httpError = True
        self.g.click('Load'); self.assertIn('HttpGet', self.o.Status.Text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
