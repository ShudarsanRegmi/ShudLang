# Academic Lab Report: Design and Implementation of a Multi-Phase Compiler for ShudLang

## Abstract
This report presents the design and implementation of a mini-compiler for a domain-specific educational language, ShudLang. The work covers a complete compilation pipeline: lexical analysis, parsing, semantic analysis with implicit type promotion, intermediate representation (IR) generation, optimization, and multiple backend strategies. Three execution/code-generation approaches were studied: (1) direct interpreted execution from analyzed AST, (2) stack-based bytecode virtual machine execution, and (3) transpilation to C followed by native compilation. An LLVM IR pathway was also developed for production-style lowering and native code generation. The study compares trade-offs in complexity, portability, and performance potential.

## 1. Introduction
Compiler construction is a core systems topic that demonstrates how high-level program specifications are transformed into executable artifacts. This lab focused on implementing a full compiler workflow and experimentally evaluating different backend methods while reusing a common front-end and middle-end.

### 1.1 Problem Statement
Build a compiler for ShudLang that:
1. Performs all classical phases of compilation.
2. Supports type inference and numeric type promotion.
3. Produces an analyzable intermediate form.
4. Supports alternative backend targets for execution.

### 1.2 Language Scope
ShudLang supports:
- Variable assignment
- Arithmetic expressions
- Conditional branching (`if/else`)
- Printing values
- Basic scalar types: integer, floating-point, string, boolean (inferred)

## 2. Objectives
The lab objectives were:
1. Implement a modular 6+ phase compiler architecture.
2. Insert implicit conversions during semantic analysis (e.g., `int -> float`).
3. Generate TAC-style intermediate representation.
4. Apply optimization at IR level.
5. Compare backend options: AST evaluator, bytecode VM, C transpilation, LLVM IR.
6. Visualize intermediate artifacts for debugging and pedagogy.

## 3. Methodology
A phase-wise compiler architecture was used.

### 3.1 Lexical Analysis
The lexer converts source code into tokens with line/column metadata.

Outputs:
- Token kind (identifier, keyword, literal, operator)
- Token lexeme/value
- Source position for diagnostics

### 3.2 Syntax Analysis
A recursive-descent parser was implemented to construct an Abstract Syntax Tree (AST).

Properties:
- Operator precedence handling
- Structured statement parsing (assignment, print, conditional blocks)
- Error reporting on unexpected tokens

### 3.3 Semantic Analysis
Semantic analysis performs symbol/type tracking and promotion insertion.

Key rule:
- In mixed numeric expressions, integer operands are promoted to floating-point when required.

Outputs:
- Symbol table
- Promotion log
- Conversion count metric (used for analysis)

### 3.4 Intermediate Representation (TAC)
The AST is lowered into three-address code (TAC):
- Temporary variables for subexpressions
- Explicit control-flow labels for branching
- Explicit cast operations emitted from semantic phase decisions

### 3.5 Optimization
IR-level simplifications were applied, primarily:
- Constant folding
- Simplification of arithmetic subexpressions where possible

## 4. Backend Strategies Explored
All strategies consume the same optimized TAC (or equivalent analyzed representation), enabling fair comparison.

### 4.1 Direct Evaluator (Reference Execution)
An evaluator executes the analyzed AST directly.

Advantages:
- Minimal runtime dependencies
- Useful as semantic ground truth

Limitations:
- No native code
- Lower scalability

### 4.2 Stack-Based Bytecode VM
TAC is lowered into a compact opcode stream and executed by a virtual machine.

Components:
- Bytecode instruction set (load/store/cast/arithmetic/branch/print/return)
- Bytecode emitter with label resolution
- VM runtime with stack + variable store

Advantages:
- Clear separation between compile-time and runtime
- Better pedagogical insight into instruction-level execution

Limitations:
- Still interpreted
- Requires VM maintenance as language features grow

### 4.3 C Transpilation Backend
Optimized TAC is translated into C, then compiled by a native C compiler.

Pipeline:
`ShudLang -> TAC -> C -> gcc -> native executable`

