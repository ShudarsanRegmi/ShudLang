from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class LLVMArtifacts:
    llvm_ir: List[str]
    llvm_optimized_ir: List[str]
    native_asm: List[str]
    native_output: List[str]


class LLVMBackend:
    def __init__(self) -> None:
        self._reg_idx = 1
        self._str_idx = 0
        self._branch_idx = 0
        self._globals: List[str] = []
        self._string_pool: Dict[str, Tuple[str, int]] = {}
        self._fmt_num_name = "@.fmt_num"
        self._fmt_num_len = 4  # "%g\n\0"
        self._fmt_str_name = "@.fmt_str"
        self._fmt_str_len = 4  # "%s\n\0"
        self._fmt_int_name = "@.fmt_int"
        self._fmt_int_len = 4  # "%d\n\0"

    def build(self, tac: List[str]) -> LLVMArtifacts:
        llvm_ir_text = self._emit_llvm_ir(tac)
        llvm_ir_lines = llvm_ir_text.splitlines()

        optimized_text = self._optimize_llvm_ir(llvm_ir_text)
        optimized_lines = optimized_text.splitlines()

        native_asm_lines = self._emit_native_asm(optimized_text)
        native_output_lines = self._run_native_binary(optimized_text)

        return LLVMArtifacts(
            llvm_ir=llvm_ir_lines,
            llvm_optimized_ir=optimized_lines,
            native_asm=native_asm_lines,
            native_output=native_output_lines,
        )

    def _emit_llvm_ir(self, tac: List[str]) -> str:
        self._reg_idx = 1
        self._str_idx = 0
        self._branch_idx = 0
        self._globals = []
        self._string_pool = {}

        var_types = self._infer_var_types(tac)
        labels = {line[:-1] for line in tac if line.strip().endswith(":")}

        body: List[str] = []
        body.append("entry:")
        for name, typ in sorted(var_types.items()):
            body.append(f"  %{name} = alloca {typ}")

        block_terminated = False

        for raw in tac:
            line = raw.strip()
            if not line:
                continue

            if line.endswith(":"):
                label = line[:-1]
                if not block_terminated:
                    body.append(f"  br label %{label}")
                body.append(f"{label}:")
                block_terminated = False
                continue

            if line.startswith("goto "):
                target = line.split()[1]
                body.append(f"  br label %{target}")
                block_terminated = True
                continue

            if line.startswith("if_false "):
                cond, target = line[len("if_false "):].split(" goto ", 1)
                cond_reg, cond_type, cond_lines = self._value_to_reg(cond.strip(), var_types)
                body.extend(cond_lines)
                cond_i1, cast_lines = self._to_i1(cond_reg, cond_type)
                body.extend(cast_lines)
                true_label = self._fresh_label("if_true")
                body.append(f"  br i1 {cond_i1}, label %{true_label}, label %{target.strip()}")
                body.append(f"{true_label}:")
                block_terminated = False
                continue

            if line.startswith("print "):
                value = line[len("print "):].strip()
                body.extend(self._emit_print(value, var_types))
                continue

            if " = " in line:
                lhs, rhs = line.split(" = ", 1)
                lhs = lhs.strip()
                rhs = rhs.strip()
                rhs_reg, rhs_type, rhs_lines = self._eval_rhs(rhs, var_types)
                body.extend(rhs_lines)
                target_type = var_types.get(lhs, rhs_type)
                store_reg = rhs_reg
                if rhs_type != target_type:
                    store_reg, cast_lines = self._cast_value(rhs_reg, rhs_type, target_type)
                    body.extend(cast_lines)
                body.append(f"  store {target_type} {store_reg}, {target_type}* %{lhs}")
                continue

        if not block_terminated:
            body.append("  ret i32 0")

        self._emit_format_globals()

        lines: List[str] = []
        lines.extend(self._globals)
        lines.append('declare i32 @printf(i8*, ...)')
        lines.append("")
        lines.append("define i32 @main() {")
        lines.extend(body)
        lines.append("}")
        return "\n".join(lines)

    def _infer_var_types(self, tac: List[str]) -> Dict[str, str]:
        vars_map: Dict[str, str] = {}
        for raw in tac:
            line = raw.strip()
            if " = " not in line:
                continue
            lhs, rhs = line.split(" = ", 1)
            lhs = lhs.strip()
            rhs = rhs.strip()
            rhs_type = self._infer_rhs_type(rhs, vars_map)
            vars_map[lhs] = rhs_type
        return vars_map

    def _infer_rhs_type(self, rhs: str, vars_map: Dict[str, str]) -> str:
        if self._is_string(rhs):
            return "i8*"
        if rhs.startswith("(") and ")" in rhs:
            cast_type = rhs[1:rhs.index(")")].strip()
            if cast_type == "float":
                return "double"
            if cast_type == "int":
                return "double"
        for op in ("<=", ">=", "==", "!=", "<", ">"):
            if f" {op} " in rhs:
                return "i1"
        for op in (" + ", " - ", " * ", " / "):
            if op in rhs:
                return "double"
        if rhs.startswith("-"):
            return "double"
        if self._is_number(rhs):
            return "double"
        if rhs in vars_map:
            return vars_map[rhs]
        return "double"

    def _eval_rhs(self, rhs: str, vars_map: Dict[str, str]) -> Tuple[str, str, List[str]]:
        if rhs.startswith("(") and ")" in rhs:
            close_idx = rhs.index(")")
            target = rhs[1:close_idx].strip()
            inner = rhs[close_idx + 1:].strip()
            reg, typ, lines = self._value_to_reg(inner, vars_map)
            if target == "float":
                cast_reg, cast_lines = self._cast_value(reg, typ, "double")
                return cast_reg, "double", lines + cast_lines
            return reg, typ, lines

        for op in ("<=", ">=", "==", "!=", "<", ">", "+", "-", "*", "/"):
            parts = rhs.split(f" {op} ")
            if len(parts) == 2:
                left, right = parts[0].strip(), parts[1].strip()
                lreg, ltyp, llines = self._value_to_reg(left, vars_map)
                rreg, rtyp, rlines = self._value_to_reg(right, vars_map)
                lines = llines + rlines
                if op in ("+", "-", "*", "/"):
                    lval, lcast = self._cast_value(lreg, ltyp, "double")
                    rval, rcast = self._cast_value(rreg, rtyp, "double")
                    lines.extend(lcast)
                    lines.extend(rcast)
                    out = self._fresh_reg()
                    fop = {"+": "fadd", "-": "fsub", "*": "fmul", "/": "fdiv"}[op]
                    lines.append(f"  {out} = {fop} double {lval}, {rval}")
                    return out, "double", lines

                lval, lcast = self._cast_value(lreg, ltyp, "double")
                rval, rcast = self._cast_value(rreg, rtyp, "double")
                lines.extend(lcast)
                lines.extend(rcast)
                out = self._fresh_reg()
                pred = {
                    "<": "olt",
                    ">": "ogt",
                    "<=": "ole",
                    ">=": "oge",
                    "==": "oeq",
                    "!=": "one",
                }[op]
                lines.append(f"  {out} = fcmp {pred} double {lval}, {rval}")
                return out, "i1", lines

        if rhs.startswith("-") and self._is_simple_value(rhs[1:].strip()):
            inner = rhs[1:].strip()
            reg, typ, lines = self._value_to_reg(inner, vars_map)
            val, cast_lines = self._cast_value(reg, typ, "double")
            out = self._fresh_reg()
            lines.extend(cast_lines)
            lines.append(f"  {out} = fsub double 0.0, {val}")
            return out, "double", lines

        return self._value_to_reg(rhs, vars_map)

    def _value_to_reg(self, token: str, vars_map: Dict[str, str]) -> Tuple[str, str, List[str]]:
        token = token.strip()
        if self._is_string(token):
            gname, glen = self._intern_string(token[1:-1])
            out = self._fresh_reg()
            return out, "i8*", [f"  {out} = getelementptr inbounds [{glen} x i8], [{glen} x i8]* {gname}, i64 0, i64 0"]

        if self._is_number(token):
            return self._normalize_number(token), "double", []

        if token in vars_map:
            vtyp = vars_map[token]
            out = self._fresh_reg()
            return out, vtyp, [f"  {out} = load {vtyp}, {vtyp}* %{token}"]

        return "0.0", "double", []

    def _emit_print(self, value: str, vars_map: Dict[str, str]) -> List[str]:
        lines: List[str] = []
        reg, typ, prep = self._value_to_reg(value, vars_map)
        lines.extend(prep)

        if typ == "i8*":
            fmt = self._fmt_ptr(self._fmt_str_name, self._fmt_str_len)
            lines.append(f"  call i32 (i8*, ...) @printf(i8* {fmt}, i8* {reg})")
            return lines

        if typ == "i1":
            int_reg = self._fresh_reg()
            lines.append(f"  {int_reg} = zext i1 {reg} to i32")
            fmt = self._fmt_ptr(self._fmt_int_name, self._fmt_int_len)
            lines.append(f"  call i32 (i8*, ...) @printf(i8* {fmt}, i32 {int_reg})")
            return lines

        val, cast_lines = self._cast_value(reg, typ, "double")
        lines.extend(cast_lines)
        fmt = self._fmt_ptr(self._fmt_num_name, self._fmt_num_len)
        lines.append(f"  call i32 (i8*, ...) @printf(i8* {fmt}, double {val})")
        return lines

    def _to_i1(self, reg: str, typ: str) -> Tuple[str, List[str]]:
        if typ == "i1":
            return reg, []
        val, lines = self._cast_value(reg, typ, "double")
        out = self._fresh_reg()
        lines.append(f"  {out} = fcmp one double {val}, 0.0")
        return out, lines

    def _cast_value(self, reg: str, src: str, dst: str) -> Tuple[str, List[str]]:
        if src == dst:
            return reg, []

        if src == "i1" and dst == "double":
            out = self._fresh_reg()
            return out, [f"  {out} = uitofp i1 {reg} to double"]

        if src == "double" and dst == "i1":
            out = self._fresh_reg()
            return out, [f"  {out} = fcmp one double {reg}, 0.0"]

        if src == "i8*" and dst == "i8*":
            return reg, []

        return reg, []

    def _emit_format_globals(self) -> None:
        if self._fmt_num_name not in "\n".join(self._globals):
            self._globals.append('@.fmt_num = private unnamed_addr constant [4 x i8] c"%g\\0A\\00"')
            self._globals.append('@.fmt_str = private unnamed_addr constant [4 x i8] c"%s\\0A\\00"')
            self._globals.append('@.fmt_int = private unnamed_addr constant [4 x i8] c"%d\\0A\\00"')

    def _intern_string(self, text: str) -> Tuple[str, int]:
        if text in self._string_pool:
            return self._string_pool[text]

        encoded = text.encode("utf-8") + b"\x00"
        llvm_bytes = "".join(self._byte_to_llvm(b) for b in encoded)
        name = f"@.str.{self._str_idx}"
        self._str_idx += 1
        glen = len(encoded)
        self._globals.append(
            f"{name} = private unnamed_addr constant [{glen} x i8] c\"{llvm_bytes}\""
        )
        self._string_pool[text] = (name, glen)
        return name, glen

    def _fmt_ptr(self, global_name: str, arr_len: int) -> str:
        out = self._fresh_reg()
        gep = f"getelementptr inbounds ([{arr_len} x i8], [{arr_len} x i8]* {global_name}, i64 0, i64 0)"
        # Inline GEP in call sites keeps IR short.
        return gep

    def _fresh_reg(self) -> str:
        reg = f"%r{self._reg_idx}"
        self._reg_idx += 1
        return reg

    def _fresh_label(self, prefix: str) -> str:
        name = f"{prefix}_{self._branch_idx}"
        self._branch_idx += 1
        return name

    def _normalize_number(self, token: str) -> str:
        if "." in token:
            return token
        return f"{token}.0"

    def _is_string(self, token: str) -> bool:
        return len(token) >= 2 and token[0] == '"' and token[-1] == '"'

    def _is_number(self, token: str) -> bool:
        try:
            float(token)
            return True
        except ValueError:
            return False

    def _is_simple_value(self, token: str) -> bool:
        return self._is_number(token) or bool(re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", token))

    def _byte_to_llvm(self, b: int) -> str:
        if b == 34:
            return "\\22"
        if b == 92:
            return "\\5C"
        if 32 <= b <= 126:
            return chr(b)
        return f"\\{b:02X}"

    def _optimize_llvm_ir(self, llvm_ir: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            in_ll = os.path.join(tmp, "program.ll")
            out_ll = os.path.join(tmp, "program.opt.ll")
            with open(in_ll, "w", encoding="utf-8") as f:
                f.write(llvm_ir)

            cmd = ["opt", "-S", "-O2", in_ll, "-o", out_ll]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            except FileNotFoundError:
                return self._missing_tool_ir_prefix("opt") + "\n" + llvm_ir
            except subprocess.TimeoutExpired:
                return "; opt timeout, showing unoptimized LLVM IR\n" + llvm_ir

            if proc.returncode != 0:
                return "; opt failed, showing unoptimized LLVM IR\n" + llvm_ir

            with open(out_ll, "r", encoding="utf-8") as f:
                return f.read()

    def _emit_native_asm(self, llvm_ir: str) -> List[str]:
        with tempfile.TemporaryDirectory() as tmp:
            in_ll = os.path.join(tmp, "program.ll")
            out_s = os.path.join(tmp, "program.s")
            with open(in_ll, "w", encoding="utf-8") as f:
                f.write(llvm_ir)

            cmd = ["llc", in_ll, "-o", out_s]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            except FileNotFoundError:
                return self._missing_tool_lines("llc", "native assembly unavailable")
            except subprocess.TimeoutExpired:
                return ["; llc timeout, native assembly unavailable"]

            if proc.returncode != 0:
                return ["; llc failed, native assembly unavailable", proc.stderr.strip()]

            with open(out_s, "r", encoding="utf-8") as f:
                return f.read().splitlines()

    def _run_native_binary(self, llvm_ir: str) -> List[str]:
        with tempfile.TemporaryDirectory() as tmp:
            in_ll = os.path.join(tmp, "program.ll")
            out_s = os.path.join(tmp, "program.s")
            out_exe = os.path.join(tmp, "program")
            with open(in_ll, "w", encoding="utf-8") as f:
                f.write(llvm_ir)

            try:
                llc_proc = subprocess.run(["llc", in_ll, "-o", out_s], capture_output=True, text=True, timeout=15)
            except FileNotFoundError:
                return self._missing_tool_lines("llc", "native run unavailable")
            except subprocess.TimeoutExpired:
                return ["native run unavailable: llc timeout"]

            if llc_proc.returncode != 0:
                return ["native run unavailable: llc failed", llc_proc.stderr.strip()]

            try:
                gcc_proc = subprocess.run(["gcc", out_s, "-o", out_exe], capture_output=True, text=True, timeout=15)
            except FileNotFoundError:
                return ["native run unavailable: gcc not found"]
            except subprocess.TimeoutExpired:
                return ["native run unavailable: gcc timeout"]

            if gcc_proc.returncode != 0:
                return ["native run unavailable: gcc failed", gcc_proc.stderr.strip()]

            run_proc = subprocess.run([out_exe], capture_output=True, text=True, timeout=15)
            if run_proc.returncode != 0:
                return ["native run failed", run_proc.stderr.strip()]
            return run_proc.stdout.splitlines()

    def _missing_tool_ir_prefix(self, tool: str) -> str:
        hint = self._install_hint(tool)
        return f"; {tool} not found ({hint}) showing unoptimized LLVM IR"

    def _missing_tool_lines(self, tool: str, context: str) -> List[str]:
        hint = self._install_hint(tool)
        return [f"{context}: {tool} not found", f"hint: {hint}"]

    def _install_hint(self, tool: str) -> str:
        # Keep hints Linux-first because this workspace runs on Linux.
        if tool in {"llc", "opt"}:
            return "install LLVM tools, e.g. `sudo apt install llvm` (or `sudo apt install llvm-15`/similar)"
        if tool == "clang":
            return "install clang, e.g. `sudo apt install clang`"
        if tool == "gcc":
            return "install GCC, e.g. `sudo apt install build-essential`"
        if shutil.which(tool):
            return f"{tool} is installed but not accessible in this process PATH"
        return f"install `{tool}` and ensure it is on PATH"
