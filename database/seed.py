"""
Заполнение базы демонстрационными данными
"""

from database import db, Car, Client, Manager, Deal, Activity
from datetime import datetime, timedelta
import random


def seed_data():
    print("⏳ Заполняем базу тестовыми данными...")

    # Менеджеры
    managers = [
        Manager(name='Кофанов Даниил',  email='Kofanov@sellcars.ru',  phone='+7 916 100-11-22'),
        Manager(name='Сиразетдинов Камиль',  email='sidorov@sellcars.ru', phone='+7 916 200-33-44'),
        Manager(name='Петров Николай',  email='petrov@sellcars.ru',  phone='+7 916 300-55-66'),
    ]
    db.session.add_all(managers)
    db.session.flush()

    # Автомобили
    cars_data = [
        dict(brand='Toyota',  model='Camry',    year=2024, color='Белый',    fuel='Бензин', transmission='AT',  engine='2.5L', mileage=0,   price=3_450_000, vin='JT2BF22K5W0123456', status='available', image_path='/static/img/cars/camry.jpg'),
        dict(brand='Toyota',  model='RAV4',     year=2024, color='Красный',  fuel='Бензин', transmission='AT',  engine='2.0L', mileage=0,   price=4_120_000, vin='JTMRJREV0D0234567', status='sold'),
        dict(brand='Toyota',  model='Corolla',  year=2023, color='Серый',    fuel='Бензин', transmission='AT',  engine='1.8L', mileage=0,   price=2_780_000, vin='JT2BF22K5W0345678', status='available'),
        dict(brand='Kia',     model='Sportage', year=2024, color='Серый',    fuel='Бензин', transmission='MT',  engine='2.0L', mileage=0,   price=2_890_000, vin='KNDJT2A25D0456789', status='available'),
        dict(brand='Kia',     model='Seltos',   year=2024, color='Синий',    fuel='Бензин', transmission='DCT', engine='1.6T', mileage=0,   price=2_340_000, vin='KNDJT2A25D0567890', status='order'),
        dict(brand='Hyundai', model='Tucson',   year=2023, color='Синий',    fuel='Бензин', transmission='DCT', engine='1.6T', mileage=0,   price=2_640_000, vin='KM8J3CA46N0678901', status='available'),
        dict(brand='Hyundai', model='Elantra',  year=2024, color='Белый',    fuel='Бензин', transmission='AT',  engine='1.6L', mileage=0,   price=2_110_000, vin='KM8J3CA46N0789012', status='available'),
        dict(brand='BMW',     model='520d',     year=2023, color='Чёрный',   fuel='Дизель', transmission='AT',  engine='2.0D', mileage=0,   price=6_200_000, vin='WBA5E51060A890123', status='available'),
        dict(brand='Mazda',   model='CX-5',     year=2024, color='Серебро',  fuel='Бензин', transmission='AT',  engine='2.5L', mileage=0,   price=3_750_000, vin='JM3KE4CY0F0901234', status='available'),
        dict(brand='Mazda',   model='3',        year=2023, color='Красный',  fuel='Бензин', transmission='AT',  engine='2.0L', mileage=800, price=2_490_000, vin='JM3BL1UF2F1012345', status='order'),
    ]
    cars = [Car(**d) for d in cars_data]
    db.session.add_all(cars)
    db.session.flush()

    # Клиенты
    clients_data = [
        dict(name='Сиразетдинов Камиль Русланович',  phone='+7 916 234-56-78', email='petrovama@email.ru',  vip=True),
        dict(name='Кофанов Данил Вячеславович',     phone='+7 903 111-22-33', email='kozlovvv@email.ru',   vip=False),
        dict(name='Николаев Пётр Сергеевич',      phone='+7 925 444-55-66', email='nikolaevps@email.ru', vip=False),
        dict(name='Смирнова Ольга Юрьевна',       phone='+7 967 777-88-99', email='smirnovaoy@email.ru', vip=False),
        dict(name='Фёдоров Иван Тимофеевич',      phone='+7 916 999-00-11', email='fedorovit@email.ru',  vip=False),
        dict(name='Кузнецова Анна Павловна',      phone='+7 903 222-33-44', email='kuznetsovaap@email.ru',vip=True),
    ]
    clients = [Client(**d) for d in clients_data]
    db.session.add_all(clients)
    db.session.flush()

    # Сделки
    now = datetime.utcnow()

    deals_data = [
        dict(car=cars[0],  client=clients[0], manager=managers[0], price=3_450_000, status='done',       comment='',                    days_ago=1),
        dict(car=cars[3],  client=clients[1], manager=managers[1], price=2_890_000, status='processing', comment='Ожидает одобрения',   days_ago=2),
        dict(car=cars[5],  client=clients[2], manager=managers[0], price=2_640_000, status='waiting',    comment='Нет документов',      days_ago=3),
        dict(car=cars[7],  client=clients[3], manager=managers[2], price=6_200_000, status='cancelled',  comment='Клиент отказался',    days_ago=4),
        dict(car=cars[1],  client=clients[4], manager=managers[1], price=4_120_000, status='done',       comment='',                    days_ago=5),
        dict(car=cars[8],  client=clients[5], manager=managers[0], price=3_750_000, status='done',       comment='',                    days_ago=10),
        dict(car=cars[2],  client=clients[0], manager=managers[0], price=2_780_000, status='done',       comment='',                    days_ago=20),
        dict(car=cars[6],  client=clients[2], manager=managers[2], price=2_110_000, status='done',       comment='',                    days_ago=35),
    ]

    for dd in deals_data:
        deal = Deal(
            car_id=dd['car'].id,
            client_id=dd['client'].id,
            manager_id=dd['manager'].id,
            price=dd['price'],
            status=dd['status'],
            comment=dd['comment'],
            created_at=now - timedelta(days=dd['days_ago'])
        )
        db.session.add(deal)

    # Лента активности
    events = [
        Activity(text='Сделка #1047 завершена — Toyota Camry · Сиразетдинов К.Р.',        category='deal',   status='done',       created_at=now - timedelta(hours=2)),
        Activity(text='Новый клиент: Кофанов Даниил Вячеславович',                      category='client', status='new',        created_at=now - timedelta(hours=8)),
        Activity(text='Сделка #1045 ожидает документов — Hyundai Tucson',            category='deal',   status='waiting',    created_at=now - timedelta(hours=22)),
        Activity(text='Сделка #1044 отменена — BMW 520d · Смирнова О.Ю.',            category='deal',   status='cancelled',  created_at=now - timedelta(days=4)),
        Activity(text='Добавлен автомобиль в каталог — Toyota RAV4 2024',            category='car',    status='available',  created_at=now - timedelta(days=5)),
        Activity(text='Сделка #1043 завершена — Toyota RAV4 · Фёдоров И.Т.',        category='deal',   status='done',       created_at=now - timedelta(days=5)),
        Activity(text='Добавлен автомобиль в каталог — Mazda CX-5 2024',             category='car',    status='available',  created_at=now - timedelta(days=8)),
    ]
    db.session.add_all(events)

    db.session.commit()

