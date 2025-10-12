from sqlalchemy.orm import Session
from app.models.filter import Filter
from app.schemas.filter import FilterCreate

def create_filter(db: Session, filter: FilterCreate):
    db_filter = Filter(name=filter.name, description=filter.description)
    db.add(db_filter)
    db.commit()
    db.refresh(db_filter)
    return db_filter

def get_filters(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Filter).offset(skip).limit(limit).all()

def get_filter_by_name(db: Session, name: str):
    return db.query(Filter).filter(Filter.name == name).first()
