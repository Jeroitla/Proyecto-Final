from app import db, Producto


# ── LOGIN / LOGOUT ──────────────────────────────────────────────────────────

def test_login_exitoso(client):
    r = client.post('/login', data={'username': 'admin', 'password': '1234'})
    assert r.status_code == 302
    assert r.headers['Location'] == '/'


def test_login_credenciales_invalidas(client):
    r = client.post('/login', data={'username': 'admin', 'password': 'mal'}, follow_redirects=True)
    assert b'Credenciales' in r.data


def test_logout(auth_client):
    r = auth_client.get('/logout')
    assert r.status_code == 302
    assert '/login' in r.headers['Location']


# ── ACCESO SIN SESIÓN ────────────────────────────────────────────────────────

def test_home_requiere_login(client):
    r = client.get('/')
    assert r.status_code == 302
    assert '/login' in r.headers['Location']


# ── DASHBOARD ────────────────────────────────────────────────────────────────

def test_home_muestra_productos(auth_client):
    r = auth_client.get('/')
    assert r.status_code == 200
    assert b'Caf' in r.data  # "Café"
    assert b'Agua' in r.data


def test_home_muestra_conteo_total(auth_client):
    r = auth_client.get('/')
    assert b'Total de items' in r.data


# ── AGREGAR PRODUCTO (HU01) ──────────────────────────────────────────────────

def test_agregar_producto(auth_client, app):
    r = auth_client.post('/add_producto', data={
        'nombre': 'Galleta', 'cantidad': '5', 'precio': '1.50'
    }, follow_redirects=True)
    assert r.status_code == 200
    with app.app_context():
        assert Producto.query.filter_by(nombre='Galleta').first() is not None


# ── SURTIR INVENTARIO (HU05) ─────────────────────────────────────────────────

def test_surtir_producto(auth_client, app):
    with app.app_context():
        cafe = Producto.query.filter_by(nombre='Café').first()
        stock_inicial = cafe.cantidad
        cafe_id = cafe.id

    auth_client.post(f'/surtir/{cafe_id}')

    with app.app_context():
        assert Producto.query.get(cafe_id).cantidad == stock_inicial + 1


# ── VENDER (HU06) ────────────────────────────────────────────────────────────

def test_venta_con_stock_suficiente(auth_client, app):
    with app.app_context():
        cafe = Producto.query.filter_by(nombre='Café').first()
        cafe_id = cafe.id

    r = auth_client.post('/venta', data={'producto_id': cafe_id, 'cantidad': '3'}, follow_redirects=True)
    assert r.status_code == 200
    with app.app_context():
        assert Producto.query.get(cafe_id).cantidad == 7


def test_venta_sin_stock_muestra_error(auth_client, app):
    with app.app_context():
        agua = Producto.query.filter_by(nombre='Agua').first()
        agua_id = agua.id

    r = auth_client.post('/venta', data={'producto_id': agua_id, 'cantidad': '1'}, follow_redirects=True)
    assert b'insuficiente' in r.data


def test_venta_cantidad_mayor_al_stock(auth_client, app):
    with app.app_context():
        cafe = Producto.query.filter_by(nombre='Café').first()
        cafe_id = cafe.id
        stock = cafe.cantidad

    r = auth_client.post('/venta', data={'producto_id': cafe_id, 'cantidad': str(stock + 99)}, follow_redirects=True)
    assert b'insuficiente' in r.data
    with app.app_context():
        assert Producto.query.get(cafe_id).cantidad == stock


# ── EDITAR PRODUCTO (HU03) ───────────────────────────────────────────────────

def test_editar_producto(auth_client, app):
    with app.app_context():
        cafe_id = Producto.query.filter_by(nombre='Café').first().id

    auth_client.post(f'/editar/{cafe_id}', data={
        'nombre': 'Café Americano', 'cantidad': '20', 'precio': '3.00'
    })

    with app.app_context():
        p = Producto.query.get(cafe_id)
        assert p.nombre == 'Café Americano'
        assert p.cantidad == 20
        assert p.precio == 3.00


def test_editar_producto_inexistente(auth_client):
    r = auth_client.post('/editar/9999', data={
        'nombre': 'X', 'cantidad': '1', 'precio': '1.0'
    })
    assert r.status_code == 302  # redirige sin error 500


# ── ELIMINAR PRODUCTO (HU04) ─────────────────────────────────────────────────

def test_eliminar_producto(auth_client, app):
    with app.app_context():
        agua_id = Producto.query.filter_by(nombre='Agua').first().id

    auth_client.post(f'/eliminar/{agua_id}')

    with app.app_context():
        assert Producto.query.get(agua_id) is None


def test_eliminar_producto_inexistente(auth_client):
    r = auth_client.post('/eliminar/9999')
    assert r.status_code == 302  # redirige sin error 500
