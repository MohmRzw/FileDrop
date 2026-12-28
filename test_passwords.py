from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO
from werkzeug.security import check_password_hash
from passwords import setup
import unittest


class PasswordTests(unittest.TestCase):
    def exercise(self, answers, actions):
        with patch("passwords.getpass", side_effect=answers), patch("builtins.input", side_effect=actions), redirect_stdout(StringIO()) as out:
            setup(self.root)
        return out.getvalue()

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_retry(self):
        a, b = "first-secret-123", "second-secret-456"
        out = self.exercise(["bad", a, b, a, a, a, "bad", b, b], [])
        for role, pw in [("admin", a), ("upload", b)]:
            self.assertNotIn(pw, out)
            self.assertTrue(check_password_hash((self.root / role).read_text(), pw))

    def test_generate(self):
        out = self.exercise(["", ""], ["", ""])
        values = []
        for role in ("admin", "upload"):
            pw = next(line.split()[-1] for line in out.splitlines() if line.startswith(role.title()+" "))
            self.assertRegex(pw, r"^[A-HJ-NP-Za-km-z2-9]{12}$")
            self.assertTrue(check_password_hash((self.root / role).read_text(), pw))
            values.append(pw)
        self.assertNotEqual(*values)

    def test_fresh_store(self):
        import os, subprocess, sys, sqlite3
        script = """
from unittest.mock import patch
import runpy
with patch('passwords.getpass', side_effect=['','']), patch('builtins.input',return_value=''):
    runpy.run_path('app.py', run_name='__main__')
"""
        env=dict(os.environ, STORE=str(self.root))
        out=subprocess.check_output([sys.executable, '-c', script], env=env, text=True)
        for role in ('admin','upload'):
            pw=next(line.split()[-1] for line in out.splitlines() if line.startswith(role.title()+' '))
            self.assertEqual(len(pw),12)
            self.assertTrue(check_password_hash((self.root/role).read_text(),pw))
        db=sqlite3.connect(self.root/'db')
        self.assertEqual(db.execute("SELECT value FROM config WHERE key='public'").fetchone(),('false',))
        db.close()
        subprocess.run([sys.executable,'-c',"""
import app
c=app.app.test_client()
c.get('/')
with c.session_transaction() as session: token=session['csrf']
assert c.post('/upload?name=test.txt&hours=1',data=b'ok',headers={'X-CSRF':token}).status_code==403
"""],env=env,check=True)

    def test_mixed(self):
        manual='manual-password'
        for answers in (['',manual,manual],[manual,manual,'']):
            out=self.exercise(answers,['',''])
            self.assertNotIn(manual,out)
            self.assertEqual(out.count('password generated.'),1)

    def test_cancel(self):
        (self.root / "admin").write_text("original")
        with self.assertRaises(SystemExit):
            self.exercise(["", ""], ["", KeyboardInterrupt()])
        self.assertEqual((self.root / "admin").read_text(), "original")
        self.assertFalse((self.root / "upload").exists())


if __name__ == "__main__":
    unittest.main()
