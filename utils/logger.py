import logging
from datetime import datetime
import os
import sys

def setup_logger(name):
    # 确保日志目录存在
    os.makedirs("logs", exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    
    # 控制台处理器 - 解决Windows终端中文编码问题
    ch = logging.StreamHandler()
    try:
        # 尝试设置UTF-8编码（主要针对Windows）
        if sys.stdout.encoding != 'UTF-8':
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    except:
        pass
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    
    # File handler
    log_file = f"logs/{datetime.now().strftime('%Y%m%d')}.log"
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # 防止重复添加处理器
    if not logger.handlers:
        logger.addHandler(ch)
        logger.addHandler(fh)
    
    return logger