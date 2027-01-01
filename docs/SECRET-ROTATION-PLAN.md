# Historical notification credentials: rotation plan

This plan is deliberately non-operational. No provider credential is included
in the repository and no live secret is rotated by this change. The independent
review found secret-like material in an earlier repository revision; deleting a
line from the current tree is not a revocation.

## Inventory and affected systems

The owner should inventory the complete Git history, CI variables, host
EnvironmentFiles, Docker/Compose secrets and provider dashboards. The affected
runtime surface is the Notifications worker and its mail/provider adapters,
the identity/contact producer that supplies recipient events, the GitHub
Actions environment, and any host secret store used by the deployment. Mailpit
is test-only and must keep synthetic credentials.

The inventory must record only secret names, provider, first/last use, scope,
and a fingerprint. Never copy a value into an issue, log, commit or chat.

## Owner-approved order of operations

1. Freeze notification configuration changes and take a redacted inventory of
   consumers and historical versions. Confirm the owner and incident ticket.
2. Revoke the exposed historical credential at its provider, and issue a new
   least-privilege credential. If the provider cannot revoke independently,
   disable the integration before creating the replacement.
3. Store the replacement in the approved secret store/EnvironmentFile with
   mode `0600`; update the worker's reference without changing event schemas.
4. Restart only the Notifications worker in an isolated staging environment.
   Send a synthetic event to Mailpit, replay the same event, restart the worker,
   and verify one effect, one message and a durable processed marker.
5. Observe retries, quarantine, provider errors and duplicate counters. After
   the observation window, revoke the old credential again if the provider
   supports staged overlap and close the incident with evidence hashes.
6. Repeat the same controlled switch for each dependent producer/consumer in
   dependency order. Do not rotate all services simultaneously.

## Required gates

The owner must approve the provider list, outage window, rollback owner and
retention period before step 2. A rollback restores the previous *reference*
only while the old credential remains valid; it never republishes an exposed
value. If the old credential has already been revoked, roll back by disabling
the integration and issuing a new credential instead.

The current branch is safe for review: a history-aware scan was run against
the working tree and new changes for private-key headers, common cloud-key
formats and long API-key literals without printing matches. A historical match
is still a rotation blocker, not a reason to commit the value or to claim the
incident is fixed.

## Test-only command

Use only synthetic values and the isolated Mailpit stack:

```sh
python -m pytest -q -p no:cacheprovider test_effects.py
```

Real provider calls, external mail delivery and credential rotation require a
separate owner decision.
