### Archivo donde se crean los tres modelos que simulan el entorno de la intersección

import mesa
import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
from agentes import (Vehiculo_Semaforos,Vehículo_Agente_Reactivo,
                    Vehículo_Agente_Comunicacion,CoordinadorCentral)
from matplotlib.lines import Line2D


class TrafficModel(mesa.Model):
    """
    Modelo base para el resto. Hijo de clase de mesa Model
    """
    def __init__(self,size=22,numero_carriles=1,movimientos_por_carril=None,nombre="modelo"):
        """
        Inicialización base. Es necesaria un tamaño del modelo, el número de carriles por sentido,
        los movimientos que se pueden hacer en cada carril y un nombre.
        """
        super().__init__()
        self.size = size
        if self.size % 2 != 0:
            raise ValueError("Size debe ser par. Size:",self.size)
        self.numero_carriles = numero_carriles
        self.nombre = nombre

        # Los carriles verticales vienen definididos por su distancia al eje central vertical.
        # Los que van en dirección al norte quedan a la derecha, por lo que tendrán coordenada x positiva
        # y los que van al sur coordenada x negativa
        self.carriles_norte = tuple(range(1, numero_carriles + 1))
        self.carriles_sur = tuple(range(1 - numero_carriles, 1))

        # Lo mismo ocurre con los horizontales respecto al eje central horizontal.
        # Los que van al este tendrán coordenada y negativa y los que van al oeste coordenada
        # y positiva
        self.carriles_este = tuple(range(1 - numero_carriles, 1))
        self.carriles_oeste = tuple(range(1, numero_carriles + 1))

        # Calculamos las coordenadas máximas y mínimas del modelo segun el tamaño indicado
        self.min_coord = -self.size//2+1
        self.max_coord = self.size//2


        # Indicamos el sentido que tiene cada carril
        self.lane_directions = {**{x: (0, 1) for x in self.carriles_norte},
            **{x: (0, -1) for x in self.carriles_sur}}
        self.horizontal_directions = {**{y: (1, 0) for y in self.carriles_este},
            **{y: (-1, 0) for y in self.carriles_oeste}}


        # Extendemos los carriles hasta self.min_coord y self.max_coord
        coordenadas_verticales = self.carriles_sur + self.carriles_norte
        coordenadas_horizontales = self.carriles_este + self.carriles_oeste
        self.road_cells = {(x, y)
            for x in range(self.min_coord, self.max_coord + 1)
            for y in range(self.min_coord, self.max_coord + 1)
            if x in coordenadas_verticales or y in coordenadas_horizontales}

        # Especificamos las casillas que pertenecen a la intersección en sí
        self.intersection_cells = {(x, y)
            for x in coordenadas_verticales
            for y in coordenadas_horizontales}

        # Guardamos en un diccionario la información sobre las 4 posibles entradas a la intersección
        # de cada una de ellas guardamos la dirección que lleva, los carriles (ordenados de derecha 
        # a izquierda desde la vista del vehículo que circula) y si pertenece al eje vertical u horizontal
        self.aproximaciones = {
            "sur": {"direccion": (0, 1),
                "carriles": tuple(reversed(self.carriles_norte)),
                "eje": "vertical"},
            "norte": {"direccion": (0, -1),
                "carriles": self.carriles_sur,
                "eje": "vertical"},
            "oeste": {"direccion": (1, 0),
                "carriles": self.carriles_este,
                "eje": "horizontal"},
            "este": {"direccion": (-1, 0),
                "carriles": tuple(reversed(self.carriles_oeste)),
                "eje": "horizontal"},
        }

        # Guardamos los movimientos permitidos en cada carril
        self.movimientos_por_carril = self._configurar_movimientos(movimientos_por_carril)

        # Guardamos los carriles por los que los vehículos salen de la intersección según su direcciión
        self.carriles_salida = {
            (0, 1): tuple(reversed(self.carriles_norte)),
            (0, -1): self.carriles_sur,
            (1, 0): self.carriles_este,
            (-1, 0): tuple(reversed(self.carriles_oeste)),
        }
        # Guardamos la posición exacta donde acaba el modelo según la dirección de salida que tenga
        # cada vehículo
        self.destinos_por_direccion = {
            (0, 1): tuple((x, self.max_coord) for x in self.carriles_salida[(0, 1)]),
            (0, -1): tuple((x, self.min_coord) for x in self.carriles_salida[(0, -1)]),
            (1, 0): tuple((self.max_coord, y) for y in self.carriles_salida[(1, 0)]),
            (-1, 0): tuple((self.min_coord, y) for y in self.carriles_salida[(-1, 0)]),
        }

        # Hacemos un mapeo entre la dirección de salida de cada coche y un color para la representación
        colores_por_direccion = {
            (0, 1): ("Norte", "purple"),
            (0, -1): ("Sur", "orange"),
            (1, 0): ("Este", "green"),
            (-1, 0): ("Oeste", "blue"),
        }
        self.nombres_destinos = {}
        self.colores_destinos = {}
        for direccion, destinos in self.destinos_por_direccion.items():
            nombre, color = colores_por_direccion[direccion]
            for destino in destinos:
                self.nombres_destinos[destino] = nombre
                self.colores_destinos[destino] = color

        # Guardamos las posibles rutas desde cada entrada del modelo
        self.rutas_vehiculos = self._crear_rutas_vehiculos()

        # Configura el control para cada tipo de modelo, semáforos en el de semáforos, casillas de observación
        # en los otros dos
        self.semaforos = {}
        self.casillas_observacion = set()
        self._configurar_control()

        # Añadimos atributos para llevar cuenta de las métricas
        self.contador_vehiculos = 0
        self.tiempos_paso_finalizados = []
        self.tiempos_paso_no_finalizados = []
        self.hay_choque = False

        # Creamos el grafo que representa el modelo
        self.graph = self.create_graph()

    def _configurar_control(self):
        pass

    def _configurar_movimientos(self, configuracion):
        """
        Configurar los movimientos posibles desde cada carril
        """

        configuracion_final = {}

        for aproximacion in self.aproximaciones:
            # Para cada aproximación obtenemos los movimientos que aparecen en la configuracion
            movimientos = configuracion.get(aproximacion)
            # Comprobamos que haya un único conjunto de movimientos por carril
            if len(movimientos) != self.numero_carriles:
                raise ValueError(f"{aproximacion} debe tener una regla por carril")

            # Convertimos a tupla 
            reglas = tuple(tuple(regla) for regla in movimientos)
            # Asignamos esa tupla a la aproximacion correspondiente
            configuracion_final[aproximacion] = reglas

        return configuracion_final

    def _crear_rutas_vehiculos(self):
        """
        Crear las rutas posibles desde cada entrada
        """
        rutas = {}
        for aproximacion, datos in self.aproximaciones.items():
            # Obtenemos la dirección asociada a cada aproximación
            dx, dy = datos["direccion"]
            for indice, coordenada in enumerate(datos["carriles"]):
                # Según la dirección de aproximación y el carril le asignamos la posición de entrada
                if aproximacion == "sur":
                    entrada = (coordenada, self.min_coord)
                elif aproximacion == "norte":
                    entrada = (coordenada, self.max_coord)
                elif aproximacion == "oeste":
                    entrada = (self.min_coord, coordenada)
                else:
                    entrada = (self.max_coord, coordenada)

                rutas[entrada] = []
                # A cada movimiento permitido en ese carril le asignamos su dirección de salida según
                # si gira o no
                for movimiento in self.movimientos_por_carril[aproximacion][indice]:
                    if movimiento == "derecha":
                        direccion_salida = (dy, -dx)
                    elif movimiento == "izquierda":
                        direccion_salida = (-dy, dx)
                    else:
                        direccion_salida = (dx, dy)

                    # Asignamos un carril de salida según el movimiento que realiza el coche.
                    # Por ejemplo, si gira a la derecha lo hace por el carril derecho .
                    # Además, asignamos la posición final de salida
                    carriles_salida = self.carriles_salida[direccion_salida]
                    coordenada_salida = carriles_salida[indice]
                    if direccion_salida == (0, 1):
                        destino = (coordenada_salida, self.max_coord)
                    elif direccion_salida == (0, -1):
                        destino = (coordenada_salida, self.min_coord)
                    elif direccion_salida == (1, 0):
                        destino = (self.max_coord, coordenada_salida)
                    else:
                        destino = (self.min_coord, coordenada_salida)
                    rutas[entrada].append((movimiento, destino))

        return rutas

    def _initialize_plot(self):
        """
        Inicializar el dibujo del modelo
        """
        graph = self.graph
        pos = nx.get_node_attributes(graph, "pos")
        self.plot_figure, self.plot_axes = plt.subplots(figsize=(9, 9))
        # Obtenemos los nodos de control (semáforos o casillas de observación)
        control_nodes = sorted(set().union(*self.semaforos.values()) | self.casillas_observacion)

        # Dibujamos las aristas del grafo
        nx.draw_networkx_edges(
            graph,
            pos,
            arrows=True,
            arrowstyle="-|>",
            arrowsize=12,
            edge_color="black",
            width=1.2,
            ax=self.plot_axes,
        )

        # Dibujamos los nodos del grafo. Hay distintos colores para las casillas generales gris claro
        # y para las de la intersección gris oscuro
        static_nodes = [node for node in graph.nodes if node not in control_nodes]
        static_colors = [
            "darkgray" if graph.nodes[node]["intersection"] else "dimgray"
            for node in static_nodes
        ]
        nx.draw_networkx_nodes(
            graph,
            pos,
            nodelist=static_nodes,
            node_size=180,
            node_color=static_colors,
            edgecolors="black",
            ax=self.plot_axes,
        )

        # Coloreamos las casillas de control de otro color. Los semáforo segun su color y las
        # casillas de observación azul clarito
        self.plot_signal_nodes = control_nodes
        self.plot_signal_artist = nx.draw_networkx_nodes(
            graph,
            pos,
            nodelist=control_nodes,
            node_size=180,
            node_color=[
                "red" if graph.nodes[node]["traffic_light"] == "red"
                else "lime" if graph.nodes[node]["traffic_light"] == "green"
                else "deepskyblue"
                for node in control_nodes
            ],
            node_shape="s" if self.casillas_observacion else "o",
            edgecolors="black",
            ax=self.plot_axes,
        )

        # Colección donde se dibujarán los vehículos. Inicialmente vacía
        self.plot_vehicle_artist = self.plot_axes.scatter(
            [],
            [],
            s=250,
            marker="s",
            edgecolors="black",
            zorder=3,
        )

        # Configuraciones del gráfico
        self.plot_title = self.plot_axes.set_title("")
        self.plot_axes.set_xlim(self.min_coord - 1, self.max_coord + 1)
        self.plot_axes.set_ylim(self.min_coord - 1, self.max_coord + 1)
        self.plot_axes.set_xticks(range(self.min_coord, self.max_coord + 1))
        self.plot_axes.set_yticks(range(self.min_coord, self.max_coord + 1))
        self.plot_axes.grid(True, alpha=0.3)
        self.plot_axes.set_aspect("equal")

        # Guardamos los destinos únicos para crear la leyenda de colores
        destinos_unicos = {}
        for destino, color in self.colores_destinos.items():
            destinos_unicos.setdefault(self.nombres_destinos[destino], color)
        leyenda = [
            Line2D(
                [0], [0],
                marker="s",
                color="w",
                label=f"Destino {nombre}",
                markerfacecolor=color,
                markeredgecolor="black",
                markersize=10
            )
            for nombre, color in destinos_unicos.items()
        ]
        # Crea la leyenda para las casillas de observación
        if self.casillas_observacion:
            leyenda.append(
                Line2D(
                    [0], [0],
                    marker="s",
                    color="w",
                    label="Casilla de observación",
                    markerfacecolor="deepskyblue",
                    markeredgecolor="black",
                    markersize=10
                )
            )
        # Crea la leyenda para los colores por destino
        self.plot_axes.legend(handles=leyenda, title="Destino de los vehículos")

    def plot_graph(self):
        """
        Dibujar el modelo
        """
        # Inicializar el gráfico si no existe
        if not hasattr(self, "plot_vehicle_artist"):
            self._initialize_plot()

        # Actualizar los colores de los semáforos, si hay alguno
        signal_colors = [
            "red" if self.graph.nodes[node]["traffic_light"] == "red"
            else "lime" if self.graph.nodes[node]["traffic_light"] == "green"
            else "deepskyblue"
            for node in self.plot_signal_nodes
        ]
        self.plot_signal_artist.set_facecolors(signal_colors)

        # Dibujamos los vehículos según su destino
        vehicles = [
            vehicle for vehicle in self.agents
            if vehicle.posicion is not None
        ]
        positions = [vehicle.posicion for vehicle in vehicles]
        colors = [
            self.colores_destinos.get(vehicle.destino, "yellow")
            for vehicle in vehicles
        ]
        offsets = np.asarray(positions, dtype=float).reshape((-1, 2))
        self.plot_vehicle_artist.set_offsets(offsets)
        self.plot_vehicle_artist.set_facecolors(colors)

        # Actualizar el titulo con el contador de vehiculos y el tick de la simulación
        self.plot_title.set_text(
            f"Simulación de tráfico - Tick: {self.time}\n"
            f"Vehículos: {self.contador_vehiculos}"
        )
        self.plot_figure.canvas.draw_idle()

    def step(self):
        """
        Función step del modelo
        """
        # Guardamos en una lista todos los agentes presentes en el modelo
        vehiculos = list(self.agents)
        # Los reordenamos en cada iteración
        # random.shuffle(vehiculos)

        # Para cada agente
        for vehiculo in vehiculos:
            # Comprobamos si no ha llegado a su destino
            if vehiculo.posicion != vehiculo.destino:
                # Llamamos a su método step y comprobamos si hay choque. Si hay choque la simulación para
                choque = vehiculo.step()
                if choque:
                    self.hay_choque = True
                    break

            # Si el agente ha llegado a su destino
            else:
                # Eliminamos el agente del modelo
                vehiculo.remove()
                # Añadimos el tiempo que ha tardado el vehículo en cruzar al tiempo de los finalizados
                self.tiempos_paso_finalizados.append(vehiculo.tiempo_en_interseccion)
                # Añadimos uno al contador de finalizados
                self.contador_vehiculos += 1

