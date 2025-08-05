import io
from pathlib import Path
import docx
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
import asyncio
from typing import AsyncGenerator


DOCX_PARSER_EXECUTOR = ThreadPoolExecutor(max_workers=4)

async def read_docx(file_stream) -> AsyncGenerator[str, None]:
    """异步流式读取docx文件内容"""
    loop = asyncio.get_event_loop()
    
    # 在线程池中执行同步IO操作
    def sync_parse():
        doc = docx.Document(io.BytesIO(file_stream))
        return [para.text for para in doc.paragraphs if para.text.strip()]
    
    paragraphs = await loop.run_in_executor(None, sync_parse)
    
    for text in paragraphs:
        yield text


def save_to_excel(df: pd.DataFrame) -> io.BytesIO:
    """将DataFrame保存为Excel字节流"""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Cost Prediction')
    output.seek(0)
    return output