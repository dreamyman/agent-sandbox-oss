from fastapi import FastAPI, HTTPException
from kubernetes import client, config
import httpx
import uuid

app = FastAPI()
config.load_kube_config()
v1 = client.CoreV1Api()

async def find_idle_worker():
    pods = v1.list_namespaced_pod(namespace="default", label_selector="pool=warm")
    async with httpx.AsyncClient() as http_client:
        for pod in pods.items:
            if pod.status.phase == "Running":
                pod_name = pod.metadata.name
                try:
                    proxy_url = f"http://127.0.0.1:8001/api/v1/namespaces/default/pods/{pod_name}:80/proxy/health"
                    resp = await http_client.get(proxy_url, timeout=2.0)
                    if resp.status_code == 200 and resp.json().get("status") == "idle":
                        return pod_name
                except Exception:
                    continue
    return None

@app.post("/analyze")
async def handle_request(pages: int = 30, task_id: str = None):
    # 如果用户没传 task_id，说明是新任务；传了说明是续传
    if not task_id:
        task_id = f"task-{uuid.uuid4().hex[:6]}"
        
    worker_name = await find_idle_worker()
    if not worker_name:
        raise HTTPException(status_code=503, detail="No idle workers available!")
    
    proxy_url = f"http://127.0.0.1:8001/api/v1/namespaces/default/pods/{worker_name}:80/proxy/do-work?task_id={task_id}&pages={pages}"
    async with httpx.AsyncClient() as http_client:
        resp = await http_client.post(proxy_url, timeout=5.0)
        
    return {
        "message": "Task assigned!",
        "assigned_to": worker_name,
        "task_id": task_id
    }

@app.get("/status/{task_id}")
async def get_status(task_id: str):
    # 随便找个存活的 Pod 去读硬盘，因为硬盘是共享的
    worker_name = await find_idle_worker()
    if not worker_name:
        return {"error": "System down."}
    
    proxy_url = f"http://127.0.0.1:8001/api/v1/namespaces/default/pods/{worker_name}:80/proxy/status/{task_id}"
    async with httpx.AsyncClient() as http_client:
        resp = await http_client.get(proxy_url)
        return resp.json()
