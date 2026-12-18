# Trading lab workspace

- For a WSL2 deployment handoff, read [DEPLOYMENT.md](../DEPLOYMENT.md)
  first. On the preview, the next named assignment is [5.1](../DEPLOYMENT.md#gateway-check-51)
  only: check actual port publication and WSL HTTP before native Windows
  HTTP/UI while the isolated gateway is running. Always stop the test gateway.
  Only after passing those checks verify worker independence. Do not sign
  in, provision accounts or load any provider file.
  Use [the review](../docs/deployment-review.md)
  and [active tasks](../openspec/changes/full-local-tool-stack/tasks.md).
  Confirm the owner-supplied base SHA and requested task before editing.
- Work on **one named task**. D1 is implemented. Do not regenerate it,
  reinitialise OpenSpec or treat a package, Compose profile, or screenshot
  as proof of working replay. Never edit an applied migration.
- Use fictional data only. Do not enable schedules, providers, live data,
  orders or unrestricted vault mounts. Do not access Hugging Face. Keep
  the worker independent of the development gateway. Only the simulator
  writes paper ledger events. Current vault search is not historical data.
- Never run integration tests on the working database, replace an active
  deployment, delete volumes or disclose credentials. Stop for missing
  permissions or unexpected changes. Do not commit, push, merge or archive
  unless the owner separately requests that action.
- Report the actual commands, expected versus observed results, failures,
  skipped tests and next decision using a **copy** of
  [the report template](../handoff/REPORT.template.txt). Keep reports local.
