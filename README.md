# 目录结构
project_cost_predictor/
│── config/                     # 配置文件
│   ├── __init__.py
│   ├── config.py               # 初始化读取配置
│   └── settings.ini            # 系统参数
│── data/                       # 训练数据
│   └── historical_tasks.xlsx
│── models/                     # 训练的模型
│   ├── __init__.py
│   ├── preprocessor.pkl
│   └── model.pkl
│── utils/                      # 工具类
│   ├── __init__.py
│   ├── file_utils.py           # 文件处理
│   ├── logger.py               # 日志记录
│   └── preprocessor.py         # 任务工时预测
│── app.py
│── model_trainer.py            # 模型训练模块
│── requirements.txt            # 依赖库
└── README.md

# 创建虚拟环境
python -m venv venv
## Linux/Mac
source venv/bin/activate
## Windows
venv/Scripts/activate

# 停用虚拟环境
deactivate

# 1. 安装依赖
pip --default-timeout=6000 install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
pip --default-timeout=6000 install pymongo
pip --default-timeout=6000 install pydantic

# 2. 训练模型
python model_trainer.py

# 3 启动API服务:
python app.py

# 4 API 请求
API文档：http://10.2.101.112:8000/docs
测试连接：10.2.101.112:8000
获取task数据：10.2.101.112:8000/tasks/getTasks