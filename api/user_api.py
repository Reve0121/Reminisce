from fastapi import FastAPI, APIRouter
from fastapi.responses import StreamingResponse
from typing import List, Dict
from data.db.db_operator import TestDB
from utils.logger import setup_logger
from data.models.task_model import Task, TaskList

userApi = APIRouter()
logger = setup_logger('User Api')

@userApi.get("/getUsers")
async def get_tasks(query:str | None = None):
    """取任务数据"""
    try:
        db = TestDB()
        list = db.find()
        return {
            "status": 200,
            "success": True,
            "data": {
                "count": list.__len__(),
                "list": list
            }
        }
    except Exception as e:
        logger.error(f"测试连接请求失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@userApi.get("/")
async def link():
    """测试连接"""
    try:
        
        return {
            "status": 200,
            "success": True,
            "data": {
                "type":"User Api"
            }
        }
    except Exception as e:
        logger.error(f"测试连接请求失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
