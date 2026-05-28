from fastapi import FastAPI, BackgroundTasks
import asyncio
import os
import json

app = FastAPI()
WORKER_ID = os.getenv("HOSTNAME", "unknown-worker")
is_busy = False

async def resilient_crawl_task(task_id: str, total_pages: int):
    global is_busy
    is_busy = True
    
    # 定义这个任务专属的 Workspace 路径
    workspace_dir = f"/workspace/{task_id}"
    os.makedirs(workspace_dir, exist_ok=True)
    ckpt_file = f"{workspace_dir}/checkpoint.json"
    
    # 1. 【恢复机制】检查是否有残留的断点
    start_page = 0
    if os.path.exists(ckpt_file):
        try:
            with open(ckpt_file, "r") as f:
                data = json.load(f)
                start_page = data.get("pages_crawled", 0)
            print(f"[{WORKER_ID}] Found checkpoint for {task_id}. Resuming from page {start_page}...")
        except Exception:
            pass
            
    # 2. 开始/继续干活
    for i in range(start_page, total_pages):
        await asyncio.sleep(1.0) # 模拟每页耗时 1 秒
        
        # 3. 【持久化机制】每爬完一页，立刻写盘打 Checkpoint
        with open(ckpt_file, "w") as f:
            json.dump({"status": "running", "pages_crawled": i + 1, "total": total_pages}, f)
        
        print(f"[{WORKER_ID}] {task_id} progress: {i+1}/{total_pages}")
        
    # 完成任务
    with open(ckpt_file, "w") as f:
        json.dump({"status": "completed", "pages_crawled": total_pages, "total": total_pages}, f)
        
    print(f"[{WORKER_ID}] Task {task_id} completed!")
    is_busy = False

@app.get("/health")
def health_check():
    return {"status": "busy" if is_busy else "idle", "worker_id": WORKER_ID}

@app.get("/status/{task_id}")
def check_status(task_id: str):
    ckpt_file = f"/workspace/{task_id}/checkpoint.json"
    if os.path.exists(ckpt_file):
        with open(ckpt_file, "r") as f:
            return json.load(f)
    return {"error": "Workspace not found or empty."}

@app.post("/do-work")
async def do_work(task_id: str, pages: int = 30, background_tasks: BackgroundTasks = None):
    global is_busy
    if is_busy:
        return {"error": "I am already busy!"}
    
    background_tasks.add_task(resilient_crawl_task, task_id, pages)
    return {"message": f"Task accepted by {WORKER_ID}", "task_id": task_id}
