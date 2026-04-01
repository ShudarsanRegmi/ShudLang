# Shud Compiler (`shudc`)

`shudc` is a mini GCC-style compiler pipeline for **ShudLang**, focused on automatic type promotion with full phase observability.

## Functional Requirements Implemented

- Input handling from source file (`.shud`)
- Lexical analysis for identifiers, numbers, strings, operators, and keywords
- Syntax analysis with AST generation
- Semantic analysis with type inference and promotion (`int -> float`)
- Conversion tracking and promotion logs
- Intermediate code generation (three-address code)
- Basic optimization (constant folding)
- Final pseudo-code generation and execution output

## ShudLang Keywords (ASCII only)

- `sthapayati`: assignment
- `prakashaya`: print
- `yadi`: if
- `anyatha`: else

## CLI Flags

```bash
python3 shudc.py input.shud
python3 shudc.py -lex input.shud
python3 shudc.py -parse input.shud
python3 shudc.py -sem input.shud
python3 shudc.py -ir input.shud
python3 shudc.py -opt input.shud
python3 shudc.py -code input.shud
python3 shudc.py -v input.shud
```

## Expected Deliverable Shape

A complete submission should include:

- Compiler source modules in `shudlang/`
- CLI entrypoint `shudc.py`
- Sample source file `example.shud`
- Documentation (`README.md`)
- Demonstration screenshots/output for each phase flag

## Example

Source (`example.shud`):

```txt
sthapayati a = 5
sthapayati b = 2.5
sthapayati sum = a + b
prakashaya sum
```

Semantic phase should report promotion from `INT` to `FLOAT` and conversion count.
