
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date
from sqlalchemy import text
from db import get_engine


CHART_COLORS = [
    "#E99AB7",  # клубничный
    "#F7C8D8",  # нежно-розовый
    "#D8759B",  # насыщенный розовый
    "#E8B8C8",  # пудровый
    "#C65D86",  # ягодный
    "#B98291",  # винтажная роза
    "#63434F",  # какао
]
CHART_BG = "#FFFAFC"
CHART_TEXT = "#63434F"

st.markdown("""
<style>

/* Основная область */
.block-container {
    padding-top: 1.4rem;
    max-width: 1500px;
}

/* Фон бокового меню */
[data-testid="stSidebar"] {
    background: #E99AB7;
}

/* Ярко-розовый текст пунктов навигации */
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label p {
    color: #E60073 !important;
    font-weight: 600 !important;
}

/* Розовый цвет при наведении */
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label:hover p {
    color: #FF1493 !important;
}

/* Розовый цвет переключателей */
[data-testid="stSidebar"] [data-testid="stRadio"] input[type="radio"] {
    accent-color: #E60073 !important;
}

/* Заголовки страниц */
h1, h2, h3 {
    color: #493629;
}

/* Карточки показателей */
div[data-testid="stMetric"] {
    background: #FFFAFC;
    padding: 16px;
    border: 1px solid #F7C8D8;
    border-radius: 12px;
}

/* Заголовок и описания в боковом меню */
[data-testid="stSidebar"] h1 {
    color: #63434F !important;
}

/* Подписи под заголовком и внизу меню */
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #63434F !important;
}

</style>
""", unsafe_allow_html=True)

engine = get_engine()

def read_df(query, params=None):
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn, params=params or {})

def write_sale(cafe_id, employee_id, items, customer_id, payment):
    """Создаёт один заказ с одной или несколькими товарными позициями."""
    if not items:
        raise ValueError("В заказе должна быть хотя бы одна товарная позиция.")

    with engine.begin() as conn:
        order_id = conn.execute(text("""
            INSERT INTO operational.orders
                (cafe_id, customer_id, employee_id,
                 order_datetime, payment_method, order_status)
            VALUES (:c, :u, :e, NOW(), :p, 'Оплачен')
            RETURNING order_id
        """), {
            "c": cafe_id,
            "u": customer_id,
            "e": employee_id,
            "p": payment
        }).scalar_one()

        # Сохраняем каждую товарную позицию отдельно
        for item in items:
            product_id = int(item["product_id"])
            qty = int(item["quantity"])

            if qty < 1:
                raise ValueError(
                    "Количество каждого товара должно быть не меньше 1."
                )

            price = conn.execute(text("""
                SELECT sale_price
                FROM operational.products
                WHERE product_id = :p AND is_active = TRUE
            """), {"p": product_id}).scalar_one()

            conn.execute(text("""
                INSERT INTO operational.order_items
                    (order_id, product_id, quantity, unit_price)
                VALUES (:o, :p, :q, :price)
            """), {
                "o": order_id,
                "p": product_id,
                "q": qty,
                "price": price
            })

    return order_id

st.sidebar.title("☕ Coffee Analytics")
st.sidebar.caption("Информационно-аналитическая система сети кофеен")
page = st.sidebar.radio("Навигация", [
    "Главная", "Продажи", "Каталог", "Клиенты", "Склад",
    "Аналитические отчёты", "Конструктор запросов", "Данные БД"
])
st.sidebar.divider()


