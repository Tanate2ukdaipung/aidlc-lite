# Reviewer Unit Protocol Module

Load this module when a review covers one Unit of a per-Unit stage. It adds to `stage-protocol-reviewer.md`.

- **What to pass the reviewer**: the Unit's own artifacts plus the shared inception contracts that pin cross-Unit boundaries (`components.md`, `contract-summary.md`, `unit-of-work.md`).
- **Code Generation reviews**: pass the Unit's source manifest and claimed source paths and review the implementation differentially at those paths rather than sweeping the workspace. A claim that looks unrelated to the Unit is a finding. Also pass the exact test command from `unit-test-instructions.md` and the recorded Construction Verification Command. The reviewer runs them and quotes the result; a command it could not run, or a claim about test results or the coverage floor with no run behind it, is a finding for the person to weigh and is never by itself a reason to withhold READY.
- **Read scope**: the reviewer must not read other Units' `construction/<other-unit>/` content, whether by opening files or by grep, glob or shell patterns that span sibling Unit paths. The one exception: when the current Unit's design explicitly names an integration point in a sibling Unit's file, the reviewer may open that single file, resolved through the shared contracts.
- **Cross-Unit claims** are verified against the shared contracts, not by searching sibling design directories.
- **Guard Policy at a Unit**: under `relaxed` and `off` a change to a Unit's code or documents after review is accepted with one line and the approval stands. Under `strict` the Unit gets one recovery review before its checkpoint can be approved.
