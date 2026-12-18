import os, sqlite3, secrets
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort, g
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
DB = Path(__file__).with_name('ebooks.db')
def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close_db(error):
    conn = g.pop('db', None)
    if conn is not None: conn.close()
with app.app_context():
    db().executescript('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL); CREATE TABLE IF NOT EXISTS ebooks (id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, stock INTEGER NOT NULL CHECK(stock >= 0));')
    db().commit()
@app.before_request
def csrf():
    if 'csrf' not in session: session['csrf'] = secrets.token_hex(32)
    if request.method == 'POST' and request.form.get('csrf') != session['csrf']: abort(400)
def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('user'): return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapped
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip(); password = request.form['password']
        if not username or len(password) < 8: flash('Enter a username and password of at least 8 characters.')
        else:
            try:
                db().execute('INSERT INTO users(username,password) VALUES (?,?)',(username,generate_password_hash(password))); db().commit()
                return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('Username already exists.')
    return render_template('auth.html', mode='Register')
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = db().execute('SELECT * FROM users WHERE username=?',(request.form['username'].strip(),)).fetchone()
        if user and check_password_hash(user['password'],request.form['password']):
            session.clear(); session['user']=user['id']; return redirect(url_for('index'))
        flash('Invalid username or password.')
    return render_template('auth.html', mode='Login')
@app.post('/logout')
def logout():
    session.clear(); return redirect(url_for('login'))
@app.route('/')
@login_required
def index():
    q=request.args.get('q',''); term='%'+q+'%'
    books=db().execute('SELECT * FROM ebooks WHERE title LIKE ? OR author LIKE ? ORDER BY id DESC',(term,term)).fetchall()
    return render_template('index.html', books=books, q=q)
@app.route('/add', methods=['GET','POST'])
@app.route('/edit/<int:id>', methods=['GET','POST'])
@login_required
def edit(id=None):
    book=db().execute('SELECT * FROM ebooks WHERE id=?',(id,)).fetchone() if id is not None else None
    if id is not None and book is None: abort(404)
    if request.method=='POST':
        title=request.form['title'].strip(); author=request.form['author'].strip()
        try: stock=int(request.form['stock']); assert 0 <= stock <= 1000000 and title and author
        except (ValueError,AssertionError): flash('Enter valid book details and nonnegative stock.')
        else:
            if id is None: db().execute('INSERT INTO ebooks(title,author,stock) VALUES (?,?,?)',(title,author,stock))
            else: db().execute('UPDATE ebooks SET title=?,author=?,stock=? WHERE id=?',(title,author,stock,id))
            db().commit(); return redirect(url_for('index'))
    return render_template('edit.html',book=book)
@app.post('/delete/<int:id>')
@login_required
def delete(id):
    db().execute('DELETE FROM ebooks WHERE id=?',(id,)); db().commit(); return redirect(url_for('index'))
@app.post('/stock/<int:id>/<action>')
@login_required
def stock(id,action):
    if action not in ('increase','decrease'): abort(400)
    db().execute('UPDATE ebooks SET stock=MAX(0,stock+?) WHERE id=?',(1 if action=='increase' else -1,id)); db().commit(); return redirect(url_for('index'))
if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=False
    )
