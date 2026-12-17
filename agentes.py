from mesa import Agent
import networkx as nx
import random


class Vehiculo(Agent):
    """ Clase base para el resto de vehículos. Es a su vez una clase hija de Agent de Mesa"""
    def __init__(self,model,posicion_inicial,destino,tick_creacion):
        # Todos los vehículos tienen un modelo asociado, una posicion inicial, un destino 
        # y un tick en el que se crearon
        super().__init__(model)
        self.posicion = posicion_inicial
        self.destino = destino
        self.model = model
        self.tick_creacion = tick_creacion

        # Atributo para guardar el último movimiento que hizo el agente
        self.movimiento_anterior = None

        # Al crearse marcamos como ocupada su posicion en el modelo
        self.model.graph.nodes[self.posicion]["occupied"] = True

        # Atributo para guardar cuanto tiempo lleva el agente en el modelo
        self.tiempo_en_interseccion = 0

        # Al iniciarse, la capa de navegación crea la ruta que debe seguir el agente 
        # para llegar a su destino
        self.crear_ruta()

    def crear_ruta(self):
        """ 
        Dado un agente con una posición inicial le añade un atributo con la ruta
        calculada con el algoritmo A*
        """

        def heuristic(a, b):
            # Distancia Manhattan, los agentes no se pueden mover en diagonal
            return abs(a[0] - b[0]) + abs(a[1] - b[1])
        
        self.ruta = nx.astar_path(self.model.graph,source=self.posicion,
                                  target=self.destino,heuristic=heuristic,weight="weight")
        
    def siguiente_paso(self):
        """
        Devuelve el siguiente paso de la ruta del agente.
        Devuelve None si no hay ruta o ya ha llegado a su destino
        """
        path = self.ruta
        try:
            siguiente_paso = path[1]
            return siguiente_paso
        except:
            return None
        
    def mover(self, nueva_posicion):
        """
        Mueve al agente desde su posición hasta la posición deseada nueva_posición.
        Devuelve True si se ha producido un choque durante el movimiento y False en otro caso.
        """
        # Calculamos el movimiento horizontal y vertical que debe realizar el agente para llegar
        # a la posición deseada
        movimiento = (nueva_posicion[0] - self.posicion[0],nueva_posicion[1] - self.posicion[1])

        # Comprobamos si hay un choque con otro agente al moverse a una nueva posición
        choque = nueva_posicion != self.posicion and self.model.graph.nodes[nueva_posicion]["occupied"]

        # Actualizamos el grafo de ocupación y la posición y movimiento del agente
        self.model.graph.nodes[self.posicion]["occupied"] = False
        self.posicion = nueva_posicion
        self.movimiento_anterior = movimiento
        self.model.graph.nodes[self.posicion]["occupied"] = True

        # Eliminamos el paso 0 de la ruta, ya que ha sido completado
        self.ruta.pop(0)
        return choque

    def remove(self):
        """ Eliminar el agente"""
        if self.posicion is not None:
            self.model.graph.nodes[self.posicion]["occupied"] = False
        super().remove()

class Vehiculo_Semaforos(Vehiculo):
    """ Clase hija de Vehiculo que funciona en el modelo con semáforos """
    def coche_delante(self, posicion_a_mirar, direccion):
        """ 
        Comprobar si hay otro agente en posicion posicion_a_mirar y 
        que además tenga la misma dirección que él
        """
        # Comprobamos si existe otro agente que este en la posicion posicion_a_mirar y cuyo último movimiento
        # sea la dirección que tiene el agente 
        return any(otro is not self and otro.posicion == posicion_a_mirar
                   and otro.movimiento_anterior == direccion for otro in self.model.agents)

    def step(self):
        """ 
        Función step del agente.
        Devuelve un booleano indicando si ha habido choque
          """
        # Añadimos 1 al tiempo que lleva en el modelo
        self.tiempo_en_interseccion += 1

        ## Capa de navegación: Decide el siguiente movimiento que quiere hacer el agente para completar
        ## la ruta.
        siguiente = self.siguiente_paso()
        if siguiente is None:
            return False
        direccion = (siguiente[0] - self.posicion[0],siguiente[1] - self.posicion[1])

        ## Capa de seguridad: Comprueba si el paso que propone navegación cruzaría un semáforo
        ## en rojo o si le hace chocar con el coche de delante. Si es así evita que el agente se mueva.
        if self.model.graph.nodes[siguiente]["traffic_light"] == "red":
            return False
        if self.coche_delante(siguiente, direccion):
            return False

        # Si el agente considera que puede avanzar se mueve
        choque = self.mover(siguiente)
        # Devolvemos si ha habido choque o no
        return choque

