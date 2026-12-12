"""Unit test for RequestGate (no Home Assistant needed)."""
import asyncio, importlib.util, pathlib, time

spec = importlib.util.spec_from_file_location("gate", pathlib.Path(__file__).parent.parent / "custom_components" / "runescape_hiscores" / "gate.py")
gate_mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate_mod)

async def main():
    gap = 0.3
    g = gate_mod.RequestGate(gap)
    starts = []
    async def worker(i):
        async with g:
            starts.append((i, time.monotonic()))
            await asyncio.sleep(0.05)       # pretend request
    t0 = time.monotonic()
    await asyncio.gather(*(worker(i) for i in range(5)))
    order = [i for i, _ in starts]
    assert order == [0, 1, 2, 3, 4], f"FIFO order broken: {order}"
    gaps = [starts[k+1][1] - (starts[k][1] + 0.05) for k in range(4)]
    assert all(x >= gap - 0.02 for x in gaps), f"gaps too small: {gaps}"
    first_delay = starts[0][1] - t0
    assert first_delay < 0.1, "first request should not wait"
    print("5 workers: FIFO ok; min gap between requests = %.2fs (wanted %.2fs); first waited %.3fs" % (min(gaps), gap, first_delay))

    # cancellation while waiting must free the queue
    g2 = gate_mod.RequestGate(5)
    async with g2: pass
    async def stuck():
        async with g2: pass
    t = asyncio.create_task(stuck()); await asyncio.sleep(0.1); t.cancel()
    try: await t
    except asyncio.CancelledError: pass
    assert not g2._lock.locked(), "lock leaked after cancellation"
    print("cancellation while waiting releases the lock")
asyncio.run(main())
