import os, sys, tempfile, unittest, json, io
from pathlib import Path
from email.message import Message
from unittest.mock import patch, MagicMock
from urllib.request import Request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'config/includes.chroot/usr/local/bin'))
import retrolinux_remote as r
import retrolinux_log as d
class Remote(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,HOME=tmp.name);env.start();self.addCleanup(env.stop)
        active=patch('retrolinux_performance.game_active',return_value=False);active.start();self.addCleanup(active.stop)
    def setup_config(self):
        c=r.defaults();c['enabled']=True;r.save_config(c);return c
    def test_opt_in_and_privacy(self):
        r.request('manual');self.assertFalse((r.base()/'requests/manual').exists())
        self.setup_config();self.assertEqual(r.config_path().stat().st_mode&0o777,0o600)
        d.log('benchmark','resultado',critical=True,mean_ms=12.5,game='private-game',message='private-message',url='https://secret.example')
        data=r.report('benchmark');raw=json.dumps(data)
        self.assertIn('12.5',raw);self.assertNotIn('private-game',raw);self.assertNotIn('secret.example',raw)
        self.assertNotIn('private-message',raw);self.assertTrue((r.base()/'requests/benchmark').exists())
    def test_retry(self):
        c=self.setup_config()
        for i in range(5):r.queue('manual',c)
        with patch.object(r,'send_relay',side_effect=r.RelayError('rate_limited')) as e:
            self.assertTrue(r.process());self.assertEqual(e.call_count,1)
        self.assertEqual(r.queue_count(),5)
        with patch.object(r,'send_relay') as e:
            r.process();r.process();self.assertEqual(e.call_count,5)
        self.assertEqual(r.queue_count(),0)
    def test_fixed_recipient_and_legacy_config(self):
        self.assertEqual(r.defaults()['recipient'],'relatorios.retrolinux@gmail.com')
        self.assertNotIn('email',r.defaults());self.assertTrue(r.RELAY_URL.endswith('/exec'))
        c=self.setup_config();c['endpoint']='https://other.example'
        with self.assertRaises(ValueError):r.save_config(c)
        r.save_json(r.config_path(),c);self.assertFalse(r.config()['enabled'])
        r.save_json(r.config_path(),{'enabled':True,'email':{'password':'old'}})
        self.assertFalse(r.config()['enabled']);self.assertNotIn('email',r.config())
    def test_legacy_queue_is_never_sent(self):
        c=self.setup_config();r.queue('manual',c)
        f=next((r.base()/'queue').glob('*.json'));item=r.read_json(f,{})
        item['targets']={'email':'old'};r.save_json(f,item)
        with patch.object(r,'send_relay') as e:r.process();e.assert_not_called()
        self.assertEqual(r.queue_count(),0)
    def test_unclean_and_disable(self):
        c=self.setup_config()
        with patch.object(d,'BOOT','boot1'):r.session(True)
        with patch.object(d,'BOOT','boot2'):r.session(True)
        self.assertTrue((r.base()/'requests/unclean').exists())
        c['enabled']=False;r.save_config(c)
        with patch.object(r,'send_relay') as e:r.process();e.assert_not_called()
    def test_endpoint_change_does_not_retarget_queue(self):
        c=self.setup_config();r.queue('manual',c)
        f=next((r.base()/'queue').glob('*.json'));item=r.read_json(f,{})
        item['targets']={'relay':'old'};r.save_json(f,item)
        with patch.object(r,'send_relay') as e:r.process();e.assert_not_called()
        self.assertEqual(r.queue_count(),1)
    def mock_response(self,result,content_type='application/json'):
        response=MagicMock();response.__enter__.return_value=response
        headers=Message();headers['Content-Type']=content_type;response.headers=headers
        response.read.return_value=json.dumps(result).encode() if isinstance(result,dict) else result
        opener=MagicMock();opener.open.return_value=response;return opener
    def test_get_and_post_ack(self):
        data=r.report('manual')
        for code in ('sent','duplicate'):
            opener=self.mock_response({'ok':True,'code':code,'report_id':data['report_id']})
            with patch.object(r,'build_opener',return_value=opener):r.send_relay(data)
            req=opener.open.call_args.args[0];self.assertEqual(req.full_url,r.RELAY_URL)
            self.assertEqual(req.get_method(),'POST');self.assertEqual(json.loads(req.data),data)
        opener=self.mock_response({'ok':True,'code':'ready'})
        with patch.object(r,'build_opener',return_value=opener):r.check_connections(r.defaults())
        self.assertEqual(opener.open.call_args.args[0].get_method(),'GET')
    def test_bad_responses(self):
        data=r.report('manual')
        for result,ctype in [({'ok':True,'code':'sent','report_id':'wrong'},'application/json'),({'ok':False,'code':'rate_limited'},'application/json'),(b'<html>Google Drive</html>','text/html')]:
            with patch.object(r,'build_opener',return_value=self.mock_response(result,ctype)):
                with self.assertRaises(r.RelayError):r.send_relay(data)
    def test_redirect_only_google_content_get(self):
        handler=r.RelayRedirect();req=Request(r.RELAY_URL,data=b'secret',method='POST')
        target='https://script.googleusercontent.com/macros/echo?x=1'
        result=handler.redirect_request(req,None,302,'',{},target)
        self.assertEqual(result.get_method(),'GET');self.assertIsNone(result.data)
        for url,code in [('https://accounts.google.com/login',302),('https://example.org',302),(target,307)]:
            with self.assertRaises(r.RelayError):handler.redirect_request(req,None,code,'',{},url)
if __name__=='__main__':unittest.main()
