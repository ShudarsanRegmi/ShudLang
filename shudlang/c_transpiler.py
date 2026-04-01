"""
C Code Transpiler - converts TAC instructions to C code.
Generates compilable C code from three-address code.
"""

class CTranspiler:
    """Converts TAC (Three-Address Code) to C source code."""
    
    def __init__(self):
        self.c_code = []
        self.variables = {}
        self.indent_level = 0
        
    def transpile(self, tac_lines):
        """
        Convert TAC instructions to C code.
        
        Args:
            tac_lines: List of TAC instruction strings
            
        Returns:
            String containing complete C source code
        """
        self._emit_headers()
        self._emit_main_start()
        
        # First pass: process all lines and map labels
        processed_lines = []
        label_map = {}
        
        for line in tac_lines:
            line = line.strip()
            if not line:
                continue
            if line.endswith(':'):
                label_name = line[:-1]
                label_map[label_name] = len(processed_lines)
                processed_lines.append(('label', label_name))
            else:
                processed_lines.append(('instruction', line))
        
        # Second pass: emit instructions
        for i, (line_type, content) in enumerate(processed_lines):
            if line_type == 'label':
                self._emit(f'{content}:')
            else:
                self._emit_instruction(content, label_map, i)
        
        self._emit_main_end()
        return '\n'.join(self.c_code)
    
    def _emit_headers(self):
        """Emit C headers and includes."""
        self.c_code.extend([
            '#include <stdio.h>',
            '#include <stdlib.h>',
            '#include <stdbool.h>',
            '',
        ])
    
    def _emit_main_start(self):
        """Emit main function start."""
        self.c_code.extend([
            'int main() {',
        ])
        self.indent_level = 1
    
    def _emit_main_end(self):
        """Emit main function end."""
        self.c_code.append('    return 0;')
        self.c_code.append('}')
    
    def _emit_instruction(self, line, label_map, line_num):
        """Emit a C statement for a single TAC instruction."""
        line = line.strip()
        
        # Skip empty lines
        if not line:
            return
        
        # Label definition
        if line.endswith(':'):
            label_name = line[:-1]
            self._emit(f'{label_name}:')
            return
        
        # Assignment: var = expression
        if '=' in line and not any(op in line.split('=')[0] for op in ['==', '!=', '<=', '>=']):
            parts = line.split('=', 1)
            lhs = parts[0].strip()
            rhs = parts[1].strip()
            
            # Type casting: (type) value
            if rhs.startswith('(') and ')' in rhs:
                cast_end = rhs.index(')') + 1
                cast_part = rhs[:cast_end]
                value_part = rhs[cast_end:].strip()
                c_type = self._python_type_to_c(cast_part[1:-1])
                self._register_variable(lhs, c_type)
                self._emit(f'{c_type} {lhs} = {cast_part} {value_part};')
            else:
                # Infer type from RHS or use float as default
                c_type = self._infer_type(rhs)
                if lhs not in self.variables:
                    self._register_variable(lhs, c_type)
                    self._emit(f'{c_type} {lhs} = {rhs};')
                else:
                    self._emit(f'{lhs} = {rhs};')
            return
        
        # Print statement
        if line.startswith('print '):
            value = line[6:].strip()
            self._emit_print(value)
            return
        
        # Conditional jump: if_false condition goto label
        if line.startswith('if_false '):
            parts = line.split()
            condition = ' '.join(parts[1:-2])
            label = parts[-1]
            self._emit(f'if (!({condition})) goto {label};')
            return
        
        # Unconditional jump
        if line.startswith('goto '):
            label = line.split()[1]
            self._emit(f'goto {label};')
            return
    
    def _emit_print(self, value):
        """Emit printf statement for printing value."""
        # Handle string literals
        if value.startswith('"') and value.endswith('"'):
            self._emit(f'printf("%s\\n", {value});')
        # Handle variables/expressions
        else:
            # Determine format specifier
            if value in self.variables:
                var_type = self.variables[value]
                if 'float' in var_type:
                    fmt = 'f'
                elif 'int' in var_type:
                    fmt = 'd'
                else:
                    fmt = 's'
            else:
                fmt = 'f'  # Default to float for expressions
            
            self._emit(f'printf("%{fmt}\\n", {value});')
    
    def _emit(self, statement):
        """Emit a C statement with proper indentation."""
        self.c_code.append('    ' * self.indent_level + statement)
    
    def _register_variable(self, var_name, c_type):
        """Register a variable with its type."""
        self.variables[var_name] = c_type
    
    def _infer_type(self, expression):
        """Infer C type from expression."""
        # Simple heuristic: if contains '.', it's float
        if '.' in str(expression):
            return 'float'
        # Check if it's a string literal
        if expression.startswith('"') and expression.endswith('"'):
            return 'const char*'
        # Check if it's a known variable
        if expression in self.variables:
            return self.variables[expression]
        # Default to float for numeric expressions
        return 'float'
    
    def _python_type_to_c(self, py_type):
        """Convert Python type name to C type."""
        type_map = {
            'int': 'int',
            'float': 'float',
            'bool': 'bool',
            'str': 'const char*',
            'string': 'const char*',
        }
        return type_map.get(py_type.strip(), 'float')
