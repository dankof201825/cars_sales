"""
AutoDealer — Система учёта продаж автомобилей
Flask-приложение с SQLite, REST API и веб-интерфейсом
"""

from flask import Flask, render_template, jsonify, request, redirect, url_for, flash
from database import db, Car, Client, Deal, Manager, Activity
from datetime import datetime, date
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///autodealer.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'autodealer-secret-key-2025'

db.init_app(app)


# ─────────────────────────── Страницы ───────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


# ─────────────────────────── API: Дашборд ───────────────────────────

@app.route('/api/dashboard')
def api_dashboard():
    """Сводная статистика для дашборда."""
    today = date.today()
    month_start = today.replace(day=1)

    # Выручка за текущий месяц
    revenue_this = db.session.query(
        db.func.coalesce(db.func.sum(Deal.price), 0)
    ).filter(
        Deal.status == 'done',
        Deal.created_at >= month_start
    ).scalar()

    # Продаж за текущий месяц
    sales_this = Deal.query.filter(
        Deal.status == 'done',
        Deal.created_at >= month_start
    ).count()

    # Новых клиентов за месяц
    new_clients = Client.query.filter(
        Client.created_at >= month_start
    ).count()

    # Открытые сделки
    open_deals = Deal.query.filter(
        Deal.status.in_(['processing', 'waiting'])
    ).count()

    # Продажи по месяцам (последние 6 месяцев)
    monthly = []
    for i in range(5, -1, -1):
        if today.month - i <= 0:
            m = today.month - i + 12
            y = today.year - 1
        else:
            m = today.month - i
            y = today.year
        cnt = Deal.query.filter(
            Deal.status == 'done',
            db.extract('month', Deal.created_at) == m,
            db.extract('year', Deal.created_at) == y
        ).count()
        monthly.append({'month': m, 'year': y, 'count': cnt})

    # Топ марок
    brands = db.session.query(
        Car.brand, db.func.count(Deal.id).label('cnt')
    ).join(Deal, Deal.car_id == Car.id).filter(
        Deal.status == 'done'
    ).group_by(Car.brand).order_by(db.desc('cnt')).limit(5).all()

    # Последние 5 сделок
    recent = Deal.query.order_by(Deal.created_at.desc()).limit(5).all()

    return jsonify({
        'revenue': int(revenue_this),
        'sales': sales_this,
        'new_clients': new_clients,
        'open_deals': open_deals,
        'monthly_sales': monthly,
        'top_brands': [{'brand': b.brand, 'count': b.cnt} for b in brands],
        'recent_deals': [d.to_dict() for d in recent]
    })


# ─────────────────────────── API: Сделки ───────────────────────────

@app.route('/api/deals')
def api_deals():
    status = request.args.get('status', '')
    q = Deal.query
    if status and status != 'all':
        q = q.filter(Deal.status == status)
    deals = q.order_by(Deal.created_at.desc()).all()
    return jsonify([d.to_dict() for d in deals])


@app.route('/api/deals', methods=['POST'])
def api_create_deal():
    data = request.get_json()
    car = Car.query.get_or_404(data['car_id'])
    client = Client.query.get_or_404(data['client_id'])
    manager = Manager.query.get_or_404(data['manager_id'])

    deal = Deal(
        car_id=car.id,
        client_id=client.id,
        manager_id=manager.id,
        price=data['price'],
        status='processing',
        comment=data.get('comment', '')
    )
    car.status = 'sold'
    db.session.add(deal)

    _log(f"Сделка создана: {car.brand} {car.model}", 'deal', 'processing')
    db.session.commit()
    return jsonify(deal.to_dict()), 201


@app.route('/api/deals/<int:deal_id>', methods=['PATCH'])
def api_update_deal(deal_id):
    deal = Deal.query.get_or_404(deal_id)
    data = request.get_json()
    if 'status' in data:
        deal.status = data['status']
        _log(f"Статус сделки #{deal.id} изменён на «{data['status']}»", 'deal', data['status'])
    if 'comment' in data:
        deal.comment = data['comment']
    db.session.commit()
    return jsonify(deal.to_dict())


@app.route('/api/deals/<int:deal_id>', methods=['DELETE'])
def api_delete_deal(deal_id):
    deal = Deal.query.get_or_404(deal_id)
    db.session.delete(deal)
    db.session.commit()
    return jsonify({'ok': True})


# ─────────────────────────── API: Автомобили ───────────────────────────

@app.route('/api/cars')
def api_cars():
    status = request.args.get('status', '')
    brand = request.args.get('brand', '')
    q = Car.query
    if status and status != 'all':
        q = q.filter(Car.status == status)
    if brand:
        q = q.filter(Car.brand.ilike(f'%{brand}%'))
    cars = q.order_by(Car.brand, Car.model).all()
    return jsonify([c.to_dict() for c in cars])


@app.route('/api/cars', methods=['POST'])
def api_create_car():
    data = request.get_json()
    car = Car(
        brand=data['brand'],
        model=data['model'],
        year=data['year'],
        color=data.get('color', ''),
        fuel=data.get('fuel', 'Бензин'),
        transmission=data.get('transmission', 'AT'),
        engine=data.get('engine', ''),
        mileage=data.get('mileage', 0),
        price=data['price'],
        vin=data.get('vin', ''),
        status=data.get('status', 'available')
    )
    db.session.add(car)
    _log(f"Добавлен автомобиль: {car.brand} {car.model} {car.year}", 'car', 'available')
    db.session.commit()
    return jsonify(car.to_dict()), 201


