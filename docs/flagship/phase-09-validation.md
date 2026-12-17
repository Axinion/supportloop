# Phase 09 release-validation follow-up

Started December 16, 2026, America/Chicago. Baseline HEAD `f6c0b89`; branch `codex/phase-09-validation`. The prior Phase 09/security work is committed and pushed by owner request. This follow-up is local; no new push, merge, workflow dispatch, deployment, billing or license choice is authorized.

## Plan / acceptance gates

- Fix the real Docker-context blocker: root `.dockerignore` excludes docs, including the review artifact newly copied by Dockerfile. Reinclude only required parents and the single public review JSON; retain secret/build/evidence exclusions. Add bounded standard-library context/COPY checks with an explicit limited syntax contract and negative tests; do not claim they replace Docker.
- Recheck the existing local API/SQL baseline under the memory guard and protected contracts. No dependency or application behavior change planned. Keep heavy jobs serial and stop services.
- Prepare a manual opt-in Linux container build/offline speech check on a standard public GitHub Ubuntu runner, without image pushes, deployment, secrets, caches or artifact uploads. Verify repository visibility and current free-runner policy. Docker/Podman/Colima/Go are absent locally; do not install a VM or claim an image pass. Workflow dispatch additionally requires registration on the default branch and owner approval for the necessary repository changes.
- Create a concrete hash-bound human label/policy/release review pack from existing synthetic data, with public excerpts only and pending reviewer fields. Do not change labels, declare human approval or choose a license.
- Record measured commands, failures, results, source hashes, remaining gates and handoff; stop at owner review.

## Findings and implementation

Two real blockers were found in the committed baseline:

1. Dockerfile copies `docs/flagship/evaluation/review-v1.json`, but the blanket `docs` rule removes it from build context. Ordered parent exceptions now include only that public JSON; other docs and evidence remain excluded. Nested `.env` files and root local AWS/Codex configuration are also excluded. The exact ignore delta is pinned in the existing protected-contract guard, not broadly waived.
2. The workflow pip command containing `--only-binary=:all: -r ...` was an unquoted YAML plain scalar. Its colon-space causes a real parser error. The baseline file was re-parsed and the expected failure preserved. Shell commands now use block scalars; the trigger key is quoted for compatibility with the local YAML1.1 parser as well as GitHub YAML1.2. The repaired file parses successfully. A regression test rejects the same unsafe scalar pattern.

