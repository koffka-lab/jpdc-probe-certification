# Search timing extension to 2048 contexts

After completion of the original frozen acquisition campaign and 2--1024-context search benchmark, the author requested an extension of measured search to 2048 contexts. This addendum freezes the extension before timing it; it is not part of the original prespecified confirmation.

The solver, 21-point grid, tolerance, scores and source classes remain unchanged. The extension repeats the original benchmark's 30-state design, with seeds 31000--31029 and both variance/deficit scores and probe/plausible-direct source classes, on one pinned logical CPU (0). It measures construction plus search, records iterations and residual bounds, and reports the three explicit score/grid array sizes. The resulting 120 timings are repeated configurations within 30 blocks, not 120 independent environments. No exhaustive product at 2048 contexts is attempted. The original timing records are preserved.

This extends measured source-search computation only. Full acquisition cost, replacement success and deployment savings remain evaluated through 128 contexts. It must not be described as 2048-context acquisition or physical deployment validation. The standalone extension script refuses to overwrite its recorded CSV.
