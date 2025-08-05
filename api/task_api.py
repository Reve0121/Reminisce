from fastapi import FastAPI, APIRouter
from fastapi.responses import StreamingResponse
from typing import List, Dict
from data.db.db_operator import TestDB
from utils.logger import setup_logger
from bson import ObjectId

taskApi = APIRouter()
logger = setup_logger('Task API')

db = TestDB()

@taskApi.get("/getTasks/{taskId}")
async def get_tasks(*,taskId:str | None = None , query:str | None = None):
    """取任务数据"""
    try:
        if taskId:
            params = { "_id": ObjectId(taskId) }
            result = db.find_one(params)
            return {
                "status": 200,
                "success": True,
                "data": result
            }        
        else:
            return { 
                "status": 200,
                "success": True,
                "data": null
        }
    except Exception as e:
        logger.error(f"获取数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@taskApi.get("/")
async def link():
    """测试连接"""
    try:
        tasks = db.find()
        return { 
            "status": 200,
            "success": True,
            "data": tasks
        }
    except Exception as e:
        logger.error(f"Tasks连接请求失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@taskApi.post("/insert")
async def insert_one(data: dict):
    try:
        logger.info(f"接收的参数：{data}")
        insert_result = db.insert_one(data)
        result = db.find_one({ "_id": insert_result.inserted_id })
        return {"status": 200, "success": True, "data": result}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@taskApi.delete("/delete/{id}")
async def delete_one(id:str):
    try:
        result = db.delete_one({ "_id":ObjectId(id) })
        logger.info(f"{id} 删除：{result}")
        return {"status": 200, "success": True, "isDeleted": result.acknowledged}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
