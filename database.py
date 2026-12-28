from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker,declarative_base
import os
from dotenv import load_dotenv
load_dotenv()
url=os.getenv("DATABASE_URL")
DATABASE_URL =url
if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing! Check your .env file path and variable name.")
engine=create_engine(DATABASE_URL,pool_pre_ping=True,
                     connect_args={
                         "ssl":{
                             "ssl":True
                         }
                     })
SessionLocal=sessionmaker(bind=engine)
Base=declarative_base()
