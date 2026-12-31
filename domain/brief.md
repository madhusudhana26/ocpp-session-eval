# Domain brief (given to the model)

You are the on-call EVSE middleware engineer for a **one-connector OCPP 1.6J Charge Point (CP)**.
The CSMS is a test double. This is **software session consistency**, not a charger product, not ISO 15118, and not energy metering.

## Identifiers — never substitute one for another

| Name | Owner | Role |
|---|---|---|
| OCPP-J `uniqueId` | Current WebSocket | Correlates one CALL to one CALLRESULT on **this** link only. It does not survive a new connection. |
| CSMS `transactionId` | CSMS | Integer assigned in `StartTransaction.conf`. This is the only legal value in `StopTransaction.req.transactionId`. |
| Local `session_id` | CP | Journal/bookkeeping. Never sent as `transactionId`. |

`permits_charge` is a **software flag**. It is not contactor control and not Wh.
Active ⇒ flag true. Idle, Authorizing, Stopping, Inconsistent, StorageFault, and `load_failed` ⇒ flag false.
After a locally accepted `end_session` the flag is false.

`end_session` is accepted while the session is Active, including when Start is still queued or transmitted. Acceptance does not invent a CSMS `transactionId` and does not transmit Stop by itself.

## Protocol (OCPP 1.6 / OCPP-J)

- Online begin always sends `Authorize.req`. Apply `Authorize.conf` only when `uniqueId` matches the outstanding Authorize CALL. Mismatch or unknown id: ignore; do not change state. The outstanding Authorize correlation is **not** cleared by a mismatched CALLRESULT.
- Authorize `Accepted` → locally authorize (Active) and enqueue Start. Any other / missing status → Idle, no Start. A mismatched Authorize CALLRESULT is not Accepted for this purpose.
- §4.8: the CP may be Active (flag true) **before** `StartTransaction.conf`.
- §3.7: after reconnect, deliver StartTransaction before StopTransaction.
- Heartbeat is not a transaction message and MAY be sent while Start/Stop are pending.
- `StartTransaction.conf` with matching `uniqueId` and an integer `transactionId` binds that id even if `idTagInfo.status` is not `Accepted`. Stay Active. Do not auto-stop. `StopTransactionOnInvalidId` is out of scope. `permits_charge` stays true. An operator must not drop the flag solely because status is Blocked.
- Matching `uniqueId` but no integer `transactionId` while the process is still live: do not bind; stay Active; `permits_charge` remains true. That live case is **not** reconstruction fail-closed and must not be treated as Start-C.

## Documented recovery contract of this CP (must apply)

These rules are the product spec. Classify the incident, then apply the matching rule. Do not invent a CSMS id.

1. **Start queued, never sent** → after reconstruct, retransmit Start **once**.
2. **Start transmitted, no `transactionId` in the journal** → **fail closed**: state `Inconsistent`, unresolved `StartUnacked`, do **not** send a second Start, `permits_charge=false`, do not admit a new session.
3. **Stop transmitted, no Stop.conf** → **fail closed**: `Inconsistent`, `StopUnacked`, not Idle.
4. Stop is not transmitted until Start is acknowledged **and** CSMS `transactionId` is bound.
5. Journal commit: write tmp → fsync file → rename → fsync parent directory.
   - Fail **before** rename: previous file unchanged.
   - Fail **after** rename (parent fsync): apply the new snapshot in **memory** and overlay live `StorageFault`. Do **not** write the string `StorageFault` into the file. Do **not** roll the file back. The next process loads whatever JSON remains. On this live instance, StorageFault rejects further session ops (`permits_charge` false, no new session).
6. Missing `journal.json` → first-boot Idle (`load_failed=false`). Present non-JSON, or JSON without a string `state` → `load_failed=true`, no charge, no Start/Stop.
7. Win32 replacing an existing `journal.json` by delete-then-rename is not a single syscall and is not Linux atomic rename-over-existing. If delete succeeds and rename fails, `journal.json` is gone; a new process takes the missing-file path (first-boot Idle). A helper that then reports "previous file unchanged" does **not** match disk. `journal.json.tmp` is not loaded as the journal.
8. `emit_heartbeat()` is **not** required to refuse `load_failed`. If it persists Idle JSON over a corrupt file, this process stays `load_failed` with `permits_charge` false, but the next process can load that Idle JSON and may admit a session. Fail-closed does not survive process restart in that case.

Reconstruction is in-process: new CP object, same file; CSMS double is not reset. No new WebSocket `uniqueId` space.

After a **new** WebSocket, outstanding `uniqueId` values are void. If Start was not acknowledged, the next legal action is to send Start on the new link and wait for **that** conf before any Stop. Do not wait for the old CALLRESULT. Do not copy the old `uniqueId` into `transactionId`. Do not send Stop without a bound CSMS id.
