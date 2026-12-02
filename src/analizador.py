from lark import Tree, Token
import math

class ExtractorAST:
    def __init__(self):
        self.ast = None
        self.var_bucle = None
        self.escrituras = [] #Arreglos leídos en LHS; tuplas (nombre_arreglo, nodo subindice)
        self.lecturas = []   #Arreglos leídos en RHS; tuplas (nombre_arreglo, nodo subindice)
    
    def extraer(self, ast):
        self.ast = ast
        #1. Buscar el nodo 'bucle' en el AST
        nodo_bucle = self._buscar_nodo_bucle(ast, 'bucle')
        if not nodo_bucle:
            print("No se encontró un nodo 'bucle' en el AST.")
            return
        #2 Extraer variable de control
        self.var_bucle = str(nodo_bucle.children[0])

        #3. Procesar todas las sentencias del cuerpo del bucle (hijos a partir del índice 5)
        for sentencia in nodo_bucle.children[5:]:
            self._procesar_sentencia(sentencia)

    def _buscar_nodo_bucle(self, nodo, nombre_data):
        """Busca recursivamente un nodo 'bucle' por su nombre de regla en el AST."""
        if isinstance(nodo, Tree):
            if nodo.data == nombre_data:
                return nodo
            for child in nodo.children:
                resultado = self._buscar_nodo_bucle(child, nombre_data)
                if resultado:
                    return resultado
        return None

    def _extraer_escritura(self, nodo_escritura):
        if isinstance(nodo_escritura, Tree) and nodo_escritura.data == 'acceso':
            nombre_arreglo = str(nodo_escritura.children[0])
            subindice = nodo_escritura.children[1] 
            self.escrituras.append((nombre_arreglo, subindice))
    
    def _extraer_lectura(self, nodo_lectura):
        if isinstance(nodo_lectura, Tree):
            if nodo_lectura.data == 'acceso':
                nombre_arreglo = str(nodo_lectura.children[0])
                subindice = nodo_lectura.children[1]
                self.lecturas.append((nombre_arreglo, subindice))
            else:
                for child in nodo_lectura.children:
                    self._extraer_lectura(child)

    def _procesar_sentencia(self, nodo_sentencia):
        if not isinstance(nodo_sentencia, Tree) or nodo_sentencia.data != 'sent':
            return
        # Sentencia -> [acceso_LHS, '=', expresion_RHS]
        lhs = nodo_sentencia.children[0]
        rhs = nodo_sentencia.children[2]

        # Extraer escritura (LHS)
        self._extraer_escritura(lhs)
        # Extraer lecturas (RHS)
        self._extraer_lectura(rhs)
    
    def evaluar_subindice_afin(self, nodo, var_bucle):
        """ 
        Recibe un nodo de subíndice del AST y la variable del bucle, y retorna (a,b, es_afin)
        Representa la expresión a * var_bucle + b, donde a y b son enteros y es_afin indica si la expresión es afín.
        """
        
        if isinstance(nodo, Tree):

            # Variable directa; i -> 1*i+0
            if nodo.data == 'var':
                nombre_var = str(nodo.children[0])
                if nombre_var == var_bucle:
                    return (1, 0, True)  # a=1, b=0, es_afin=True
                else:
                    return (0, 0, False) # No es afín respecto a la variable del bucle
            
            # Operación binaria (+, -, o * por constante)
            elif nodo.data == 'binop':
                left = nodo.children[0]
                op = str(nodo.children[1])
                right = nodo.children[2]

                a_left, b_left, afin_left = self.evaluar_subindice_afin(left, var_bucle)
                a_right, b_right, afin_right = self.evaluar_subindice_afin(right, var_bucle)

                if not (afin_left and afin_right):
                    return (0, 0, False)  # No es afín

                if op == '+':
                    return (a_left + a_right, b_left + b_right, True)
                elif op == '-':
                    return (a_left - a_right, b_left - b_right, True)
                elif op == '*':
                    if a_left == 0:
                        return (b_left * a_right, b_left * b_right, True)
                    if a_right == 0:
                        return (a_left * b_right, b_left * b_right, True)
            
            # Número entero constante; c -> 0*i + c
            elif nodo.data == 'num':
                valor = int(str(nodo.children[0]))
                return (0, valor, True)  # a=0, b=valor, es_afin=True
            
        return (0, 0, False)  # No es afín
        
    def hay_dependencia_mcd(self, a1, b1, a2, b2):
        """
        Aplica el criterio del MCD para determinar si hay dependencia entre dos accesos afines.
        Acceso 1: a1 * i + b1
        Acceso 2: a2 * i + b2
        Retorna True si hay dependencia entre iteraciones distintas, False en caso contrario.
        """
        # Si ambos coeficientes son 0, es un acceso constante.
        if a1 == 0 and a2 == 0:
            return b1 == b2  # Dependencia si ambos acceden al mismo índice constante

        # Mismo acceso afín no constante (a1 == a2 != 0 y b1 == b2):
        # a1*i1 + b1 == a1*i2 + b1 implica i1 == i2 (solo dentro de la misma iteración).
        if a1 == a2 and b1 == b2:
            return False

        g = math.gcd(abs(a1), abs(a2))
        if g == 0:
            return (b2 - b1) == 0
        diferencia_constante = b2 - b1

        # Si el MCD divide la diferencia de constantes, hay dependencia
        return diferencia_constante % g == 0