Advantages:
- Portable native code generation
- Reuses mature C toolchain
- Easier low-level debugging via generated C and assembly

Limitations:
- Mapping from source semantics to C must be carefully preserved
- Generated C may be verbose

### 4.4 LLVM IR Backend
TAC is lowered to LLVM IR, optionally optimized, then lowered to machine assembly and executable form.

Pipeline:
`ShudLang -> TAC -> LLVM IR -> opt -> llc -> gcc/clang -> native executable`

Advantages:
- Production-grade optimization ecosystem
- Target-independent IR with high extensibility

Limitations:
- Toolchain dependency (`opt`, `llc`, `clang/gcc`)
- Higher implementation complexity

## 5. Experimental Observations
### 5.1 Functional Correctness
All implemented paths preserved the same observable semantics on tested programs:
- Correct arithmetic
- Correct conditional branching
- Correct type promotion behavior
- Matching printed outputs

### 5.2 Phase Visibility
A visualization interface was used to inspect:
- Lexical tokens
- Parse tree
- Semantic annotations
- TAC and optimized TAC
- Backend artifacts (bytecode/C/LLVM/native forms)

This greatly improved debugging and helped validate phase-to-phase correctness.

### 5.3 Toolchain Effects
The LLVM workflow depends on local availability of LLVM binaries.
- Without `opt`, optimized LLVM IR falls back to unoptimized IR view.
- Without `llc`, native assembly/native execution from LLVM cannot complete.

This emphasizes that production backends require environment preflight checks.

## Screenshots

1. Front page / project overview
![Front page and project overview](images/1_frontpage.png)

2. Secondary overview / setup snapshot
![Secondary overview or setup snapshot](images/2_second_photo.png)

3. Parse tree visualization
![Parse tree visualization](images/3_parse_tree.png)

4. Semantic analysis output
![Semantic analysis and type promotion details](images/4_semantic.png)

5. IR (TAC) generation
![Three-address code generation](images/5_ir_tac.png)

6. Optimized TAC output
![Optimized intermediate representation](images/6_optimized_tac.png)

7. Code generation phase output
![Code generation phase output](images/7_output_code_gen.png)

8. CLI execution/output snapshot
![CLI output snapshot](images/8_cli_output.png)


## 6. Comparative Discussion
### 6.1 Complexity vs Capability
- Evaluator: lowest complexity, lowest execution sophistication.
- Bytecode VM: medium complexity, strong educational value.
- C backend: medium-high complexity, practical native code path.
- LLVM backend: high complexity, strongest long-term production potential.

### 6.2 Recommended Usage Context
- Teaching semantics and basic compilation: Evaluator + TAC.
- Teaching runtime models and VM internals: Bytecode backend.
- Practical systems lab with native output: C backend.
- Advanced compiler course/project: LLVM backend.

## 7. Limitations
Current implementation scope is intentionally bounded:
- No user-defined functions
- No loops in the tested language subset
- No full static type checker beyond supported constructs
- No register allocation research (delegated to downstream compilers)

## 8. Conclusion
The lab successfully demonstrated a modular compiler architecture and validated that a common front-end/middle-end can target multiple backend paradigms. The study highlights a key compiler engineering principle: clean intermediate representations enable backend experimentation without redesigning the whole compiler. Among explored approaches, C and LLVM paths provide native execution potential, while bytecode VM provides excellent pedagogical transparency.

## 9. Future Work
1. Extend language with loops and functions.
2. Add backend conformance tests to ensure output equivalence across targets.
3. Add performance benchmarking across evaluator/VM/C/LLVM.
4. Introduce SSA-based middle-end optimizations before backend lowering.
5. Add robust diagnostics and recovery in parser/semantic phases.

## 10. References
1. Aho, Lam, Sethi, Ullman, *Compilers: Principles, Techniques, and Tools*.
2. Appel, *Modern Compiler Implementation*.
3. LLVM Project Documentation: IR, `opt`, `llc`, and code generation flow.


