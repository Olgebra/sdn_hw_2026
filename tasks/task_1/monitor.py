"""Task 1 (6 points): compute per-source traffic rates from flow counters.

Pure Python: the tests exercise this module without Mininet or OSKen.
"""
from common.models import FlowCounter, SourceRate


class FlowRateTracker:
    def __init__(self):
        # dpid -> {'timestamp': float, 'flows': {flow_id: (src_ip, packets, bytes, duration)}}
        self._switches = {}

    def reset(self, dpid: int) -> None:
        """Discard old measurements when a switch disconnects/reconnects."""
        self._switches.pop(dpid, None)

    def update(
        self, dpid: int, timestamp: float, flows: list[FlowCounter]
    ) -> dict[str, SourceRate]:
        """Return per-source cumulative counters and latest pps/bps.

        Rules:
        * First snapshot is a baseline (pps=bps=0).
        * Rate = delta packets/time, delta bytes*8/time.
        * Sum traffic across multiple flows of the same src_ip.
        * A newly installed flow must NOT cause a false traffic spike.
        * Handle flow deletion, counter resets and non-increasing timestamps.
        * Do not mix different switch DPIDs.
        """
        current = {}
        totals: dict[str, list[int]] = {}
        for flow in flows:
            current[flow.flow_id] = (flow.src_ip, flow.packets, flow.bytes, flow.duration)
            entry = totals.setdefault(flow.src_ip, [0, 0])
            entry[0] += flow.packets
            entry[1] += flow.bytes

        state = self._switches.get(dpid)
        if state is None:
            # First snapshot for this switch is only a baseline.
            self._switches[dpid] = {'timestamp': timestamp, 'flows': current}
        else:
            state['flows'] = current
            state['timestamp'] = timestamp
        return {
            src_ip: SourceRate(packets, nbytes, 0.0, 0.0)
            for src_ip, (packets, nbytes) in totals.items()
        }
