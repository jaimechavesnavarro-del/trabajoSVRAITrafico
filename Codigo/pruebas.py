### Archivo para realizar simulaciones con distintos parametros.
# Se puede tanto realizar las simulaciones a las tablas de la memoria como personalizarlas 

from simulacion import simulacion,simulaciones_repetidas
from entorno import TrafficModelReactivo, TrafficModelSemaforos, TrafficModelComunicacion



# True en REPRODUCIR_METRICAS_MEMORIA permite obtener los resultados que aparecen en la memoria,
# con su misma configuración (Tarda bastante).
# False permite realizar distinto numero de simulaciones y personalizar la configuración
REPRODUCIR_METRICAS_MEMORIA = True # True, False

### Configuración general (Cambios aquí NO afectan a reproducir métricas memoria)
TIEMPO_SIMULACION = 300
NUMERO_SIMULACIONES = 1000
SEMILLA_INICIAL = 42
RATIO_APARICION = 0.5
NUMERO_CARRILES = 3
MODELO = "semaforos" # semaforos, reactivo, comunicacion
VISUALIZAR = True # True, False. Solo para simulaciones individuales (NUMERO_SIMULACIONES = 1)





# Hiperparametros de los modelos (Cambios aquí SÍ afectan a reproducir métricas memoria)
TIEMPO_VERDE_X_CARRILES = {
    1: 8,
    2: 10,
    3: 13
}

TIEMPO_SEGURIDAD_X_CARRILES = {
    1: 3,
    2: 5,
    3: 8
}

MAX_VEHICULOS_X_CARRILES = {
    1: 3,
    2: 6,
    3: 9
}

# Configuración de movimientos (No cambiar)
MOVIMIENTOS_X_CARRILES = {
    1: {
        "sur": (("derecha", "recto"),),
        "norte": (("derecha", "recto"),),
        "este": (("derecha", "recto"),),
        "oeste": (("derecha", "recto"),)
    },

    2: {
        "sur": (("derecha", "recto"), ("recto",)),
        "norte": (("derecha", "recto"), ("recto",)),
        "este": (("derecha", "recto"), ("recto",)),
        "oeste": (("derecha", "recto"), ("recto",))
    },

    3: {
        "sur": (("derecha", "recto"), ("recto",), ("izquierda",)),
        "norte": (("derecha", "recto"), ("recto",), ("izquierda",)),
        "este": (("derecha", "recto"), ("recto",), ("recto",)),
        "oeste": (("derecha", "recto"), ("recto",), ("recto",))
    }
}

# Funcion para simular con la configuracion indicada
def simular_modelo(nombre_modelo,numero_carriles,ratio_aparicion,tiempo_simulacion,
                   numero_simulaciones,semilla_inicial,visualizar):
    movimientos_por_carril = MOVIMIENTOS_X_CARRILES[numero_carriles]
    if nombre_modelo.strip().lower() == "semaforos":
        tiempo_verde = TIEMPO_VERDE_X_CARRILES[numero_carriles]
        tiempo_seguridad = TIEMPO_SEGURIDAD_X_CARRILES[numero_carriles]
        modelo = TrafficModelSemaforos(tiempo_verde=tiempo_verde,tiempo_seguridad=tiempo_seguridad,
                            numero_carriles=numero_carriles,movimientos_por_carril=movimientos_por_carril)

    elif nombre_modelo.strip().lower() == "reactivo":
        max_vehiculos_en_interseccion = MAX_VEHICULOS_X_CARRILES[numero_carriles]
        modelo = TrafficModelReactivo(max_vehiculos_interseccion=max_vehiculos_en_interseccion,numero_carriles=numero_carriles,
                                      movimientos_por_carril=movimientos_por_carril)
    elif nombre_modelo.strip().lower() == "comunicacion":
        modelo = TrafficModelComunicacion(numero_carriles=numero_carriles,movimientos_por_carril=movimientos_por_carril)
    else:
        print("Introduzca un nombre de modelo valido (semaforos,reactivo,comunicacion).")
        print("Ha introducido",nombre_modelo)
        return None
    if numero_simulaciones == 1:
        return simulacion(modelo,ratio_aparicion,tiempo_simulacion,visualizar,numero_carriles)
    return simulaciones_repetidas(modelo,numero_simulaciones,ratio_aparicion,tiempo_simulacion,
                                  numero_carriles,semilla_inicial)

def main()  :      
    if REPRODUCIR_METRICAS_MEMORIA:
        ratios = [0.2,0.3,0.4,0.5]
        modelos = ["semaforos","reactivo","comunicacion"]
        carriles = [1,2,3]
        for carril in carriles:
            print("Número carriles:",carril)
            for modelo in modelos:
                print("Modelo tipo:",modelo)
                for ratio in ratios:
                    print("Ratio aparicion:",ratio)
                    simular_modelo(modelo,carril,ratio,300,1000,42,False)
                    print("-----")
                if carril == 3:
                    simular_modelo(modelo,carril,0.6,300,1000,42,False)   
                print("=====")
            print("*****")
            print("*****")
    else:
        simular_modelo(MODELO,NUMERO_CARRILES,RATIO_APARICION,TIEMPO_SIMULACION,NUMERO_SIMULACIONES,
                    SEMILLA_INICIAL,VISUALIZAR)

main()