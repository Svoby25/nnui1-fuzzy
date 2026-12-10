import tkinter as tk
from tkinter import ttk

from fuzzy import TEMP, HUM, OCC, FAN, RULES_A, RULES_B, XS, infer, rule_text

COLORS = ["#1f77b4", "#2ca02c", "#d62728", "#9467bd", "#ff7f0e"]
W, H = 380, 240
ML, MR, MT, MB = 40, 10, 24, 30  # okraje grafu


class Plot:
    def __init__(self, parent, width=W, height=H):
        self.c = tk.Canvas(parent, width=width, height=height, bg="white",
                           highlightthickness=1, highlightbackground="#bbb")
        self.w, self.h = width, height

    def setup(self, title, lo, hi):
        c = self.c
        c.delete("all")
        self.lo, self.hi = lo, hi
        x0, y0, x1, y1 = ML, MT, self.w - MR, self.h - MB
        c.create_text(self.w / 2, 12, text=title, font=("Segoe UI", 10, "bold"))
        c.create_rectangle(x0, y0, x1, y1, outline="#888")
        for k in range(5):
            u = k / 4
            y = self.py(u)
            c.create_line(x0, y, x0 - 4, y)
            c.create_text(x0 - 6, y, text=f"{u:g}", anchor="e", font=("Segoe UI", 8))
        for k in range(6):
            xv = lo + (hi - lo) * k / 5
            x = self.px(xv)
            c.create_line(x, y1, x, y1 + 4)
            c.create_text(x, y1 + 6, text=f"{xv:g}", anchor="n", font=("Segoe UI", 8))

    def px(self, x):
        return ML + (x - self.lo) / (self.hi - self.lo) * (self.w - ML - MR)

    def py(self, u):
        return self.h - MB - u * (self.h - MT - MB)

    def curve(self, xs, us, color, width=2, fill=None, dash=None):
        pts = []
        for x, u in zip(xs, us):
            pts += [self.px(x), self.py(u)]
        if fill:
            poly = [self.px(xs[0]), self.py(0)] + pts + [self.px(xs[-1]), self.py(0)]
            self.c.create_polygon(poly, fill=fill, outline="")
        self.c.create_line(pts, fill=color, width=width, dash=dash)

    def vline(self, x, color, text=None):
        X = self.px(x)
        self.c.create_line(X, self.py(0), X, self.py(1), fill=color, width=2)
        if text:
            self.c.create_text(X + 3, self.py(1) + 2, text=text, anchor="nw",
                               fill=color, font=("Segoe UI", 9, "bold"))

    def legend(self, items):
        for k, (text, color) in enumerate(items):
            self.c.create_text(self.w - MR - 4, MT + 4 + 13 * k, text=text, anchor="ne",
                               fill=color, font=("Segoe UI", 8))


