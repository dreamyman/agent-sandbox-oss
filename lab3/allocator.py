from fastapi import FastAPI, HTTPException
from kubernetes import client, config
import httpx
import time

app = FastAPI()

# 加载 K8s 配置
config.load_kube_config()
v1 = client.CoreV1Api()

async def find_idle_worker():
    """遍历温池，找出一个空闲的 Pod"""
    pods = v1.list_namespaced_pod(namespace="default", label_selector="pool=warm")
    
    if not pods.items:
        print("WARNING: 温池里没有找到任何 Pod！请检查 warm-pool.yaml 是否 apply。")
        return None

    async with httpx.AsyncClient() as http_client:
        for pod in pods.items:
            if pod.status.phase == "Running":
                pod_name = pod.metadata.name
                try:
                    # 【核心修改】通过 KubeAPI Proxy 隧道，绕过物理网络隔离！
                    proxy_url = f"http://127.0.0.1:8001/api/v1/namespaces/default/pods/{pod_name}:80/proxy/health"
                    resp = await http_client.get(proxy_url, timeout=2.0)
                    
                    if resp.status_code == 200 and resp.json().get("status") == "idle":
                        return pod_name
                except Exception as e:
                    print(f"无法连接到 {pod_name}: {e}")
                    continue
    return None

@app.post("/analyze")
async def handle_request(pages: int = 20):
    start_time = time.time()
    
    # 1. 瞬间找到空闲 Worker
    worker_name = await find_idle_worker()
    
    if not worker_name:
        raise HTTPException(status_code=503, detail="No idle workers available in the warm pool!")
    
    # 2. 将任务直接派发给选中的 Worker
    proxy_url = f"http://127.0.0.1:8001/api/v1/namespaces/default/pods/{worker_name}:80/proxy/do-work?pages={pages}"
    async with httpx.AsyncClient() as http_client:
        resp = await http_client.post(proxy_url, timeout=5.0)
        
    latency = round(time.time() - start_time, 3)
    
    return {
        "message": "Task assigned instantly!",
        "assigned_to": worker_name,
        "time_to_interactive_seconds": latency,
        "worker_response": resp.json()
    }