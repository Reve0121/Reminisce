import configparser
import os
from pathlib import Path

class Config:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.config = configparser.ConfigParser()
        config_path = Path(__file__).parent / 'settings.ini'
    
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config.read_file(f)
        except UnicodeDecodeError:
            # 如果utf-8失败，尝试其他编码
            with open(config_path, 'r', encoding='gbk') as f:
                self.config.read_file(f)
        
    def get(self, section, key):
        return self.config.get(section, key)
    
    def getint(self, section, key):
        return self.config.getint(section, key)
    
    def getfloat(self, section, key):
        return self.config.getfloat(section, key)
    
    def get_dict(self, section, key):
        import ast
        return ast.literal_eval(self.config.get(section, key))

config = Config()