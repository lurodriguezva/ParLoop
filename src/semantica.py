class ErrorSemantico(Exception):
    pass


def verificar_variable_bucle(arbol):
    """La variable del for debe ser la misma en inicialización, condición e incremento."""
    bucle = next(arbol.find_data("bucle"))
    # hijos del bucle: [var_init, expr_init, var_cond, expr_cond, var_paso, sent...]
    init, cond, paso = bucle.children[0], bucle.children[2], bucle.children[4]

    for tok, donde in ((cond, "la condición"), (paso, "el incremento")):
        if str(tok) != str(init):
            raise ErrorSemantico(
                f"Línea {tok.line}: {donde} del for usa '{tok}', "
                f"pero la variable del bucle es '{init}'"
            )
