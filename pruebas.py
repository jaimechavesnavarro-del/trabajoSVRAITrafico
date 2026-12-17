from simulacion import simulacion,simulaciones_repetidas
from entorno import TrafficModelReactivo, TrafficModelSemaforos, TrafficModelComunicacion
import time

### Configuración general
RATIO_APARICION = 0.45
TIEMPO_SIMULACION = 300
VISUALIZAR = True

### Modelo 1 (Un carril. No se puede girar a la izq)
tiempo_verde_1 = 8
tiempo_seguridad_1 = 3
intentos_generacion_por_tick_1 = 1
movimientos_por_carril_1  = {"sur":(("derecha","recto"),),
                             "norte":(("derecha","recto"),),
                             "este":(("derecha","recto"),),
                             "oeste":(("derecha","recto"),)}
numero_carriles_1 = 1
model_1 = TrafficModelSemaforos(tiempo_verde_1,tiempo_seguridad_1,
                       numero_carriles=numero_carriles_1,movimientos_por_carril=movimientos_por_carril_1,
                       nombre="Modelo 1 carril")

### Modelo 2 (Dos carriles, no se puede girar a la izquierda, solo se gira a la derecha
# desde el de la derecha)
tiempo_verde_2 = 8
tiempo_seguridad_2 = 5
intentos_generacion_por_tick_2 = 2
movimientos_por_carril_2  = {"sur":(("derecha","recto"),("recto",)),
                             "norte":(("derecha","recto"),("recto",)),
                             "este":(("derecha","recto"),("recto",)),
                             "oeste":(("derecha","recto"),("recto",))}
numero_carriles_2 = 2
model_2 = TrafficModelSemaforos(tiempo_verde_2,tiempo_seguridad_2,
                       numero_carriles=numero_carriles_2,movimientos_por_carril=movimientos_por_carril_2,
                       nombre="Modelo 2 carriles")

# ### Modelo 3 (Tres carriles, solo se gira a la derecha
# desde el de la derecha y el carril izquierdo es únicamente para girar a la izquierda)
tiempo_verde_3 = 8
tiempo_seguridad_3 = 7
intentos_generacion_por_tick_3 = 3
movimientos_por_carril_3 = {"sur":   (("derecha", "recto"), ("recto",),("izquierda",)),
                            "norte": (("derecha", "recto"), ("recto",),("izquierda",)),
                            "este":  (("derecha", "recto"), ("recto",),("recto",)),
                            "oeste": (("derecha", "recto"), ("recto",),("recto",))}
numero_carriles_3 = 3
model_3 = TrafficModelSemaforos(tiempo_verde_3,tiempo_seguridad_3,
                       numero_carriles=numero_carriles_3,movimientos_por_carril=movimientos_por_carril_3,
                       nombre="Modelo 3 carriles")


def pruebas_tiempo_verde(numero_carriles,tiempo_seguridad,movimientos_por_carril,tiempos_a_probar,
                         num_repeticiones,ratio_aparicion,tiempo_simulacion):
    """
    Probar diferentes configuraciones de tiempo en verde para encontrar el mejor para ese número de carriles
    """
    for t_verde in tiempos_a_probar:
        modelo = TrafficModelSemaforos(t_verde,tiempo_seguridad=tiempo_seguridad,
                        numero_carriles=numero_carriles,movimientos_por_carril=movimientos_por_carril,
                        nombre=f"Modelo {t_verde}")
        print(modelo.nombre)
        simulaciones_repetidas(modelo,num_repeticiones,ratio_aparicion,tiempo_simulacion,numero_carriles)

def pruebas_max_vehiculos_en_interseccion(numero_carriles,movimientos_por_carril,
                                          max_vehiculos_a_probar,num_repeticiones,ratio_aparicion,
                                          tiempo_simulacion):
    """
    Probar diferentes configuraciones de max_vehiculos_en_intersección para encontrar el mejor
    para ese número de carriles
    """
    for max_vehiculos in max_vehiculos_a_probar:
        modelo = TrafficModelReactivo(max_vehiculos,numero_carriles=numero_carriles,movimientos_por_carril=movimientos_por_carril,
                        nombre=f"Modelo {max_vehiculos}")
        print(modelo.nombre)
        simulaciones_repetidas(modelo,num_repeticiones,ratio_aparicion,tiempo_simulacion,numero_carriles)

# modeloC = TrafficModelComunicacion(size=22,numero_carriles=3,movimientos_por_carril=movimientos_por_carril_3,max_vehiculos_interseccion=5)
modeloR = TrafficModelReactivo(size=22,numero_carriles=3,movimientos_por_carril=movimientos_por_carril_3,max_vehiculos_interseccion=10)
inicio = time.time()
# simulaciones_repetidas(modeloC,1000,RATIO_APARICION,TIEMPO_SIMULACION,3)
print("----")
simulaciones_repetidas(modeloR,1000,RATIO_APARICION,TIEMPO_SIMULACION,3)
print("Tiempo: ", {time.time()-inicio})
