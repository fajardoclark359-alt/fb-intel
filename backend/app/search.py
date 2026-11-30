from . import crud
from sqlalchemy.orm import Session


def search_posts(db: Session, user_id: int, params):
    return crud.get_posts(db, user_id, params)