def mf_points(var, name, n=300):
    xs = [var.lo + (var.hi - var.lo) * i / (n - 1) for i in range(n)]
    for p in var.sets[name]:  # body zlomu pro přesné vykreslení
        xs.append(p)
    xs = sorted(set(min(max(x, var.lo), var.hi) for x in xs))
    return xs, [var.mu(name, x) for x in xs]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Fuzzy systém – řízení otáček ventilátoru")
        self.system = tk.StringVar(value="B")
        self.inference = tk.StringVar(value="Mamdani")
        self.and_op = tk.StringVar(value="min")
        self.method = tk.StringVar(value="COG")
        self.vals = {TEMP: tk.DoubleVar(value=28), HUM: tk.DoubleVar(value=60),
                     OCC: tk.DoubleVar(value=8)}

        left = ttk.Frame(self, padding=8)
        left.grid(row=0, column=0, sticky="ns")
        right = ttk.Frame(self, padding=8)
        right.grid(row=0, column=1, sticky="nsew")

        def radios(title, var, options):
            f = ttk.LabelFrame(left, text=title, padding=4)
            f.pack(fill="x", pady=3)
            for val, text in options:
                ttk.Radiobutton(f, text=text, value=val, variable=var,
                                command=self.update_all).pack(side="left", padx=3)

        radios("Systém", self.system, [("A", "A – 2 vstupy"), ("B", "B – 3 vstupy")])

        f = ttk.LabelFrame(left, text="Vstupy", padding=4)
        f.pack(fill="x", pady=3)
        self.scales = {}
        for var, res in ((TEMP, 0.1), (HUM, 1), (OCC, 1)):
            tk.Label(f, text=f"{var.name} [{var.unit}]").pack(anchor="w")
            s = tk.Scale(f, from_=var.lo, to=var.hi, resolution=res, orient="horizontal",
                         length=300, variable=self.vals[var],
                         command=lambda _e: self.update_all())
            s.pack(fill="x")
            self.scales[var] = s

        radios("Inference", self.inference, [("Mamdani", "Mamdani"), ("Larsen", "Larsen")])
        radios("Operátor AND", self.and_op, [("min", "minimum"), ("prod", "součin")])
        radios("Defuzzifikace", self.method,
               [("COG", "COG"), ("FOM", "FOM"), ("MOM", "MOM"), ("LOM", "LOM")])

        self.result = tk.Label(left, font=("Segoe UI", 14, "bold"), fg="#c00")
        self.result.pack(pady=6)

        f = ttk.LabelFrame(left, text="Aktivní pravidla (stupeň aktivace)", padding=4)
        f.pack(fill="both", expand=True)
        self.rules_box = tk.Text(f, width=58, height=16, font=("Consolas", 8), wrap="word")
        self.rules_box.pack(fill="both", expand=True)

        self.p_in = {}
        for col, var in enumerate((TEMP, HUM, OCC)):
            p = Plot(right)
            p.c.grid(row=0, column=col, padx=3, pady=3)
            self.p_in[var] = p
        self.p_out = Plot(right)
        self.p_out.c.grid(row=1, column=0, padx=3, pady=3)
        self.p_agg = Plot(right, width=2 * W + 6)
        self.p_agg.c.grid(row=1, column=1, columnspan=2, padx=3, pady=3)

        self.update_all()

    def update_all(self):
        use_b = self.system.get() == "B"
        self.scales[OCC].configure(state="normal" if use_b else "disabled",
                                   fg="black" if use_b else "#aaa")
        inputs = {TEMP: self.vals[TEMP].get(), HUM: self.vals[HUM].get()}
        if use_b:
            inputs[OCC] = self.vals[OCC].get()
        rules = RULES_B if use_b else RULES_A
        r = infer(inputs, rules, self.and_op.get(), self.inference.get(), self.method.get())

        # vstupní funkce příslušnosti + fuzzifikace
        for var, p in self.p_in.items():
            used = var in inputs
            p.setup(f"{var.name} [{var.unit}]" + ("" if used else " – nepoužito (systém A)"),
                    var.lo, var.hi)
            leg = []
            for k, s in enumerate(var.sets):
                col = COLORS[k] if used else "#ccc"
                p.curve(*mf_points(var, s), col)
                if used:
                    leg.append((f"μ_{s} = {r['fuzz'][var][s]:.3f}", col))
            if used:
                p.vline(inputs[var], "black", f"{inputs[var]:g}")
                p.legend(leg)

        # výstupní funkce příslušnosti + výstupy jednotlivých pravidel
        self.p_out.setup(f"{FAN.name} [{FAN.unit}] – funkce příslušnosti", FAN.lo, FAN.hi)
        for k, s in enumerate(FAN.sets):
            self.p_out.curve(*mf_points(FAN, s), COLORS[k])
        self.p_out.legend([(s, COLORS[k]) for k, s in enumerate(FAN.sets)])

        # agregovaná výstupní množina + výsledek
        self.p_agg.setup(f"Agregovaná výstupní fuzzy množina ({self.inference.get()}, "
                         f"AND={self.and_op.get()}, {self.method.get()})", FAN.lo, FAN.hi)
        for k, s in enumerate(FAN.sets):
            self.p_agg.curve(*mf_points(FAN, s), "#ccc", width=1, dash=(3, 3))
        self.p_agg.curve(XS, r["agg"], "#c00", fill="#f6c6c6")
        if r["y"] is not None:
            self.p_agg.vline(r["y"], "black", f"{self.method.get()} = {r['y']:.2f} %")
            self.result.configure(text=f"Otáčky ventilátoru: {r['y']:.2f} %")
        else:
            self.result.configure(text="Žádné pravidlo není aktivní")

        self.rules_box.configure(state="normal")
        self.rules_box.delete("1.0", "end")
        for i, (rule, alpha) in enumerate(r["activations"], 1):
            if alpha > 0:
                self.rules_box.insert("end", f"R{i} [{alpha:.3f}]: {rule_text(rule)}\n")
        self.rules_box.configure(state="disabled")


if __name__ == "__main__":
    App().mainloop()