class TrafficModelSemaforos(TrafficModel):
    """
    Clase hija de TrafficModel que modela una intersección con semáforos
    """
    def __init__(self,tiempo_verde,tiempo_seguridad,size=22,numero_carriles=1,
                 movimientos_por_carril=None,nombre="modelo"):
        """
        Inicialización de la clase
        """
        # A los atributos de TrafficModel le añadimos cuanto tiempo está el semáforo en verde
        self.tiempo_verde = tiempo_verde
        # Cuanto pasa desde que uno se pone en rojo hasta que el siguiente se pone en verde
        self.tiempo_seguridad = tiempo_seguridad
        # También atributos relacionados con la fase del semáforo para saber cuando cambiar
        self.fase_semaforo = 0
        self.contador_fase = 0
        self.fases_semaforo = []
        super().__init__(size,numero_carriles,movimientos_por_carril,nombre)
 
    def añadir_vehiculo(self, posicion_inicial, destino,tick_creacion):
        """
        Añadir un agente del tipo Vehículo_Semaforos al modelo
        """
        return Vehiculo_Semaforos(self, posicion_inicial, destino,tick_creacion)

    def _configurar_control(self):
        """
        Crear los semáforos y sus fases
        """
        self.semaforos = self._crear_semaforos()
        self.fases_semaforo = self._crear_fases_semaforo()

    def create_graph(self):
        """
        Crear el grafo del modelo usando networkx
        """
        # Creamos el grafo
        graph = nx.DiGraph()

        # Los semáforos verticales empiezan en verde y los horizontales en rojo
        traffic_lights = {
            node: ("green" if grupo == "vertical" else "red")
            for grupo, nodos in self.semaforos.items()
            for node in nodos
        }

        # Para cada posición del modelo la añadimos al grado incluyendo un booleano para indicar si
        # pertenecen a la intersección, si hay un semáforo y si la posición esta ocupada
        for x, y in self.road_cells:
            graph.add_node((x, y),pos=(x, y),intersection=(x, y) in self.intersection_cells,
                           traffic_light=traffic_lights.get((x, y), None),occupied=False)

        # Añadimos las aristas verticales
        for x, y in self.road_cells:
            if x in self.lane_directions:
                dx, dy = self.lane_directions[x]
                neighbor = (x + dx, y + dy)
                if neighbor in self.road_cells:
                    graph.add_edge(
                        (x, y),
                        neighbor,
                        weight=1
                    )

        # Añadimos las aristas horizontales
        for x, y in self.road_cells:
            if y in self.horizontal_directions:
                dx, dy = self.horizontal_directions[y]
                neighbor = (x + dx, y + dy)
                if neighbor in self.road_cells:
                    graph.add_edge(
                        (x, y),
                        neighbor,
                        weight=1
                    )

        return graph

    def _crear_semaforos(self):
        """
        Crear los semáforos en cada entrada de la intersección
        """
        # Buscamos las entradas verticales y horizontales de cada sentido.
        # Para ello buscamos el mayor y menor valor de las tuplas que indican las coords de los carriles
        # que será el borde interno de la intersección
        minimo_vertical = min(self.carriles_sur + self.carriles_norte)
        maximo_vertical = max(self.carriles_sur + self.carriles_norte)
        minimo_horizontal = min(self.carriles_este + self.carriles_oeste)
        maximo_horizontal = max(self.carriles_este + self.carriles_oeste)

        # Agrupamos los semáforos por grupos para poder cambiarlos a la vez
        semaforos = {
            "vertical": {
                *((x, minimo_horizontal - 1) for x in self.carriles_norte),
                *((x, maximo_horizontal + 1) for x in self.carriles_sur),
            },
            "horizontal": {
                *((minimo_vertical - 1, y) for y in self.carriles_este),
                *((maximo_vertical + 1, y) for y in self.carriles_oeste),
            },
        }

        # Los semáforos de giro a la izquierda los agrupamos aparte
        for aproximacion, datos in self.aproximaciones.items():
            for indice, coordenada in enumerate(datos["carriles"]):
                regla = self.movimientos_por_carril[aproximacion][indice]
                if set(regla) != {"izquierda"}:
                    continue

                if aproximacion == "sur":
                    nodo = (coordenada, minimo_horizontal - 1)
                elif aproximacion == "norte":
                    nodo = (coordenada, maximo_horizontal + 1)
                elif aproximacion == "oeste":
                    nodo = (minimo_vertical - 1, coordenada)
                else:
                    nodo = (maximo_vertical + 1, coordenada)

                grupo_izquierda = f"izquierda_{aproximacion}"
                semaforos.setdefault(grupo_izquierda, set()).add(nodo)
                semaforos[datos["eje"]].remove(nodo)

        return semaforos

    def _crear_fases_semaforo(self):
        """
        Crear las fases de los semáforos 
        """
        todos_rojos = {grupo: "red" for grupo in self.semaforos}
        # Se alterna un grupo en verde y otro en rojo con todos en rojo para esperar a que se vacie
        # la intersección
        fases = [
            ({**todos_rojos, "vertical": "red", "horizontal": "green"}, self.tiempo_verde),
            (todos_rojos.copy(), self.tiempo_seguridad),
            ({**todos_rojos, "vertical": "green", "horizontal": "red"}, self.tiempo_verde),
            (todos_rojos.copy(), self.tiempo_seguridad),
        ]

        # Buscamos si hay algún semáforo que permita giro a la izquierda
        for grupo in self.semaforos:
            if not grupo.startswith("izquierda_"):
                continue
            # Si existe creamos una fase donde solo el este en verde
            estados = todos_rojos.copy()
            estados[grupo] = "green"
            fases.extend(
                [
                    (estados, self.tiempo_verde),
                    (todos_rojos.copy(), self.tiempo_seguridad),
                ]
            )

        return fases

    def change_trafic_light(self):
        """
        Controlar el cambio de fase de los semáforos
        """
        estados, duracion = self.fases_semaforo[self.fase_semaforo]

        # Se le asigna el color correspondiente a cada grupo de semáforos
        for grupo, color in estados.items():
            for node in self.semaforos[grupo]:
                self.graph.nodes[node]["traffic_light"] = color
        # Se añade uno al contador de la fase actual
        self.contador_fase += 1

        # Si el contador de la fase actual supera la duración de la fase se reinicia y se 
        # cambia la fase a la siguiente
        if self.contador_fase >= duracion:
            self.contador_fase = 0
            self.fase_semaforo = (self.fase_semaforo + 1) % len(self.fases_semaforo)
    
    def nueva_instancia(self):
        """
        Crear una nueva instancia del modelo con los mismos parámetros
        """
        return type(self)(
            tiempo_verde=self.tiempo_verde,
            tiempo_seguridad=self.tiempo_seguridad,
            size=self.size,
            numero_carriles=self.numero_carriles,
            movimientos_por_carril=self.movimientos_por_carril,
            nombre=self.nombre
        )

    def step(self):
        """
        Función step del modelo
        """
        # Es igual que la base pero se añade también el cambio de semáforos al principio del todo
        self.change_trafic_light()
        super().step()

