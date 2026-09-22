import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv() 

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "15432")
DB_NAME = os.getenv("DB_NAME", "fabops")
DB_USER = os.getenv("DB_USER", "fabops")
DB_PASSWORD = os.getenv("DB_PASSWORD", "fabops_dev_password")


DATABASE_URL = (
    "postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)


engine = create_engine(
    DATABASE_URL,
    echo=False,
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)
'''
$env:DB_HOST="127.0.0.1"
$env:DB_PORT="15432"
$env:DB_NAME="fabops"
$env:DB_USER="fabops"
$env:DB_PASSWORD="fabops_dev_password"
'''