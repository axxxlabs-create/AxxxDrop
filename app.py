from flask import request,render_template,redirect,flash,Response,jsonify,abort
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from urllib.parse import urlsplit
from common import make_app
import csv,io,re,os
CHECKS=['Niche and competitor research','Supplier identity and samples','Product rights and safety','Pricing and shipping estimates','Shopify theme and domain','Payment verification and test checkout','Shipping / tax settings','Fulfillment and tracking test','Email consent and abandon-cart test','Analytics / Meta events and consent','Policies and mobile review','Owner handover and backup']
SCHEMA="""CREATE TABLE IF NOT EXISTS evidence(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,name TEXT NOT NULL,url TEXT NOT NULL,notes TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,title TEXT NOT NULL,handle TEXT UNIQUE NOT NULL,description TEXT NOT NULL,vendor TEXT NOT NULL,source_url TEXT NOT NULL,cost INTEGER NOT NULL,shipping INTEGER NOT NULL,price INTEGER NOT NULL,ad INTEGER NOT NULL,fee_bp INTEGER NOT NULL,fixed_fee INTEGER NOT NULL,approved INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS checklist(item TEXT PRIMARY KEY,done INTEGER NOT NULL,note TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,reference TEXT UNIQUE NOT NULL,product_id INTEGER REFERENCES products(id),status TEXT NOT NULL,tracking TEXT NOT NULL DEFAULT '');"""
def cents(v):
 d=Decimal(v)
 if not d.is_finite() or d<0 or d>1000000 or d!=d.quantize(Decimal('.01')):raise ValueError('Invalid amount')
 return int(d*100)
def economics(r):
 fee=int((Decimal(r['price'])*r['fee_bp']/10000).quantize(Decimal('1'),rounding=ROUND_HALF_UP))+r['fixed_fee']
 profit=r['price']-r['cost']-r['shipping']-r['ad']-fee
 return {'fee':fee,'profit':profit,'margin':round(100*profit/r['price'],2) if r['price'] else 0}
def weburl(v):
 u=urlsplit(v)
 if u.scheme not in {'http','https'} or not u.hostname or u.username:raise ValueError('Source must be an HTTP(S) URL')
 return v
def create_app(config=None):
 app=make_app('Axxx Drop',8782,SCHEMA,config);db=app.db
 def product(i):
  r=db().execute('SELECT * FROM products WHERE id=?',(i,)).fetchone()
  if not r:abort(404)
  return r
 @app.get('/')
 def index():
  products=[dict(r)|economics(r) for r in db().execute('SELECT * FROM products ORDER BY id DESC')];checks={r['item']:r for r in db().execute('SELECT * FROM checklist')}
  return render_template('index.html',products=products,evidence=db().execute('SELECT * FROM evidence ORDER BY id DESC').fetchall(),checks=CHECKS,done=checks,orders=db().execute('SELECT o.*,p.title FROM orders o JOIN products p ON p.id=o.product_id ORDER BY o.id DESC').fetchall())
 @app.post('/evidence')
 def evidence():
  try:
   kind=request.form['kind'];name=request.form['name'].strip();url=weburl(request.form['url'].strip());notes=request.form['notes'].strip()
   if kind not in ['Niche','Competitor','Supplier','Product'] or not name or not notes:raise ValueError('Complete all evidence fields')
   db().execute('INSERT INTO evidence(kind,name,url,notes) VALUES(?,?,?,?)',(kind,name,url,notes));db().commit();flash('Evidence recorded.')
  except (ValueError,KeyError) as e:flash(str(e),'error')
  return redirect('/')
 @app.post('/product')
 def create():
  try:
   f=request.form;title=f['title'].strip();handle=re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-');desc=f['description'].strip();vendor=f['vendor'].strip();source=weburl(f['source_url'])
   if not handle or not desc or not vendor:raise ValueError('Product title, description and vendor are required.')
   vals=[cents(f[k]) for k in ['cost','shipping','price','ad','fee','fixed_fee']]
   if vals[2]<=0 or vals[4]>10000:raise ValueError('Price must be positive; fee cannot exceed 100%.')
   db().execute('INSERT INTO products(title,handle,description,vendor,source_url,cost,shipping,price,ad,fee_bp,fixed_fee) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(title,handle,desc,vendor,source,*vals));db().commit();flash('Draft product created.')
  except (ValueError,InvalidOperation,KeyError) as e:flash(str(e),'error')
  except Exception as e:
   import sqlite3
   if isinstance(e,sqlite3.IntegrityError):flash('Product handle already exists.','error')
   else:raise
  return redirect('/')
 @app.post('/product/<int:i>/approve')
 def approve(i):
  r=product(i)
  if request.form.get('confirmed')!='yes':abort(400)
  db().execute('UPDATE products SET approved=1 WHERE id=?',(i,));db().commit();flash('Approved for draft CSV export, not publication.');return redirect('/')
 @app.post('/check')
 def check():
  item=request.form.get('item')
  if item not in CHECKS:abort(400)
  note=request.form.get('note','').strip();done=request.form.get('done')=='yes'
  if done and not note:flash('Record verification evidence before completing a check.','error')
  else:
   db().execute('INSERT INTO checklist VALUES(?,?,?) ON CONFLICT(item) DO UPDATE SET done=excluded.done,note=excluded.note',(item,done,note));db().commit()
  return redirect('/')
 @app.post('/order')
 def order():
  ref=request.form.get('reference','').strip();i=request.form.get('product_id',type=int)
  if not ref or not i:abort(400)
  if not product(i)['approved']:abort(400)
  import sqlite3
  try:db().execute("INSERT INTO orders(reference,product_id,status) VALUES(?,?,'Pending')",(ref,i));db().commit()
  except sqlite3.IntegrityError:flash('Duplicate order reference.','error')
  return redirect('/')
 @app.post('/order/<int:i>')
 def order_status(i):
  status=request.form.get('status');tracking=request.form.get('tracking','').strip()
  if status not in ['Pending','Ordered from supplier','Shipped','Delivered','Cancelled'] or (status in ['Shipped','Delivered'] and not tracking):abort(400)
  db().execute('UPDATE orders SET status=?,tracking=? WHERE id=?',(status,tracking,i));db().commit();return redirect('/')
 def csv_data():
  f=io.StringIO();w=csv.writer(f);w.writerow(['Title','URL handle','Description','Vendor','Price','Cost per item','Status'])
  def safe(s):return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
  for r in db().execute('SELECT * FROM products WHERE approved=1 ORDER BY id'):
   w.writerow([safe(r['title']),r['handle'],safe(r['description']),safe(r['vendor']),f"{r['price']/100:.2f}",f"{r['cost']/100:.2f}",'draft'])
  return f.getvalue()
 @app.get('/export.csv')
 def export():return Response(csv_data(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=shopify-drafts.csv'})
 @app.get('/api/drafts.csv')
 def api_csv():return Response(csv_data(),mimetype='text/csv')
 @app.get('/api/readiness')
 def readiness():
  return jsonify(checks_done=db().execute('SELECT COUNT(*) FROM checklist WHERE done=1').fetchone()[0],checks_total=len(CHECKS),approved_products=db().execute('SELECT COUNT(*) FROM products WHERE approved=1').fetchone()[0],live_store_verified=False)
 return app
if __name__=='__main__':create_app().run(host='127.0.0.1',port=int(os.getenv('PORT','8782')),debug=False)
