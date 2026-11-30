# Completed major-revision validation

The current verification result is results/revision/verification.json (PASS). A fresh-directory run of `reproduce.py --mode analysis` also passes and reproduces all seven revision table fragments byte-for-byte; results/revision/reproduction_check.json records this integration check.

- All 1,119 new saved neural endpoints replay against prepared test inputs, including seen and unseen writers. This is output replay, not independent full retraining.
- All 441,000 simulated training-round receipt outcomes are regenerated and their count/byte accounting checked.
- All 3,120 candidate confidence bounds are recalculated across 60 independent audit contracts and associated studies.
- All 120 physical endpoint states replay; 98 are admitted trained endpoints and 22 are paused untrained states. Physical records contain 153,000 acquisition rounds and 11,760 admitted training rounds. Cancellation, late-upload and wasted-work accounting agree.
- All 350 label-permutation checks preserve the revised strata. The five additional writer cohorts contain 1,440 disjoint writers, separate from the initial cohort; prepared input hashes and roles are checked.
- All 1,200 smooth controlled paths satisfy the tested bounds. Neural theorem constants remain unverified.
- All 5,940 causal hard-budget replays respect their waiting caps. Ex-post resource feasibility is separately labelled and is not used as an optional-stopping certificate.
- The 20-page manuscript compiles without unresolved references or overflowing text. Its 25 references, 217-word abstract, seven keywords, tables and figures are included. All manuscript pages and six pages across the five submission documents were rendered and visually inspected.
- The final outer archive supplies SHA-256 file hashes and is tested for ZIP integrity.

Historical diagnostics and their validation are retained in VALIDATION_LEGACY.md. Their run counts are not added to the new primary study. Passing checks establish numerical and reporting consistency, not independence of the operating system, transfer under unknown shifts, production-network reliability or universal scientific validity. GPU experiments and multi-host field validation remain deferred.