class Vehículo_Agente_Reactivo(Vehiculo):
    """
    Clase hija de vehículo que funciona en el modelo reactivo
    """
    def __init__(self,model,posicion_inicial,destino,tick_creacion,max_vehiculos_en_interseccion):
        """ 
        Inicialización para Vehículo_Agente_Reactivo.
        """

        # Además de los parámetros de la clase Vehículo le añadimos un atributo que controle 
        # a partir de con cuantos vehículos el agente no cruza la intersección
        self.max_vehiculos_en_interseccion = max_vehiculos_en_interseccion
        super().__init__(model,posicion_inicial,destino,tick_creacion)
        # Añadimos también un contador que controle el tiempo que lleva el vehículo sin moverse
        # dentro de la intersección
        self.ticks_bloqueado = 0

    def recalcular_ruta(self):
        """
        Recalcular la ruta teniendo en cuenta los coches que están en la intersección en ese momento
        """
        grafo = self.model.graph.copy()

        # Calculamos las celdas ocupadas en la intersección para eliminarlas del grafo a la hora 
        # de recalcular la ruta
        bloqueadas = [nodo for nodo, datos in grafo.nodes(data=True) if datos["occupied"] 
                      and nodo != self.posicion and nodo in self.model.intersection_cells]
        grafo.remove_nodes_from(bloqueadas)

        # Calculamos la ruta si existe alguna
        def heuristic(a, b):return abs(a[0] - b[0]) + abs(a[1] - b[1])

        try:
            return nx.astar_path(grafo,source=self.posicion,target=self.destino,
                                 heuristic=heuristic,weight="weight",)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None
        
    def siguiente_celda_ocupada(self,siguiente_paso):
        """
        Comprobar si la celda a la que se quiere mover el agente está ocupada
        """
        return self.model.graph.nodes[siguiente_paso]["occupied"]

    def interseccion_ocupada(self):
        """
        Comprobar si la intersección está ocupada (siguiendo el criterio de self.max_vehiculos_en_interseccion)
        solo cuando el agente llega al borde de la misma
        """
        # Comprobamos si el agente está en el borde de la intersección
        if self.posicion not in self.model.casillas_observacion:
            return False

        # Calculamos el número de agentes que hay en la intersección en ese momento
        casillas_ocupadas = sum(self.model.graph.nodes[casilla]["occupied"] 
                                for casilla in self.model.intersection_cells)

        # Si el número de agentes supera el máximo establecido para el agente devolvemos que
        # está ocupada
        if casillas_ocupadas >= self.max_vehiculos_en_interseccion:
            return True
        
        return False

    def step(self):
        """
        Función step del agente
        """
        # Añadimos 1 al tiempo que lleva el agente en el modelo
        self.tiempo_en_interseccion += 1

        ## Capa de Navegación: Se encarga de seguir el recorrido planificado y proponer
        # el siguiente movimiento

        # Si el agente no tiene ruta asignada crea una nueva
        if self.ruta is None:
            self.ruta = self.recalcular_ruta()

        # Propone el siguiente paso de la ruta
        siguiente_paso = self.siguiente_paso()
        if siguiente_paso is None:
            return False

        ## Capa de seguridad: Comprieba si el movimiento propuesto es seguro evitando colisiones
        ## y avisando si hay bloqueo

        # Comprobamos si la intersección está ya ocupada
        if self.interseccion_ocupada():
            return False

        # Comprobamos si el agente está bloqueado en la intersección, es decir,
        # si la casilla a la que se quiere mover está ocupada durante más de un tick
        # de la simulación
        en_interseccion = self.posicion in self.model.intersection_cells
        bloqueado = self.siguiente_celda_ocupada(siguiente_paso)

        if bloqueado:
            # Si está bloqueado pero no está en la intersección simplemente no se mueve
            if not en_interseccion:
                self.ticks_bloqueado = 0
                return False

            # Si sí que está le añadimos uno al tiempo que lleva bloqueado
            self.ticks_bloqueado += 1

            # Si lleva menos de dos ticks bloquedo no se mueve y espera
            if self.ticks_bloqueado < 2:
                return False
            
            # Si el bloqueo es persistente, se vuelve a activar
            # la capa de navagción que recalcula la ruta para evitar el bloqueo
            self.ruta = self.recalcular_ruta()

            # Si no existe la ruta o solo tiene un paso (quedarse donde está) no se mueve
            if self.ruta is None or len(self.ruta) < 2:
                return False
            
            # La capa de navegación propone el siguiente paso
            siguiente_paso = self.ruta[1]

            # La capa de seguridad vuelve a comprobar la celda antes de moverse.
            if self.siguiente_celda_ocupada(siguiente_paso):
                return False
        else:
            self.ticks_bloqueado = 0

        # El agente se mueve y devuelve si ha habido choque
        choque = self.mover(siguiente_paso)
        self.ticks_bloqueado = 0
        return choque

