import sys
from pathlib import Path
from lark import Lark, UnexpectedInput
from semantica import ErrorSemantico, verificar_variable_bucle

GRAMATICA = Path(__file__).with_name("grammar.lark").read_text()
parser = Lark(GRAMATICA, parser="lalr")


def main():
    if len(sys.argv) != 2:
        print("Uso: python src/parloop.py archivo.c")
        sys.exit(1)
    codigo = Path(sys.argv[1]).read_text()
    try:
        arbol = parser.parse(codigo)
    except UnexpectedInput as e:
        print("Error de sintaxis:")
        print(e.get_context(codigo))
        sys.exit(1)
    try:
        verificar_variable_bucle(arbol)
    except ErrorSemantico as e:
        print(f"Error semántico: {e}")
        sys.exit(1)
    print(arbol.pretty())


main()
