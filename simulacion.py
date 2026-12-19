### Archivo donde se definen las funciones necesarias para simular los distintos modelos

import matplotlib.pyplot as plt
from agentes import generar_vehiculos_por_tick
import time
import random
import numpy as np


def paso_simulacion(model,ratio_aparicion,intentos_generacion_por_tick,visualizar,tick):
    """
    Simular un tick del modelo
    """
    # Generamos los nuevos vehículos en la simulación
    generar_vehiculos_por_tick(model,ratio_aparicion,intentos_generacion_por_tick,tick)
    # El modelo avanza un paso
    model.step()

    # Si la visualización está activa la actualizamos
    if visualizar:
        model.plot_graph()
        plt.pause(0.01)

    # Devolvemos si ha habido algun choque
    if model.hay_choque:
        return True

def cálculo_métricas(model,tiempo_ejecucion,mostrar_resultados=False):
    """
    Cálcular las métricas y mostrarlas si mostrar_resultados=True
    """
    # Calculamos cuantos agentes han finalizado el recorrido
    num_vehiculos_finalizados = model.contador_vehiculos
    # Cuantos no
    num_vehiculos_no_finalizados = len(model.agents)

    # Suma de los tiempos de paso de los finalizados y los no finalizados
    tiempo_total_finalizados = sum(model.tiempos_paso_finalizados)
    tiempo_total_no_finalizados = sum(model.tiempos_paso_no_finalizados)

    # Percentil 0.9 de tiempo de paso de los finalizados y los no finalizados
    tiempos_finalizados_ordenados = sorted(model.tiempos_paso_finalizados)
    top_10_tiempos_finalizados = tiempos_finalizados_ordenados[
        int(len(model.tiempos_paso_finalizados) * 0.9):
    ]

    tiempos_no_finalizados_ordenados = sorted(model.tiempos_paso_no_finalizados)
    top_10_tiempos_no_finalizados = tiempos_no_finalizados_ordenados[
        int(len(model.tiempos_paso_no_finalizados) * 0.9):
    ]

    # Número de choques (solo puede haber 1 como máximo)
    numero_choques = 1 if model.hay_choque else 0

    # Devolvemos todas las métricas:
    # Tiempos medios. media del percentil 0.9, numero de vehiculos finalizados,no finalizados y total
    # y numero de choques
    metricas = {
        "tiempo_medio_finalizados": (
            tiempo_total_finalizados / num_vehiculos_finalizados
            if num_vehiculos_finalizados
            else None
        ),
        "tiempo_medio_no_finalizados": (
            tiempo_total_no_finalizados / num_vehiculos_no_finalizados
            if num_vehiculos_no_finalizados
            else None
        ),
        "media_top_10_finalizados": (
            sum(top_10_tiempos_finalizados) / len(top_10_tiempos_finalizados)
            if top_10_tiempos_finalizados
            else None
        ),
        "media_top_10_no_finalizados": (
            sum(top_10_tiempos_no_finalizados) / len(top_10_tiempos_no_finalizados)
            if top_10_tiempos_no_finalizados
            else None
        ),
        "vehiculos_finalizados": num_vehiculos_finalizados,
        "vehiculos_no_finalizados": num_vehiculos_no_finalizados,
        "num_choques": numero_choques,
        "vehiculos_totales": num_vehiculos_finalizados + num_vehiculos_no_finalizados,
        "tiempo_ejecucion": tiempo_ejecucion,
        "mensajes_enviados": getattr(model, "contador_mensajes", 0),
    }

    # Imprimimos las métricas en pantalla si está activo mostrar_resultados
    if mostrar_resultados:
        print("=====")
        print("Modelo:", model.nombre)
        print("Tiempo medio en interseccion (Finalizados):", metricas["tiempo_medio_finalizados"])
        print("Tiempo medio en interseccion (No Finalizados):", metricas["tiempo_medio_no_finalizados"])
        print("Media del percentil 90% de espera de finalizados:", metricas["media_top_10_finalizados"])
        print("Media del percentil 90% de espera de no finalizados:", metricas["media_top_10_no_finalizados"])
        print("Numero de vehiculos que han cruzado:", num_vehiculos_finalizados)
        print("Numero de vehículos que aún estan cruzando:", num_vehiculos_no_finalizados)
        print("Ha habido choque:", model.hay_choque)
        print("Total de vehículos:", num_vehiculos_finalizados + num_vehiculos_no_finalizados)
        print("Tiempo de ejecución:", round(metricas["tiempo_ejecucion"],4), "segundos")
        print("Mensajes enviados", metricas["mensajes_enviados"])
    return metricas