class Vehículo_Agente_Comunicacion(Vehiculo):
    """ Clase hija de Vehículo que funciona en el modelo de comunicación"""
    def __init__(self,model,posicion_inicial,posicion_final,tick_creacion):
        super().__init__(model,posicion_inicial,posicion_final,tick_creacion)
        # Además de todos los atributos de la clase padre le añadimos un indicador de si tiene
        # permiso para cruzar la intersección o no
        self.paso = False
        # Quien es el coordinador que debe escuchar
        self.coordinador = model.coordinador

        # Añadimos también un contador que controle el tiempo que lleva el vehículo sin moverse
        # dentro de la intersección
        self.ticks_bloqueado = 0

        # La capa de comunicación del agente informa al coordinador de su ruta planeada, 
        # su posición y el tick en el que entró a la red
        self.enviar_mensaje(self.coordinador,"ruta",self.ruta,self.tick_creacion)
        self.enviar_mensaje(self.coordinador,"posicion",self.posicion,self.tick_creacion)
        self.enviar_mensaje(self.coordinador,"entrada en red",self.tick_creacion,self.tick_creacion)
        
    def esperando_paso(self):
        """
        Comprobar si el agente está a la espera de paso en el borde la intersección
        """
        return self.posicion in self.model.casillas_observacion and not self.paso

    def siguiente_celda_ocupada(self,siguiente_paso):
        """
        Comprobar si la celda a la que se quiere mover el agente está ocupada
        """
        return self.model.graph.nodes[siguiente_paso]["occupied"]
    
    def recalcular_ruta(self):
        """
        Recalcular la ruta teniendo en cuenta los coches que están en la intersección en ese momento
        """
        grafo = self.model.graph.copy()

        # Calculamos las celdas ocupadas en la intersección para eliminarlas del grafo a la hora 
        # de recalcular la ruta
        bloqueadas = [nodo for nodo, datos in grafo.nodes(data=True) if datos["occupied"] 
                      and nodo != self.posicion and nodo in self.model.intersection_cells]
        grafo.remove_nodes_from(bloqueadas)

        # Calculamos la ruta si existe alguna
        def heuristic(a, b):return abs(a[0] - b[0]) + abs(a[1] - b[1])

        try:
            return nx.astar_path(grafo,source=self.posicion,target=self.destino,
                                 heuristic=heuristic,weight="weight",)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None
    
    def recibir_mensaje(self, mensaje):
        """ 
        Recibir un mensaje de la clase Mensaje.
        Solo acepta mensajes con contenido 'Dar paso' o 'Quitar paso'
        """
        # Accedemos al contenido del mensaje
        contenido = mensaje.contenido

        # Según el contenido le damos o quitamos el paso al agente
        if contenido == "Dar paso":
            self.paso = True
        elif contenido == "Quitar paso":
            self.paso = False

    def enviar_mensaje(self,receptor,tipo,contenido,tick_envio):
        """
        Enviar un mensaje a receptor. También se guarda
        el tick en el que ha sido enviado
        """
        mensaje = Mensaje(self,receptor,tipo,contenido,tick_envio)
        receptor.recibir_mensaje(mensaje)

    def step(self):
        """
        Función step del agente
        """
        # Añadimos 1 al tiempo en el modelo
        self.tiempo_en_interseccion += 1

        ## Capa de navegación: Se encarga de proponer el siguiente paso y crear una ruta si no tiene
        # Si el agente no tiene ruta asignada crea una nueva
        if self.ruta is None:
            self.ruta = self.recalcular_ruta()
            print(self.ruta)
            self.enviar_mensaje(self.model.coordinador,"ruta",self.ruta,self.tick_creacion+self.tiempo_en_interseccion)
        siguiente_paso = self.siguiente_paso()
        if siguiente_paso is None:
            return False
        
        ## Capa de seguridad: Se encarga de comprobar si el paso que propone la de navegación es seguro
        # y de que el agente tenga permiso para cruzar
        # Si está en el borde de la intersección y no tiene paso no avanza
        if self.esperando_paso():
            return False
        # Comprobamos si el agente está bloqueado en la intersección, es decir,
        # si la casilla a la que se quiere mover está ocupada durante más de un tick
        # de la simulación
        en_interseccion = self.posicion in self.model.intersection_cells
        bloqueado = self.siguiente_celda_ocupada(siguiente_paso)

        if bloqueado:
            # Si está bloqueado pero no está en la intersección simplemente no se mueve
            if not en_interseccion:
                self.ticks_bloqueado = 0
                return False

            # Si sí que está le añadimos uno al tiempo que lleva bloqueado
            self.ticks_bloqueado += 1

            # Si lleva menos de dos ticks bloquedo no se mueve y espera
            if self.ticks_bloqueado < 2:
                return False
            
            # Si el bloqueo es persistente, se vuelve a activar
            # la capa de navagción que recalcula la ruta para evitar el bloqueo
            ruta_antigua = self.ruta.copy()
            self.ruta = self.recalcular_ruta()
            

            # Si no existe la ruta o solo tiene un paso (quedarse donde está) conserva la antigua
            if self.ruta is None or len(self.ruta) < 2:
                self.ruta = ruta_antigua
                self.enviar_mensaje(self.coordinador,"ruta",self.ruta,
                                    self.tick_creacion + self.tiempo_en_interseccion)
                return False
            self.enviar_mensaje(self.coordinador,"ruta",self.ruta,
                                self.tick_creacion + self.tiempo_en_interseccion)
                # La capa de navegación propone el siguiente paso
            siguiente_paso = self.ruta[1]

            # La capa de seguridad vuelve a comprobar la celda antes de moverse.
            if self.siguiente_celda_ocupada(siguiente_paso):
                return False
        else:
            self.ticks_bloqueado = 0

        # El agente se mueve y guardamos si ha habido choque
        choque = self.mover(siguiente_paso)

        ## La capa de navegación comunica al coordinador de la nueva posición.
        self.enviar_mensaje(self.coordinador,"posicion",self.posicion,self.tiempo_en_interseccion+self.tick_creacion)
        # Y la ruta restante
        self.enviar_mensaje(self.coordinador,"ruta",
                            self.ruta,self.tick_creacion + self.tiempo_en_interseccion)
        # Si el agente ha llegado a su destino, la capa de navegación informa al coordinador que ha
        # finalizado su recorrido
        if self.posicion == self.destino:
            self.enviar_mensaje(self.coordinador,"finalizado",True,self.tiempo_en_interseccion+self.tick_creacion)
        return choque

