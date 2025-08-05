# data/db_operator.py
from data.db.db_connect import db
from data.db.db_json_encoder import UniversalJSONEncoder
mongoJSONEncoder = UniversalJSONEncoder(indent=2)

from utils.logger import setup_logger
logger = setup_logger('MongoDB_Operator')


class DBOperator:
    def __init__(self, collection_name):
        self.collection = db[collection_name]

    def insert_one(self, document):
        try:
            result = self.collection.insert_one(document)
            logger.debug(f"Inserted document id: {result.inserted_id}")
            return result
        except Exception as e:
            logger.error(f"Error inserting document: {e}")
            return None

    def find_one(self, query, projection=None):
        try:
            data = self.collection.find_one(query, projection)
            return mongoJSONEncoder.encode(data)
        except Exception as e:
            logger.error(f"Error finding document: {e}")
            return None

    def find(self, query=None, sort=None, limit=0, projection=None):
        if query is None:
            query = {}
        try:
            cursor = self.collection.find(query, projection)
            if sort:
                cursor = cursor.sort(sort)
            if limit:
                cursor = cursor.limit(limit)
            return mongoJSONEncoder.encode(list(cursor))
        except Exception as e:
            logger.error(f"Error finding documents: {e}")
            return []

    def update_one(self, query, update_data, upsert=False):
        try:
            return self.collection.update_one(query, {'$set': update_data}, upsert=upsert)
        except Exception as e:
            logger.error(f"Error updating document: {e}")
            return None

    def delete_one(self, query):
        try:
            return self.collection.delete_one(query)
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            return None

class StockAnalysisDB(DBOperator):
    def __init__(self):
        super().__init__('stock_analysis')
        
class TradeRecordDB(DBOperator):
    def __init__(self):
        super().__init__('trade_records')
        
class PortfolioDB(DBOperator):
    def __init__(self):
        super().__init__('portfolio')

class TestDB(DBOperator):
    def __init__(self):
        super().__init__("Test")