
import pandas as pd
from sqlalchemy import text
from db import get_engine

engine = get_engine()

def main():
    with engine.begin() as conn:
        # Измерения кофеен и продукции
        cafes = pd.read_sql("""
            SELECT cafe_id, cafe_name, city FROM operational.cafes
        """, conn)
        for _, r in cafes.iterrows():
            conn.execute(text("""
                INSERT INTO analytics.dim_cafe(source_cafe_id,cafe_name,city)
                VALUES (:id,:name,:city)
                ON CONFLICT(source_cafe_id) DO UPDATE SET cafe_name=EXCLUDED.cafe_name, city=EXCLUDED.city
            """), {"id":int(r.cafe_id),"name":r.cafe_name,"city":r.city})

        products = pd.read_sql("""
            SELECT p.product_id,p.product_name,p.sale_price,p.is_seasonal,pc.category_name
            FROM operational.products p JOIN operational.product_categories pc USING(category_id)
        """, conn)
        for _, r in products.iterrows():
            conn.execute(text("""
                INSERT INTO analytics.dim_product(source_product_id,product_name,category_name,sale_price,is_seasonal)
                VALUES (:id,:name,:cat,:price,:seasonal)
                ON CONFLICT(source_product_id) DO UPDATE SET product_name=EXCLUDED.product_name,
                  category_name=EXCLUDED.category_name,sale_price=EXCLUDED.sale_price,is_seasonal=EXCLUDED.is_seasonal
            """), {"id":int(r.product_id),"name":r.product_name,"cat":r.category_name,
                   "price":r.sale_price,"seasonal":bool(r.is_seasonal)})

        customers = pd.read_sql("""
            SELECT customer_id, loyalty_level FROM operational.customers
        """, conn)
        conn.execute(text("""
            INSERT INTO analytics.dim_customer(source_customer_id,loyalty_level,customer_type)
            SELECT NULL,'Без регистрации','Гость'
            WHERE NOT EXISTS (SELECT 1 FROM analytics.dim_customer WHERE source_customer_id IS NULL)
        """))
        for _, r in customers.iterrows():
            conn.execute(text("""
                INSERT INTO analytics.dim_customer(source_customer_id,loyalty_level,customer_type)
                VALUES (:id,:level,'Участник программы')
                ON CONFLICT(source_customer_id) DO UPDATE SET loyalty_level=EXCLUDED.loyalty_level
            """), {"id":int(r.customer_id),"level":r.loyalty_level})

        # Дата факта берётся из времени продажи; ключ даты имеет формат YYYYMMDD
        sales = pd.read_sql("""
            SELECT oi.order_item_id, o.order_id, o.order_datetime::date AS sale_date,
                   o.cafe_id, o.customer_id, oi.product_id, oi.quantity,
                   (oi.quantity * oi.unit_price - oi.discount) AS revenue,
                   oi.discount
            FROM operational.order_items oi
            JOIN operational.orders o USING(order_id)
            WHERE o.order_status='Оплачен'
        """, conn)
        for d in sorted(set(sales["sale_date"].tolist())):
            key = int(d.strftime("%Y%m%d"))
            month = d.month
            season = "Зима" if month in (12,1,2) else "Весна" if month in (3,4,5) else "Лето" if month in (6,7,8) else "Осень"
            conn.execute(text("""
                INSERT INTO analytics.dim_date(date_key,calendar_date,day_num,month_num,month_name,quarter_num,year_num,season)
                VALUES (:k,:d,:day,:m,:mn,:q,:y,:s)
                ON CONFLICT(date_key) DO NOTHING
            """), {"k":key,"d":d,"day":d.day,"m":month,"mn":d.strftime("%B"),
                   "q":(month-1)//3+1,"y":d.year,"s":season})

        # Гость получает отдельную строку измерения с source_customer_id IS NULL
        guest_key = conn.execute(text("""
            SELECT customer_key FROM analytics.dim_customer WHERE source_customer_id IS NULL LIMIT 1
        """)).scalar_one()
        for _, r in sales.iterrows():
            d = r.sale_date
            date_key = int(d.strftime("%Y%m%d"))
            cafe_key = conn.execute(text("SELECT cafe_key FROM analytics.dim_cafe WHERE source_cafe_id=:x"),
                                    {"x":int(r.cafe_id)}).scalar_one()
            product_key = conn.execute(text("SELECT product_key FROM analytics.dim_product WHERE source_product_id=:x"),
                                       {"x":int(r.product_id)}).scalar_one()
            customer_key = guest_key if pd.isna(r.customer_id) else conn.execute(
                text("SELECT customer_key FROM analytics.dim_customer WHERE source_customer_id=:x"),
                {"x":int(r.customer_id)}).scalar_one()
            conn.execute(text("""
                INSERT INTO analytics.fact_sales(source_order_item_id,date_key,cafe_key,product_key,customer_key,
                    quantity,revenue,discount,order_id)
                VALUES (:src,:date,:cafe,:product,:customer,:qty,:revenue,:discount,:order)
                ON CONFLICT(source_order_item_id) DO UPDATE SET quantity=EXCLUDED.quantity,
                    revenue=EXCLUDED.revenue,discount=EXCLUDED.discount
            """), {"src":int(r.order_item_id),"date":date_key,"cafe":cafe_key,"product":product_key,
                   "customer":customer_key,"qty":int(r.quantity),"revenue":float(r.revenue),
                   "discount":float(r.discount),"order":int(r.order_id)})
    print(f"ETL завершён. Обработано строк продаж: {len(sales)}.")

if __name__ == "__main__":
    main()
