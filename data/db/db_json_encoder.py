from bson import ObjectId
from datetime import datetime, date
import json
from decimal import Decimal
from typing import Any, Union
import re

class UniversalJSONEncoder(json.JSONEncoder):
    """
    通用JSON编码器，支持：
    1. MongoDB ObjectId 转为字符串并重命名 _id 为 id
    2. 完整保留中文及其他非ASCII字符
    3. 支持日期时间、Decimal等特殊类型
    4. 递归处理嵌套数据结构
    """
    
    def __init__(self, *args, **kwargs):
        # 强制设置ensure_ascii=False以保留所有非ASCII字符
        kwargs['ensure_ascii'] = False
        super().__init__(*args, **kwargs)
    
    def default(self, o: Any) -> Any:
        """处理特殊数据类型"""
        if isinstance(o, ObjectId):
            return str(o)
        elif isinstance(o, (datetime, date)):
            return o.isoformat()
        elif isinstance(o, Decimal):
            return float(o)
        elif hasattr(o, '__dict__'):  # 处理自定义对象
            return self.transform_data(o.__dict__)
        return super().default(o)
    
    @staticmethod
    def transform_data(obj: Any) -> Any:
        """
        递归转换数据结构：
        1. 将 _id 字段重命名为 id
        2. 转换所有层级的 ObjectId
        3. 保留中文及其他特殊字符
        """
        if isinstance(obj, dict):
            transformed = {}
            for k, v in obj.items():
                new_key = 'id' if k == '_id' else k
                transformed[new_key] = UniversalJSONEncoder.transform_data(v)
            return transformed
        elif isinstance(obj, (list, tuple, set)):
            return [UniversalJSONEncoder.transform_data(item) for item in obj]
        elif isinstance(obj, ObjectId):
            return str(obj)
        return obj
    
    def encode(self, o: Any) -> str:
        """先转换数据结构，再序列化为JSON"""
        transformed_data = self.transform_data(o)
        json_str = super().encode(transformed_data)
        return  json.loads(json_str)

# 高级使用：支持二进制数据的Base64编码（可选）
class EnhancedJSONEncoder(UniversalJSONEncoder):
    """增强版编码器，额外支持二进制数据Base64编码"""
    def default(self, o: Any) -> Any:
        if isinstance(o, bytes):
            # 使用Base64编码二进制数据
            import base64
            return base64.b64encode(o).decode('utf-8')
        return super().default(o)