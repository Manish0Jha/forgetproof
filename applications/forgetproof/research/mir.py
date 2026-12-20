"""Extract branch obligations for the scalar policy from stage 0's actual MIR.

This small translator is trusted. It handles only the straight-line, local-storage
fragment emitted for this crate. It is independent of the Rattle proof generator.
See rattle/logic/semantics/language/src/Syntax.antt for the node definitions.
"""

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

U = "M.int M.u64"
B = "M.bool"
T = "M.int M.u16"
V = "M.int M.u8"
BINDINGS = {
    "purchase": ([U, U, B, U], B, "permits (account a b c) d"),
    "step": ([U, U, U, B, U, T, U], "M.generic 5", "transact a b c d e f g"),
    "capacity": ([U, U, B], U, "capacity (account a b c)"),
    "gap": ([U, U], U, "gap a b"),
}
MAX = {U: 2**64 - 1, T: 65535, V: 255}
IMPORTS = """from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌, ◌≤◌
from native.Bool use eqb, leb, ltb
from std.Bool use Bool, false, true, not
from std.Path use ◌≡◌
from forgetproof use account, permits, capacity, gap, transact
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(text):
    """Read the normalized, fully parenthesized application and cons syntax."""
    tokens = iter(re.findall(r"[()]|[^()\s]+", text))

    def group():
        parts = []
        for word in tokens:
            if word == ")":
                return tuple(parts)
            parts.append(group() if word == "(" else word)
        raise ValueError("truncated MIR")

    require(next(tokens) == "(", "expected a body")
    body = group()
    require(next(tokens, None) is None, "trailing MIR")
    return body


def args(items):
    require(items[-1] == "[]" and all(x == "∷" for x in items[2::3]), "operand list")
    require(len(items) % 3 == 1, "operand list arity")
    return [items[i : i + 2] for i in range(0, len(items) - 1, 3)]


def ty(node):
    return " ".join(node) if isinstance(node, tuple) else node


@dataclass(frozen=True)
class Value:
    kind: str
    term: str


@dataclass
class PathState:
    registers: dict
    cells: dict
    conditions: tuple = ()
    jump: int | None = None
    output: Value | None = None

    def branch(self, fact):
        return PathState(
            self.registers.copy(), self.cells.copy(), self.conditions + (fact,)
        )

    def operand(self, node):
        match node:
            case ("M.copy", index):
                return self.registers[int(index)]
            case ("M.constant", kind, bits):
                k, n = ty(kind), int(bits)
                if k == B and n in (0, 1):
                    return Value(B, ("false", "true")[n])
                if k == "M.unit" and n == 0:
                    return Value(k, "tt")
                require(0 <= n <= MAX[k], "noncanonical constant")
                return Value(k, str(n))
        raise ValueError(f"unsupported operand {node}")

    def cell(self, place):
        op, (pointer, index), kind = place
        require((op, pointer) == ("M.deref", "M.copy"), "unsupported place")
        require(self.cells[int(index)][0] == ty(kind), "memory type")
        return int(index)


class Translation:
    def __init__(self, name, variables, purchase_id):
        self.name = name
        self.parameters, self.result, self.contract = BINDINGS[name]
        self.types = self.parameters + variables
        self.purchase_id = purchase_id
        self.claims = []
        self.returns = 0

    def put(self, p, index, v):
        require(self.types[int(index)] == v.kind, "assignment type")
        p.registers[int(index)] = v

    def obligation(self, p, goal):
        names = "abcdefg"[: len(self.parameters)]
        bind = " ".join(
            f"({a} : {'Bool' if k == B else 'ℕ'})"
            for a, k in zip(names, self.parameters)
        )
        bounds = [f"{a} ≤ {MAX[k]}" for a, k in zip(names, self.parameters) if k != B]
        conditions = bounds + list(p.conditions)
        fn = f"check_{self.name}_{len(self.claims)}"
        hyps = " ".join("h" + str(i) for i in range(len(conditions)))
        self.claims.append(
            f"pub {fn} : {bind}\n    → "
            + " → ".join([*conditions, goal])
            + f"\n{fn} {' '.join(names)} {hyps} = grind\n"
        )

    def expression(self, p, expr):
        match expr:
            case ("M.operand", x):
                return p.operand(x)
            case ("M.load", place):
                v = p.cells[p.cell(place)][1]
                require(v is not None, "uninitialized load")
                return v
            case ("M.cast", small, large, x):
                v = p.operand(x)
                require(
                    (v.kind, ty(small), ty(large)) == (V, V, T), "non-widening cast"
                )
                return Value(T, v.term)
            case ("M.construct", kind, "0", items):
                values = [p.operand(x) for x in args(items)]
                require(
                    ty(kind) == "M.generic 5" and self.name == "step",
                    "unexpected aggregate",
                )
                require([v.kind for v in values] == [U, U, U, B, V], "reply layout")
                return Value(ty(kind), "(" + ", ".join(v.term for v in values) + ")")
            case ("M.binary", op, kind, x, y):
                a, b = p.operand(x), p.operand(y)
                require(a.kind == b.kind == ty(kind) and a.kind in MAX, "binary type")
                left, right = a.term, b.term
                if op == ("M.sub", "M.strict"):
                    self.obligation(p, f"{right} ≤ {left}")
                    return Value(a.kind, f"({left} - {right})")
                if op == ("M.add", "M.strict"):
                    self.obligation(p, f"{left} + {right} ≤ {MAX[a.kind]}")
                    return Value(a.kind, f"({left} + {right})")
                term = {
                    "M.lt": f"ltb {left} {right}",
                    "M.gt": f"ltb {right} {left}",
                    "M.le": f"leb {left} {right}",
                    "M.eq": f"eqb {left} {right}",
                    "M.ne": f"not (eqb {left} {right})",
                }[op]
                return Value(B, f"({term})")
        raise ValueError(f"unsupported expression {expr}")

    def execute(self, node, p):
        if node == "M.skip":
            yield p
            return
        match node:
            case ("M.seq", first, rest):
                for q in self.execute(first, p):
                    if q.jump is not None or q.output is not None:
                        yield q
                    else:
                        yield from self.execute(rest, q)
                return
            case ("M.with_storage", i, k, inner):
                n = int(i)
                require(
                    self.types[n] == "M.non_null" and n not in p.cells, "storage alias"
                )
                p.cells[n] = (ty(k), None)
                for q in self.execute(inner, p):
                    del q.cells[n]
                    yield q
                return
            case ("M.store", place, operand):
                n = p.cell(place)
                v = p.operand(operand)
                require(p.cells[n][0] == v.kind, "store type")
                p.cells[n] = v.kind, v
            case ("M.assign", i, expr):
                self.put(p, i, self.expression(p, expr))
            case ("M.block", inner):
                for q in self.execute(inner, p):
                    if q.jump is not None:
                        q.jump = q.jump - 1 if q.jump else None
                    yield q
                return
            case ("M.exit", depth):
                p.jump = int(depth)
            case ("M.cond", which, yes, no):
                test = p.operand(which)
                require(test.kind == B, "non-boolean condition")
                for truth, branch in (("true", yes), ("false", no)):
                    if test.term in ("true", "false") and test.term != truth:
                        continue
                    yield from self.execute(branch, p.branch(f"{test.term} ≡ {truth}"))
                return
            case ("M.call", dest, ("M.function", target, "[]"), items):
                require(
                    self.name == "step" and int(target) == self.purchase_id,
                    "unknown call",
                )
                values = [p.operand(x) for x in args(items)]
                require(
                    [v.kind for v in values] == BINDINGS["purchase"][0],
                    "call signature",
                )
                a, b, c, d = [v.term for v in values]
                # The generated purchase obligations are checked in the same run.
                self.put(p, dest, Value(B, f"(permits (account {a} {b} {c}) {d})"))
            case ("M.return", x):
                p.output = p.operand(x)
            case _:
                raise ValueError(f"unsupported reachable instruction {str(node)[:90]}")
        yield p

    def translate(self, body):
        p = PathState(
            {i: Value(k, "abcdefg"[i]) for i, k in enumerate(self.parameters)}, {}
        )
        for end in self.execute(body, p):
            require(
                end.output and end.output.kind == self.result and end.jump is None,
                "missing return",
            )
            self.obligation(end, f"{self.contract} ≡ {end.output.term}")
            self.returns += 1
        require(self.returns, "no paths")
        return self.claims


def extract(work):
    """Match exactly one policy batch and map IDs through the compiler's crate table."""
    names = {}
    for i, points, parent, crate in re.findall(
        r"id = (\d+); name = ([\d ∷]+)\[\]; parent = (\d+); crate = (\d+);",
        (work / "Crate_policy").read_text(),
    ):
        if parent == crate and i != parent:
            names[int(i)] = bytes(map(int, re.findall(r"\d+", points))).decode("ascii")
    require(len(names) == 4 and set(names.values()) == set(BINDINGS), "policy symbols")
    batches = [
        p
        for p in (work / "src").glob("StepMir*.antt")
        if "translate_batch Seen_policy " in p.read_text()
    ]
    require(len(batches) == 1, "expected one policy batch")
    batch = batches[0].stem.removeprefix("Step")
    require(
        f"from Build.{batch} use value as {batch}\n"
        in (work / "src/Whole.antt").read_text(),
        "absent policy",
    )
    text = (work / batch).read_text().strip()
    prefix = "record {failures = []; skipped = []; definitions = "
    require(text.startswith(prefix) and text.endswith(" ∷ []}"), "bad MIR batch")
    functions = {}
    for item in text[len(prefix) : -len(" ∷ []}")].split(
        " ∷ RattleReference.Encoding.BuiltIn.of_code "
    ):
        item = item.removeprefix("RattleReference.Encoding.BuiltIn.of_code ")
        match = re.fullmatch(
            r"(\d+) record \{generics = record \{parameter_count = 0; terms = (.*?)\}; parameters = (.*?); result = (.*?); variables = (.*?); body = (.*)\}",
            item,
        )
        require(match is not None, "unexpected function")
        id_, terms, params, result, variables, body = match.groups()
        name = names[int(id_)]
        expect, output, _ = BINDINGS[name]
        require(
            params == " ∷ ".join([*expect, "[]"]) and output == result, "MIR signature"
        )
        if name == "step":
            require(
                terms
                == "M.type_term (M.int M.u64) ∷ M.type_term M.bool ∷ M.type_term (M.int M.u8) ∷ M.type_term M.unit ∷ M.type_term (M.int M.u16) ∷ M.named_term 18446744090889420805 (0 ∷ 0 ∷ 0 ∷ 1 ∷ 2 ∷ []) ∷ M.named_term 4294967296 [] ∷ []",
                "unrecognized tuple",
            )
        require(
            name not in functions and variables.endswith(" ∷ []"),
            "duplicate or corrupt MIR",
        )
        functions[name] = (variables.split(" ∷ ")[:-1], parse("(" + body + ")"))
    require(set(functions) == set(BINDINGS), "incomplete policy")
    return functions, next(i for i, name in names.items() if name == "purchase")


def generate(work, out):
    functions, target = extract(work)
    obligations = [IMPORTS]
    stats = {}
    for name, (variables, body) in functions.items():
        t = Translation(name, variables, target)
        obligations += t.translate(body)
        stats[name] = dict(paths=t.returns, arithmetic=len(t.claims) - t.returns)
    spec = Path(__file__).resolve().parents[1] / "formal"
    cfg = json.loads((spec / "antt-project.json").read_text())
    cfg["mounts"] = {k: str((spec / v).resolve()) for k, v in cfg["mounts"].items()}
    cfg["mounts"]["forgetproof"] = str(spec)
    cfg.pop("src")
    cfg["name"] = "Audit"
    (out / "src").mkdir(parents=True, exist_ok=False)
    (out / "antt-project.json").write_text(json.dumps(cfg))
    (out / "src/Lib.antt").write_text("\n".join(obligations))
    print(json.dumps(stats, sort_keys=True))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
