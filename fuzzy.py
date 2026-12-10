"""Fuzzy inferenční systém - řízení otáček ventilátoru klimatizace."""


def trap(x, a, b, c, d):
    """Lichoběžníková funkce příslušnosti (trojúhelník pro b == c)."""
    if x < a or x > d:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    if x <= c:
        return 1.0
    return (d - x) / (d - c)


class Variable:
    def __init__(self, name, unit, lo, hi, sets):
        self.name, self.unit, self.lo, self.hi = name, unit, lo, hi
        self.sets = sets  # {název množiny: (a, b, c, d)}

    def mu(self, set_name, x):
        return trap(x, *self.sets[set_name])

    def fuzzify(self, x):
        return {s: self.mu(s, x) for s in self.sets}


TEMP = Variable("Teplota", "°C", 10, 40, {
    "nízká": (10, 10, 18, 24),
    "střední": (18, 25, 25, 32),
    "vysoká": (26, 32, 40, 40),
})
HUM = Variable("Vlhkost", "%", 0, 100, {
    "nízká": (0, 0, 25, 45),
    "střední": (30, 50, 50, 70),
    "vysoká": (55, 75, 100, 100),
})
OCC = Variable("Počet osob", "os.", 0, 20, {
    "nízký": (0, 0, 3, 8),
    "střední": (4, 10, 10, 16),
    "vysoký": (12, 17, 20, 20),
})
FAN = Variable("Otáčky ventilátoru", "%", 0, 100, {
    "velmi nízké": (0, 0, 10, 20),
    "nízké": (10, 27.5, 27.5, 45),
    "střední": (35, 50, 50, 65),
    "vysoké": (55, 72.5, 72.5, 90),
    "velmi vysoké": (80, 90, 100, 100),
})

OUT_NAMES = list(FAN.sets)


def _build_rules(variables):
    """Báze pravidel: čím vyšší úroveň vstupů, tím vyšší otáčky.
    Index výstupní množiny = round(součet úrovní vstupů * 4 / max. součet)."""
    rules = [[]]
    for v in variables:
        rules = [r + [(v, s, i)] for r in rules for i, s in enumerate(v.sets)]
    max_sum = 2 * len(variables)
    result = []
    for r in rules:
        level = sum(i for _, _, i in r)
        out = OUT_NAMES[int(level * 4 / max_sum + 0.5)]
        result.append(([(v, s) for v, s, _ in r], out))
    return result


RULES_A = _build_rules([TEMP, HUM])          # 9 pravidel, 2 vstupy
RULES_B = _build_rules([TEMP, HUM, OCC])     # 27 pravidel, 3 vstupy

N_POINTS = 1001
XS = [FAN.lo + (FAN.hi - FAN.lo) * i / (N_POINTS - 1) for i in range(N_POINTS)]


def rule_text(rule):
    ante, out = rule
    cond = " A ".join(f"{v.name} je {s}" for v, s in ante)
    return f"JESTLIŽE {cond} PAK {FAN.name} jsou {out}"


def defuzzify(xs, mu, method):
    m = max(mu)
    if m <= 0:
        return None
    if method == "COG":
        return sum(x * u for x, u in zip(xs, mu)) / sum(mu)
    maxima = [x for x, u in zip(xs, mu) if u >= m - 1e-9]
    if method == "FOM":
        return maxima[0]
    if method == "LOM":
        return maxima[-1]
    return sum(maxima) / len(maxima)  # MOM


def infer(inputs, rules, and_op="min", inference="Mamdani", method="COG"):
    """inputs: {Variable: ostrá hodnota}. Vrací slovník s mezivýsledky."""
    # 1) fuzzifikace
    fuzz = {v: v.fuzzify(x) for v, x in inputs.items()}
    # 2) vyhodnocení pravidel (stupeň aktivace)
    activations = []
    for rule in rules:
        alpha = 1.0
        for v, s in rule[0]:
            d = fuzz[v][s]
            alpha = min(alpha, d) if and_op == "min" else alpha * d
        activations.append((rule, alpha))
    # 3) implikace + agregace (max)
    agg = [0.0] * N_POINTS
    for (ante, out), alpha in activations:
        if alpha <= 0:
            continue
        for i, x in enumerate(XS):
            u = FAN.mu(out, x)
            u = min(alpha, u) if inference == "Mamdani" else alpha * u
            if u > agg[i]:
                agg[i] = u
    # 4) defuzzifikace
    y = defuzzify(XS, agg, method)
    return {"fuzz": fuzz, "activations": activations, "agg": agg, "y": y}
