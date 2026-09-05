'''创建数据库表脚本文件'''
from backend.app.database import engine
from backend.app.models import Base


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")


if __name__ == "__main__":
    main()