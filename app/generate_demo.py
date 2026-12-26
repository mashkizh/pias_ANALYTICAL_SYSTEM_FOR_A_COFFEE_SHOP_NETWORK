"""Создание демонстрационного набора данных: справочники и 700 заказов."""
import random
from datetime import date, datetime, timedelta
from decimal import Decimal
from sqlalchemy import text
from db import get_engine

random.seed(42)
engine = get_engine()

cafes = [
    ("Кофейня Центр", "Москва", "ул. Центральная, 10"),
    ("Кофейня Парк", "Москва", "пр-т Парковый, 5"),
    ("Кофейня Вокзал", "Тверь", "пл. Вокзальная, 2"),
    ("Кофейня Университет", "Тверь", "ул. Студенческая, 14"),
]
categories = ["Кофе", "Чай", "Холодные напитки", "Выпечка", "Десерты"]
products = [
    ("Эспрессо", "Кофе", "S", 150, False),
    ("Американо", "Кофе", "M", 190, False),
    ("Капучино", "Кофе", "M", 260, False),
    ("Латте", "Кофе", "M", 290, False),
    ("Раф тыквенный", "Кофе", "M", 350, True),
    ("Матча латте", "Чай", "M", 320, False),
    ("Чай ягодный", "Чай", "M", 240, False),
    ("Лимонад клубничный", "Холодные напитки", "M", 280, True),
    ("Айс-латте", "Холодные напитки", "M", 300, False),
    ("Круассан", "Выпечка", "1 шт.", 180, False),
    ("Чизкейк", "Десерты", "1 порция", 320, False),
]
ingredients = [
    ("Кофейное зерно", "г", 1500),
    ("Молоко", "мл", 5000),
    ("Сироп тыквенный", "мл", 500),
    ("Чай ягодный", "г", 300),
    ("Клубничное пюре", "мл", 500),
    ("Лёд", "г", 1000),
    ("Мука", "г", 2000),
    ("Сливочный сыр", "г", 1000),
    ("Матча", "г", 200),
]
suppliers = [("КофеТрейд", "Москва"), ("ФудСнаб", "Тверь"), ("МолокоОпт", "Москва")]
first_names = ["Анна","Мария","Иван","Алексей","Елена","Дмитрий","Ольга","Павел","Ирина","Сергей"]
last_names = ["Иванова","Петров","Сидорова","Смирнов","Кузнецова","Попов","Васильева","Соколов"]

