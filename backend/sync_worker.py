import asyncio

from backend.cloud_sync import sync_all_local_data


SYNC_INTERVAL = 60


async def periodic_cloud_sync():
    while True:
        try:
            await asyncio.to_thread(sync_all_local_data)

        except Exception:
            print("[CLOUD] Periodic sync failed. Will retry.")

        await asyncio.sleep(SYNC_INTERVAL)