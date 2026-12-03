"""Static front-end asset checks. Guards against shipping unparseable JS/HTML.

These run as part of the normal test command. They use Node for the JS syntax
check when it is available on PATH and skip gracefully when it is not, so the
project keeps its zero-Node-toolchain requirement while still catching the
common "broken edit to app.js" mistake in any environment that has Node.
"""
import shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / 'static'


class StaticAssets(unittest.TestCase):
    def test_app_js_parses(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js not available; skipping JS syntax check.')
        result = subprocess.run(
            [node, '--check', str(STATIC / 'app.js')],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, msg='app.js failed to parse:\n' + result.stderr)

    def test_required_assets_present(self):
        for name in ('index.html', 'app.js', 'style.css', 'favicon.svg'):
            self.assertTrue((STATIC / name).is_file(), msg=f'Missing static asset: {name}')

    def test_index_references_app_js(self):
        html = (STATIC / 'index.html').read_text(encoding='utf-8')
        self.assertIn('/app.js', html)
        self.assertIn('/style.css', html)


if __name__ == '__main__':
    unittest.main()
