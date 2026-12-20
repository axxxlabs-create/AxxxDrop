import os,tempfile,unittest
from app import create_app,economics
class TestDrop(unittest.TestCase):
 def test_workflow(self):
  with tempfile.TemporaryDirectory() as d:
   os.environ['AXXX_DATA']=d;app=create_app({'TESTING':True,'PASSWORD_HASH':'x','API_KEY':'test'});c=app.test_client()
   self.assertEqual(c.get('/api/readiness').status_code,401)
   with c.session_transaction() as s:s['auth']=True;s['csrf']='test'
   def post(path,**kw):return c.post(path,data={'csrf':'test',**kw})
   self.assertEqual(c.get('/').status_code,200)
   self.assertEqual(post('/evidence',kind='Supplier',name='Example supplier',url='https://example.org',notes='Unverified sample').status_code,302)
   self.assertEqual(post('/product',title='Sample',vendor='Example',description='Sample item',source_url='https://example.org',cost='5',shipping='3',price='20',ad='2',fee='3',fixed_fee='.30').status_code,302)
   self.assertNotIn(b'Sample item',c.get('/export.csv').data)
   self.assertEqual(post('/product/1/approve',confirmed='yes').status_code,302)
   self.assertIn(b'draft',c.get('/export.csv').data);self.assertIn(b'Sample item',c.get('/export.csv').data)
   self.assertEqual(economics({'price':2000,'cost':500,'shipping':300,'ad':200,'fee_bp':300,'fixed_fee':30})['profit'],910)
   self.assertEqual(post('/order',reference='TEST01',product_id='1').status_code,302)
   self.assertEqual(post('/order/1',status='Shipped',tracking='TEST').status_code,302)
   self.assertEqual(post('/check',item='Niche and competitor research',done='yes',note='test evidence').status_code,302)
   self.assertEqual(c.get('/api/readiness',headers={'Authorization':'Bearer test'}).json['checks_done'],1)
   self.assertEqual(c.get('/').status_code,200)