if page == "Главная":
    st.title("Панель управления сетью кофеен")
    st.caption("Операционные показатели и аналитика продаж")
    try:
        kpi = read_df("""
            SELECT COUNT(DISTINCT order_id) orders, COALESCE(SUM(revenue),0) revenue,
                   COALESCE(SUM(quantity),0) items
            FROM analytics.fact_sales
        """).iloc[0]
        a,b,c = st.columns(3)
        a.metric("Заказы", f"{int(kpi['orders']):,}".replace(","," "))
        b.metric("Выручка", f"{float(kpi['revenue']):,.0f} ₽".replace(","," "))
        c.metric("Продано единиц", f"{int(kpi['items']):,}".replace(","," "))
        trend = read_df("""
            SELECT d.calendar_date, SUM(f.revenue) revenue
            FROM analytics.fact_sales f JOIN analytics.dim_date d USING(date_key)
            GROUP BY d.calendar_date ORDER BY d.calendar_date
        """)
        if not trend.empty:
            fig = px.area(
            trend,
            x="calendar_date",
            y="revenue",
            title="Динамика выручки",
            labels={
                "calendar_date": "Дата",
                "revenue": "Выручка, ₽"
            },
            color_discrete_sequence=["#D8759B"])

        fig.update_traces(
            line_color="#D8759B",
            fillcolor="rgba(216, 117, 155, 0.20)"
        )   

        fig.update_layout(
            plot_bgcolor=CHART_BG,
            paper_bgcolor=CHART_BG,
            font=dict(color=CHART_TEXT),
            title_font=dict(color="#C65D86")
        )

        st.plotly_chart(fig, use_container_width=True)
        left,right = st.columns(2)
        top = read_df("""
            SELECT p.product_name, SUM(f.quantity) quantity
            FROM analytics.fact_sales f JOIN analytics.dim_product p USING(product_key)
            GROUP BY p.product_name ORDER BY quantity DESC LIMIT 8
        """)
        cafes = read_df("""
            SELECT c.cafe_name, SUM(f.revenue) revenue
            FROM analytics.fact_sales f JOIN analytics.dim_cafe c USING(cafe_key)
            GROUP BY c.cafe_name ORDER BY revenue DESC
        """)
        with left:
            fig = px.bar(
            top,
            x="product_name",
            y="quantity",
            title="Популярные товары",
            color_discrete_sequence=["#E99AB7"]
                )

            fig.update_layout(
                plot_bgcolor=CHART_BG,
                paper_bgcolor=CHART_BG,
                font=dict(color=CHART_TEXT),
                title_font=dict(color="#C65D86")
            )

            st.plotly_chart(fig, use_container_width=True)
        with right:
            fig = px.bar(
                cafes,
                x="cafe_name",
                y="revenue",
                title="Выручка по кофейням",
                color_discrete_sequence=["#C65D86"]
            )

            fig.update_layout(
                plot_bgcolor=CHART_BG,
                paper_bgcolor=CHART_BG,
                font=dict(color=CHART_TEXT),
                title_font=dict(color="#C65D86")
            )

            st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.warning("Аналитическая витрина пока не заполнена. Сначала выполните генерацию данных и ETL.")
        st.caption(str(e))

