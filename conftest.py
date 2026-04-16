import pytest
from app import app as flask_app, db, User, Producto


@pytest.fixture
def app():
    flask_app.config['TESTING'] = True
    flask_app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    flask_app.config['WTF_CSRF_ENABLED'] = False
    flask_app.config['SECRET_KEY'] = 'test-secret'

    with flask_app.app_context():
        db.create_all()
        db.session.add(User(username='admin', password='1234', role='admin'))
        db.session.add(User(username='cajero', password='pass', role='cajero'))
        db.session.add(Producto(nombre='Café', cantidad=10, precio=2.5))
        db.session.add(Producto(nombre='Agua', cantidad=0, precio=1.0))
        db.session.commit()
        yield flask_app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_client(client):
    client.post('/login', data={'username': 'admin', 'password': '1234'})
    return client
