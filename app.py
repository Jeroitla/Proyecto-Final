# ================== SISTEMA PRO CAFETERÍA (UI MODERNA) ==================


from flask import Flask, render_template, redirect, url_for, request, flash
from flask import request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///cafeteria_pro.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ------------------ MODELOS ------------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(20), default='cajero')

class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    precio = db.Column(db.Float, nullable=False)

class Venta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    total = db.Column(db.Float)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ------------------ ROLES ------------------
def is_admin(): return current_user.role == 'admin'
def is_cajero(): return current_user.role in ['admin','cajero']

# ------------------ RUTAS ------------------
@app.route('/')
@login_required
def home():
    productos = Producto.query.all()
    total_items = sum(p.cantidad for p in productos)
    return render_template('dashboard.html', productos=productos, user=current_user, total_items=total_items)

@app.route('/vender/<int:id>', methods=['POST'])
@login_required
def vender(id):
    producto = Producto.query.get(id)

    if producto:
        if producto.cantidad > 0:
            producto.cantidad -= 1
            db.session.commit()

    return redirect(url_for('home'))


@app.route('/surtir/<int:id>', methods=['POST'])
@login_required
def surtir(id):
    producto = Producto.query.get(id)

    if producto:
        producto.cantidad += 1
        db.session.commit()

    return redirect(url_for('home'))

@app.route('/add_producto', methods=['POST'])
@login_required
def add_producto():
    nombre = request.form['nombre']
    cantidad = int(request.form['cantidad'])
    precio = float(request.form['precio'])

    nuevo = Producto(nombre=nombre, cantidad=cantidad, precio=precio)
    db.session.add(nuevo)
    db.session.commit()

    return redirect('/')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.password == request.form['password']:
            login_user(user)
            return redirect(url_for('home'))
        flash('Credenciales inválidas')
    return render_template('login.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/venta', methods=['POST'])
@login_required
def venta():
    if not is_cajero(): return "No autorizado"
    producto = db.session.get(Producto, int(request.form['producto_id']))
    cantidad = int(request.form['cantidad'])
    if producto and producto.cantidad >= cantidad:
        producto.cantidad -= cantidad
        db.session.add(Venta(total=producto.precio * cantidad))
        db.session.commit()
        flash(f'Venta registrada: {cantidad} x {producto.nombre}')
    else:
        flash('Stock insuficiente')
    return redirect(url_for('home'))

@app.route('/editar/<int:id>', methods=['POST'])
@login_required
def editar(id):
    producto = db.session.get(Producto, id)
    if producto:
        producto.nombre = request.form['nombre']
        producto.cantidad = int(request.form['cantidad'])
        producto.precio = float(request.form['precio'])
        db.session.commit()
        flash('Producto actualizado')
    return redirect(url_for('home'))

@app.route('/eliminar/<int:id>', methods=['POST'])
@login_required
def eliminar(id):
    producto = db.session.get(Producto, id)
    if producto:
        db.session.delete(producto)
        db.session.commit()
        flash('Producto eliminado')
    return redirect(url_for('home'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        if not User.query.filter_by(username='admin').first():
            db.session.add(User(username='admin', password='1234', role='admin'))
            db.session.commit()

    app.run(debug=True)