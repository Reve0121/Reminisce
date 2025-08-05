import io
import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
import pandas as pd
import numpy as np
from typing import List, Dict
import asyncio
import aiohttp
from docx import Document
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from config.config import config
from utils.file_utils import read_docx, save_to_excel
from utils.logger import setup_logger
from model_trainer import ModelTrainer
import secrets
from api.task_api import taskApi
from api.user_api import userApi

app = FastAPI(title="D")
logger = setup_logger('API')

# 全局模型加载
try:
    model_handler = ModelTrainer.load_model()
except Exception as e:
    logger.error(f"模型加载失败: {e}")
    raise

async def call_deepseek_api(content: str) -> str:
    """异步调用DeepSeek API解析需求文档"""
    api_key = config.get('deepseek', 'api_key')
    api_url = config.get('deepseek', 'api_url')
    model_name = config.get('deepseek', 'model_name')
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    task_types = list(config.get_dict('cost', 'human_cost').keys())
    prompt = f"""
    请根据以下需求文档内容，生成完整的WBS(工作分解结构)表格，包含以下列:
    - task_name: 任务名称
    - task_type: 任务类型（从{', '.join(task_types)}中选择）
    - risk_level: 风险系数（0-5整数）
    - complexity_level: 复杂度系数（0-5整数） 
    - priority_level: 优先级系数（1-3整数）

    要求：
    1. 任务拆分到最小工作包级别，每个任务应是可独立交付的工作单元
    2. 系数评估标准：
        - 风险系数：考虑技术难度/依赖关系（0=无风险，5=极高风险）
        - 复杂度：考虑实现难度（0=简单，5=极其复杂）
        - 优先级：业务重要性（1=关键路径，3=可延期）
    3. 输出格式必须为规范的JSON列表，示例：
        [
            {{
                'task_name': '示例任务',
                'task_type': '需求设计',
                'risk_level': 2,
                'complexity_level': 3,
                'priority_level': 1
            }}
        ]

    需求文档内容：
    {content}
    """
    
    
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3
    }
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(api_url, json=payload, headers=headers) as response:
                if response.status != 200:
                    raise HTTPException(
                        status_code=response.status,
                        detail=f"DeepSeek API error: {await response.text()}")
                
                result = await response.json()
                return result['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"DeepSeek API调用失败: {e}")
            raise HTTPException(status_code=500, detail="DeepSeek API调用失败")

def parse_wbs_from_response(response: str) -> List[Dict]:
    """解析DeepSeek API返回的WBS数据"""
    try:
        # 尝试从响应中提取JSON部分
        start_idx = response.find('[')
        end_idx = response.rfind(']') + 1
        json_str = response[start_idx:end_idx]
        return json.loads(json_str)
    except Exception as e:
        logger.error(f"DeepSeek解析WBS失败: {e}")
        raise HTTPException(
            status_code=400,
            detail="DeepSeek解析WBS失败")

async def process_docx(file: UploadFile) -> List[Dict]:
    """处理上传的docx文件并生成WBS"""
    try:
        # 流式读取文件内容
        content = await file.read()
        fileChunks = read_docx(content)
        contentText = "\n".join([chunk async for chunk in fileChunks])
        
        # 调用DeepSeek API
        response = await call_deepseek_api(contentText)
        
        # 解析WBS
        wbs_tasks = parse_wbs_from_response(response)
        return wbs_tasks
    except Exception as e:
        logger.error(f"需求文档解析失败: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"需求文档解析失败: {str(e)}")

def predict_task_hours(task: Dict) -> float:
    """预测单个任务的工时"""
    try:
        # 创建DataFrame
        task_df = pd.DataFrame([task])
        
        # 预处理
        processed_data = model_handler.preprocessor.transform(task_df)
        
        # 预测
        hours = model_handler.model.predict(processed_data)[0]
        return max(0.5, hours)  # 确保最小工时为0.5小时
    except Exception as e:
        logger.error(f"单个任务工时预测失败: {e}")
        raise

def predict_batch_hours(tasks: List[Dict]) -> List[Dict]:
    """批量预测任务工时"""
    try:
        # 创建DataFrame
        tasks_df = pd.DataFrame(tasks)
        logger.info(f"批量预测工时的DataFrame：\n{tasks_df}")
        # 预处理
        processed_data = model_handler.preprocessor.transform(tasks_df)
        logger.info(f"批量预测工时预处理：\n{processed_data}")
        # 批量预测
        hours = model_handler.model.predict(processed_data)
        logger.info(f"批量预测工时预处理：\n{hours}")
        # 更新任务数据
        for i, task in enumerate(tasks):
            task['predicted_hours'] = max(0.5, hours[i])
        return tasks
    except Exception as e:
        logger.error(f"工时批量预测失败: {e}")
        raise

def calculate_costs(tasks: List[Dict]) -> pd.DataFrame:
    """计算任务成本和总成本"""
    try:
        human_cost = config.get_dict('cost', 'human_cost')
        
        # 创建DataFrame
        df = pd.DataFrame(tasks)
        
        # 计算成本
        df['human_cost'] = df['task_type'].map(human_cost)
        df['task_cost'] = df['predicted_hours'] * df['human_cost']
        total_cost = df['task_cost'].sum()
        
        # 添加总成本行
        total_row = pd.DataFrame([{
            'task_name': '总计',
            'task_type': '',
            'risk_level': '',
            'complexity_level': '',
            'priority_level': '',
            'predicted_hours': df['predicted_hours'].sum(),
            'human_cost': '',
            'task_cost': total_cost
        }])
        
        return pd.concat([df, total_row], ignore_index=True)
    except Exception as e:
        logger.error(f"成本计算失败: {e}")
        raise

@app.post("/predict_cost/")
async def predict_cost(file: UploadFile = File(...)):
    """API端点：上传需求文档并获取成本预测"""
    try:
        # 1. 处理文档并生成WBS
        logger.info(f"需求文档上传成功...")
        tasks = await process_docx(file)
        logger.info(f"解析的WBS：{tasks}")

        # 2. 批量预测工时
        logger.info("预测工时...")
        tasks_with_hours = predict_batch_hours(tasks)
        logger.info(f"预测工时结果：\n{tasks_with_hours}")
        # 3. 计算成本
        logger.info("计算成本...")
        result_df = calculate_costs(tasks_with_hours)
        logger.info(f"计算成本结果：\n{result_df}")
        # 4. 生成Excel响应
        logger.info("生成报告...")
        excel_stream = save_to_excel(result_df)
        
        return StreamingResponse(
            excel_stream,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=cost_prediction.xlsx"})
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"成本预测失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/easygo/travel")
async def get_plan(data:dict):
    """健康检查端点"""
    try:
        # 接收请求数据
        logger.info(f"请求成功...")
        logger.info(f"接收的参数：{data}")
        
        return {"status": 200, "success": True, "data": data,}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"请求失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def link():
    """测试连接"""
    try:
        return {
            "status": 200,
            "success": True,
            "port": config.getint('server', 'port'),
            "secret": secrets.token_hex(4)
        }
    except Exception as e:
        logger.error(f"测试连接请求失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# 挂载task api应用，使用FastAPI定义
# app.mount("/tasks", taskApi)

# 路由分发，子路由需使用APIRouter定义
app.include_router(taskApi, prefix="/tasks", tags=['任务'])
app.include_router(userApi, prefix="/users", tags=['用户'])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        log_config=None,
        access_log=False,
        reload=True
    )