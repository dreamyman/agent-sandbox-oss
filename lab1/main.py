from fastapi import FastAPI, BackgroundTasks, HTTPException
import asyncio
import uuid

app = FastAPI()

# 【致命设计】状态存在内存中，Pod 一死全丢
IN_MEMORY_DB = {}

async def run_data_research_task(task_id: str, target_pages: int, simulate_leak: bool = False):
    IN_MEMORY_DB[task_id] = {"status": "running", "pages_crawled": 0, "data": []}
    
    try:
        for i in range(target_pages):
            await asyncio.sleep(0.5) # 模拟爬取耗时
            IN_MEMORY_DB[task_id]["pages_crawled"] += 1
            IN_MEMORY_DB[task_id]["data"].append("A" * 1024) # 正常数据 1KB

            # 【混沌注入点】模拟遇到恶意网页，内存疯狂暴涨
            if simulate_leak and i > 5:
                print(f"[{task_id}] Warning: Massive data block encountered!")
                IN_MEMORY_DB[task_id]["data"].append("B" * 20 * 1024 * 1024) # 每次塞入 20MB
                
        IN_MEMORY_DB[task_id]["status"] = "completed"
    except Exception as e:
        IN_MEMORY_DB[task_id]["status"] = f"failed: {str(e)}"

@app.post("/analyze")
async def start_analysis(target_pages: int = 50, simulate_leak: bool = False, background_tasks: BackgroundTasks = None):
    task_id = str(uuid.uuid4())
    background_tasks.add_task(run_data_research_task, task_id, target_pages, simulate_leak)
    return {"task_id": task_id, "message": "Research task started."}

@app.get("/status/{task_id}")
async def get_status(task_id: str):
    if task_id not in IN_MEMORY_DB:
        raise HTTPException(status_code=404, detail="Task not found. Data lost due to Pod crash!")
    task_info = IN_MEMORY_DB[task_id]
    return {
        "status": task_info["status"],
        "pages_crawled": task_info["pages_crawled"],
        "data_size_kb": len("".join(task_info["data"])) / 1024 
    }
