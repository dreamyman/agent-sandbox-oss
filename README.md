# 🛡️ Agent Sandbox OSS: The Resilient Runtime for Data-Heavy AI Agents

![Kubernetes](https://img.shields.io/badge/Kubernetes-Compatible-blue?logo=kubernetes)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![License](https://img.shields.io/badge/License-MIT-green)

A production-grade, Kubernetes-native runtime designed specifically for long-running, resource-intensive AI Agents. 

Most AI tutorials teach you how to write prompts or chain API calls. But what happens when you deploy a complex AI Agent to production? 
- ❌ **OOM Crashes:** One memory-heavy agent kills the entire API server.
- ❌ **Cold Start Hell:** Provisioning isolated pods on-demand takes 40+ seconds.
- ❌ **Data Loss:** When a node reboots, the agent's 2-hour progress vanishes.

**Agent Sandbox OSS** solves these infrastructure nightmares. It provides a robust architecture using Warm Pools, Persistent Workspaces, and Asynchronous Scheduling, reducing cold starts to **< 100ms** while guaranteeing **zero state loss** during node failures.

---

## 🚀 Prime Use Cases

This architecture is battle-tested for scenarios where stability and state persistence are critical:

1. **Long-running Industrial Bidding Data Aggregation:** Agents crawling, parsing, and standardizing fragmented SaaS bidding platforms across domains for hours without interruption.
2. **Quantitative Trading Strategy Backtesting:** Agents running heavy computational models for A-shares or US stocks where isolated execution environments and persistent state checkpoints are non-negotiable.
3. **Automated Code Auditing & Research:** Safely executing generated code and long-chain reasoning tasks in isolated, replaceable worker nodes.

---

## ✨ Core Features & Architecture

* ⚡ **Sub-second Cold Starts (Warm Pool):** Eliminates KubeAPI scheduling bottlenecks. Agents are dispatched to pre-warmed, idle pods in `~80ms`.
* 💾 **Compute-State Decoupling (Workspaces):** Workers are ephemeral "cattle"; Workspaces are persistent "pets". If a pod is killed, a new worker instantly mounts the PVC and resumes from the exact `checkpoint.json`.
* 🚦 **Peak Shaving (Async Scheduler):** A Redis-backed queuing system handles massive traffic spikes gracefully, preventing 503 errors and resource contention.

### System Topology

```mermaid
graph TD
    User[Client / Trigger] -->|Submit Task| Allocator[API Gateway & Allocator]
    Allocator -->|Enqueue| Redis[(Redis Task Queue)]
    
    Scheduler[Async Scheduler] -->|1. Poll Queue| Redis
    
    subgraph K8s Worker Pool
        Worker1[Worker Pod - Idle]
        Worker2[Worker Pod - Busy]
        Worker3[Worker Pod - Busy]
    end
    
    Scheduler -->|2. Dispatch via KubeAPI Proxy| Worker1
    
    subgraph Persistent Storage
        PVC[(Shared PVC / S3)]
    end
    
    Worker1 <-->|Read/Write Checkpoints| PVC
    Worker2 <-->|Read/Write Checkpoints| PVC
    Worker3 <-->|Read/Write Checkpoints| PVC
```

## 🛠️ The 7-Step Evolution Labs

This repository contains the exact code from our 7-stage architectural evolution. We encourage you to run them locally to truly understand the distributed system trade-offs.

Each lab has a write-up explaining what broke, what the numbers were and why the next step looked the way it did. The whole series, plus the project overview, is at **[pierceliu.top](https://www.pierceliu.top/en/projects/agent-sandbox-oss)**.

| **Lab**   | **Directory** | **Focus Area**        | **Key Takeaway**                                     | **Write-up** |
| --------- | ------------- | --------------------- | ---------------------------------------------------- | ---------- |
| **Lab 1** | `/lab1`       | The Monolith Illusion | Shared memory = Noisy neighbor crashes (OOM).        | [read](https://www.pierceliu.top/en/blog/agent-sandbox-monolith-illusion) |
| **Lab 2** | `/lab2`       | On-Demand Creation    | KubeAPI in the data plane = 40s cold starts.         | [read](https://www.pierceliu.top/en/blog/agent-sandbox-kubeapi-bottleneck) |
| **Lab 3** | `/lab3`       | Warm Pool Magic       | Pre-provisioning drops TTI to 86ms.                  | [read](https://www.pierceliu.top/en/blog/agent-sandbox-warm-pool-tradeoff) |
| **Lab 4** | `/lab4`       | Workspace Decoupling  | PVC checkpoints enable seamless recovery.            | [read](https://www.pierceliu.top/en/blog/agent-sandbox-pods-die-context-lives) |
| **Lab 5** | `/lab5`       | The Scheduler         | Redis queue prevents 503s during traffic spikes.     | [read](https://www.pierceliu.top/en/blog/agent-sandbox-push-to-pull) |
| **Lab 6** | *(Theory)*    | Hard Isolation        | Why Docker is unsafe & the need for MicroVMs (Kata). | [read](https://www.pierceliu.top/en/blog/agent-sandbox-what-is-still-missing) |
| **Lab 7** | `/lab7`       | Chaos Engineering     | Testing MTTD/MTTR by killing pods & schedulers.      | [read](https://www.pierceliu.top/en/blog/agent-sandbox-what-is-still-missing) |

## 💻 Quick Start (Local Sandbox)

You can run the ultimate resilient architecture (Lab 7) locally using `Kind` and `Python`.

**Prerequisites:** Docker, `kubectl`, `kind`, Python 3.10+

Bash

```
# 1. Create a local K8s cluster
kind create cluster --name agent-sandbox

# 2. Setup virtual environment & dependencies
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn kubernetes httpx redis

# 3. Deploy infrastructure (Redis & Workspace Pool)
cd lab7
kubectl apply -f workspace-pool.yaml
kubectl run redis --image=redis:alpine --port=6379

# 4. Open K8s tunnels (in separate terminal tabs)
kubectl proxy --port=8001
kubectl port-forward pod/redis 6379:6379

# 5. Start the Control Plane
uvicorn allocator:app --host 0.0.0.0 --port 8089 &
python scheduler.py &

# 6. Fire the stress test!
python stress_test.py
```

## 🛡️ Enterprise Edition (Roadmap)

While the OSS version provides a robust Foundation using standard Docker containers, the upcoming Enterprise Edition focuses on extreme multi-tenant security and horizontal scalability:

- **MicroVM Hard Isolation:** Native integration with Kata Containers/Firecracker for executing untrusted AI code safely.
- **S3-Backed Workspaces:** Cross-node, cross-cluster workspace drifting.
- **Priority Queuing:** VIP tenant traffic lane allocation.

*If your team is struggling to move AI Agents from local scripts to production K8s, feel free to open an issue or reach out.*