import asyncio
import time

from app.services.probe import simulate_device_probe


async def main() -> None:
    ids = ["RTR-101", "SW-102", "SRV-103"]
    start = time.perf_counter()
    sequential = [await simulate_device_probe(device_id) for device_id in ids]
    sequential_time = time.perf_counter() - start

    start = time.perf_counter()
    concurrent = await asyncio.gather(*(simulate_device_probe(device_id) for device_id in ids))
    concurrent_time = time.perf_counter() - start
    print(f"Sequential ({sequential_time:.3f}s): {sequential}")
    print(f"Concurrent ({concurrent_time:.3f}s): {concurrent}")


if __name__ == "__main__":
    asyncio.run(main())
