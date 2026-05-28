import redis
import json
import time
import httpx
from kubernetes import client, config
import asyncio

config.load_kube_config()
v1 = client.CoreV1Api()
r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)
QUEUE_NAME = "task_queue:fifo"

async def find_idle_worker():
    """和之前一样，找空闲 Worker"""
    pods = v1.list_namespaced_pod(namespace="default", label_selector="pool=warm")
    async with httpx.AsyncClient() as http_client:
        for pod in pods.items:
            if pod.status.phase == "Running":
                pod_name = pod.metadata.name
                try:
                    proxy_url = f"http://127.0.0.1:8001/api/v1/namespaces/default/pods/{pod_name}:80/proxy/health"
                    resp = await http_client.get(proxy_url, timeout=1.0)
                    if resp.status_code == 200 and resp.json().get("status") == "idle":
                        return pod_name
                except Exception:
                    continue
    return None

async def dispatch_task(worker_name, task_data):
    """派发任务给选定的 Worker"""
    task_id = task_data["task_id"]
    pages = task_data["pages"]
    proxy_url = f"http://127.0.0.1:8001/api/v1/namespaces/default/pods/{worker_name}:80/proxy/do-work?task_id={task_id}&pages={pages}"
    async with httpx.AsyncClient() as http_client:
        await http_client.post(proxy_url, timeout=5.0)
    print(f"[Scheduler] Assigned {task_id} ({pages} pages) to {worker_name}")

async def run_scheduler():
    print("Scheduler started. Watching for tasks...")
    while True:
        # 1. 检查队列是否有任务
        if r.llen(QUEUE_NAME) > 0:
            # 2. 检查是否有空闲 Worker
            worker_name = await find_idle_worker()
            
            if worker_name:
                # 3. 从队列右侧取出一个任务 (RPOP) - FIFO 策略
                task_json = r.rpop(QUEUE_NAME)
                if task_json:
                    task_data = json.loads(task_json)
                    await dispatch_task(worker_name, task_data)
            else:
                # 队列有任务，但没工人，小歇一下防止 CPU 空转
                await asyncio.sleep(1)
        else:
            await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(run_scheduler())