[Docker documents](https://docs.docker.com/build/concepts/context/#dockerignore-files) that ignored files are removed from context and the last matching exception determines inclusion. The standard-library preflight explicitly handles only this repo’s restricted patterns and one-line COPY syntax. It walks actual disk entries, pruning excluded directories before reading their contents; Git-ignored local files cannot silently escape checking. Unsupported syntax and symlinks fail closed. Probes cover environment/config/Git/venv/dependencies/build/cache/evidence boundaries. Only the review JSON may enter docs context. This is a static contract check, **not Docker/BuildKit or Linux execution**.

No app source, dependency pin, migration, corpus, generated API or runtime policy changed. All existing identity/access/citation/exact-confirmation/action/replay invariants remain protected. No new application dependency or persistent service was installed.

## Remote baseline and zero-cost Linux plan

Read-only GitHub inspection confirms `Axinion/supportloop` is public and prior work was merged through PR#2 into main at `5d20c2dabc7ebe64f498640e709e4e2677ba170b`, the same tree as local baseline `f6c0b89`. The workflow is registered as ID 454614713. Two existing push-event failure records are preserved; [the main failure](https://github.com/Axinion/supportloop/actions/runs/49466652541) reports zero runner jobs. No new workflow was dispatched or rerun by this phase. Do not mislabel those existing failures as successful Linux validation.

Docker, Podman, Colima and Go are absent locally. Installing a VM would add resource cost without proving hosted constraints, so none was installed. The prepared workflow remains manual-only, with the Linux input default false, read-only repository permissions and serial jobs. The opt-in Linux job builds an image only on a standard Ubuntu public runner, then runs the existing offline Linux speech smoke under one CPU/384 MiB/96 PIDs/90 seconds, read-only root, no network/capabilities and a bounded tmpfs. The job has a 25-minute limit and removes its local image. It does not push an image, deploy, use provider/database credentials or upload caches/artifacts. The offline job must pass first. A failure of the future job is a failure, never permission to bypass a gate.

Current [GitHub billing documentation](https://docs.github.com/en/billing/concepts/product-billing/github-actions) says standard public-repository runners are free; larger runners are not. Visibility is verified and both jobs explicitly require public visibility and `ubuntu-24.04`; no larger/private/custom runner is configured. No billing setting or spending limit changed. Artifact/cache upload steps are absent. Recheck visibility/policy when dispatching; this is a dated observation, not an indefinite service-price guarantee.

The [manual-workflow documentation](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) requires a workflow on the default branch. Registration already exists here. The corrected local workflow still needs an owner-approved commit/push so it is available on the selected remote ref, then an explicit manual dispatch. No merge or deployment is part of the proposed job. If GitHub requires default-branch repair, stop for separate merge approval rather than forcing it.

## Concrete human review pack

[PACK.md](review/PACK.md), [DECISIONS.json](review/DECISIONS.json) and [manifest](review/manifest.json) bind 16 existing synthetic benchmark cases plus one bounded public candidate and one synthetic notice to input hashes. All 18 entries and reviewer name/role/date are blank/pending. Only public policy excerpts are exported; restricted passages are absent and missing authorized context is labeled. Existing author labels are visible, so this is not blind independent benchmarking or a new holdout evaluation.

The generator refuses to overwrite an existing folder. A new input snapshot requires a new versioned pack; completed human decisions must be preserved. The checker validates bindings, membership, verdict schema and reviewer/reason fields if entries are filled. It always reports no runtime/deployment authority. Human identity/independence is self-attested metadata, not cryptographic proof. No label, candidate threshold, source or review decision was changed by the assistant. No license was selected or applied.

## Actual checks and measured resources

- **165/165 existing API/SQL/voice tests**, 28.536 seconds, one local HTTP worker/isolated PostgreSQL/controlled providers, with cleanup. No real provider request or quota consumed.
- **Seven packaging/workflow tests**: baseline review exclusion reproduced; narrow current inclusion/secret probes; ordered parent exceptions; unsupported patterns/COPY rejection; double-star directory exclusion; workflow scalar/trigger regression. These are static tests, not image acceptance.
- **Three review-integrity tests**: reproduction/pending state/no restricted excerpts; stale membership/pack rejection; claimed verdicts require reviewer/reason fields and never grant runtime authority.
- Actual Ruby/Psych YAML parse plus decoded manual/public-runner/input/permission/serial-job/no-upload checks pass. This is not full Actions execution or a complete Actions schema validator. Initial invalid baseline YAML is preserved as an expected failure.
- Protected UI/evaluation/release contracts and Ruff/format checks pass; generated API/corpus/dataset remain unchanged. Fresh OSV audit completed on 32 installed Python versions with zero known findings; npm audit also reports zero known findings. No blind upgrades or advisory waivers.
- Browser/build source is unchanged; earlier 85 fixture checks and ten actual-API browser checks retain their original dates/scopes. They are not newly rerun or falsely counted as this phase’s Linux evidence.

Full regression sampled 256912 KiB (~251 MiB), minimum reported headroom 32%, warning pressure but never critical, no guard stop. Jobs were serial/nice 15/one worker under the explicit moderate guard (1 GiB sampled process tree, Node heap 256 MiB, headroom floor 20%, critical/unknown stop). Measurements omit compressed/graphics/user-app memory and are not OS hard caps or hosted/FPS guarantees. No new preview, VM, model or browser was left running. Task-owned DB/API services are stopped; pre-existing 48240 remains untouched. Context file count/byte total in evidence is a local-disk observation, not an image size or stable benchmark; ignored development caches can change it.

## Handoff and approval boundary

Current status, handoff, README, architecture/threat/reproduction docs are updated. [Evidence](evidence/phase-09-validation/verification.json) includes source hashes, baseline parser failure, current parsed workflow/gate checks, read-only repository/run metadata, source exclusions, tests, audit results and sampled memory. Earlier phase evidence is retained unchanged.

**Ready for owner review; actual Linux image/OS gate and human review remain pending.** Request approval only after these concrete fixes are reviewable: commit/push this branch and dispatch its opt-in Linux CI. Standing user instructions require approval before pushing, so no new commit/push, merge, dispatch, deployment, billing change or production mutation occurred. Physical acoustics, sustained hosted capacity, independent semantic/calibration evidence and project-license choice remain separate pending gates. Phase 05 candidate remains disabled.
