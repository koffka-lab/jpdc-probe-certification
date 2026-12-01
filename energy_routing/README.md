# Energy-aware routing application

This simulation adds low-, medium- and high-energy paths with heterogeneous relay batteries. It demonstrates reserve-aware low-to-medium-to-high transitions and compares certification acquisition controls under an identical energy guard. It is not a physical power measurement, a new routing protocol, or evidence of universal network-lifetime improvement.

## Reproduce

The protocol, implementation and primary analysis were frozen before confirmation at https://github.com/koffka-lab/jpdc-probe-certification/commit/347e25456ce8bf216bd2cefcd4600d65a54a368e . Read PROTOCOL.md for all laws, tariffs, capacities, error allocations and comparators. Each saved block contains standardized acquisition snapshots and, for the first 24 blocks, full battery-depletion mission records. All unsuccessful cases remain included.

From the repository or extracted archive root, with Python 3, NumPy, SciPy and pandas:

```sh
python energy_routing/analyze.py
```

A separate replication can execute `python energy_routing/experiment.py` after preserving original records. Existing records are not overwritten. The shared confidence primitives contain no learned planner. The `.04` risk allowance and `.005` continuation-cost allowance are each divided over at most eight adaptive epochs.

All energy amounts are illustrative normalized units. Host process CPU time is measured; its one-unit-per-second energy tariff is an accounting assumption, not a radio or microcontroller power measurement. Relay batteries pay baseline renewal, unsuccessful probes, retries, telemetry and deployment. A separate ledger retains exogenous background traffic. Smaller total consumption from an early-terminated mission is not called an efficiency gain; attempted and delivered requests and energy per delivery must be read together.

The low and medium paths are cheaper to forward on but have smaller batteries. At a bottleneck relay's reserve threshold the candidate is retired; the next eligible higher-energy path is investigated or the currently certified high path is retained. If the high fallback cannot fund a protected packet, service stops. External traffic can exhaust retired nodes, while service transmissions never exceed their launch guard. Certificates expire after 4000 packet opportunities and cannot authorize a retired path.

`DEVELOPMENT.md` and the `development/` directory retain the implementation pilots and event-handling repair. `FREEZE.json` identifies the unchanged confirmation sources. `validation.json`, CSV summaries and RESULTS.md report the completed population. The internal label `near_binding` denotes the harder candidate law; target-mixture risks are approximately 0.09–0.11 and are not asserted to approach the 0.15 limit asymptotically.

Residual-energy routing is established: RFC 6551, https://www.rfc-editor.org/rfc/rfc6551.html ; Smail et al. (2014), https://doi.org/10.1186/1687-1499-2014-139 . This application studies the extra cost of acquiring certificates on those routes.

## Complete archive

Download [Energy_Routing_Supplement.zip](../supplement/Energy_Routing_Supplement.zip), extract at a working root, then follow the reconstruction commands above. The archive contains all sixty confirmation blocks, all pilots and the code. Its SHA-256 is `5eae550d7b01d6aa7b89257a44e4d4f9df9f217788328734e4ec8fe67ff275a7`.
