import os

from sqlalchemy import create_engine

from shop_api.database import Base

if __name__ == "__main__":
    Base.metadata.create_all(bind=create_engine(os.environ["DATABASE_URL"]))