elif page == "Продажи":
    st.title("Продажи")
    cafes = read_df("SELECT cafe_id,cafe_name FROM operational.cafes WHERE is_active ORDER BY cafe_name")
    products = read_df("SELECT product_id,product_name,sale_price FROM operational.products WHERE is_active ORDER BY product_name")
    customers = read_df("SELECT customer_id,full_name FROM operational.customers ORDER BY full_name")
    employees = read_df("""
        SELECT employee_id,cafe_id,full_name,position
        FROM operational.employees WHERE is_active ORDER BY full_name
    """)
    st.subheader("Регистрация новой продажи")
    if cafes.empty or products.empty:
        st.info("Сначала загрузите демонстрационные данные.")
    else:
        # Кофейня вынесена за пределы формы, чтобы список продавцов
        # автоматически обновлялся при выборе другой точки.
        cafe = st.selectbox("Кофейня", cafes.itertuples(index=False),
                            format_func=lambda x: x.cafe_name, key="sale_cafe")
        cafe_employees = employees[employees["cafe_id"] == int(cafe.cafe_id)]
        if cafe_employees.empty:
            st.warning("Для выбранной кофейни нет активных сотрудников. Добавьте сотрудника перед регистрацией продажи.")
        else:
            employee_options = list(cafe_employees.itertuples(index=False))
            product_options = list(products.itertuples(index=False))

            employee = st.selectbox(
                "Продавец",
                employee_options,
                format_func=lambda x: f"{x.full_name} — {x.position}",
                key="sale_employee"
            )

            # Выбор нескольких товаров для одного заказа
            selected_products = st.multiselect(
                "Продукты в заказе",
                options=product_options,
                format_func=lambda x: f"{x.product_name} — {x.sale_price} ₽",
                key="sale_products",
                help="Можно выбрать несколько разных товаров для одного заказа."
            )

            quantities = {}

            if selected_products:
                st.caption("Укажите количество для каждой выбранной позиции:")

                qty_columns = st.columns(2)

                for index, product in enumerate(selected_products):
                    with qty_columns[index % 2]:
                        quantities[int(product.product_id)] = st.number_input(
                            f"Количество — {product.product_name}",
                            min_value=1,
                            max_value=100,
                            value=1,
                            step=1,
                            format="%d",
                            key=f"sale_qty_{int(product.product_id)}"
                        )

                # Предварительный расчёт заказа
                total_units = sum(
                    int(value) for value in quantities.values()
                )

                total_amount = sum(
                    float(product.sale_price)
                    * int(quantities[int(product.product_id)])
                    for product in selected_products
                )

                st.caption(
                    f"Позиций товаров: {len(selected_products)} · "
                    f"Всего единиц: {total_units} · "
                    f"Сумма: {total_amount:,.2f} ₽"
                )

                # Оформление заказа
                with st.form("sale_form"):
                    customer = st.selectbox(
                        "Клиент",
                        ["Гость"] + [
                            f"{r.customer_id}: {r.full_name}"
                            for r in customers.itertuples(index=False)
                        ]
                    )

                    payment = st.selectbox(
                        "Способ оплаты",
                        ["Карта", "Наличные", "Онлайн"]
                    )

                    ok = st.form_submit_button(
                        "Сохранить заказ",
                        type="primary"
                    )

                if ok:
                    customer_id = (
                        None if customer == "Гость"
                        else int(customer.split(":")[0])
                    )

                    items = [
                        {
                            "product_id": int(product.product_id),
                            "quantity": int(
                                quantities[int(product.product_id)]
                            )
                        }
                        for product in selected_products
                    ]

                    try:
                        order_id = write_sale(
                            int(cafe.cafe_id),
                            int(employee.employee_id),
                            items,
                            customer_id,
                            payment
                        )

                        st.success(
                            f"Заказ №{order_id} сохранён. "
                            f"Продавец: {employee.full_name}. "
                            f"Товарных позиций: {len(items)}, "
                            f"всего единиц: {total_units}. "
                            "Для обновления аналитической витрины выполните ETL."
                        )

                    except Exception as exc:
                        st.error(f"Не удалось сохранить заказ: {exc}")

            else:
                st.info(
                    "Выберите один или несколько товаров "
                    "и укажите их количество."
                )
    st.subheader("Последние продажи")
    st.dataframe(read_df("""
        SELECT o.order_id,o.order_datetime,c.cafe_name,e.full_name AS seller,
               p.product_name,oi.quantity,
               oi.quantity*oi.unit_price-oi.discount AS revenue
        FROM operational.orders o JOIN operational.cafes c USING(cafe_id)
        LEFT JOIN operational.employees e USING(employee_id)
        JOIN operational.order_items oi USING(order_id)
        JOIN operational.products p USING(product_id)
        ORDER BY o.order_datetime DESC LIMIT 50
    """), use_container_width=True, hide_index=True)