class TrafficModelReactivo(TrafficModel):
    """
    Clase hija de TrafficModel que modela una intersección con agentes reactivoss
    """
    def __init__(self,max_vehiculos_interseccion,size=22,numero_carriles=1,
                 movimientos_por_carril=None,nombre="modelo"):
        """
        Inicialización de la clase
        """
        # Se añade un atributo para controlar cuantos agentes reactivos puede haber a la vez
        # en la intersección
        self.max_vehiculos_interseccion = max_vehiculos_interseccion
        super().__init__(size,numero_carriles,movimientos_por_carril,nombre)
        # Y uno para indicar desde donde esperan a poder pasar los agentes

    def añadir_vehiculo(self, posicion_inicial, destino,tick_creacion):
        """
        Añadir un agente al modelo de la clase Vehículo_Agente_reactivo
        """
        return Vehículo_Agente_Reactivo(self, posicion_inicial, destino,tick_creacion,self.max_vehiculos_interseccion)

    def _configurar_control(self):
        """
        Añadir a los atributos las casillas de observación
        """
        self.casillas_observacion = self._crear_casillas_observacion()

    def _crear_casillas_observacion(self):
        """
        Crear las casillas de observación
        """

        # Se busca el borde interno de la intersección para todas las aproximaciones
        minimo_vertical = min(self.carriles_sur + self.carriles_norte)
        maximo_vertical = max(self.carriles_sur + self.carriles_norte)
        minimo_horizontal = min(self.carriles_este + self.carriles_oeste)
        maximo_horizontal = max(self.carriles_este + self.carriles_oeste)

        # Las casillas de observación se crean justo en la posición anterior al borde interno,
        # es decir, en el borde externo de la intersección
        return {
            *((x, minimo_horizontal - 1) for x in self.carriles_norte),
            *((x, maximo_horizontal + 1) for x in self.carriles_sur),
            *((minimo_vertical - 1, y) for y in self.carriles_este),
            *((maximo_vertical + 1, y) for y in self.carriles_oeste),
        }

    def nueva_instancia(self):
        """
        Crear una nueva instancia del modelo con los mismos parámetros
        """
        return type(self)(size=self.size,
            numero_carriles=self.numero_carriles,
            max_vehiculos_interseccion=self.max_vehiculos_interseccion,
            movimientos_por_carril=self.movimientos_por_carril,
            nombre=self.nombre)
    
    def create_graph(self):
        """
        Crear el grafo del modelo usando networkx
        """
        graph = nx.DiGraph()

        # Para cada posición del modelo la añadimos al grado incluyendo un booleano para indicar si
        # pertenecen a la intersección, si hay una casilla de observación y si la posición esta ocupada

        for x, y in self.road_cells:
            graph.add_node((x, y),pos=(x, y),intersection=(x, y) in self.intersection_cells,
                           observation_cell=(x, y) in self.casillas_observacion,traffic_light=None,
                           occupied=False)

        # Añadimos las aristas verticales
        for x, y in self.road_cells:

            if x in self.lane_directions:

                dx, dy = self.lane_directions[x]
                neighbor = (x + dx, y + dy)

                if neighbor in self.road_cells:

                    graph.add_edge(
                        (x, y),
                        neighbor,
                        weight=1
                    )

        # Añadimos las aristas horizontales
        for x, y in self.road_cells:

            if y in self.horizontal_directions:

                dx, dy = self.horizontal_directions[y]
                neighbor = (x + dx, y + dy)

                if neighbor in self.road_cells:

                    graph.add_edge(
                        (x, y),
                        neighbor,
                        weight=1
                    )

        return graph