class CoordinadorCentralV1:
    """
    Clase que actúa como coordinadora en el modelo con comunicación
    """
    def __init__(self,model):
        """
        Inicialización de la clase
        """
        # Asociamos al coordinador un modelo
        self.model = model
        # Atributo que guarda el historial de mensajes que son relevantes, los antiguos
        # se van borrando. Los mensajes están ordenados por agente que lo manda y por tipo de mensaje
        self.historial_mensajes = {}
        # Atributo para llevar la cuenta de cuantos vehículos hay en la intersección en ese momento
        self.numero_vehiculos_en_interseccion = 0

        # Atributo para guardar el tick actual
        self.tick_actual = 0

        # Atributo que guarda el numero máximo de vehiculos que permite entrar el coordinador
        # en la intersección
        self.max_vehiculos_en_interseccion = model.max_vehiculos_interseccion

    def recibir_mensaje(self, mensaje):
        """
        Recibir un mensaje de otro agente (un vehículo) y guardarlo en el historial
        """
        # Obtenemos el vehículo emisor, el tipo de mensaje y el contenido
        vehiculo = mensaje.emisor
        tipo = mensaje.tipo_mensaje
        contenido = mensaje.contenido

        # Si el mensaje es tipo finalizado borra del historial toda la info
        # asociada a ese vehículo, ya que ha acabado de cruzar
        if tipo == "finalizado":
            self.historial_mensajes.pop(vehiculo)
            return

        # Si no tiene todavía nada de ese vehículo guarda el mensaje con 
        # tipo:contenido
        if vehiculo not in self.historial_mensajes:
            self.historial_mensajes[vehiculo] = {tipo:contenido}
            return
        # Si ya tenía información de ese vehículo la guarda en su diccionario correspondiente.
        # Sobreescribe mensajes del mismo tipo antiguos.
        self.historial_mensajes[vehiculo][tipo] = contenido

    def enviar_mensaje(self,receptor,contenido,tick_envio):
        """ 
        Envía un mensaje a un receptor. También se guarda el tick de envío
        """
        mensaje = Mensaje(self,receptor,None,contenido,tick_envio)
        receptor.recibir_mensaje(mensaje)

    def buscar_agente_mas_antiguo_en_espera(self):
        """
        Devolver al agente de los que están esperando paso para cruzar la intersección que más
        tiempo lleve circulando en el modelo
        """
        # Filtra los agentes que están en espera
        agentes_en_espera = [vehiculo for vehiculo in self.historial_mensajes if 
                             vehiculo.esperando_paso()]
        if not agentes_en_espera:
            return None

        # Devuelve el que le mandara un mensaje de entrada en red más antiguo,
        # que será el que más lleve en el modelo.
        return min(agentes_en_espera,
                    key=lambda agente: self.historial_mensajes[agente]["entrada en red"])

    def calcular_vehiculos_interseccion(self):
        """
        Calcular el número de vehículos que hay en la intersección a partir de los mensajes de posición 
        que tiene en su historial
        """
        # Nos quedamos solo con los mensajes de tipo posición del historial
        posiciones = (mensajes.get("posicion") for mensajes in self.historial_mensajes.values())
        # Calculamos cuantas posiciones hay en las casillas de la intersección
        return sum (posicion in self.model.intersection_cells for posicion in posiciones)
    
    def step(self):
        """ 
        Función step del agente
        """
        vehiculos_en_interseccion = self.calcular_vehiculos_interseccion()
        # Mientras la intersección no esté llena. Tiene en cuenta a cuantos les ha dado paso
        # en ese turno
        while vehiculos_en_interseccion<self.max_vehiculos_en_interseccion:
            # Busca el agente más antiguo en espera
            agente_mas_antiguo = self.buscar_agente_mas_antiguo_en_espera()
            # Le da paso
            if agente_mas_antiguo is None:
                break
            self.enviar_mensaje(agente_mas_antiguo,"Dar paso",self.tick_actual)
            vehiculos_en_interseccion += 1
        self.tick_actual += 1

