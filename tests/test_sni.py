"""Run with python -m unittest discover -s tests -v."""
import base64
import os
from pathlib import Path
import unittest

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Snipress(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = sync_playwright().start()
        cls.browser = cls.api.chromium.launch(
            executable_path=os.getenv('CHROMIUM'))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.api.stop()

    def setUp(self):
        self.page = p = self.browser.new_page(viewport={'width': 1380, 'height': 900})
        self.addCleanup(p.context.close)
        p.set_default_timeout(2500)
        self.errors, self.external = [], []
        p.on('pageerror', lambda e: self.errors.append(str(e)))
        p.on('request', lambda r: self.external.append(r.url) if r.url.startswith('http') else None)
        p.goto((ROOT / 'Snipress.html').as_uri())
        self.code = p.locator('#code')
        self.save = p.locator('#save')

    def tearDown(self):
        self.assertEqual(self.errors + self.external, [])

    def pixels(self):
        return self.page.locator('canvas').evaluate('c => c.toDataURL()')

    def export(self):
        with self.page.expect_download() as info:
            self.save.click()
        download = info.value
        data = download.path().read_bytes()
        self.assertEqual(data, base64.b64decode(self.pixels().split(',')[1]))
        with Image.open(download.path()) as im:
            self.assertEqual(im.format, 'PNG')
            self.assertEqual(im.width, 1440)
            self.assertLessEqual(im.height, 4096)
            im.load()
        return download.suggested_filename

    def test_download_matches_preview(self):
        self.page.locator('#title').fill('hello.js')
        self.code.fill('const word = "你好 👋";')
        self.assertEqual(self.export(), 'hello.js.png')

    def test_blank_invalidates_old_preview(self):
        self.code.fill('  \n\t')
        self.assertTrue(self.save.is_disabled())
        self.assertFalse(self.page.locator('canvas').is_visible())
        self.code.fill('ok')
        self.assertTrue(self.save.is_enabled())

    def test_no_silent_truncation(self):
        self.page.get_by_text('小', exact=True).click()
        self.code.fill('a' * 4000)
        self.assertTrue(self.save.is_enabled())
        self.code.fill('a' * 4001)
        self.assertEqual(len(self.code.input_value()), 4001)
        self.assertTrue(self.save.is_disabled())
        self.assertIn('4000', self.page.locator('#notice').inner_text())
        self.code.fill('x\n' * 100)
        self.assertTrue(self.save.is_disabled())
        self.code.fill('code')
        self.export()

    def test_themes_and_settings(self):
        p = self.page
        views = {self.pixels()}
        for name in ('海湾', '松林', '暮色'):
            p.get_by_text(name, exact=True).click()
            views.add(self.pixels())
        self.assertEqual(len(views), 3)
        p.locator('label[for="numbers"]').click()
        views.add(self.pixels())
        p.get_by_text('大', exact=True).click()
        views.add(self.pixels())
        self.assertEqual(len(views), 5)
        self.export()

    def test_keycap_and_numbers(self):
        p = self.page
        p.evaluate("""() => {
            const proto = CanvasRenderingContext2D.prototype, orig = proto.fillText;
            window.calls = [];
            proto.fillText = function(s,...rest) {
                if (this.textAlign === 'center') calls.length = 0;
                calls.push([this.textAlign, s]);
                orig.call(this,s,...rest);
            };
        }""")
        self.code.fill('x' * 150 + '\n1️⃣ 中文 2️⃣')
        calls = p.evaluate('calls')
        self.assertEqual([s for align,s in calls if align == 'right'], ['1', '2'])
        for glyph in ('1️⃣', '2️⃣'):
            self.assertTrue(any(glyph in s for _,s in calls), calls)
        p.evaluate('calls.length=0')
        p.locator('label[for="numbers"]').click()
        self.assertFalse(any(a == 'right' for a,_ in p.evaluate('calls')))
        self.export()

    def test_bad_encoder_does_not_download(self):
        p = self.page
        p.evaluate("""() => {
            const image = document.getElementById('image');
            window.original = image.toDataURL;
            window.linkClicks = 0;
            const click = HTMLAnchorElement.prototype.click;
            HTMLAnchorElement.prototype.click = function() {
                linkClicks++;
            };
            window.restore = () => {
                image.toDataURL = original;
                HTMLAnchorElement.prototype.click = click;
            };
        }""")
        for encoder in ("() => 'data:,'", "() => {throw Error('encode')}"):
            p.evaluate("() => {document.getElementById('image').toDataURL = " + encoder + ";}")
            self.save.click()
            self.assertEqual(p.evaluate('linkClicks'), 0)
            self.assertIn('重试', p.locator('#status').inner_text())
        p.evaluate('restore()')
        self.export()

    def test_wrapping(self):
        p = self.page
        p.evaluate("""() => {
            const proto = CanvasRenderingContext2D.prototype, orig = proto.fillText;
            window.drawn = [];
            proto.fillText = function(s,x,y,...rest) {
                if (this.textAlign === "center") drawn.length = 0;
                if (s.includes("界") || s.includes("👩") || s.includes("🚀")) {
                    const end=this.getTransform().transformPoint({x:x+this.measureText(s).width,y});
                    drawn.push([s,end.x,end.y]);
                }
                orig.call(this,s,x,y,...rest);
            }
        }""")
        code = '界👩🏽‍🚀' * 70
        self.code.fill(code)
        rows = p.evaluate('drawn')
        self.assertEqual(''.join(r[0] for r in rows), code)
        self.assertGreater(len(set(r[2] for r in rows)), 1)
        for s, right, y in rows:
            self.assertLessEqual(right, 1280)
            self.assertEqual(s.count('👩'), s.count('🚀'))
        self.export()

    def test_filename_validation_and_recovery(self):
        title = self.page.locator('#title')
        title.fill('x' * 61)
        self.assertTrue(self.save.is_disabled())
        title.fill('')
        self.assertEqual(self.export(), 'snipress.png')
        title.fill('lib/main.js')
        self.assertEqual(self.export(), 'lib_main.js.png')

    def test_height_breakpoint(self):
        # At medium size, each visible row is 51 px with 466 px fixed.
        self.code.fill('x\n' * 70 + 'end')
        self.assertEqual(self.page.locator('#dimensions').inner_text(), '1440 × 4087 px')
        self.export()
        self.code.fill('x\n' * 71 + 'end')
        self.assertTrue(self.save.is_disabled())
        self.page.get_by_text('小', exact=True).click()
        self.assertTrue(self.save.is_enabled())

    def test_pasted_markup_is_text(self):
        self.code.fill('<script>window.ran=true</script>\n<img src="https://example.invalid">')
        self.assertIsNone(self.page.evaluate('window.ran'))
        self.assertEqual(self.page.locator('img').count(), 0)
        self.export()

    def test_narrow_view(self):
        p = self.page
        p.set_viewport_size({'width': 360, 'height': 780})
        self.code.fill('a' * 120)
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        self.assertLessEqual(p.locator('canvas').bounding_box()['width'], 360)
        self.export()
