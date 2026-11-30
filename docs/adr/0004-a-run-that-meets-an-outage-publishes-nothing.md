# A run that meets a simulator outage publishes nothing and is never retried

The simulator is shared and drops out: three times in 72 minutes on 29 November. CI treats an outage the same way before a run and during it. Before any test, CI creates one account through the API layer, the first call of every test but the contract test; if that fails, the run stops with "Simulator unavailable". If the run summary later counts a test under `Simulator unavailable`, the run stays red and keeps its artifacts. In both cases nothing goes to GitHub Pages, so the published report and its run history describe the simulator's behaviour and never its absence. CI does not retry; a person re-runs the workflow.

## Considered Options

- **Read `/health` before the tests:** the ticket's first wording. Rejected: `/health` sometimes answers 500 beside an account creation on the shared simulator, in 3 of 16 probe rounds in ticket 08, so another user's traffic would stop a healthy run.
- **Retry the run, or its failed tests, automatically:** rejected: the suite retries nothing, because a retry turns a race-condition defect into a green run.
- **Publish the report with its `Simulator unavailable` category:** rejected: the README links the latest report, and its run history feeds flaky-test detection. An outage would stand there as failing tests until the next run.

## Consequences

The published report can be older than the latest run. The run's page says why: an error annotation names the outage, and for an outage during the run the job summary does too.

Two outages would still publish, as unexpected failures, because the run summary counts only a 502, 503 or 504 as `Simulator unavailable`. One is a restart that wipes the simulator's accounts in the middle of a run with none of those statuses reaching a test. The other is a backend that hangs or refuses connections, so that a call ends in a timeout or a connection error with no status at all; the check before the tests does count those. Both are inferred, not observed: in the three outages seen, the load balancer answered 502 or 503 at once.
