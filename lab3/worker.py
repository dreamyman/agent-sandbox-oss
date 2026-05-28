from fastapi import FastAPI, BackgroundTasks
import asyncio
import os

app = FastAPI()
# 用主机名作为 Worker ID
WORKER_ID = os.getenv("HOSTNAME", "unknown-worker")
is_busy = False

async def fake_heavy_task(pages: int):
    global is_busy
    is_busy = True
    print(f"[{WORKER_ID}] Started crawling {pages} pages...")
    # 模拟干活
    await asyncio.sleep(pages * 0.1) 
    print(f"[{WORKER_ID}] Finished crawling {pages} pages.")
    is_busy = False

@app.get("/health")
def health_check():
    # Allocator 靠这个接口知道它是不是空闲
    return {"status": "busy" if is_busy else "idle", "worker_id": WORKER_ID}

@app.post("/do-work")
async def do_work(pages: int = 10, background_tasks: BackgroundTasks = None):
    global is_busy
    if is_busy:
        return {"error": "I am already busy!"}
    
    background_tasks.add_task(fake_heavy_task, pages)
    return {"message": f"Task accepted by {WORKER_ID}"}
