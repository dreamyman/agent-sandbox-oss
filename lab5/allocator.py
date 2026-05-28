from fastapi import FastAPI
import redis
import json
import uuid

app = FastAPI()
# 连接到 K8s 里的 Redis 服务
# 注意：我们这里是通过 KubeAPI 代理连接的，所以用 local_port
r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 简单策略：先进先出队列
QUEUE_NAME = "task_queue:fifo"

@app.post("/analyze")
async def submit_task(pages: int = 10, is_vip: bool = False):
    task_id = f"task-{uuid.uuid4().hex[:6]}"
    task_data = {
        "task_id": task_id,
        "pages": pages,
        "is_vip": is_vip
    }
    
    # 核心逻辑：不直接找 Worker，而是推入 Redis 队列
    r.lpush(QUEUE_NAME, json.dumps(task_data))
    
    # 看看现在排队有多少人
    queue_length = r.llen(QUEUE_NAME)
    
    return {
        "message": "Task queued successfully!",
        "task_id": task_id,
        "position_in_queue": queue_length,
        "note": "We are processing it as fast as we can."
    }

@app.get("/queue/status")
async def queue_status():
    return {"pending_tasks": r.llen(QUEUE_NAME)}
