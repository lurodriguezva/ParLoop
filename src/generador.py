class GeneradorOpenMP:
    def __init__(self, codigo_original, analizador):
        self.codigo_original = codigo_original
        self.analizador = analizador
    
    def generar_codigo(self):
        """
        Evalua el bucle y genera el codigo C transformado.
        - Si hay dependencia entre iteraciones: añade un comentario indicando que no se puede paralelizar.
        - Si es paralelizable con reducción: inserta #pragma omp parallel for reduction(op:var)
        - Si es paralelizable éstandar: inserta #pragma omp parallel for
        """

        hay_dep, mensaje = self.analizador.evaluar_bucle()

        # Caso 1: Hay dependencia
        if hay_dep:
            comentario = f"// No se puede paralelizar: {mensaje}"
            return comentario + "\n" + self.codigo_original

        # Caso 2: Paralelizable con reducción
        if self.analizador.reduccion:
            var_red, op_red = self.analizador.reduccion
            pragma = f"#pragma omp parallel for reduction({op_red}:{var_red})"
        else:
            # Caso 3: Paralelizable estándar
            pragma = "#pragma omp parallel for"
        
        # Insertar la directiva OpenMP antes del bucle
        lineas = self.codigo_original.splitlines()
        lineas_resultado = []
        pragma_insertado = False

        for linea in lineas:
            # Buscar la línea donde inicia el bucle (for)
            if not pragma_insertado and linea.strip().startswith("for"):
                indentacion = linea[:len(linea) - len(linea.lstrip())]  # Mantener la indentación
                lineas_resultado.append(f"{indentacion}{pragma}")
                pragma_insertado = True
            lineas_resultado.append(linea)
        return "\n".join(lineas_resultado)