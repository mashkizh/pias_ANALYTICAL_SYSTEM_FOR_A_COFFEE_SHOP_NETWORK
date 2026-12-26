import os
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

def get_engine():
    user = os.getenv("DB_USER", "coffee_user")
    password = os.getenv("DB_PASSWORD", "coffee_pass")
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "coffee_ias")
    return create_engine(
        f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}",
        pool_pre_ping=True
    )
