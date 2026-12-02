import sys
from pathlib import Path
from lark import Lark, UnexpectedInput
from semantica import ErrorSemantico, verificar_variable_bucle
from analizador import ExtractorAST, AnalizadorDependencias
from generador import GeneradorOpenMP

GRAMATICA = Path(__file__).with_name("grammar.lark").read_text()
parser = Lark(GRAMATICA, parser="lalr")

NOMBRES = {
    "SEMICOLON": ";", "RPAR": ")", "LPAR": "(", "RSQB": "]", "LSQB": "[",
    "RBRACE": "}", "LBRACE": "{", "MULT": "* o /", "SUMA": "+ o -",
    "ASIGNA": "+=, -=, *= o =", "NAME": "identificador", "NUMBER": "número",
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


    extractor = ExtractorAST()
    extractor.extraer(arbol)

    analizador = AnalizadorDependencias(extractor)
    hay_dep, mensaje = analizador.evaluar_bucle()

    generador = GeneradorOpenMP(codigo, analizador)
    codigo_final = generador.generar_codigo()


    print("\n--- RESULTADOS PASO 1 Y 2 ---")
    for arr, sub in extractor.escrituras:
        a, b, afin = extractor.evaluar_subindice_afin(sub, extractor.var_bucle)
        print(f"Escritura en {arr}: Coeficientes a={a}, b={b} (Afín: {afin})")

    for arr, sub in extractor.lecturas:
        a, b, afin = extractor.evaluar_subindice_afin(sub, extractor.var_bucle)
        print(f"Lectura en {arr}: Coeficientes a={a}, b={b} (Afín: {afin})")
    
    
    print("\n--- RESULTADOS PASO 3 (TEST DEL MCD) ---")
    print(f"¿Hay dependencia?: {hay_dep}")
    print(f"Detalle: {mensaje}")

    print("\n================ CÓDIGO GENERADO ================")
    print(codigo_final)
    print("=================================================")

main()
