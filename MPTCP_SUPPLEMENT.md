# Complete MPTCP supplement

Published 1 December 2026. These archives contain the complete recorded populations, including unsuccessful investigations, development pilots, frozen protocols, source dependencies, analysis and reconstruction instructions. No experimental records were regenerated for this publication.

| Study | Population | Download |
|---|---|---|
| Four active paths | 40 contracts; 280 complete jobs | [MPTCP_Active_Path_Records.zip](supplement/MPTCP_Active_Path_Records.zip) |
| Earlier paced study | 48 blocks crossing four and eight paths; 672 jobs | [MPTCP_Live_Acquisition_Records.zip](supplement/MPTCP_Live_Acquisition_Records.zip) |

The earlier paced study's inconclusive eight-path complete-job comparison and predominantly primary-subflow traffic remain included. The active-path confirmation passes its six prespecified criteria in its controlled population. Both studies use genuine kernel MPTCP on virtual links; physical certificates remain nominal.

## Integrity and reconstruction

Archive SHA-256 checksums are listed in [supplement/SHA256SUMS](supplement/SHA256SUMS). Each archive also contains a `MANIFEST.sha256` for its individual files. Extract the archives into separate working directories, preserving all paths. Each directory then contains the relevant `mptcp_*` study and its controller dependencies. Read that study's `README.md` and `PROTOCOL.md` before reconstruction. NumPy, SciPy and pandas are needed; reconstruction of saved observations does not require running the guest.

The active-path `ANALYSIS_CORRECTION.md` documents the corrected size-group diagnostics; frozen decisions and primary criteria are unchanged. The paced `EXECUTION_INTERRUPTION.md` documents the original execution interruption. No failed outcomes have been removed. Third-party runtime binaries are not redistributed; pinned preparation instructions are included.

The source protocols were frozen before data collection. Publication of these complete archives does not change either freeze. The experimental supplement remains separate from the journal submission package.
