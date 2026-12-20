# Research questions

1. The [second decoder](research/session_oracle.py) matched both binaries over [4,316 distinct sessions](BENCHMARKS.md#whole-session-differential-check). Can an independent reviewer reproduce this with a different generator and fault-injected I/O?
2. Can an independent monotonic anchor survive restoration of the authority itself? What retention costs are unavoidable for unbounded retry windows?
3. The [paired study](research/FINAL_RESULTS.md) measures equal byte budgets with two local models. How sensitive are these results to alternative prompt formats and distributions without outcome controls?
4. Can future independent reviewers reproduce the results with unrelated hardware, kernels and MCP clients? These evaluations are deferred.
5. What information survives changes to the policy language, client membership or time source? G2 fixes exactly two account identities and logical ticks.

See the [review log](research/REVIEW.md), [lab brief](research/LAB.md) and [enterprise brief](research/ENTERPRISE.md).