@app.route('/api/cars/<int:car_id>', methods=['PATCH'])
def api_update_car(car_id):
    car = Car.query.get_or_404(car_id)
    data = request.get_json()
    for field in ('brand', 'model', 'year', 'color', 'fuel', 'transmission',
                  'engine', 'mileage', 'price', 'vin', 'status'):
        if field in data:
            setattr(car, field, data[field])
    db.session.commit()
    return jsonify(car.to_dict())


@app.route('/api/cars/<int:car_id>', methods=['DELETE'])
def api_delete_car(car_id):
    car = Car.query.get_or_404(car_id)
    db.session.delete(car)
    db.session.commit()
    return jsonify({'ok': True})


# ─────────────────────────── API: Клиенты ───────────────────────────

@app.route('/api/clients')
def api_clients():
    clients = Client.query.order_by(Client.name).all()
    return jsonify([c.to_dict() for c in clients])


@app.route('/api/clients', methods=['POST'])
def api_create_client():
    data = request.get_json()
    client = Client(
        name=data['name'],
        phone=data.get('phone', ''),
        email=data.get('email', ''),
        vip=data.get('vip', False)
    )
    db.session.add(client)
    _log(f"Новый клиент: {client.name}", 'client', 'new')
    db.session.commit()
    return jsonify(client.to_dict()), 201


@app.route('/api/clients/<int:client_id>', methods=['PATCH'])
def api_update_client(client_id):
    client = Client.query.get_or_404(client_id)
    data = request.get_json()
    for field in ('name', 'phone', 'email', 'vip'):
        if field in data:
            setattr(client, field, data[field])
    db.session.commit()
    return jsonify(client.to_dict())


@app.route('/api/clients/<int:client_id>', methods=['DELETE'])
def api_delete_client(client_id):
    client = Client.query.get_or_404(client_id)
    db.session.delete(client)
    db.session.commit()
    return jsonify({'ok': True})


# ─────────────────────────── API: Менеджеры ───────────────────────────

@app.route('/api/managers')
def api_managers():
    managers = Manager.query.order_by(Manager.name).all()
    return jsonify([m.to_dict() for m in managers])


# ─────────────────────────── API: Аналитика ───────────────────────────

@app.route('/api/analytics')
def api_analytics():
    """Расширенная аналитика: топ моделей, KPI менеджеров, метрики."""
    # Средний чек
    avg_price = db.session.query(
        db.func.avg(Deal.price)
    ).filter(Deal.status == 'done').scalar() or 0

    # Конверсия (завершённые / все)
    total = Deal.query.count()
    done = Deal.query.filter_by(status='done').count()
    conversion = round(done / total * 100, 1) if total else 0

    # Топ 5 моделей
    top_models = db.session.query(
        Car.brand, Car.model, db.func.count(Deal.id).label('cnt')
    ).join(Deal, Deal.car_id == Car.id).filter(
        Deal.status == 'done'
    ).group_by(Car.brand, Car.model).order_by(db.desc('cnt')).limit(5).all()

    # KPI менеджеров
    kpi = db.session.query(
        Manager.name, db.func.count(Deal.id).label('cnt'),
        db.func.coalesce(db.func.sum(Deal.price), 0).label('revenue')
    ).join(Deal, Deal.manager_id == Manager.id).filter(
        Deal.status == 'done'
    ).group_by(Manager.id).order_by(db.desc('cnt')).all()

    return jsonify({
        'avg_price': int(avg_price),
        'conversion': conversion,
        'top_models': [
            {'brand': r.brand, 'model': r.model, 'count': r.cnt}
            for r in top_models
        ],
        'manager_kpi': [
            {'name': r.name, 'deals': r.cnt, 'revenue': int(r.revenue)}
            for r in kpi
        ]
    })


# ─────────────────────────── API: Активность ───────────────────────────

@app.route('/api/activity')
def api_activity():
    events = Activity.query.order_by(Activity.created_at.desc()).limit(30).all()
    return jsonify([e.to_dict() for e in events])


# ─────────────────────────── Утилиты ───────────────────────────

def _log(text: str, category: str, status: str):
    db.session.add(Activity(text=text, category=category, status=status))


# ─────────────────────────── Загрузка фото ───────────────────────────

from werkzeug.utils import secure_filename

UPLOAD_FOLDER = 'static/uploads/cars'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@app.route('/api/cars/<int:car_id>/image', methods=['POST'])
def upload_car_image(car_id):
    car = Car.query.get_or_404(car_id)
    if 'image' not in request.files:
        return jsonify({'error': 'No file'}), 400
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    filename = f"car_{car_id}_{secure_filename(file.filename)}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    car.image_path = f'/static/uploads/cars/{filename}'
    db.session.commit()
    return jsonify({'image_url': car.image_path})


# ─────────────────────────── Запуск ───────────────────────────

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        from sqlalchemy import inspect

        inspector = inspect(db.engine)
        if 'image_path' not in [c['name'] for c in inspector.get_columns('cars')]:
            with db.engine.connect() as conn:
                conn.execute(
                    db.text('ALTER TABLE cars ADD COLUMN image_path VARCHAR(255) DEFAULT "static/img/default-car.png"'))
                conn.commit()

        # Заполняем тестовыми данными если база пустая
        if not Manager.query.first():
            from seed import seed_data
            seed_data()

    app.run(debug=True, port=5000)

