# 🪨📄✂️🦎🖖 RPSLS Pro — Piedra-Papel-Tijera-Lagarto-Spock con IA adaptativa

Versión mejorada y ambiciosa de la práctica de IA: juego clásico de 5 movimientos
con una **IA que aprende de tus patrones** (sin hacer trampa: nunca ve tu jugada actual),
torneos, ELO, rachas, logros, dashboard en tiempo real y arquitectura limpia.

![RPSLS Pro](screenshot_check2.png)

## Reglas

| Movimiento | Gana a |
|---|---|
| 🪨 Piedra | ✂️ Tijera, 🦎 Lagarto |
| 📄 Papel | 🪨 Piedra, 🖖 Spock |
| ✂️ Tijera | 📄 Papel, 🦎 Lagarto |
| 🦎 Lagarto | 🖖 Spock, 📄 Papel |
| 🖖 Spock | ✂️ Tijera, 🪨 Piedra |

## La IA (ensemble adaptativo)

Las **3 primeras jugadas son aleatorias** (como pide la práctica). Desde la 4ª,
la IA predice tu siguiente movimiento combinando cuatro modelos:

1. **Frecuencias** — qué jugadas usas más (suavizado de Laplace).
2. **Cadenas de Markov (orden 1–3)** — qué juegas *después* de tu secuencia reciente.
3. **Detector de patrones** — secuencias repetidas (2–4 jugadas) y anti-patrón
   ("nadie repite lo mismo 3 veces seguidas").
4. **Bandit UCB** — explora/explota contra-movimientos según recompensa esperada
   (matriz de pagos 5×5), con softmax (temperatura 0.5).

El resultado se muestra en vivo: **medidor de confianza**, probable predicción y
desglose por modelo. Niveles: `easy` · `normal` · `hard` · `expert` · `adaptive`
(ajusta su aleatoriedad según tu win-rate: si vas ganando mucho, se pone serio).

> Benchmark rápido mental: contra un jugador que repite siempre Piedra, tras
> ~10 rondas la IA juega Papel/Spock casi siempre. Pruébalo: mantén Piedra.

## Features

- **Dificultad** configurable (menú Configuración, Ctrl+,)
- **Torneo** mejor de 3/5/7/9 con marcador de partidas (Ctrl+T)
- **ELO** persistente con rangos: Hierro → Gran Maestro
- **Rachas** actuales/mejores/peores y **9 logros** desbloqueables
- **Dashboard en tiempo real**: tarjetas de stats, gráfica de evolución
  (tú/IA/empates), heatmap de tus patrones, medidor de confianza de la IA
- **Historial** de rondas, exportación de partida a JSON
- **4 temas**: Cyberpunk (default), Retro Ámbar, Matrix, Synthwave (menú Ver)
- **Animaciones**: pop/shake en tableros, contadores animados, glow en selección
- **Atajos**: `1`–`5` movimientos · `Espacio` aleatorio · `Ctrl+N` nueva · `Ctrl+T` torneo
- Persistencia en `~/.rpsls_pro/` (perfil, configuración e historial en JSON)

## Ejecutar

### Opción A — ejecutable (sin Python)

`dist/RPSLSPro.exe` — doble clic. Generado con PyInstaller (`build.bat`).

### Opción B — desde código (Windows, Python 3.12 verificado)

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install PySide6 numpy
python main.py
```

> ⚠️ Usa Python **3.12** (o ≥3.10). El `python` por defecto de esta máquina era
> 3.9 y el código usa `dataclass(slots=...)` (3.10+).

### Tests

```bat
pip install pytest pytest-qt
python -m pytest tests/ -v
```

74 tests: reglas y matriz de pagos, cada predictor, engine/UCB, ELO, torneos,
logros, casos de uso y smoke-tests de GUI (construcción de ventana y juego real
por clicks).

### Reconstruir el .exe

```bat
build.bat
```

## Arquitectura (Clean Architecture)

```
rpsls_pro/
├── domain/          # lógica pura, sin Qt: movimientos, IA, reglas, ELO/torneo
│   ├── moves.py     #   Move, Outcome, resolve(), matriz 5×5, verbos en español
│   ├── ai.py        #   Frecuencias + Markov + Patrones + UCB + dificultades
│   └── game.py      #   GameStats, PlayerProfile, Tournament, ELO, logros
├── application/     # casos de uso
│   └── game_use_case.py  # play_round (IA decide ANTES de ver tu jugada), finish_game
├── infrastructure/  # persistencia JSON atómica
│   └── persistence.py    # JsonStorage, Profile/Settings/History repositories
├── presentation/    # PySide6
│   ├── theme.py     #   4 temas QSS cyberpunk/retro
│   ├── widgets.py   #   MoveButton, MoveDisplay, StatCard, charts, heatmap…
│   └── main_window.py    # ventana principal, menús, diálogos, torneos
├── tests/           # pytest (dominio + GUI smoke)
├── main.py          # entry point
└── build.bat        # PyInstaller → dist/RPSLSPro.exe
```

**Regla anti-trampa (por diseño):** en `GameUseCase.play_round()` la IA elige
movimiento con el historial *previo*; solo después se registra tu jugada en los
predictores. Imposible que vea la jugada actual.


