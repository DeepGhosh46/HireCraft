from sqlalchemy import Column, Integer, String, ForeignKey, Text
from database import Base,engine
class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True)
    email=Column(String(255),unique=True,nullable=False)
    password=Column(String(255),nullable=False)

class Reports(Base):
    __tablename__="reports"
    id=Column(Integer,primary_key=True)
    userid=Column(Integer,ForeignKey("users.id"),nullable=False)
    resume_text=Column(Text)
    result=Column(Text)

Base.metadata.create_all(bind=engine)
    