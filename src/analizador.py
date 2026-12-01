from lark import Tree, Token
import math

class ExtractorAST:
    def __init__(self):
        self.var_bucle = None
        self.escrituras = [] #Arreglos leídos en LHS; tuplas (nombre_arreglo, nodo subindice)
        self.lecturas = []   #Arreglos leídos en RHS; tuplas (nombre_arreglo, nodo subindice)
    
    def extraer(self, ast):
        #1. Buscar el nodo 'bucle' en el AST
        nodo_bucle = self._buscar_nodo_bucle(ast, 'bucle')
        if not nodo_bucle:
            print("No se encontró un nodo 'bucle' en el AST.")
            return
        #2 Extraer variable de control
        self.var_bucle = str(nodo_bucle.children[0])

        #3. Procesar el cuerpo del bucle (está en el último hijo del nodo 'bucle')
        cuerpo = nodo_bucle.children[-1]
        self._procesar_sentencia(cuerpo)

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
            
            # Operación binarias, suma o resta
            elif nodo.data == 'binop':
                left = nodo.children[0]
                op = str(nodo.children[1])
                right = nodo.children[2]

                a_left, b_left, es_afin_left = self.evaluar_subindice_afin(left, var_bucle)
                a_right, b_right, es_afin_right = self.evaluar_subindice_afin(right, var_bucle)

                if not afin_left and isinstance(left, Tree) and left.data == 'num':
                    b_left = int(str(left.children[0]))
                    afin_left = True
                if not afin_right and isinstance(right, Tree) and right.data == 'num':
                    b_right = int(str(right.children[0]))
                    afin_right = True
                if not (afin_left or afin_right):
                    return (0, 0, False)  # No es afín

                if op == '+':
                    return (a_left + a_right, b_left + b_right, True)
                elif op == '-':
                    return (a_left - a_right, b_left - b_right, True)
            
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
        Retorna True si hay dependencia, False en caso contrario.
        """
        #Si ambos coeficientes son 0, es un acceso constante.
        if a1 == 0 and a2 == 0:
            return b1 == b2  # Dependencia si ambos acceden al mismo índice constante        
        
        g = math.gcd(abs(a1), abs(a2))
        if g==0:
            return (b2 - b1) == 0 
        diferencia_constante = b2 - b1

        # Si el MCD divide la diferencia de constantes, hay dependencia
        if diferencia_constante % g == 0:
            if a1 == 0 or a2 == 0:
                return True  # Uno de los accesos es constante, hay dependencia
            return True  # Hay dependencia
        else:
            return False  # No hay dependencia

class AnalizadorDependencias:
    def __init__(self, extractor):
        self.extractor = extractor

    def evaluar_bucle(self):
        """
        Analiza las escrituras y lecturas extraídas del bucle para determinar dependencias.
        Retorna (hay_dependencia: bool, detalles: str)
        """
        
        var_bucle = self.extractor.var_bucle

        #Comparar cada escritura con cada lectura para determinar dependencias
        for arr_esc, sub_esc in self.extractor.escrituras:
            a1, b1, afin1 = self.extractor.evaluar_subindice_afin(sub_esc, var_bucle)
            if not afin1:
                return (True, f"Dependencia no afín detectada en escritura: {arr_esc}[{sub_esc}]")
            for arr_lec, sub_lec in self.extractor.lecturas:
                a2, b2, afin2 = self.extractor.evaluar_subindice_afin(sub_lec, var_bucle)
                if not afin2:
                    return (True, f"Dependencia no afín detectada en lectura: {arr_lec}[{sub_lec}]")
                
                if self.extractor.hay_dependencia_mcd(a1, b1, a2, b2):
                    return (True, f"Dependencia detectada entre {arr_esc}[{sub_esc}] y {arr_lec}[{sub_lec}]")
        return (False, "No se detectaron dependencias entre escrituras y lecturas.")