def simulacion(model,ratio_aparicion,tiempo_simulacion,visualizar,
               intentos_generacion_por_tick,mostrar_resultados=True):
    """
    Simular `tiempo_simulacion` veces los pasos de un modelo
    """
    t_inicial = time.perf_counter()
    # Si la visualización está activa mostramos el plot inicial
    if visualizar:
        plt.ion()
        model.plot_graph()
        plt.pause(0.01)

    # Bucle que va haciendo paso_simulación y se corta si ha habido algún choque.
    # Si visualizar está activo paso_simulación va dibujando todos los estados
    for tick in range(tiempo_simulacion):
        model.hay_choque = paso_simulacion(model,ratio_aparicion,intentos_generacion_por_tick,visualizar,tick)
        if model.hay_choque:
            break
    # Si visualizar está activo mostramos el plot final
    if visualizar:
        plt.ioff()
        plt.show()

    # Añadimos al final de la simulación los tiempos de los que no han acabado de cruzar
    for agent in model.agents:
        model.tiempos_paso_no_finalizados.append(agent.tiempo_en_interseccion)
    tiempo_ejecucion = time.perf_counter()-t_inicial

    return cálculo_métricas(model,tiempo_ejecucion,mostrar_resultados)
    
def simulaciones_repetidas(modelo,n,ratio_aparicion,tiempo_simulacion,
                           intentos_generacion_por_tick,semilla=42,visualizar=False):
    """
    Realizar n simulaciones independientes y obtener las medias de sus métricas
    """
    resultados = []

    for indice_simulacion in range(n):

        random.seed(semilla + indice_simulacion)

        resultado = simulacion(modelo.nueva_instancia(),ratio_aparicion,tiempo_simulacion,
                               visualizar,intentos_generacion_por_tick,mostrar_resultados=False)
        resultados.append(resultado)

    etiquetas = {"tiempo_medio_finalizados": "Tiempo medio en interseccion (Finalizados)",
        "tiempo_medio_no_finalizados": "Tiempo medio en interseccion (No Finalizados)",
        "media_top_10_finalizados": "Media del percentil 90% de espera de finalizados",
        "media_top_10_no_finalizados": "Media del percentil 90% de espera de no finalizados",
        "vehiculos_finalizados": "Numero de vehiculos que han cruzado",
        "vehiculos_no_finalizados": "Numero de vehículos que aún estan cruzando",
        "num_choques": "Número de choques",
        "vehiculos_totales": "Total de vehículos",
        "tiempo_ejecucion": "Tiempo de ejecucion",
        "mensajes_enviados": "Mensajes enviados"}
    resumen = {}
    for metrica, etiqueta in etiquetas.items():
        valores = [resultado[metrica]for resultado in resultados if resultado[metrica] is not None]
        if valores:
            precision = 6 if metrica == "num_choques" else 2
            media = round(float(np.mean(valores)),precision)
            desviacion_tipica = round(float(np.std(valores)),2)
        else:
            media = None
            desviacion_tipica = None

        resumen[metrica] = {"media": media,"desviacion_tipica": desviacion_tipica}
        print(f"{etiqueta}: media={media}, "
            f"desviacion tipica={desviacion_tipica} ")
    return resumen

