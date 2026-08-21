import asyncio
import logging
from collections.abc import Callable
from contextlib import suppress


logger = logging.getLogger("uvicorn.error")

class PeriodicScheduler:
    def __init__(
        self,
        job: Callable[[], None],
        interval_seconds: int,
        run_on_startup: bool = False,
    ) -> None:
        if interval_seconds <= 0:
            raise ValueError(
                "interval_seconds debe ser mayor que cero."
            )

        self._job = job
        self._interval_seconds = interval_seconds
        self._run_on_startup = run_on_startup
        self._task: asyncio.Task[None] | None = None

    @property
    def is_running(self) -> bool:
        return (
            self._task is not None
            and not self._task.done()
        )

    def start(self) -> None:
        if self.is_running:
            return

        self._task = asyncio.create_task(
            self._run(),
            name="biwenger-periodic-sync",
        )

        logger.info(
            "Scheduler iniciado. Intervalo: %s segundos.",
            self._interval_seconds,
        )

    async def stop(self) -> None:
        if self._task is None:
            return

        self._task.cancel()

        with suppress(asyncio.CancelledError):
            await self._task

        self._task = None

        logger.info("Scheduler detenido.")

    async def _execute_job(self) -> None:
        try:
            await asyncio.to_thread(self._job)

        except Exception:
            logger.exception(
                "Error no controlado al ejecutar el trabajo periódico."
            )

    async def _run(self) -> None:
        if self._run_on_startup:
            await self._execute_job()

        while True:
            await asyncio.sleep(self._interval_seconds)
            await self._execute_job()