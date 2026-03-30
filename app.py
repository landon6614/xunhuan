from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from flask_ngrok import run_with_ngrok
from datetime import datetime

app = Flask(__name__)
run_with_ngrok(app)
app.secret_key = "textbook_platform_2026_final"

# 数据库连接（已修复）
app.config['SQLALCHEMY_DATABASE_URI'] = (
    "mssql+pyodbc://@localhost/textbook_platform"
    "?driver=ODBC Driver 17 for SQL Server"
    "&Trusted_Connection=yes"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ===================== 数据表模型 =====================
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    nickname = db.Column(db.String(50))
    create_time = db.Column(db.DateTime, default=datetime.now)

class Textbook(db.Model):
    __tablename__ = "textbook"
    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(50))
    publisher = db.Column(db.String(50))
    price = db.Column(db.Numeric(10,2), nullable=False)
    book_condition = db.Column(db.String(20))
    cover_url = db.Column(db.String(255))
    status = db.Column(db.Integer, default=1)
    borrower_id = db.Column(db.Integer, nullable=True)
    create_time = db.Column(db.DateTime, default=datetime.now)

# ===================== 主页 =====================
@app.route('/')
def index():
    return render_template('index.html')

# ===================== 登录 =====================
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        sid = request.form['student_id']
        pwd = request.form['password']
        user = User.query.filter_by(student_id=sid, password=pwd).first()
        if user:
            session['uid'] = user.id
            session['nickname'] = user.nickname
            return redirect('/dashboard')
        return "账号或密码错误"
    return render_template('login.html')

# ===================== 注册 =====================
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        u = User(
            student_id=request.form['student_id'],
            password=request.form['password'],
            nickname=request.form['nickname']
        )
        db.session.add(u)
        db.session.commit()
        return redirect('/login')
    return render_template('register.html')

# ===================== 个人中心 =====================
@app.route('/dashboard')
def dashboard():
    uid = session.get('uid')
    if not uid:
        return redirect('/login')
    u = User.query.get(uid)
    publish = Textbook.query.filter_by(seller_id=uid).count()
    borrow = Textbook.query.filter_by(borrower_id=uid, status=2).count()
    my_borrow = Textbook.query.filter_by(borrower_id=uid, status=2).all()
    return render_template('dashboard.html', user=u, publish=publish, borrow=borrow, my_borrow=my_borrow)

# ===================== 退出登录 =====================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ===================== 发布者中心 =====================
@app.route('/seller')
def seller():
    if not session.get('uid'):
        return redirect('/login')
    books = Textbook.query.all()
    return render_template('seller.html', books=books)

# ===================== 发布教材 =====================
@app.route('/publish', methods=['GET','POST'])
def publish():
    if not session.get('uid'):
        return redirect('/login')
    if request.method == 'POST':
        b = Textbook(
            seller_id=session['uid'],
            title=request.form['title'],
            author=request.form['author'],
            publisher=request.form['publisher'],
            price=request.form['price'],
            book_condition=request.form['condition'],
            cover_url="https://picsum.photos/200/280"
        )
        db.session.add(b)
        db.session.commit()
        return redirect('/seller')
    return render_template('publish.html')

# ===================== 借阅者页面 =====================
@app.route('/borrower')
def borrower():
    search = request.args.get('search','')
    if search:
        books = Textbook.query.filter(Textbook.title.contains(search)).all()
    else:
        books = Textbook.query.all()
    groups = {}
    for b in books:
        key = f"{b.title}|{b.author}"
        if key not in groups:
            groups[key] = []
        groups[key].append(b)
    return render_template('borrower.html', groups=groups.values(), search=search)

# ===================== 书籍详情 =====================
@app.route('/book/<int:book_id>')
def book_detail(book_id):
    book = Textbook.query.get_or_404(book_id)
    seller = User.query.get(book.seller_id)
    return render_template('detail.html', book=book, seller=seller.nickname if seller else "未知发布者")

# ===================== 借阅书籍 =====================
@app.route('/borrow/<int:book_id>')
def borrow(book_id):
    if not session.get('uid'):
        return redirect('/login')
    b = Textbook.query.get_or_404(book_id)
    b.status = 2
    b.borrower_id = session['uid']
    db.session.commit()
    return redirect('/borrower')

# ===================== 归还书籍 =====================
@app.route('/return/<int:book_id>')
def return_book(book_id):
    b = Textbook.query.get_or_404(book_id)
    b.status = 1
    b.borrower_id = None
    db.session.commit()
    return redirect('/dashboard')

# ===================== 购买书籍 =====================
@app.route('/buy/<int:book_id>')
def buy(book_id):
    b = Textbook.query.get_or_404(book_id)
    db.session.delete(b)
    db.session.commit()
    return redirect('/borrower')

# ===================== 启动上线 =====================
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)