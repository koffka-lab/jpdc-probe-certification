# Historical validation of the preceding outage version

The counts and manuscript details below describe the preceding version, not the current major revision. See VALIDATION.md for current checks.

# Completed validation

The main numerical replay reports PASS in results/verification.json. A fresh-directory analysis run reproduces all ten numerical table fragments byte-for-byte; results/reproduction_check.json records that check. This verifies saved outputs, not a second independent full retraining.

- All 910 main runs have the required five seeds in each dataset/method/regime cell; all saved losses are finite.
- Predictions and summary metrics from all 925 saved neural models are recomputed against the prepared test inputs. FEMNIST unseen-writer predictions are included.
- All 296,400 simulated round outcomes are reconstructed from seeded action-specific worlds. Coverage-event definitions, invitation totals, acceptance and late-upload accounting agree with stored records.
- All 3,200 calibration batches are recomputed from matched counts and compared with exact finite-fixture risks. The known failure under naive dependent sampling is retained; PASS means the reported result is reproducible, not that every statistical procedure has valid coverage.
- Thirty small occupancy problems agree with independent vertex enumeration, including infeasible examples. Ten random envelope problems agree with a separate LP. The finite identification and biased-matching constructions agree with their exact values.
- All 12,000 controlled paths satisfy their pathwise descent enclosures. This is the verified smooth benchmark, not the neural models.
- Four feature-model gradients agree with independent double-precision PyTorch autodifferentiation within 4.6e-8 after clipping. Three CNN directional finite differences agree within 2.8e-5 at the tested points.
- Exact image hashes do not overlap across input roles; unseen FEMNIST writers are disjoint from seen test writers. Near-duplicate removal is not asserted.
- The reserve-price follow-up retains 50 selections across ten fresh audit contracts and recomputes all 450 candidate confidence limits. All selected candidates are certified under the stipulated simulation assumptions; paired exploratory intervals retain uncertainty about event-risk changes.
- Five TCP seeds each complete 2,700 audit and 360 training rounds. All 15 physical models replay correctly. The audit process returns four uncertified fallbacks and one nominally certified policy; this does not verify the OS independence assumption.
- The PDF is compiled with the supplied Elsevier class, contains 22 references, a 225-word abstract, seven keywords and the full measured tradeoff discussion. The manuscript and five submission documents have been rendered for layout inspection. The final package includes file hashes and ZIP integrity verification.

Scientific limits remain: synthetic outage laws, one physical host, fixed physical method order, no measured wireless interference, no energy measurements, five neural seeds, no complete named-system reproductions, and unverified neural theorem constants. CPU timing and simulated deadline sums must not be conflated. No GPU experiment has been run. No result is omitted because its comparative direction is unfavorable.
