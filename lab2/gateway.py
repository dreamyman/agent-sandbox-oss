# gateway.py

from fastapi import FastAPI
from kubernetes import client, config
import time
import uuid

app = FastAPI()

# 加载本地的 ~/.kube/config，连通 Kind 集群
config.load_kube_config()
v1 = client.CoreV1Api()

@app.post("/spawn-agent")
async def spawn_agent():
    task_id = f"agent-{uuid.uuid4().hex[:8]}"
    start_time = time.time()
    
    # 1. 定义一个独立的 Agent Pod
    pod_manifest = client.V1Pod(
        metadata=client.V1ObjectMeta(name=task_id),
        spec=client.V1PodSpec(
            restart_policy="Never",
            containers=[
                client.V1Container(
                    name="worker",
                    image="python:3.10-slim",
                    # 模拟 Agent 启动并执行任务，然后退出
                    command=["python", "-c", "import time; print('Agent started'); time.sleep(10); print('Done')"]
                )
            ]
        )
    )
    
    # 2. 向 K8s APIServer 发送创建请求
    print(f"[{task_id}] Submitting Pod to KubeAPI...")
    v1.create_namespaced_pod(namespace="default", body=pod_manifest)
    
    # 3. 轮询等待 Pod 变为 Running 状态 (这就是用户要经历的黑暗时刻)
    while True:
        pod = v1.read_namespaced_pod(name=task_id, namespace="default")
        if pod.status.phase == "Running":
            break
        elif pod.status.phase in ["Failed", "Succeeded"]:
            return {"error": "Pod exited prematurely"}
        
        print(f"[{task_id}] Status: {pod.status.phase}, waiting...")
        time.sleep(0.5) # 降低 KubeAPI 压力
        
    ready_time = time.time()
    latency = round(ready_time - start_time, 2)
    
    return {
        "task_id": task_id,
        "message": "Agent Pod is Ready and Running!",
        "time_to_interactive_seconds": latency
    }
