# ParLoop

Detección de bucles paralelizables y generación de OpenMP a partir de un subconjunto de C.

Proyecto final de Compiladores 2026-2, Universidad Nacional de Colombia.

## Qué hace

ParLoop lee un programa en un subconjunto mínimo de C (declaraciones de arreglos y un bucle `for` con asignaciones), construye su árbol sintáctico y verifica su consistencia semántica. Después analiza las dependencias de datos entre iteraciones (test del MCD sobre subíndices afines) para decidir si el bucle es paralelizable y, en ese caso, genera código C con `#pragma omp parallel for`.

Estado actual:
- [x] Análisis léxico y sintáctico (Lark, LALR)
- [x] Verificación semántica: misma variable en inicialización, condición e incremento del `for`
- [ ] Análisis de dependencias (test del MCD)
- [ ] Generación de código OpenMP
- [ ] Extensión: detección de reducciones

## Requisitos

- Python 3.10 o superior
- Para compilar el código generado: `gcc` con soporte OpenMP

## Instalación

```
git clone https://github.com/lurodriguezva/ParLoop.git
cd ParLoop
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

```
python src/parloop.py tests/paralelo1.c
```

Imprime el árbol sintáctico del programa, o un mensaje de error de sintaxis o semántico.

## Estructura

- `src/grammar.lark`: gramática del lenguaje
- `src/parloop.py`: punto de entrada
- `src/semantica.py`: verificaciones semánticas
- `tests/`: programas de prueba (válidos y con errores)

## Casos de prueba

| Archivo | Qué prueba |
|---|---|
| `paralelo1.c` | Bucle sin dependencias entre iteraciones |
| `no_paralelo1.c` | Dependencia entre iteraciones (`a[i] = a[i-1] + 1`) |
| `reduccion1.c` | Reducción (`sum += a[i]`) |
| `no_afin1.c` | Subíndice no afín (`a[i*i]`) |
| `error_sintaxis1.c`, `2`, `3` | Errores de sintaxis (falta `;`, llave sin cerrar, operador mal puesto) |
| `error_semantico1.c` | Variable del `for` inconsistente |

## Referencias

- Lark: https://lark-parser.readthedocs.io
- Cooper, K. y Torczon, L. (2022). *Engineering a Compiler*. Morgan Kaufmann.
- Documentación de OpenMP: https://www.openmp.org