class CoordinadorCentral:
    """
    Clase que actúa como coordinadora en el modelo con comunicación
    """
    def __init__(self,model):
        """
        Inicialización de la clase
        """
        # Asociamos al coordinador un modelo
        self.model = model
        # Atributo que guarda el historial de mensajes que son relevantes, los antiguos
        # se van borrando. Los mensajes están ordenados por agente que lo manda y por tipo de mensaje
        self.historial_mensajes = {}
        # Atributo para llevar la cuenta de cuantos vehículos hay en la intersección en ese momento
        self.numero_vehiculos_en_interseccion = 0

        # Atributo para guardar el tick actual
        self.tick_actual = 0

        # Atributo que guarda el numero máximo de vehiculos que permite entrar el coordinador
        # en la intersección
        self.max_vehiculos_en_interseccion = model.max_vehiculos_interseccion

    def recibir_mensaje(self, mensaje):
        """
        Recibir un mensaje de otro agente (un vehículo) y guardarlo en el historial
        """
        # Obtenemos el vehículo emisor, el tipo de mensaje y el contenido
        vehiculo = mensaje.emisor
        tipo = mensaje.tipo_mensaje
        contenido = mensaje.contenido

        # Si el mensaje es tipo finalizado borra del historial toda la info
        # asociada a ese vehículo, ya que ha acabado de cruzar
        if tipo == "finalizado":
            self.historial_mensajes.pop(vehiculo)
            return

        # Si no tiene todavía nada de ese vehículo guarda el mensaje con 
        # tipo:contenido
        if vehiculo not in self.historial_mensajes:
            self.historial_mensajes[vehiculo] = {tipo:contenido}
            return
        # Si ya tenía información de ese vehículo la guarda en su diccionario correspondiente.
        # Sobreescribe mensajes del mismo tipo antiguos.
        self.historial_mensajes[vehiculo][tipo] = contenido

    def enviar_mensaje(self,receptor,contenido,tick_envio):
        """ 
        Envía un mensaje a un receptor. También se guarda el tick de envío
        """
        mensaje = Mensaje(self,receptor,None,contenido,tick_envio)
        receptor.recibir_mensaje(mensaje)

    def buscar_agente_mas_antiguo_en_espera(self,antiguedad=0):
        """
        Devolver al agente de los que están esperando paso para cruzar la intersección que más
        tiempo lleve circulando en el modelo
        """
        # Filtra los agentes que están en espera
        agentes_en_espera = [vehiculo for vehiculo in self.historial_mensajes if 
                             vehiculo.esperando_paso()]
        if not agentes_en_espera:
            return None

        # Devuelve el que le mandara un mensaje de entrada en red más antiguo,
        # que será el que más lleve en el modelo.
        ordenados = sorted(agentes_en_espera,
                    key=lambda agente: self.historial_mensajes[agente]["entrada en red"])
        if antiguedad>=len(ordenados):
            return None
        return ordenados[antiguedad]

    def rutas_compatibles(self,ruta,rutas):
        """
        Comparar si hay una colisión espacio-temporal entre ruta y alguna de las rutas en rutas.
        Devuelve True si no hay colisión y False si sí la hay
        """
        for ruta_a_comparar in rutas:
            if ruta_a_comparar is None:
                return False
            for posicion, posicion_a_comparar in zip(ruta, ruta_a_comparar):
                if posicion == posicion_a_comparar:
                    return False
        return True
    
    def obtener_rutas_vehiculos_interseccion(self):
        """
        Obtener las rutas de los vehiculos que actualmente están en la interseccion
        """
        # Nos quedamos solo con los mensajes de tipo ruta del historial
        rutas = (mensajes.get("ruta") for mensajes in self.historial_mensajes.values())
        posiciones = (mensajes.get("posicion") for mensajes in self.historial_mensajes.values())
        rutas_posiciones = zip(rutas,posiciones)
        # Calculamos cuantas posiciones hay en las casillas de la intersección
        return [ruta for ruta,posicion in rutas_posiciones if posicion in self.model.intersection_cells]
    
    def step(self):
        """ 
        Función step del agente
        """
        rutas_interseccion = self.obtener_rutas_vehiculos_interseccion()
        intentos_fallidos = 0
        while intentos_fallidos < 3:
            agente_mas_antiguo = self.buscar_agente_mas_antiguo_en_espera(intentos_fallidos)
            if not agente_mas_antiguo:
                break
            ruta = agente_mas_antiguo.ruta
            if self.rutas_compatibles(ruta,rutas_interseccion):
                self.enviar_mensaje(agente_mas_antiguo,"Dar paso",self.tick_actual)
                rutas_interseccion.append(ruta)
            else:
                intentos_fallidos += 1
        self.tick_actual += 1