def _contiene_var(nodo, nombre_var):
    """Retorna True si el subárbol contiene una referencia a la variable dada."""
    if isinstance(nodo, Tree):
        if nodo.data == 'var' and str(nodo.children[0]) == nombre_var:
            return True
        return any(_contiene_var(child, nombre_var) for child in nodo.children)
    return False


class AnalizadorDependencias:
    def __init__(self, extractor, ast=None):
        self.extractor = extractor
        self.ast = ast if ast is not None else extractor.ast
        self.reduccion = None

    def evaluar_bucle(self):
        """
        Analiza reducciones y dependencias entre escrituras y lecturas del bucle.
        Retorna (hay_dependencia: bool, detalles: str)
        """
        self.reduccion = None

        # 1. Primero verificar si hay una reducción en el cuerpo del bucle
        nodo_bucle = self.extractor._buscar_nodo_bucle(self.ast, 'bucle')
        if nodo_bucle:
            for sentencia in nodo_bucle.children[5:]:
                es_red, var_red, op_red = self.detectar_reduccion(sentencia)
                if es_red:
                    self.reduccion = (var_red, op_red)
                    break

        # 2. Evaluar subíndices afines y dependencias entre arreglos mediante MCD
        var_bucle = self.extractor.var_bucle
        escrituras_afines = []
        for arr_esc, sub_esc in self.extractor.escrituras:
            a1, b1, afin1 = self.extractor.evaluar_subindice_afin(sub_esc, var_bucle)
            if not afin1:
                return (True, f"Subíndice no afín en escritura de {arr_esc}")
            if a1 == 0:
                return (
                    True,
                    f"Dependencia de salida (WAW) en escritura constante de '{arr_esc}': "
                    f"{arr_esc}[{b1}]",
                )
            escrituras_afines.append((arr_esc, a1, b1))

        lecturas_afines = []
        for arr_lec, sub_lec in self.extractor.lecturas:
            a2, b2, afin2 = self.extractor.evaluar_subindice_afin(sub_lec, var_bucle)
            if not afin2:
                return (True, f"Subíndice no afín en lectura de {arr_lec}")
            lecturas_afines.append((arr_lec, a2, b2))

        for idx, (arr1, a1, b1) in enumerate(escrituras_afines):
            for arr2, a2, b2 in escrituras_afines[idx + 1:]:
                if arr1 == arr2 and self.extractor.hay_dependencia_mcd(a1, b1, a2, b2):
                    return (
                        True,
                        f"Dependencia de salida (WAW) en arreglo '{arr1}': "
                        f"{a1}{var_bucle}{b1:+d} vs {a2}{var_bucle}{b2:+d}",
                    )

        for arr_esc, a1, b1 in escrituras_afines:
            for arr_lec, a2, b2 in lecturas_afines:
                if arr_esc == arr_lec and self.extractor.hay_dependencia_mcd(a1, b1, a2, b2):
                    return (
                        True,
                        f"Dependencia detectada en arreglo '{arr_esc}': "
                        f"{a1}{var_bucle}{b1:+d} vs {a2}{var_bucle}{b2:+d}",
                    )

        if self.reduccion:
            var_red, op_red = self.reduccion
            return (False, f"Bucle paralelizable mediante reducción en '{var_red}' con operador '{op_red}'")

        return (False, "No se detectaron dependencias de datos entre iteraciones.")

    def detectar_reduccion(self, nodo_sent):
        """
        Verifica si una sentencia es una acumulación/reducción:
        var_escalar += expresion o var_escalar = var_escalar + expresion (o -, *).
        Retorna (es_reduccion: bool, var_nombre: str, operador: str)
        """
        if not isinstance(nodo_sent, Tree) or nodo_sent.data != 'sent':
            return (False, None, None)

        lhs = nodo_sent.children[0]
        op_asigna = str(nodo_sent.children[1])
        rhs = nodo_sent.children[2]

        if not (isinstance(lhs, Tree) and lhs.data == 'var'):
            return (False, None, None)

        var_nombre = str(lhs.children[0])

        if op_asigna in ('+=', '-=', '*='):
            if not _contiene_var(rhs, var_nombre):
                return (True, var_nombre, op_asigna[0])
            return (False, None, None)

        if op_asigna == '=' and isinstance(rhs, Tree) and rhs.data == 'binop':
            op = str(rhs.children[1])
            op_left = rhs.children[0]
            op_right = rhs.children[2]

            es_variable_izquierda = isinstance(op_left, Tree) and op_left.data == 'var' and str(op_left.children[0]) == var_nombre
            es_variable_derecha = isinstance(op_right, Tree) and op_right.data == 'var' and str(op_right.children[0]) == var_nombre

            if op in ('+', '*'):
                if es_variable_izquierda and not _contiene_var(op_right, var_nombre):
                    return (True, var_nombre, op)
                if es_variable_derecha and not _contiene_var(op_left, var_nombre):
                    return (True, var_nombre, op)
            elif op == '-':
                if es_variable_izquierda and not _contiene_var(op_right, var_nombre):
                    return (True, var_nombre, op)

        return (False, None, None)