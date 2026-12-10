# 🌀 Fuzzy systém – řízení otáček ventilátoru

Desktopová aplikace s **fuzzy inferenčním systémem**, který určuje otáčky ventilátoru klimatizace podle teploty, vlhkosti a počtu osob v místnosti.

Semestrální práce z předmětu **NNUI1**.

---

## ✨ Funkce

- **Dva systémy:** A se 2 vstupy (9 pravidel) a B se 3 vstupy (27 pravidel)
- **Inference:** Mamdani nebo Larsen
- **Operátor AND:** minimum nebo součin
- **Defuzzifikace:** COG, FOM, MOM, LOM
- **Zobrazení:** funkce příslušnosti, aktivní pravidla se stupněm aktivace, agregovaná výstupní množina a výsledek
- **Okamžitý přepočet** po každé změně vstupu nebo nastavení

## 🌡️ Jazykové proměnné

| Proměnná | Univerzum | Fuzzy množiny |
|---|:---:|---|
| Teplota (vstup) | 10–40 °C | nízká, střední, vysoká |
| Vlhkost (vstup) | 0–100 % | nízká, střední, vysoká |
| Počet osob (vstup, jen systém B) | 0–20 | nízký, střední, vysoký |
| Otáčky ventilátoru (výstup) | 0–100 % | velmi nízké, nízké, střední, vysoké, velmi vysoké |

## 🚀 Spuštění

Je potřeba **Python 3** s knihovnou tkinter (na Windows je součástí instalace). Další knihovny nejsou potřeba.

```bash
python gui.py
```

## 📦 Sestavení .exe

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed gui.py
```

Výsledný `dist/gui.exe` běží na Windows bez instalace Pythonu.

## 🗂️ Struktura projektu

```
├── gui.py      okno aplikace, grafy a ovládání
└── fuzzy.py    proměnné, báze pravidel, inference a defuzzifikace
```

## 🔍 Jak výpočet funguje

1. **Fuzzifikace** převede vstupy na stupně příslušnosti.
2. **Vyhodnocení pravidel** spočítá stupeň aktivace α operátorem AND.
3. **Implikace** výstupní množinu ořízne (Mamdani), nebo vynásobí α (Larsen).
4. **Agregace** spojí výstupy pravidel maximem.
5. **Defuzzifikace** převede výslednou množinu na jednu hodnotu.