class TrafficModelComunicacion(TrafficModel):
    """
    Clase hija de TrafficModel que modela la intersección con agentes reactivos y capaces de comunicarse
    con un coordinador central
    """
    def __init__(self,size=22,numero_carriles=1,movimientos_por_carril=None,nombre="modelo"):
        """
        Inicialización de la clase
        """
        # Además de los atributos de la clase padre añadimos el coordinador con el que se comunican los
        # agentes y cuantos vehiculos deja pasar a la vez el coordinador
        self.coordinador = CoordinadorCentral(self)

        # Atributo que cuenta el númerp de mensajes que se han enviado/recibido en total
        self.contador_mensajes = 0

        super().__init__(size=size,numero_carriles=numero_carriles,movimientos_por_carril=movimientos_por_carril,
                       nombre=nombre)
        
    def añadir_vehiculo(self, posicion_inicial, destino,tick_creacion):
        """
        Añadir un agente al modelo de la clase Vehículo_Agente_Comunicación
        """
        return Vehículo_Agente_Comunicacion(self, posicion_inicial, destino,tick_creacion)
    
    def create_graph(self):
        """
        Crear el grafo del modelo usando networkx
        """
        graph = nx.DiGraph()

        # Para cada posición del modelo la añadimos al grado incluyendo un booleano para indicar si
        # pertenecen a la intersección, si hay una casilla de observación y si la posición esta ocupada
        for x, y in self.road_cells:
            graph.add_node((x, y),pos=(x, y),intersection=(x, y) in self.intersection_cells,
                           observation_cell=(x, y) in self.casillas_observacion,traffic_light=None,
                           occupied=False)

        # Añadimos las aristas verticales
        for x, y in self.road_cells:

            if x in self.lane_directions:

                dx, dy = self.lane_directions[x]
                neighbor = (x + dx, y + dy)

                if neighbor in self.road_cells:

                    graph.add_edge(
                        (x, y),
                        neighbor,
                        weight=1
                    )

        # Añadimos las aristas horizontales
        for x, y in self.road_cells:

            if y in self.horizontal_directions:

                dx, dy = self.horizontal_directions[y]
                neighbor = (x + dx, y + dy)

                if neighbor in self.road_cells:

                    graph.add_edge(
                        (x, y),
                        neighbor,
                        weight=1
                    )

        return graph
    
    def _crear_casillas_observacion(self):
        """
        Crear las casillas de observación
        """

        # Se busca el borde interno de la intersección para todas las aproximaciones
        minimo_vertical = min(self.carriles_sur + self.carriles_norte)
        maximo_vertical = max(self.carriles_sur + self.carriles_norte)
        minimo_horizontal = min(self.carriles_este + self.carriles_oeste)
        maximo_horizontal = max(self.carriles_este + self.carriles_oeste)

        # Las casillas de observación se crean justo en la posición anterior al borde interno,
        # es decir, en el borde externo de la intersección
        return {
            *((x, minimo_horizontal - 1) for x in self.carriles_norte),
            *((x, maximo_horizontal + 1) for x in self.carriles_sur),
            *((minimo_vertical - 1, y) for y in self.carriles_este),
            *((maximo_vertical + 1, y) for y in self.carriles_oeste),
        }

    def _configurar_control(self):
        """
        Añadir a los atributos las casillas de observación
        """
        self.casillas_observacion = self._crear_casillas_observacion()

    def nueva_instancia(self):
        """
        Crear una nueva instancia del modelo con los mismos parámetros
        """
        return type(self)(size=self.size,
            numero_carriles=self.numero_carriles,
            movimientos_por_carril=self.movimientos_por_carril,
            nombre=self.nombre)

    def step(self):
        """
        Función step del modelo
        """
        # Es igual que la base pero se añade también el step del coordinador al principio del todo
        self.coordinador.step()
        super().step()