elif page == "Каталог":
    st.title("Каталог продукции")
    st.dataframe(read_df("""
        SELECT p.product_id,p.product_name,pc.category_name,p.size_label,p.sale_price,
               p.is_seasonal,p.is_active
        FROM operational.products p JOIN operational.product_categories pc USING(category_id)
        ORDER BY pc.category_name,p.product_name
    """), use_container_width=True, hide_index=True)

elif page == "Клиенты":
    st.title("Клиентская база")
    customers = read_df("""
        SELECT customer_id,full_name,loyalty_level,registration_date
        FROM operational.customers ORDER BY registration_date DESC
    """)
    st.metric("Зарегистрировано клиентов", len(customers))
    st.dataframe(customers, use_container_width=True, hide_index=True)

elif page == "Склад":
    st.title("Складской учёт")
    stock = read_df("""
        SELECT c.cafe_name,i.ingredient_name,i.unit,v.quantity_on_hand,i.min_stock,
          CASE WHEN v.quantity_on_hand < i.min_stock THEN 'Нужно пополнить' ELSE 'Норма' END status
        FROM operational.inventory v JOIN operational.cafes c USING(cafe_id)
        JOIN operational.ingredients i USING(ingredient_id)
        ORDER BY c.cafe_name,i.ingredient_name
    """)
    st.subheader("Остатки ингредиентов")
    st.dataframe(stock, use_container_width=True, hide_index=True)
    st.subheader("История списаний")
    writeoffs = read_df("""
        SELECT w.writeoff_datetime,c.cafe_name,i.ingredient_name,w.quantity,i.unit,w.reason
        FROM operational.writeoffs w JOIN operational.cafes c USING(cafe_id)
        JOIN operational.ingredients i USING(ingredient_id)
        ORDER BY w.writeoff_datetime DESC
    """)
    st.dataframe(writeoffs, use_container_width=True, hide_index=True)

