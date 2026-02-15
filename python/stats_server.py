from fastapi import FastAPI
from fastapi.responses import JSONResponse
import psutil
import GPUtil
import traceback

app = FastAPI()


@app.get("/stats")
def get_stats():
    try:
        # CPU
        try:
            cpu_usage = psutil.cpu_percent(interval=1)
        except Exception as e:
            cpu_usage = None
            print(f"[Error] CPU usage failed: {e}")
            traceback.print_exc()

        # Memory
        try:
            memory_info = psutil.virtual_memory()
            memory_total = memory_info.total
            memory_used = memory_info.used
            memory_free = memory_info.free
        except Exception as e:
            memory_total = memory_used = memory_free = None
            print(f"[Error] Memory info failed: {e}")
            traceback.print_exc()

        # GPU
        gpu_list = []
        try:
            for gpu in GPUtil.getGPUs():
                gpu_list.append({
                    "name": gpu.name,
                    "load": getattr(gpu, "load", None),
                    "memory_total": getattr(gpu, "memoryTotal", None),
                    "memory_used": getattr(gpu, "memoryUsed", None),
                    "memory_free": getattr(gpu, "memoryFree", None)
                })
        except Exception as e:
            print(f"[Error] GPU info failed: {e}")
            traceback.print_exc()

        stats = {
            "cpu_usage": cpu_usage,
            "memory_total": memory_total,
            "memory_used": memory_used,
            "memory_free": memory_free,
            "gpu_info": gpu_list
        }

        return stats

    except Exception as e:
        # Catch-all to avoid crashing the server
        print(f"[Critical Error] Failed to get stats: {e}")
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"error": "Failed to retrieve system stats"}
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=5000)