class Mensaje:
    """
    Clase para definir la estructura de los mensajes en el modelo con comunicación
    """
    def __init__(self,emisor,receptor,tipo_mensaje,contenido,tick_envio):
        """ Inicialización de la clase"""
        # Un mensaje debe tener emisor, receptor, tipo de mensaje, contenido del mensaje
        # y tick de envío
        self.emisor = emisor
        self.receptor = receptor
        self.tipo_mensaje = tipo_mensaje
        self.contenido = contenido
        self.tick_envio = tick_envio


    
            

def generar_vehiculos_por_tick(model,ratio_aparicion,intentos_generacion_por_tick=1,tick_creacion=0):
    """ 
    Intentar generar 'intentos_generacion_por_tick' vehiculos con una probabilidad
    de que aparezca cada uno de `ratio_aparicion' en el modelo
    """
    for _ in range(intentos_generacion_por_tick):
        _generar_vehiculo(model, ratio_aparicion,tick_creacion)

def _generar_vehiculo(model, ratio_aparicion,tick_creacion):
    """
    Intentar generar un vehículo en 'model' con probabilidad 'ratio_aparicion'
    """
    # Comprobamos si el vehículo se genera
    if random.random() >= ratio_aparicion:
        return None

    # Vemos las entradas del modelo que no están ya ocupadas
    entradas_libres = [entrada for entrada, rutas in model.rutas_vehiculos.items()
        if rutas and not model.graph.nodes[entrada]["occupied"]]

    # Si no hay entradas libres el vehículo no se genera
    if not entradas_libres:
        return None

    # Elegimos una entrada al azar de las libres
    entrada = random.choice(entradas_libres)
    # Con esa entrada vemos los destinos alcanzables en el modelo
    destinos_validos = model.rutas_vehiculos[entrada]

    # Si no hay destinos válidos el vehículo no se genera
    if not destinos_validos:
        return None

    # Elegimos un destino válido al azar
    _,destino = random.choice(destinos_validos)

    # Añadimos al modelo el vehículo
    model.añadir_vehiculo(entrada, destino,tick_creacion)

        