elif page == "Аналитические отчёты":
    st.title("Аналитические отчёты")
    cafe_df = read_df("""
        SELECT c.cafe_name,SUM(f.revenue) revenue,COUNT(DISTINCT f.order_id) orders
        FROM analytics.fact_sales f JOIN analytics.dim_cafe c USING(cafe_key)
        GROUP BY c.cafe_name ORDER BY revenue DESC
    """)
    st.subheader("Сравнение кофеен")
    st.dataframe(cafe_df, use_container_width=True, hide_index=True)
    if not cafe_df.empty:
        fig = px.bar(
            cafe_df,
            x="cafe_name",
            y="revenue",
            title="Выручка по кофейням",
            color_discrete_sequence=["#D8759B"]
        )

        fig.update_layout(
            plot_bgcolor=CHART_BG,
            paper_bgcolor=CHART_BG,
            font=dict(color=CHART_TEXT),
            title_font=dict(color="#C65D86")
        )

        st.plotly_chart(fig, use_container_width=True)
    season = read_df("""
        SELECT d.season,p.product_name,SUM(f.quantity) quantity
        FROM analytics.fact_sales f JOIN analytics.dim_date d USING(date_key)
        JOIN analytics.dim_product p USING(product_key)
        GROUP BY d.season,p.product_name ORDER BY d.season,quantity DESC
    """)
    st.subheader("Сезонный спрос")

    if not season.empty:

        # Яркая палитра Pink Café
        season_colors = [
            "#E60073",  # фуксия
            "#C2185B",  # малина
            "#9B5DE5",  # орхидея
            "#F15BB5",  # яркий розовый
            "#FF7F50",  # коралл
            "#7B2CBF",  # фиолетовый
            "#E76F51",  # персик
            "#A44A75",  # ягодный
        ]

        # Единый порядок товаров для стабильного распределения цветов
        product_order = sorted(
            season["product_name"].dropna().unique()
        )

        fig = px.bar(
            season,
            x="season",
            y="quantity",
            color="product_name",
            barmode="group",
            title="Сезонный спрос на продукцию",
            color_discrete_sequence=season_colors,
            category_orders={
                "product_name": product_order
            },
            labels={
                "season": "Сезон",
                "quantity": "Количество продаж",
                "product_name": "Продукция"
            }
        )

        fig.update_layout(
            plot_bgcolor="#FFFAFC",
            paper_bgcolor="#FFFAFC",
            font=dict(
                color="#63434F",
                size=12
            ),
            title_font=dict(
                color="#C65D86",
                size=20
            ),
            legend_title_text="Продукция",
            xaxis_title="Сезон",
            yaxis_title="Количество проданных единиц",
            bargap=0.20,
            legend=dict(
                bgcolor="#FFFAFC"
            )
        )

        fig.update_traces(
            marker_line_color="#FFFFFF",
            marker_line_width=0.8
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            season,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Данные о сезонном спросе пока отсутствуют.")
    segments = read_df("""
        SELECT c.loyalty_level,COUNT(DISTINCT f.order_id) orders,SUM(f.revenue) revenue
        FROM analytics.fact_sales f JOIN analytics.dim_customer c USING(customer_key)
        GROUP BY c.loyalty_level ORDER BY revenue DESC
    """)
    st.subheader("Клиентские сегменты")
    st.dataframe(segments, use_container_width=True, hide_index=True)

elif page == "Конструктор запросов":
    st.title("Графический конструктор аналитических запросов")
    st.write("Выберите показатель, группировку и фильтры. Система сформирует SQL-запрос и покажет результат без ручного написания SQL.")
    cafes = read_df("SELECT cafe_key,cafe_name FROM analytics.dim_cafe ORDER BY cafe_name")
    products = read_df("SELECT product_key,product_name FROM analytics.dim_product ORDER BY product_name")
    date_bounds = read_df("SELECT MIN(calendar_date) min_date, MAX(calendar_date) max_date FROM analytics.dim_date").iloc[0]
    if pd.isna(date_bounds.min_date):
        st.warning("Витрина пуста. Сначала создайте тестовые данные и выполните ETL.")
    else:
        with st.form("query_builder"):
            c1,c2 = st.columns(2)
            metric_label = c1.selectbox("Показатель", [
                "Выручка", "Количество проданных единиц", "Количество заказов", "Средний чек"])
            group_label = c2.selectbox("Группировать по", [
                "Без группировки", "Кофейня", "Продукт", "Категория", "Месяц", "Сезон"])
            d1,d2 = st.columns(2)
            start_date = d1.date_input("Дата начала", value=date_bounds.min_date,
                min_value=date_bounds.min_date, max_value=date_bounds.max_date)
            end_date = d2.date_input("Дата окончания", value=date_bounds.max_date,
                min_value=date_bounds.min_date, max_value=date_bounds.max_date)
            cafe_options = ["Все кофейни"] + cafes["cafe_name"].tolist()
            cafe_filter = st.selectbox("Фильтр по кофейне", cafe_options)
            product_options = ["Вся продукция"] + products["product_name"].tolist()
            product_filter = st.selectbox("Фильтр по продукту", product_options)
            chart_label = st.selectbox("Представление результата", ["Таблица", "Столбчатая диаграмма", "Линейный график"])
            submitted = st.form_submit_button("Сформировать запрос", type="primary")

        if submitted:
            if start_date > end_date:
                st.error("Дата начала не может быть позже даты окончания.")
            else:
                metric_sql = {
                    "Выручка": "SUM(f.revenue)",
                    "Количество проданных единиц": "SUM(f.quantity)",
                    "Количество заказов": "COUNT(DISTINCT f.order_id)",
                    "Средний чек": "SUM(f.revenue) / NULLIF(COUNT(DISTINCT f.order_id),0)"
                }
                group_sql = {
                    "Без группировки": (None, None),
                    "Кофейня": ("c.cafe_name", "Кофейня"),
                    "Продукт": ("p.product_name", "Продукт"),
                    "Категория": ("p.category_name", "Категория"),
                    "Месяц": ("TO_CHAR(d.calendar_date, 'YYYY-MM')", "Месяц"),
                    "Сезон": ("d.season", "Сезон")
                }
                g_expr, g_alias = group_sql[group_label]
                select_group = f", {g_expr} AS group_name" if g_expr else ""
                group_clause = f" GROUP BY {g_expr} ORDER BY value DESC" if g_expr else ""
                sql = f"""
                    SELECT {g_expr + ' AS group_name, ' if g_expr else ''}
                           {metric_sql[metric_label]} AS value
                    FROM analytics.fact_sales f
                    JOIN analytics.dim_date d USING(date_key)
                    JOIN analytics.dim_cafe c USING(cafe_key)
                    JOIN analytics.dim_product p USING(product_key)
                    WHERE d.calendar_date BETWEEN :start_date AND :end_date
                    {"AND c.cafe_name = :cafe_name" if cafe_filter != "Все кофейни" else ""}
                    {"AND p.product_name = :product_name" if product_filter != "Вся продукция" else ""}
                    {group_clause}
                """
                params = {"start_date": start_date, "end_date": end_date}
                if cafe_filter != "Все кофейни": params["cafe_name"] = cafe_filter
                if product_filter != "Вся продукция": params["product_name"] = product_filter
                result = read_df(sql, params)
                st.subheader("Результат")
                st.caption(f"Показатель: {metric_label} · Группировка: {group_label}")
                st.dataframe(result, use_container_width=True, hide_index=True)
                if not result.empty and g_expr and chart_label != "Таблица":
                    if chart_label == "Столбчатая диаграмма":
                        fig = px.bar(
                            result,
                            x="group_name",
                            y="value",
                            title=metric_label,
                            color_discrete_sequence=["#E99AB7"]
                        )

                    else:
                        fig = px.line(
                            result,
                            x="group_name",
                            y="value",
                            markers=True,
                            title=metric_label,
                            color_discrete_sequence=["#D8759B"]
                        )

                        fig.update_traces(
                            line=dict(width=3),
                            marker=dict(size=9, color="#C65D86")
                        )

                    fig.update_layout(
                        plot_bgcolor=CHART_BG,
                        paper_bgcolor=CHART_BG,
                        font=dict(color=CHART_TEXT),
                        title_font=dict(color="#C65D86")
                    )

                    st.plotly_chart(fig, use_container_width=True)
                elif result.empty:
                    st.info("По выбранным условиям данные не найдены.")
                st.download_button("Скачать результат CSV",
                    result.to_csv(index=False).encode("utf-8-sig"),
                    file_name="coffee_query_result.csv", mime="text/csv")
                with st.expander("Показать сформированный SQL-запрос"):
                    st.code(sql, language="sql")
                    st.caption("Пользовательские значения передаются отдельно как параметры SQLAlchemy; названия полей выбираются только из заранее заданного списка.")

elif page == "Данные БД":
    st.title("Просмотр данных базы")
    tables = {
        "Кофейни": "SELECT * FROM operational.cafes ORDER BY cafe_id",
        "Заказы": "SELECT * FROM operational.orders ORDER BY order_datetime DESC LIMIT 200",
        "Позиции заказов": "SELECT * FROM operational.order_items ORDER BY order_item_id DESC LIMIT 200",
        "Клиенты": "SELECT * FROM operational.customers ORDER BY customer_id",
        "Продукция": "SELECT * FROM operational.products ORDER BY product_id",
        "Ингредиенты": "SELECT * FROM operational.ingredients ORDER BY ingredient_id",
        "Аналитические факты": "SELECT * FROM analytics.fact_sales ORDER BY sales_key DESC LIMIT 200"
    }
    selected = st.selectbox("Выберите таблицу", list(tables))
    df = read_df(tables[selected])
    st.caption(f"Строк показано: {len(df)}")
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button("Экспортировать CSV", df.to_csv(index=False).encode("utf-8-sig"),
        file_name="database_table.csv", mime="text/csv")
