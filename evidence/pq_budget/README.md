# Access Pass PQ budget pilot (draft)

After the existing CI rebuilds the two WASM modules, the pilot replays the
same behavioral journey with numeric FUEL and linear-memory telemetry enabled.
It compares measurements to the previously reproduced AVM PQ Budget Lab
SDK 0.6.8 reference (11 call commands, 26 replayed inputs), separately for
Access Pass and its wallet. The candidate artifact hashes are recorded; a
changed runtime, missing measurement or mismatched replay count is
inconclusive. There is no live deployment; Falcon is not measured.

The 25% memory margin, +10% FUEL delta and +one WASM page delta are **pilot
policy**, not official network limits. The negative-control draft differs
from the positive draft only by raising required memory headroom to 80%.
The current 131,072 B peak on a 393,216 B declaration leaves 66% when
rounded down, so that policy must fail even though the journey passes.
Do not merge the negative control. This pilot does not set required checks
or modify branch protection.
