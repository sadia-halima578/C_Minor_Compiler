# Member 3 — SRS Requirement Traceability

**Project:** C Minor Compiler  
**Responsible Component:** Student Intermediate Representation and QBE Backend

This document maps the Member 3 implementation to the compulsory requirements in the Software Requirements Specification (SRS).

| SRS ID | Requirement | Implementation / Evidence | Status |
|---|---|---|---|
| CM-IR-001 | Separate, documented and inspectable Student IR | `student_ir.py`, `--dump-student-ir`, `--emit-student-ir`, `MEMBER3_IR_DOCUMENTATION.md` | Implemented |
| CM-IR-002 | IR represents constants, variables, assignments, arithmetic, comparisons, Boolean values, branches, calls and returns | `student_ir.py`; arithmetic, comparison, logical and six-parameter function tests | Implemented for tested cases |
| CM-IR-003 | Explicit control flow for conditions, loops, break, continue, early returns, recursion and short-circuit evaluation | `student_ir.py`; control-flow, recursion and short-circuit tests | Implemented for tested cases |
| CM-IR-004 | Deterministic Student IR output | Repeated `--dump-ir` output compared using `diff` | Verified |
| CM-CG-001 | Translate Student IR into QBE IL | `student_ir_to_qbe.py` | Implemented |
| CM-CG-002 | Translate variable identity, reads, writes, branches, temporaries, calls, function boundaries and returns | `student_ir_to_qbe.py`; function and control-flow tests | Implemented for tested cases |
| CM-CG-003 | Use QBE 32-bit word values, signed arithmetic and valid control flow | QBE translator; signed arithmetic and control-flow tests | Implemented for tested cases |
| CM-CG-004 | Generate assembly, object files and executables through the required toolchain | `main.py`; `--emit-asm` and `--build` tests | Verified |
| CM-CG-005 | Identify selected backend in compiler capabilities | `main.py --capabilities` reports QBE and `amd64_sysv` | Verified |
| CM-CG-006 | Use QBE with the required target configuration | QBE invoked with `-t amd64_sysv` | Verified |
| CM-CG-007 | Handle backend failures, preserve existing assembly output and clean temporary files | Atomic assembly generation; simulated QBE failure test | Verified for tested failure case |
| CM-CG-008 | Generate executables using ordinary Linux startup and linking conventions | `main.py` uses GCC to assemble and link generated assembly/object files | Verified for tested programs |
| CM-CG-009 | Implement custom Student IR to QBE translation | `student_ir_to_qbe.py` | Implemented |

## Backend Environment

| Item | Configuration |
|---|---|
| Backend | QBE |
| Installed QBE package version | 1.2-3build1 |
| Target | amd64_sysv |
| Assembly toolchain | GCC |
| Operating environment | Ubuntu on WSL |

The SRS references QBE 1.3. The installed version is documented accurately, and compatibility should be evaluated against the required backend behavior.

## Test Evidence

The following tests were performed during development:

1. Basic arithmetic — expected result 5.
2. Function call — expected result 30.
3. Recursive factorial — expected result 120.
4. For loop with break and continue — expected result 6.
5. Variable shadowing — expected result 10.
6. Void function — expected result 7.
7. Function prototype — expected result 25.
8. Recursive function with prototype — expected result 120.
9. Logical OR — expected result 9.
10. Short-circuit evaluation — expected result 8.
11. Mutual recursion — expected result 1.
12. Six-parameter function — expected result 21.
13. Signed arithmetic — expected result -7 (observed process exit code 249).
14. Signed division and remainder — expected result 1.
15. Variable names beginning with `t` — expected result 15.
16. Deterministic IR generation — repeated outputs compared with `diff`.
17. Assembly, object file and executable generation — verified.
18. Backend failure handling — existing assembly preserved and temporary file cleaned.

## Scope and Limitations

This traceability record covers the Member 3 Student IR and QBE backend responsibilities. Requirements assigned to other team members and team-wide acceptance requirements must be verified separately.

A status of "Implemented" or "Verified" refers to the implementation and tests performed during development; it does not by itself establish complete acceptance of every possible input or edge case.