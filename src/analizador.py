from lark import Tree, Token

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
    
