import os,secrets,hmac,sqlite3
from pathlib import Path
from flask import Flask,request,session,abort,redirect,render_template,g,jsonify
from werkzeug.security import generate_password_hash,check_password_hash

def make_app(name,port,schema,config=None):
    root=Path(__file__).resolve().parent
    data=Path(os.environ.get('AXXX_DATA',root/'data'));data.mkdir(mode=0o700,parents=True,exist_ok=True)
    def local_secret(name, generate):
        p=data/name
        try:
            fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,'w') as f:f.write(generate())
        except FileExistsError:pass
        return p.read_text().strip()
    app=Flask(name,root_path=str(root))
    app.config.update(SECRET_KEY=local_secret('session.key',lambda:secrets.token_hex(32)),DATABASE=str(data/'app.sqlite'),DATA_DIR=str(data),PASSWORD_HASH='',API_KEY=os.getenv('AXXX_API_KEY',''),SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict',SESSION_COOKIE_SECURE=os.getenv('AXXX_HTTPS')=='1',MAX_CONTENT_LENGTH=32*1024*1024,TITLE=name,PORT=port)
    if config:app.config.update(config)
    if not app.config['PASSWORD_HASH']:
        pw=os.environ.get('AXXX_PASSWORD','')
        if len(pw)<12:raise RuntimeError('Set AXXX_PASSWORD to a private password of 12+ characters.')
        app.config['PASSWORD_HASH']=generate_password_hash(pw)
    def db():
        if 'db' not in g:
            g.db=sqlite3.connect(app.config['DATABASE'],timeout=15);g.db.row_factory=sqlite3.Row;g.db.execute('PRAGMA foreign_keys=ON')
        return g.db
    app.db=db
    with app.app_context():db().executescript(schema);db().commit()
    @app.teardown_appcontext
    def close(_):
        if 'db' in g:g.db.close()
    @app.before_request
    def auth():
        if 'csrf' not in session:session['csrf']=secrets.token_urlsafe(32)
        if request.path.startswith('/api/'):
            key=app.config['API_KEY'];supplied=request.headers.get('Authorization','')
            if not key or not hmac.compare_digest(supplied,'Bearer '+key):return jsonify(error='Unauthorized'),401
            return
        if request.method=='POST' and not hmac.compare_digest(request.form.get('csrf',''),session['csrf']):abort(400)
        if request.endpoint not in {'login','static','health'} and not session.get('auth'):return redirect('/login')
    @app.after_request
    def headers(r):
        r.headers.update({'X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff','Cache-Control':'no-store','Referrer-Policy':'same-origin','Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; media-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"})
        return r
    @app.context_processor
    def context():return {'csrf':session.get('csrf'),'app_title':name}
    @app.route('/login',methods=['GET','POST'])
    def login():
        if request.method=='POST' and check_password_hash(app.config['PASSWORD_HASH'],request.form.get('password','')[:256]):
            session.clear();session['auth']=True;session['csrf']=secrets.token_urlsafe(32);return redirect('/')
        return render_template('login.html',failed=request.method=='POST')
    @app.post('/logout')
    def logout():session.clear();return redirect('/login')
    @app.get('/health')
    def health():return jsonify(status='ok')
    return app
