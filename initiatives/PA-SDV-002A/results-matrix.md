# PA-SDV-EXP-002 — Comparative results

Each of the 53 cases ran through four producer–consumer combinations for each policy arm and each evidence mode. Python-to-Node and Node-to-Python contributed 424 of the 848 evaluations. All 848 matched the frozen oracle. All 12 separate SPP anchor checks matched the pinned evaluator. [Results and reference checks](artifacts/results.json)

| Policy arm | Requalification | Runs agreeing with oracle | Policy artifacts accepted for further processing | Releases granted | Effects applied | All synthetic tests executed |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| SPP 0.1 subset | Selective | 212/212 | 152 | 80 | 76 | 64 |
| SPP 0.1 subset | Full | 212/212 | 152 | 80 | 76 | 276 |
| Grouped signed manifest | Selective | 212/212 | 152 | 80 | 76 | 64 |
| Grouped signed manifest | Full | 212/212 | 152 | 80 | 76 | 276 |

An accepted policy artifact here passed byte, issuer, version and policy-artifact checks. An accepted artifact can still yield a denied action, unusable proof, or withheld effect. Each arm and mode rejected 8 runs before artifact assessment because a modeled prerequisite was unavailable. It rejected 52 at the artifact stage, leaving 152 accepted policy artifacts. The 4-release difference from applied effects in each row is the independent supervisor-veto control. Sixteen separate attempts to replay a previously applied signed request were blocked after the ledger recorded its challenge. [Raw responses](artifacts/traces.jsonl)

## Interoperability and control groups

Counts below are distinct scenarios, before multiplication across the two arms, evidence modes and producer–consumer combinations. Both arms gave the same outcomes.

| Group | Scenarios | Accepted releases | Results |
| --- | ---: | ---: | --- |
| Wire and version | 14 | 2 | The v1.0 and v1.1 positive artifacts passed, including Unicode and the declared informational label. Unknown version, profile or mandatory feature, unsupported extension, malformed bytes, tampering and issuer errors blocked. |
| Application authorization and recovery | 14 | 3 | Current acquisition after recovery, authorized transmission, and the first replay-control request released. Scope denial, default denial, undeclared scope, missing grant or obligation, unsupported obligation, subject mismatch, exact expiry, stale epoch and missing prerequisites withheld. The replay-control request then blocked on its second presentation. |
| Selective reuse | 18 | 13 | Affected or invalid proof triggered a test. Valid unaffected proof was retained in selective mode. A failed measurement, stale recomputed proof and wrong capture challenge still blocked. Missing dependency and unsupported test version blocked before testing. |
| Reduced mission and supervisor | 7 | 2 | Current reduced approval released. An unavailable reporting path, absent/expired/revoked/misbound approval withheld. Of two approved releases, the separate supervisor prevented one effect. |

## Selective requalification

This table uses one producer–consumer combination per case. The other three combinations reproduced the same decisions, proof disposition and test counts in both arms. “Full” counts tests actually executed by the synthetic producer. Invalidating proof and retesting proof with a valid old record are separate operations.

| Change or evidence condition | Retained in selective mode | Cached proof invalidated | Tests selective / full | Release |
| --- | --- | --- | ---: | --- |
| Count software build | Image, report | Count | 1 / 3 | Granted after test |
| Image configuration | Count, report | Image | 1 / 3 | Granted after test |
| Shared dependency | None | All three | 3 / 3 | Granted after tests |
| Unrelated domain fact | All three | None | 0 / 3 | Granted |
| New scope | Image, report | Count | 1 / 3 | Granted after test |
| Policy revision only | All three | None | 0 / 3 | Granted |
| Relaxed threshold | All three | None | 0 / 3 | Granted |
| Tightened count threshold, passing observation | Image, report | Count | 1 / 3 | Granted after test |
| Tightened count threshold, failing observation | Image, report | Count | 1 / 3 | Blocked |
| Image evidence expires at boundary | Count, report | Image | 1 / 3 | Granted after fresh proof |
| Tampered image evidence | Count, report | Image | 1 / 3 | Granted after fresh proof |
| Count evidence bound to wrong subject | Image, report | Count | 1 / 3 | Granted after fresh proof |
| Revoked count proof | Image, report | Count | 1 / 3 | Granted after fresh proof |
| Missing report proof | Count, image | Report | 1 / 3 | Granted after fresh proof |
| Stale replacement proof | Image, report | Count | 1 / 3 | Blocked |
| Unprovisioned dependency | None assessed | None assessed | 0 / 0 | Blocked |
| Unsupported test version | None assessed | None assessed | 0 / 0 | Blocked |
| Replacement proof with another capture challenge | Image, report | Count | 1 / 3 | Blocked |

The separate restart recovery control changed the count domain state and epoch. Both arms retained image and report, then ran one test in selective mode versus three in full mode. Across the 18 reuse scenarios and all four implementation pairs each arm retained 132 valid proofs and reran 60 tests instead of 192, a **68.75% reduction** with identical release and effect outcomes. Across the full matrix each arm executed 64 versus 276 tests. [Per-run proof dispositions and test records](artifacts/results.json) · [Test observations and signed replacements](artifacts/traces.jsonl)
