import asyncio
import logging
import time
from typing import Optional

from chimera.database import Database, TaskStatus

logger = logging.getLogger(__name__)

class TaskReaper:
    """Background service to clean up stale tasks."""
    
    def __init__(self, db: Database, check_interval: int = 60, timeout: int = 300):
        self.db = db
        self.check_interval = check_interval
        self.timeout = timeout
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info("TaskReaper started")

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("TaskReaper stopped")

    async def _run_loop(self):
        while self._running:
            try:
                await self._reap_stale_tasks()
            except Exception as e:
                logger.error(f"TaskReaper error: {e}")
            
            await asyncio.sleep(self.check_interval)

    async def _reap_stale_tasks(self):
        # We need to add a method to Database to handle this efficiency
        # But for now we can do raw SQL here if Database doesn't support it, 
        # or better yet, verify if we can add it to Database class.
        # Since we are in the server context, we probably have access to db._db
        
        cutoff = time.time() - self.timeout
        
        async with self.db._db.execute(
            """
            UPDATE command_queue 
            SET status = ?, completed_at = ?
            WHERE status = ? AND dispatched_at < ?
            """,
            (TaskStatus.TIMED_OUT, time.time(), TaskStatus.RUNNING, cutoff)
        ) as cursor:
            if cursor.rowcount > 0:
                await self.db._db.commit()
                logger.warning(f"Reaped {cursor.rowcount} stale tasks (TIMED_OUT)")
