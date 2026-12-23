import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import quote

BIN=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/local/bin"
sys.path.insert(0,str(BIN))
import retrolinux_webapps as m

class WebApps(unittest.TestCase):
    def test_registration_and_removal(self):
        with tempfile.TemporaryDirectory() as h,patch.dict(os.environ,{"HOME":h}):
            t=Path(h)/"apps.tsv"
            title='Meu app "teste"'
            url="https://example.org/?x=%22"
            t.write_text(quote(title,safe="")+"\t"+quote(url,safe="")+"\tfirefox\n")
            m.sync(t)
            ident=m.app_id("firefox",url,title)
            self.assertEqual(m.registered(ident),("firefox",url,title))
            desktop=Path(h)/".local/share/applications"/("retrolinux-webapp-"+ident+".desktop")
            self.assertIn("Exec=retrolinux-webapp --launch-id "+ident,desktop.read_text())
            self.assertNotIn(url,desktop.read_text())
            self.assertEqual(len(list(desktop.parent.glob("*.desktop"))),4)
            profile=m.firefox_profile(url,title)
            self.assertIn("visibility: collapse",(profile/"chrome/userChrome.css").read_text())
            self.assertNotEqual(profile,m.firefox_profile(url,"Outro app"))
            t.write_text("")
            m.sync(t)
            self.assertFalse(desktop.exists())
            self.assertTrue(profile.exists())
    def test_window_class_and_security(self):
        loader=importlib.machinery.SourceFileLoader("wrapper",str(BIN/"retrolinux-app"))
        spec=importlib.util.spec_from_loader(loader.name,loader)
        wrapper=importlib.util.module_from_spec(spec);loader.exec_module(wrapper)
        ident=m.window_class("firefox","https://example.org","X")
        self.assertTrue(wrapper.window_matches(ident,"Navigator",ident))
        self.assertFalse(wrapper.window_matches(ident,"firefox","firefox"))
        self.assertTrue(wrapper.window_matches("firefox-esr","Navigator","firefox"))
        self.assertFalse(m.valid_url("javascript:alert(1)"))
        self.assertFalse(m.valid_url("https://example.org/\n"))
        with self.assertRaises(ValueError):m.registered("../../etc/passwd")
    def test_sync_cli(self):
        with tempfile.TemporaryDirectory() as h:
            subprocess.run([str(BIN/"retrolinux-webapp"),"--sync",str(Path(h)/"missing.tsv")],env={**os.environ,"HOME":h},check=True)
            self.assertEqual(len(list((Path(h)/".local/share/applications").glob("*.desktop"))),3)
if __name__=="__main__":unittest.main()
