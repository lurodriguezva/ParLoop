import sys
from pathlib import Path
from lark import Lark, UnexpectedInput
from semantica import ErrorSemantico, verificar_variable_bucle

GRAMATICA = Path(__file__).with_name("grammar.lark").read_text()
parser = Lark(GRAMATICA, parser="lalr")

NOMBRES = {
    "SEMICOLON": ";", "RPAR": ")", "LPAR": "(", "RSQB": "]", "LSQB": "[",
    "RBRACE": "}", "LBRACE": "{", "MULT": "* o /", "SUMA": "+ o -",
    "ASIGNA": "= o +=", "NAME": "identificador", "NUMBER": "número",
}


def main():
    if len(sys.argv) != 2:
        print("Uso: python src/parloop.py archivo.c")
        sys.exit(1)
    codigo = Path(sys.argv[1]).read_text()
    try:
        arbol = parser.parse(codigo)
    except UnexpectedInput as e:
        print(f"Error de sintaxis en la línea {e.line}, columna {e.column}:")
        print(e.get_context(codigo))
        esperados = getattr(e, "expected", None) or getattr(e, "allowed", None)
        if esperados:
            print("Se esperaba: " + ", ".join(sorted(NOMBRES.get(t, t) for t in esperados)))
        sys.exit(1)
    try:
        verificar_variable_bucle(arbol)
    except ErrorSemantico as e:
        print(f"Error semántico: {e}")
        sys.exit(1)
    print(arbol.pretty())


main()
