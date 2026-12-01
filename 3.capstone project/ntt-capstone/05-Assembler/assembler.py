#!/usr/bin/env python3
"""Two-pass Hack assembler for the Nand2Tetris capstone (K=84)."""
from pathlib import Path
import argparse
import re
import sys

PREDEFINED = {
    "SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
    **{f"R{i}": i for i in range(16)},
    "SCREEN": 16384, "KBD": 24576,
}
DEST = {"": "000", "M": "001", "D": "010", "MD": "011",
        "A": "100", "AM": "101", "AD": "110", "AMD": "111"}
JUMP = {"": "000", "JGT": "001", "JEQ": "010", "JGE": "011",
        "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111"}
COMP = {
    "0":"0101010", "1":"0111111", "-1":"0111010",
    "D":"0001100", "A":"0110000", "M":"1110000",
    "!D":"0001101", "!A":"0110001", "!M":"1110001",
    "-D":"0001111", "-A":"0110011", "-M":"1110011",
    "D+1":"0011111", "A+1":"0110111", "M+1":"1110111",
    "D-1":"0001110", "A-1":"0110010", "M-1":"1110010",
    "D+A":"0000010", "D+M":"1000010",
    "D-A":"0010011", "D-M":"1010011",
    "A-D":"0000111", "M-D":"1000111",
    "D&A":"0000000", "D&M":"1000000",
    "D|A":"0010101", "D|M":"1010101",
}

SYMBOL_RE = re.compile(r"^[A-Za-z_.$:][\w.$:]*$")

def clean_lines(path):
    result = []
    for line_no, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.split("//", 1)[0].strip()
        line = re.sub(r"\s+", "", line)
        if line:
            result.append((line_no, line))
    return result

def first_pass(lines):
    symbols = dict(PREDEFINED)
    labels = {}
    rom = 0
    for line_no, line in lines:
        if line.startswith("(") and line.endswith(")"):
            label = line[1:-1]
            if not SYMBOL_RE.match(label):
                raise ValueError(f"Line {line_no}: invalid label '{label}'")
            if label in symbols or label in labels:
                print(f"Warning: Line {line_no}: duplicate label '{label}'", file=sys.stderr)
                continue
            labels[label] = rom
        else:
            rom += 1
    symbols.update(labels)
    return symbols, labels

def assemble_c(line, line_no):
    if line.count("=") > 1 or line.count(";") > 1:
        raise ValueError(f"Line {line_no}: invalid C-instruction '{line}'")
    if ";" in line:
        left, jump = line.split(";", 1)
    else:
        left, jump = line, ""
    if "=" in left:
        dest, comp = left.split("=", 1)
    else:
        dest, comp = "", left
    if dest not in DEST:
        raise ValueError(f"Line {line_no}: invalid destination '{dest}'")
    if comp not in COMP:
        raise ValueError(f"Line {line_no}: invalid computation '{comp}'")
    if jump not in JUMP:
        raise ValueError(f"Line {line_no}: invalid jump '{jump}'")
    return "111" + COMP[comp] + DEST[dest] + JUMP[jump]

def second_pass(lines, symbols):
    machine = []
    variables = {}
    next_variable = 16
    for line_no, line in lines:
        if line.startswith("(") and line.endswith(")"):
            continue
        if line.startswith("@"):
            symbol = line[1:]
            if not symbol:
                raise ValueError(f"Line {line_no}: missing A-instruction value")
            if symbol.isdigit():
                value = int(symbol)
            else:
                if not SYMBOL_RE.match(symbol):
                    raise ValueError(f"Line {line_no}: invalid symbol '{symbol}'")
                if symbol not in symbols:
                    symbols[symbol] = next_variable
                    variables[symbol] = next_variable
                    next_variable += 1
                value = symbols[symbol]
            if not 0 <= value <= 32767:
                raise ValueError(f"Line {line_no}: A-instruction value out of range: {value}")
            machine.append(f"{value:016b}")
        else:
            machine.append(assemble_c(line, line_no))
    return machine, variables

def main():
    parser = argparse.ArgumentParser(description="Assemble Hack .asm into .hack")
    parser.add_argument("input", help="input .asm file")
    parser.add_argument("-o", "--output", help="output .hack file")
    parser.add_argument("--symbols", default="symbols.txt", help="symbol table output (default: symbols.txt)")
    args = parser.parse_args()
    source = Path(args.input)
    output = Path(args.output) if args.output else source.with_suffix(".hack")
    try:
        lines = clean_lines(source)
        symbols, labels = first_pass(lines)
        machine, variables = second_pass(lines, symbols)
        output.write_text("\n".join(machine) + "\n", encoding="utf-8")
        # K=84; 84 mod 3 = 0: save labels and variables with addresses.
        symbol_rows = ["SYMBOL\tADDRESS\tTYPE"]
        for name, address in sorted(labels.items(), key=lambda item: item[1]):
            symbol_rows.append(f"{name}\t{address}\tLABEL")
        for name, address in sorted(variables.items(), key=lambda item: item[1]):
            symbol_rows.append(f"{name}\t{address}\tVARIABLE")
        Path(args.symbols).write_text("\n".join(symbol_rows) + "\n", encoding="utf-8")
        print(f"Assembled {len(machine)} instructions -> {output}")
        print(f"Symbol table saved -> {args.symbols}")
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
