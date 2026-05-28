import asyncio
import httpx

async def submit_task(client, i):
    try:
        # 提交一个耗时 60 秒的超长任务，确保持续处于高负载
        resp = await client.post("http://localhost:8089/analyze?pages=60")
        data = resp.json()
        print(f"Task {i} queued: {data.get('task_id')} (Position: {data.get('position_in_queue')})")
    except Exception as e:
        print(f"Task {i} failed: {e}")

async def main():
    print("Launching 20 concurrent 60-second tasks...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        tasks = [submit_task(client, i) for i in range(20)]
        await asyncio.gather(*tasks)
    print("All tasks submitted to Redis Queue.")

if __name__ == "__main__":
    asyncio.run(main())