with engine.begin() as c:
    # Демонстрационный повторный запуск не дублирует записи
    c.execute(text("""TRUNCATE analytics.fact_sales, analytics.dim_date, analytics.dim_cafe,
        analytics.dim_product, analytics.dim_customer RESTART IDENTITY CASCADE"""))
    c.execute(text("""TRUNCATE operational.writeoffs, operational.purchase_items, operational.purchases,
        operational.inventory_movements, operational.inventory, operational.order_items,
        operational.orders, operational.product_recipes, operational.products,
        operational.product_categories, operational.ingredients, operational.suppliers,
        operational.employees, operational.customers, operational.cafes RESTART IDENTITY CASCADE"""))

    for x in cafes:
        c.execute(text("INSERT INTO operational.cafes(cafe_name,city,address,opening_date) VALUES (:a,:b,:c,:d)"),
                  {"a":x[0],"b":x[1],"c":x[2],"d":date(2022,1,1)})
    for x in categories:
        c.execute(text("INSERT INTO operational.product_categories(category_name) VALUES (:x)"), {"x":x})
    for x in products:
        c.execute(text("""INSERT INTO operational.products(category_id,product_name,size_label,sale_price,is_seasonal)
            SELECT category_id,:n,:s,:p,:z FROM operational.product_categories WHERE category_name=:cat"""),
            {"n":x[0],"cat":x[1],"s":x[2],"p":x[3],"z":x[4]})
    for x in ingredients:
        c.execute(text("INSERT INTO operational.ingredients(ingredient_name,unit,min_stock) VALUES (:a,:b,:c)"),
                  {"a":x[0],"b":x[1],"c":x[2]})
    for x in suppliers:
        c.execute(text("INSERT INTO operational.suppliers(supplier_name,city) VALUES (:a,:b)"), {"a":x[0],"b":x[1]})
    for cafe_id in range(1,5):
        for i in range(3):
            c.execute(text("""INSERT INTO operational.employees(cafe_id,full_name,position,hire_date)
                VALUES (:c,:n,'Бариста',:d)"""),
                {"c":cafe_id,"n":random.choice(first_names)+" "+random.choice(last_names),
                 "d":date(2023,1,1)+timedelta(days=random.randint(0,800))})
    for i in range(120):
        name = random.choice(first_names)+" "+random.choice(last_names)
        c.execute(text("""INSERT INTO operational.customers(full_name,email,phone,birth_date,registration_date,loyalty_level)
            VALUES (:n,:e,:p,:b,:r,:l)"""),
            {"n":name,"e":f"customer{i}@example.test","p":f"+7999{i:07d}",
             "b":date(1980,1,1)+timedelta(days=random.randint(0,14000)),
             "r":date(2024,1,1)+timedelta(days=random.randint(0,700)),
             "l":random.choice(["Стандарт","Серебро","Золото"])})
    # Рецептуры: только для демонстрации связи продукции с ингредиентами
    recipe_map = {
        1:{1:18},2:{1:18},3:{1:18,2:150},4:{1:18,2:200},5:{1:18,2:180,3:20},
        6:{2:180,9:3},7:{4:8},8:{5:40,6:100},9:{1:18,2:150,6:100},
        10:{7:100},11:{8:120}
    }
    for pid, rec in recipe_map.items():
        for iid, qty in rec.items():
            c.execute(text("""INSERT INTO operational.product_recipes(product_id,ingredient_id,quantity_required)
                VALUES (:p,:i,:q)"""), {"p":pid,"i":iid,"q":qty})
    # Остатки и начальные движения
    for cafe_id in range(1,5):
        for iid, ing in enumerate(ingredients, start=1):
            qty = random.randint(20,100)*100
            c.execute(text("""INSERT INTO operational.inventory(cafe_id,ingredient_id,quantity_on_hand)
                VALUES (:c,:i,:q)"""), {"c":cafe_id,"i":iid,"q":qty})
            c.execute(text("""INSERT INTO operational.inventory_movements(cafe_id,ingredient_id,movement_datetime,
                movement_type,quantity,comment) VALUES (:c,:i,NOW(),'Приход',:q,'Начальный остаток')"""),
                {"c":cafe_id,"i":iid,"q":qty})

    # 700 заказов за год; часть заказов анонимная, часть привязана к программе лояльности
    start = datetime.now() - timedelta(days=365)
    for n in range(700):
        cafe_id = random.randint(1,4)
        customer_id = random.choice([None] + list(range(1,121)))
        employee_id = random.choice(list(range((cafe_id-1)*3+1, cafe_id*3+1)))
        dt = start + timedelta(minutes=random.randint(0,525600))
        order_id = c.execute(text("""INSERT INTO operational.orders(cafe_id,customer_id,employee_id,order_datetime,
            order_channel,payment_method,order_status) VALUES (:c,:u,:e,:d,:ch,:pm,'Оплачен') RETURNING order_id"""),
            {"c":cafe_id,"u":customer_id,"e":employee_id,"d":dt,
             "ch":random.choice(["Касса","Мобильное приложение","Самообслуживание"]),
             "pm":random.choice(["Карта","Наличные","Онлайн"])}).scalar_one()
        for _ in range(random.randint(1,3)):
            product_id = random.randint(1,len(products))
            quantity = random.randint(1,2)
            price = products[product_id-1][3]
            discount = random.choice([0,0,0,10,20])
            c.execute(text("""INSERT INTO operational.order_items(order_id,product_id,quantity,unit_price,discount)
                VALUES (:o,:p,:q,:pr,:di)"""),
                {"o":order_id,"p":product_id,"q":quantity,"pr":price,"di":discount})
    # Закупки и списания для складской аналитики
    for _ in range(35):
        cafe_id = random.randint(1,4)
        supplier_id = random.randint(1,3)
        pdate = date.today()-timedelta(days=random.randint(0,180))
        purchase_id = c.execute(text("""INSERT INTO operational.purchases(cafe_id,supplier_id,purchase_date)
            VALUES (:c,:s,:d) RETURNING purchase_id"""),
            {"c":cafe_id,"s":supplier_id,"d":pdate}).scalar_one()
        iid = random.randint(1,len(ingredients))
        c.execute(text("""INSERT INTO operational.purchase_items(purchase_id,ingredient_id,quantity,unit_cost)
            VALUES (:p,:i,:q,:cost)"""),
            {"p":purchase_id,"i":iid,"q":random.randint(5,40)*100,"cost":random.randint(20,250)})
    for _ in range(50):
        c.execute(text("""INSERT INTO operational.writeoffs(cafe_id,ingredient_id,writeoff_datetime,quantity,reason)
            VALUES (:c,:i,:d,:q,:r)"""),
            {"c":random.randint(1,4),"i":random.randint(1,len(ingredients)),
             "d":datetime.now()-timedelta(days=random.randint(0,180)),
             "q":random.randint(1,15)*10,"r":random.choice(["Истёк срок годности","Повреждение","Технологические потери"])})
print("Демонстрационные данные созданы: 4 кофейни, 120 клиентов, 700 заказов и связанные справочники.")
