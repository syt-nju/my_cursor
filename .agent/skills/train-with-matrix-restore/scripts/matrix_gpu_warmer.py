# matrix_gpu_warmer.py
import argparse
import time
import torch
from multiprocessing import Process

def warm_gpu(gpu_id, mem_gb, busy_ms, idle_ms, n):
    torch.cuda.set_device(gpu_id)
    device = torch.device(f"cuda:{gpu_id}")
    dtype = torch.float16

    gib = 1024 ** 3
    elem_size = torch.tensor([], dtype=dtype).element_size()

    work_bytes = 3 * n * n * elem_size
    reserve_bytes = max(0, int(mem_gb * gib) - work_bytes - 256 * 1024**2)

    reserve = torch.empty(reserve_bytes // elem_size, dtype=dtype, device=device)
    reserve.fill_(0)

    a = torch.randn(n, n, device=device, dtype=dtype)
    b = torch.randn(n, n, device=device, dtype=dtype)
    c = torch.empty_like(a)

    print(f"GPU {gpu_id} warming: mem ~{mem_gb}GB, busy={busy_ms}ms, idle={idle_ms}ms")

    while True:
        start = time.perf_counter()
        while (time.perf_counter() - start) * 1000 < busy_ms:
            torch.mm(a, b, out=c)
            torch.cuda.synchronize()
        if idle_ms > 0:
            time.sleep(idle_ms / 1000)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--gpus", type=str, default="0,1,2,3,4,5,6,7")
    parser.add_argument("--mem-gb", type=float, default=5.0)
    parser.add_argument("--busy-ms", type=float, default=55.0)
    parser.add_argument("--idle-ms", type=float, default=45.0)
    parser.add_argument("--n", type=int, default=4096)
    args = parser.parse_args()

    gpu_ids = [int(x) for x in args.gpus.split(",")]

    procs = []
    for gid in gpu_ids:
        p = Process(target=warm_gpu, args=(gid, args.mem_gb, args.busy_ms, args.idle_ms, args.n))
        p.start()
        procs.append(p)
        print(f"  → GPU {gid} process started (PID: {p.pid})")

    try:
        for p in procs:
            p.join()
    except KeyboardInterrupt:
        print("\nStopping all...")
        for p in procs:
            p.terminate()
