# data/models.py
from pymongo import MongoClient
from config.config import config
from utils.logger import setup_logger
logger = setup_logger('MongoDB')

class MongoDB:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MongoDB, cls).__new__(cls)
            cls._instance.connect()
        return cls._instance

    def connect(self):
        host = config.get('mongodb', 'host')
        port = config.getint('mongodb', 'port')
        db_name = config.get('mongodb', 'db_name')
        try:
            self.client = MongoClient(
                host,
                port,
                serverSelectionTimeoutMS=60000
            )
            self.client.server_info()  # 测试连接
            self.db = self.client[db_name]
            logger.info("MongoDB connected successfully")
        except Exception as e:
            logger.error(f"MongoDB connection error: {e}")
            raise

    def get_db(self):
        return self.db

db = MongoDB().db