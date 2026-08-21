import asyncio

import pytest

from app.scheduler.scheduler import PeriodicScheduler


def test_scheduler_rejects_non_positive_interval():
    with pytest.raises(ValueError) as error:
        PeriodicScheduler(
            job=lambda: None,
            interval_seconds=0,
        )

    assert str(error.value) == (
        "interval_seconds debe ser mayor que cero."
    )


@pytest.mark.anyio
async def test_scheduler_runs_periodic_job():
    executions = 0
    execution_event = asyncio.Event()

    def job():
        nonlocal executions

        executions += 1
        execution_event.set()

    scheduler = PeriodicScheduler(
        job=job,
        interval_seconds=1,
        run_on_startup=True,
    )

    scheduler.start()

    await asyncio.wait_for(
        execution_event.wait(),
        timeout=2,
    )

    await scheduler.stop()

    assert executions >= 1
    assert scheduler.is_running is False


@pytest.mark.anyio
async def test_scheduler_start_is_idempotent():
    scheduler = PeriodicScheduler(
        job=lambda: None,
        interval_seconds=60,
    )

    scheduler.start()
    first_task = scheduler._task

    scheduler.start()
    second_task = scheduler._task

    await scheduler.stop()

    assert first_task is second_task
    assert scheduler.is_running is False


@pytest.mark.anyio
async def test_scheduler_can_stop_before_first_execution():
    executions = 0

    def job():
        nonlocal executions
        executions += 1

    scheduler = PeriodicScheduler(
        job=job,
        interval_seconds=60,
        run_on_startup=False,
    )

    scheduler.start()
    await scheduler.stop()

    assert executions == 0
    assert scheduler.is_running is False