from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'xunhuan_2025_secret_key'

# 数据库连接
def get_db_connection():
    conn = sqlite3.connect('xunhuan.db')
    conn.row_factory = sqlite3.Row
    return conn

# 初始化所有表
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # 教材表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS textbooks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            author TEXT,
            publisher TEXT,
            condition TEXT NOT NULL,
            price REAL,
            user_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password TEXT NOT NULL,
            contact TEXT
        )
    ''')

    # 标注表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS annotations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            textbook_id INTEGER NOT NULL,
            chapter TEXT NOT NULL,
            page INTEGER NOT NULL,
            content TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (textbook_id) REFERENCES textbooks (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # 交易表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            textbook_id INTEGER NOT NULL,
            buyer_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL,
            transaction_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (textbook_id) REFERENCES textbooks (id),
            FOREIGN KEY (buyer_id) REFERENCES users (id),
            FOREIGN KEY (seller_id) REFERENCES users (id)
        )
    ''')

    conn.commit()
    conn.close()

# 项目启动时自动建表
with app.app_context():
    init_db()

# ------------------- 路由 -------------------
# 首页
@app.route('/')
def index():
    conn = get_db_connection()
    textbooks = conn.execute('SELECT * FROM textbooks').fetchall()
    conn.close()
    return render_template('index.html', textbooks=textbooks)

# 用户注册
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        student_id = request.form['student_id']
        name = request.form['name']
        password = request.form['password']
        contact = request.form['contact']

        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (student_id,name,password,contact) VALUES (?,?,?,?)',
                         (student_id,name,password,contact))
            conn.commit()
        except:
            conn.close()
            return "学号已注册！"
        conn.close()
        return redirect(url_for('login'))
    return render_template('register.html')

# 用户登录
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        student_id = request.form['student_id']
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE student_id=? AND password=?',
                           (student_id,password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            return redirect('/')
        else:
            return "账号或密码错误"
    return render_template('login.html')

# 退出登录
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# 发布教材
@app.route('/add_book', methods=['GET','POST'])
def add_book():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name']
        author = request.form['author']
        publisher = request.form['publisher']
        condition = request.form['condition']
        price = request.form['price']
        user_id = session['user_id']

        conn = get_db_connection()
        conn.execute('INSERT INTO textbooks (name,author,publisher,condition,price,user_id) VALUES (?,?,?,?,?,?)',
                     (name,author,publisher,condition,price,user_id))
        conn.commit()
        conn.close()
        return redirect('/')
    return render_template('add_book.html')

# 查看教材详情
@app.route('/book/<int:id>')
def book_detail(id):
    conn = get_db_connection()
    book = conn.execute('SELECT * FROM textbooks WHERE id=?', (id,)).fetchone()
    annotations = conn.execute('SELECT * FROM annotations WHERE textbook_id=?', (id,)).fetchall()
    conn.close()
    return render_template('book_detail.html', book=book, annotations=annotations)

# 添加标注
@app.route('/add_annotation/<int:book_id>', methods=['POST'])
def add_annotation(book_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    chapter = request.form['chapter']
    page = request.form['page']
    content = request.form['content']
    user_id = session['user_id']

    conn = get_db_connection()
    conn.execute('INSERT INTO annotations (textbook_id,chapter,page,content,user_id) VALUES (?,?,?,?,?)',
                 (book_id,chapter,page,content,user_id))
    conn.commit()
    conn.close()
    return redirect(f'/book/{book_id}')

# 购买教材（创建交易）
@app.route('/buy/<int:book_id>')
def buy_book(book_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    book = conn.execute('SELECT user_id FROM textbooks WHERE id=?', (book_id,)).fetchone()
    seller_id = book['user_id']
    buyer_id = session['user_id']

    conn.execute('INSERT INTO transactions (textbook_id,buyer_id,seller_id) VALUES (?,?,?)',
                 (book_id,buyer_id,seller_id))
    conn.commit()
    conn.close()
    return "交易成功！"

# 启动
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)