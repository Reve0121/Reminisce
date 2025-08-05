import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error
from sklearn.utils import class_weight
from sklearn.model_selection import KFold
import joblib
from utils.preprocessor import TaskPreprocessor
from utils.logger import setup_logger
from config.config import config

logger = setup_logger('ModelTrainer')

class ModelTrainer:
    def __init__(self):
        self.data_path = config.get('paths', 'historical_data')
        self.model_path = config.get('paths', 'model_path')
        self.preprocessor_path = config.get('paths', 'preprocessor_path')
        self.model = None
        self.preprocessor = TaskPreprocessor()
        
    def load_data(self) -> pd.DataFrame:
        try:
            df = pd.read_excel(self.data_path)
            required_columns = ['task_name', 'task_type', 'risk_level', 
                               'complexity_level', 'priority_level', 'actual_hours']
            
            if not all(col in df.columns for col in required_columns):
                raise ValueError("历史数据缺少必要列")
                
            if len(df) < 20:  # 至少需要20条数据
                raise ValueError(f"训练数据量不足: 只有 {len(df)} 条. 至少需要20条.")
            
            # 检查类别分布
            logger.info("任务类型分布:\n%s", df['task_type'].value_counts())
    
            # 检查数值特征相关性
            logger.info("特征相关性:\n%s", df[['risk_level','complexity_level','priority_level']].corr())

            return df[required_columns]
        except Exception as e:
            logger.error(f"历史数据加载错误: {e}")
            raise
            
    def train(self):
        try:
            # 加载数据
            df = self.load_data()
            
            # 预处理
            X = df.drop('actual_hours', axis=1)
            y = df['actual_hours']

            logger.info("原始数据样例:")
            logger.info(f"\n{X.head()}")
            
            # 训练预处理管道
            self.preprocessor.fit(X)
            X_processed = self.preprocessor.transform(X)

            # 验证特征
            expected_count = self.preprocessor.get_expected_feature_count()
            if X_processed.shape[1] != expected_count:
                actual_features = "\n".join(X_processed.columns)
                raise ValueError(
                    f"特征数量验证失败！\n"
                    f"预期数量: {expected_count} (基础{expected_count-2}+2交互)\n"
                    f"实际数量: {X_processed.shape[1]}\n"
                    f"实际特征列表:\n{actual_features}")
            

            # 在预处理后添加特征交互
            X_processed['risk_complexity'] =( X['risk_level'] * X['complexity_level']) / 12.5
            X_processed['priority_risk'] = (X['priority_level'] * X['risk_level']) / 15.0

            logger.info("预处理后数据形状: %s", X_processed.shape)
            logger.info("特征名称: %s", self.preprocessor.get_feature_names_out())
            
            # 保存预处理器
            self.preprocessor.save(self.preprocessor_path)

             # 定义训练LightGBM模型
            self.model = lgb.LGBMRegressor(
                objective='mae',
                boosting_type='gbdt',
                n_estimators=2000,    # 树的数量
                learning_rate=0.05,  # 学习率
                max_depth=7,         # 深度
                num_leaves=31,       # 叶子数
                min_child_samples=20, # 最小样本数
                subsample=0.8,
                subsample_freq=1,
                colsample_bytree=0.8,
                reg_alpha=0.1,
                reg_lambda=0.1,
                random_state=42,
                n_jobs=-1,
                importance_type='gain',  # 按信息增益评估特征重要性
                force_row_wise=True
            )  

            # 第一层级：划分训练集和最终测试集（保持20%作为不可见的最终测试集）
            X_train_all, X_test_final, y_train_all, y_test_final = train_test_split(
                X_processed, y, 
                test_size=0.2, 
                random_state=42,
                stratify=X['task_type']  # 按任务类型分层抽样
            )

            # 第二层级：在训练集上使用交叉验证
            kf = KFold(n_splits=5, shuffle=True, random_state=42)
            cv_scores = []
        
            for fold, (train_idx, val_idx) in enumerate(kf.split(X_train_all)):
                X_train, X_val = X_train_all.iloc[train_idx], X_train_all.iloc[val_idx]
                y_train, y_val = y_train_all.iloc[train_idx], y_train_all.iloc[val_idx]
            
                # 训练模型
                self.model.fit(
                    X_train, y_train,
                    eval_set=[(X_val, y_val)],
                    eval_metric='mae',
                    callbacks=[
                        lgb.early_stopping(stopping_rounds=50, verbose=True),
                        lgb.log_evaluation(period=50),
                        lgb.record_evaluation({})
                    ]
                )
            
                # 验证评估
                val_score = mean_absolute_error(y_val, self.model.predict(X_val))
                cv_scores.append(val_score)
                logger.info(f"训练集 {fold+1} 平均绝对误差: {val_score:.2f}")

            logger.info(f"交叉验证平均绝对误差: {np.mean(cv_scores):.2f} ± {np.std(cv_scores):.2f}")

           
            # 添加类别样本平衡
            weights = class_weight.compute_sample_weight(
                'balanced',
                y_train_all
            )
    
            self.model.fit(
                X_train_all, y_train_all,
                sample_weight=weights,  # 添加样本权重
                eval_set=[(X_test_final, y_test_final)],
                eval_metric='mae',
                callbacks=[
                    lgb.early_stopping(stopping_rounds=50, verbose=True),
                    lgb.log_evaluation(period=50),
                    lgb.record_evaluation({})
                ])
            
            # 训练后添加特征重要性检查
            logger.info("特征重要性检查:")
            for name, importance in zip(
                X_processed.columns,
                self.model.feature_importances_):
                logger.info(f"{name}: {importance}")
            
            # 评估模型
            y_pred = self.model.predict(X_test_final)
            mae = mean_absolute_error(y_test_final, y_pred)
            logger.info(f"测试X：{X_test_final}，测试y：{y_test_final}，预测值：{y_pred}")
            logger.info(f"模型训练完成，测试集平均绝对误差: {mae:.2f} 小时")
            
            # 保存模型
            joblib.dump(self.model, self.model_path)
            logger.info(f"模型已保存至： {self.model_path}")
            
        except Exception as e:
            logger.error(f"模型训练失败: {e}")
            raise
            
    @classmethod
    def load_model(cls):
        try:
            instance = cls()
            instance.model = joblib.load(instance.model_path)
            instance.preprocessor = TaskPreprocessor.load(instance.preprocessor_path)
            return instance
        except Exception as e:
            logger.error(f"模型加载错误: {e}")
            raise

if __name__ == "__main__":
    trainer = ModelTrainer()
    trainer.train()