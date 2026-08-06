from pymongo import MongoClient

from app.config import settings


class MongoDB:
    """
    MongoDB connection manager.
    """

    def __init__(self):
        self.client = MongoClient(settings.MONGODB_URI)
        self.database = self.client[settings.DATABASE_NAME]

    def get_database(self):
        return self.database

    


mongodb = MongoDB()
db = mongodb.get_database()
research_collection = db["research_history"]