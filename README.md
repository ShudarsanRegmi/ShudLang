# ShudLang Multi-Backend Experiment Report

Date: 2026-04-01
Repository: `shud_compiler`

## 1. Objective
This project started with a baseline educational compiler for ShudLang and then explored multiple backend strategies from the same frontend/middle-end pipeline:

- Baseline interpreter + pseudo-assembly view
- Bytecode VM backend
- C transpiler backend
- LLVM IR backend

The goal was to evaluate implementation complexity, execution strategy, and visualization depth for each approach.

## 2. Branch Overview

### `baseline` / `master` (tag `v1.0`)
Reference compiler pipeline and visualizer state.

Key commit:
- `48e26f9` (tag: `v1.0`) - interactive graph visualization for parse tree

What it contains:
- Lexer, parser, semantic analyzer with type promotions
- TAC generation + optimizer
- Pseudo-assembly emission (`AssemblyEmitter`)
- Evaluator-based execution path
- Web visualizer with compiler phases

Notes:
- This branch is the clean academic baseline.

---

### `main`
Base branch used for creating experiment branches.

Key commit:
- `ad07896` - added `.gitignore` and cleaned cache artifacts

What it contains:
- Baseline functionality plus repository hygiene improvements.

---

### `bytecodevm`
Stack VM backend experiment.

Key commit:
- `d005d56` - bytecode VM execution engine

Core implementation tried:
- Added `shudlang/bytecode.py`
- Added `shudlang/bytecode_emitter.py` (TAC -> bytecode)
- Added `shudlang/vm.py` (stack-based VM runtime)
- Wired CLI and visualizer to bytecode/VM phases

Execution model:
- `Optimized TAC -> bytecode instructions -> VM interpreter`

What worked:
- End-to-end bytecode emission and VM execution
- Type promotions preserved through backend
- Visualizer extended to show bytecode phase

Challenges handled:
- Label/jump resolution logic in bytecode emitter
- Jump target validation in VM

Assessment:
- Strong educational backend
- Good control over VM semantics
- Still interpreted runtime (not native machine code)

---

### `c-transpiler`
C code generation backend experiment.

Key commits:
- `65bf5a2` - initial C transpiler backend
- `ac70a83` - comprehensive C compilation phase visualization

Core implementation tried:
- Added `shudlang/c_transpiler.py` (TAC -> C source)
- CLI support for C views/run
- Visualizer expanded to show C-specific compilation phases

Execution model:
- `Optimized TAC -> C -> gcc -> native executable`

What worked:
- C code generation from compiler IR
- GCC compile-and-run flow
- Multiple C toolchain phase views (preprocess/assembly/object/symbol-level in visualizer flow)

Challenges handled:
- Format-string and print mapping issues
- Label/control-flow mapping from TAC to C
- UI phase expansion and scaling

Assessment:
- Practical and portable route to native code
- Great visibility into downstream compilation stages
- Easy to debug compared to direct machine code backend

---

### `llvm-ir`
LLVM IR backend experiment (production-oriented path).

Key commit:
- `678445e` - LLVM implementation

Files touched in this branch:
- `shudlang/llvm_backend.py`
- `shudc.py`
- `visualizer/backend/compiler_service.py`
- `visualizer/frontend/src/App.jsx`
- `visualizer/frontend/src/styles.css`

Core implementation tried:
- Added LLVM backend that lowers optimized TAC to LLVM IR
- Added LLVM-specific CLI phases:
  - `-llvm`
  - `-llvm-opt`
  - `-native-asm`
  - `-run-native`
- Added visualizer phases for:
  - LLVM IR
  - Optimized LLVM IR
  - Native assembly
  - Native output

Execution model:
- `Optimized TAC -> LLVM IR -> (opt) -> (llc) -> (gcc) -> native executable`

What worked:
- LLVM IR generation confirmed
- UI/backend integration for LLVM artifacts confirmed
- Graceful fallback messaging when LLVM tools are missing

Observed environment blocker:
- System currently has `gcc` only; missing `llc` and `opt`
- Result:
  - `-llvm` works
  - `-llvm-opt` falls back to unoptimized IR with warning
  - `-native-asm` / `-run-native` report missing `llc`

Diagnostics improved:
- Error messages were updated to include concrete Linux install hints.

Assessment:
- Architecturally the most scalable/production-style path
- Requires LLVM toolchain availability on host

## 3. Comparative Summary

| Backend | Branch | Complexity | Runtime Style | Native Code | Tooling Dependency |
|---|---|---:|---|---|---|
| Baseline Evaluator | `baseline`/`main` | Low | AST interpret | No | Python only |
| Bytecode VM | `bytecodevm` | Medium | Bytecode interpret | No | Python only |
| C Transpiler | `c-transpiler` | Medium-High | AOT via gcc | Yes | gcc |
| LLVM IR | `llvm-ir` | High | AOT/JIT-ready | Yes | LLVM (`opt`,`llc`) + gcc/clang |

## 4. What Was Tried Across Branches

1. Common front/mid-end retained in all paths:
- Lexing
- Parsing
- Semantic typing + promotion tracking
- TAC generation
- TAC optimization

2. Backend alternatives tested:
- Bytecode instruction set + VM interpreter
- C transpilation and native build via gcc
- LLVM IR lowering and native assembly/runtime pipeline hooks

3. Visualization strategy expanded over time:
- Started with core compiler phases
- Added graph parse-tree UX
- Added backend-specific phase tabs (bytecode, C pipeline, LLVM pipeline)

## 5. Current Status Snapshot

- `main` remains clean base for branching.
- `bytecodevm` is complete and runnable.
- `c-transpiler` is complete and includes rich C-phase visualizations.
- `llvm-ir` implementation exists and compiles at project level; full native LLVM execution requires installing LLVM tools.

## 6. Gaps / Risks

1. Toolchain portability risk:
- LLVM backend behavior depends on host toolchain availability.

2. Feature coverage risk:
- As language features grow (loops/functions), backend lowerings must stay aligned.

3. UX complexity risk:
- Too many phases can overwhelm users without grouping/filtering.

## 7. Recommended Next Steps

1. Standardize branch naming:
- Keep one canonical branch per approach (`bytecodevm`, `c-transpiler`, `llvm-ir`).

2. Add environment preflight command:
- Example: `shudc --doctor` to verify `gcc`, `opt`, `llc`, `clang` availability.

3. For LLVM branch completion:
- Install LLVM toolchain on dev machine:
  - `sudo apt update`
  - `sudo apt install llvm clang`
- Re-run native pipeline checks.

4. Add small backend conformance tests:
- Same source program should match output across evaluator, VM, C, LLVM backends.

## 8. Commit Trail (High Signal)

- `026f077` - baseline implementation
- `48e26f9` - parse tree graph visualizer (`v1.0`)
- `ad07896` - `.gitignore`/cleanup on base branch
- `d005d56` - bytecode VM backend
- `65bf5a2` - initial C transpiler backend
- `ac70a83` - advanced C phase visualization
- `678445e` - LLVM IR backend integration

## 9. Final Conclusion
All three backend strategies were successfully explored from a shared compiler core:

- Bytecode VM proved backend control and pedagogical clarity.
- C transpiler delivered practical native compilation with strong phase visibility.
- LLVM IR path established a production-grade architecture, currently limited only by missing host LLVM tools.

This repository now serves as a multi-backend compiler lab with progressively advanced code-generation strategies.
