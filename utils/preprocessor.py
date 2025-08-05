import pandas as pd
import numpy as np
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
import joblib
from config.config import config

class TaskPreprocessor:
    def __init__(self):
        self.categorical_features = ['task_type']
        self.numerical_features = ['risk_level', 'complexity_level', 'priority_level']
        self.target = 'actual_hours'
        self.preprocessor = None
        
    def build_preprocessor(self):
        numeric_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler())])

        categorical_transformer = Pipeline(steps=[
            ('imputer', SimpleImputer(strategy='most_frequent')),
            ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False, drop=None))]) # 非稀疏格式

        self.preprocessor = ColumnTransformer(
            transformers=[
                ('num', numeric_transformer, self.numerical_features),
                ('cat', categorical_transformer, self.categorical_features)],
                remainder='drop',    # 丢弃未指定的列 
                verbose_feature_names_out=False)  # 避免自动添加前缀
        return self.preprocessor

    def get_feature_names_out(self):
        """获取处理后的特征名称"""
        if self.preprocessor is None:
            self.build_preprocessor()
        return self.preprocessor.get_feature_names_out()    
    
    def fit(self, df: pd.DataFrame):
        self.build_preprocessor()
        self.preprocessor.fit(df)
        return self
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.preprocessor is None:
            raise RuntimeError("预处理器未初始化")

        transformed = self.preprocessor.transform(df)
        features = list(self.get_feature_names_out())
        
        # 创建基础DataFrame
        result_df = pd.DataFrame(transformed, columns=features)

        # 添加标准化后的交互特征（重要修改）
        result_df['risk_complexity'] = (
            df['risk_level'] * df['complexity_level']) / 12.5  # 最大5*5=25，缩放为0-2
        result_df['priority_risk'] = (
            df['priority_level'] * df['risk_level']) / 15.0  # 最大3*5=15，缩放为0-1
            
        return result_df
    
    def get_expected_feature_count(self):
        """返回预期的总特征数量"""
        base_features = len(self.preprocessor.get_feature_names_out())
        return base_features + 2  # 基础特征 + 2个交互特征

    def save(self, path):
        if self.preprocessor is None:
            raise RuntimeError("预处理器未初始化")

        joblib.dump(self.preprocessor, path)
        
    @classmethod
    def load(cls, path):
        preprocessor = cls()
        preprocessor.preprocessor = joblib.load(path)
        return preprocessor