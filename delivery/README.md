# Delivery primitives (incomplete)

These are internal building blocks, not a usable delivery harness. No command,
evidence validation, completion gate, trusted lock storage, contract amendment,
or transition to `verified` or `delivered` is implemented yet. Do not rely on
these primitives to authorize completion. No existing agent is wired to them.

`contract.validate` checks an acceptance index. `freeze` snapshots explicitly
listed project-relative inputs, including the contents of listed directories;
list entire acceptance, fixture and runner directories to detect additions there.
The caller must separately protect and retain the approved lock digest, bind the
lock to the actual contract and acceptance files, and govern revision changes.
The helper rejects symlinks in or on the path to protected inputs. `verify`
compares the snapshot, but cannot protect it from a same-user process or a
caller that supplies a replacement lock.

`state.locked` is an advisory, nonblocking file lock; callers must hold it for
every read-modify-write operation. `write` uses atomic replacement. Transitions
intentionally do not allow verification or delivery until a real completion
gate and integration checks exist. Retry and repair limits, Git reconciliation,
state ownership and authorization are not enforced here yet.

An experimental, deliberately non-completing Phase 2 checker is described in [phase2.md](../docs/implementation/phase2.md). It cannot authorize verification.
