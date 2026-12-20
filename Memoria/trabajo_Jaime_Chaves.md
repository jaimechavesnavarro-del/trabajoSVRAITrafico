<div class="cover">
  <h1 class="cover-title">Gestión de intersecciones<br>mediante agentes inteligentes</h1>
  <div class="cover-rule"></div>
  <p class="cover-course-label">Proyecto para la asignatura de</p>
  <p class="cover-course">Síntesis, Verificación y Razonamiento<br>de Agentes Inteligentes</p>
  <p class="cover-author">Jaime Chaves Navarro</p>
</div>

## Introducción
El objetivo de este trabajo es analizar y comparar tres estrategias de gestión de tráfico en una intersección: semáforos convencionales, vehículos que toman decisiones reactivas y vehículos que se comunican con un coordinador central, que es el encargado de gestionar el tráfico. Para cada una de estas estrategias se utilizará un modelo distinto, sin embargo, en todos los casos los vehículos son agentes inteligentes, aunque con distintos sensores y actuadores. Para comparar las estrategias se ha desarrollado una simulación discreta (temporal y espacialmente) donde se representa el cruce mediante un grafo dirigido. Se han realizado pruebas con distinto número de carriles y densidades de tráfico.

La cuestión principal será determinar que estrategia tiene mejores resultados modificando las condiciones del tráfico y el tipo de intersección.

Antes de empezar es importante destacar que durante el trabajo se llamará "intersección" a el cruce entre todos los sentidos y "modelo" al conjunto de todos los carriles.

El flujo de la simulación es el siguiente: en cada paso de la simulación se comprueba si aparece un nuevo vehículo en el modelo, la probabilidad de esto viene determinada por el hiperparámetro `ratio_aparicion` y se hará una comprobación por cada carril de la intersección, de forma que más carriles supongan más tráfico. Posteriormente, los agentes analizan su entorno y si lo consideran avanzan un paso en su ruta.

El entorno en los tres modelos es estocástico (ya que la probabilidad de aparición de un vehículo es aleatoria), secuencial (la posición de los agentes varía según sus movimientos), estático (los agentes deliberan de forma instantánea, por lo que no puede cambiar la situación mientras lo hacen) y multiagente.

El entorno tiene observabilidad parcial, ya que los agentes solo tienen acceso a cierta información del entorno, que dependerá del tipo de agente que sea y se explicará en cada modelo.

La arquitectura de los agentes es híbrida en los tres modelos y se ampliará en la sección correspondiente

Durante este trabajo solo se estudian intersecciones con uno,dos o tres carriles y siempre con las mismas configuraciones de giros por carril:
- 1 carril: Se puede seguir recto o girar a la derecha
- 2 carriles: Por el carril derecho se puede girar a la derecha o seguir recto y por el izquierdo solo seguir recto
- 3 carriles: Por el carril derecho se puede girar a la derecha o seguir recto y por el central solo seguir recto. El carril izquierdo varía, en las direcciones verticales solo se puede girar a la izquierda
y en las horizontales solo seguir recto. 

Las métricas se ampliarán en la sección de simulación pero el objetivo de cada agente siempre será intentar ir desde su posición inicial hasta un destino fijado en el menor tiempo posible.   

## Modelo con semáforos
Los vehículos son agentes inteligentes capaces de percibir:
- Su posición actual.
- Semáforos en la casilla de delante.
- Otros vehículos en la casilla de delante si tienen la misma dirección del agente.

Las acciones que puede realizar son:
- Avanzar un paso en su ruta
- Quedarse quieto

Como se ha comentado la arquitecura es híbrida y tiene dos capas: 
- Una de navegación (deliberativa), que crea la ruta al inicio y en cada paso de la simulación propone el siguiente movimiento para completar esa ruta. 
- Una de seguridad (reactiva), que comprueba si el movimiento propuesto es seguro. Para que el movimiento sea seguro deben cumplirse dos condiciones a la vez: La primera es que no atraviese un semáforo en rojo, mientras que la segunda es que no haya otro vehículo delante y que lleve la misma dirección que él. Esta capa tiene prioridad sobre la de navegación, el paso no se da si no se considera seguro.

Que la capa de seguridad solo detecte coches que se mueven en su misma dirección pretende simular que el agente detecta otros vehículos que se avanzan por su carril y frena si estos se paran, mientras que no es capaz de detectar vehículos que se cruzan perperdicularmente en su trayectoria.

En cuanto al modelo en sí. Cada carril tiene un semáforo asociado y estos van cambiando de color por grupos, intercalando entre medias un tiempo (`tiempo_seguridad`) donde todos los semáforos están en rojo para esperar a que la intersección se vacíe antes de dar paso a los siguientes. El `tiempo_seguridad` ha sido elegido como el mínimo tiempo en el que 3.000 simulaciones (de 300 ticks) han provocado 0 choques. El tiempo que están en verde los semáforos (`tiempo_verde`) se ha elegido haciendo un barrido en 1.000 simulaciones (de 300 ticks con un `ratio_aparicion` de 0.3) y fijando `tiempo_seguridad` al obtenido anteriormente. El criterio de elección ha sido maximizar el número de vehículos que han finalizado su recorrido, minimizando el tiempo medio para realizarlo y el tiempo medio de los que no han finalizado.

Los resultados obtenidos son:
|        | 1 carril | 2 carriles | 3 carriles |
|--------|------|--------|------|
| tiempo_verde    | 8   |10 | 13 |
| tiempo_seguridad   | 3  | 5  | 8 |

Arquitecura de un paso del agente:
```mermaid
flowchart TD
    A["PERCEPCIONES<br/>"]
    B["CAPA DE NAVEGACIÓN<br/>Propone el paso"]
    C["CAPA DE SEGURIDAD<br/>Comprobar paso"]
    D["SE MUEVE"]
    E["NO SE MUEVE"]

    A --> B
    B --> C
    C -->|Seguro| D
    C -->|No seguro| E

    style A fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style B fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style C fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style D fill:#d9ead3,stroke:#6a9c59,color:#1a1a1a
    style E fill:#f4cccc,stroke:#b45f5f,color:#1a1a1a
```
## Modelo Reactivo
Aunque a este modelo y a sus agentes se les llame reactivos, realmente también tienen una capa deliberativa. Este abuso de notación se debe a que lo que controla el tráfico es exclusivamente la capa reactiva de los agentes.

Los vehículos son agentes inteligentes capaces de percibir:
- Otros vehículos que se encuentren en la posición a la que se quieren desplazar.
- Dónde comienza la intersección.
- Cuántos vehículos hay cruzando en ese momento cuando el agente esté en el borde de la intersección.

Las acciones que puede realizar son:
- Avanzar un paso en su ruta.
- Quedarse quieto.

La arquitectura es híbrida y tiene dos capas que pueden actuar hasta dos veces en la misma iteración:

- Una capa de navegación (deliberativa), que crea la ruta al inicio y propone el siguiente movimiento en cada paso de la simulación. 
- Una capa de seguridad (reactiva), que comprueba si el paso propuesto es seguro. Para que el movimiento no sea considerado seguro debe cumplirse una de las siguientes condiciones: La primera es que haya un vehículo en la posición que quiere alcanzar el agente. La segunda es que la intersección esté demasiado llena, aunque esto solo se comprueba si el agente está al borde de la misma. Esta capa tiene prioridad sobre la de navegación, el paso no se da si no se considera seguro

El criterio de si la intersección está llena se controla con el hiperparámetro (`max_vehiculos_en_interseccion`) y evita que la intersección se colapse por tener demasiados vehículos. Para encontrar el mejor valor se ha realizado un barrido sobre 1.000 simulaciones (de 300 ticks con `ratio_aparicion` 0.3) optimizando las mismas métricas que en el caso de los semáforos.
Los resultados obtenidos son:
|        | 1 carril | 2 carriles | 3 carriles |
|--------|------|--------|------|
| max_vehiculos_en_interseccion    | 3  |6 | 9 |

El parámetro es común para todos los agentes del modelo ya que es una medida impuesta según el tipo de intersección.

A pesar de esto, hay ocasiones donde la intersección se bloquea porque hay 4 coches que no se dejan pasar entre sí, como se puede ver en la imagen

<div align="center">
  <img src="../Imagenes/interseccion_bloqueada.png"
       alt="Intersección bloqueada con posibilidad de desbloquarse"
       style="max-width:100%;">
  <p><strong>Figura 1. Intersección bloqueada con posibilidad de desbloqueo.</strong></p>
</div>

Los coches de interés están marcados con puntos rojos. El coche verde quiere ir hacia el este, el amarillo hacia el sur, el azul hacia el oeste y el morado hacia el norte, por lo que cada uno bloquea a otro. Sin embargo, el verde podría cambiarse de carril para evitar el bloqueo y después seguir su ruta, lo que dejaría vía libre al resto.

Para evitar estos bloqueos artificiales, el agente realiza una comprobación extra. Si lleva suficiente tiempo sin avanzar, y solo si está dentro de la intersección, la capa de navegación recalcula una nueva ruta teniendo en cuenta las casillas bloqueadas en la intersección. Si la encuentra, la capa de seguridad comprueba que el siguiente paso sea seguro y si es así el agente se mueve. El hecho de tener que esperar un poco antes de recalcular la ruta provoca que tarde más en salir del bloqueo, pero evita que cambie constantemente su ruta por coches que se crucen en su camino momentáneamente, lo que da más estabilidad al movimiento de los agentes.

Arquitecura de un paso del agente:
```mermaid
flowchart TD
    A["PERCEPCIONES"]
    B["CAPA DE NAVEGACIÓN<br/>Propone el paso"]
    C["CAPA DE SEGURIDAD<br/>Bloquea el paso"]
    D["SE MUEVE"]
    E["CAPA DE SEGURIDAD<br/>Comprobar bloqueo"]
    F["NO SE MUEVE"]
    G["CAPA DE NAVEGACIÓN<br/>Recalcula la ruta"]
    H["CAPA DE SEGURIDAD<br/>Comprobar el paso"]
    I["SE MUEVE"]
    J["NO SE MUEVE"]

    A --> B
    B --> C
    C -->|Paso permitido| D
    C -->|Paso bloqueado| E

    E -->|Bloqueo momentaneo| F
    E -->|Bloqueo persistente| G

    G --> H
    H -->|Seguro| I
    H -->|No seguro| J

    style A fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style B fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style C fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style D fill:#d9ead3,stroke:#6a9c59,color:#1a1a1a
    style E fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style F fill:#f4cccc,stroke:#b45f5f,color:#1a1a1a
    style G fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style H fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style I fill:#d9ead3,stroke:#6a9c59,color:#1a1a1a
    style J fill:#f4cccc,stroke:#b45f5f,color:#1a1a1a
```


## Modelo con comunicación
Los vehículos son agentes inteligentes capaces de percibir:
- Otros vehículos que se encuentren en la posición a la que se quieren desplazar.
- Donde comienza la intersección.

Las acciones que pueden realizar son:
- Avanzar un paso en su ruta.
- Quedarse quietos.
- Enviar mensajes y recibir mensajes de un coordinador central.

El agente tiene una arquitectura híbrida con tres capas:
- Una capa de navegación (deliberativa), idéntica a la del modelo reactivo
- Una capa de seguridad (reactiva), casi idéntica a la del modelo reactivo. La única diferencia es que al llegar al borde de la intersección no comprueba si la intersección está  llena sino que espera a tener permiso de paso, que se lo debe otorgar el coordinador
- Una capa de comunicación (social), se encarga de la comunicación con el coordinador de la intersección, recibe órdenes del mismo y le envía mensajes indicando posición, ruta, cuándo ha entrado en el modelo y cuándo sale.

Al igual que los agentes reactivos si el agente considera que lleva un tiempo bloqueado recalcula una nueva ruta y la ejecuta.

Para la comunicación entre los vehículos y el coordinador se usa una estructura fija de mensajes que deben contener el emisor y el receptor del mensaje, el tipo de mensaje para que el receptor pueda clasificarlo, el contenido del mensaje y el tick de la simulación en el que se ha enviado el mensaje. Todos los mensajes que los agentes vehículos envían al coordinador son informativos mientras que los que van del coordinador a los vehículos son siempre ejecutivas.

El coordinador puede dar dos órdenes a los vehículos, "Dar paso" y "Quitar paso". "Dar paso" permite al agente cruzar la intersección mientras que "Quitar paso" se lo prohibe. Por defecto, el agente empieza con el paso prohibido y espera al borde de la intersección hasta que recibe la orden de cruzar. 

Por su parte, los vehículos pueden informar de distintas cosas al coordinador, según el tipo de mensaje que le envíen:
- "ruta" para indicar la ruta que van a seguir. Se envía una nueva ruta cada vez que el agente avanza o replanifica su ruta.
- "posicion" para indicar la posición actual del agente. Se envía una nueva posición cada vez que el agente avanza.
- "entrada en red" para indicar que ha entrado en la simulación.
- "finalizado" para indicar que sale de la simulación.

El coordinador solo guarda en su memoria el último mensaje de cada tipo enviado por cada vehículo, ya que las posiciones y rutas antiguas quedan obsoletas con las nuevas.

El criterio del coordinador para dar paso es el siguiente: En cada paso de la simulación, comprueba los agentes que no tienen paso permitido, y estén esperando en el borde de la intersección, y los ordena por cuanto tiempo llevan circulando en la simulación, colocando primero los que lleven más tiempo. Comprueba si se produciría una colisión si deja pasar al primer agente con los vehículos que están cruzando ese momento por la intersección y si no es así le deja pasar. Si las rutas no fueran compatibles prueba con el siguiente vehículo. Este proceso se repite hasta que comprueba que hay 3 agentes esperando sin rutas compatibles. El objetivo es que si hay varios vehículos esperando se le de prioridad al que lleve más tiempo, pero a la vez si ese no puede pasar en ese momento se le permita el paso a otros. 

Flujo del coordinador central en cada tick:
```mermaid
flowchart LR
    E["Comenzar tick"]
    E --> F["Obtener rutas de vehículos<br/>dentro de la intersección"]
    F --> G["Buscar al vehículo más antiguo<br/>que espera permiso"]
    G --> H{"¿Hay alguien<br/>esperando?"}
    H -->|No| N["Terminar tick"]
    H -->|Sí| I["Comparar su ruta con las rutas<br/>ocupadas o ya autorizadas"]
    I --> J{"¿Son<br/>compatibles?"}
    J -->|Sí| K["Enviar «Dar paso»<br/>y reservar su ruta"]
    K --> G
    J -->|No| L["Contar intento<br/>incompatible"]
    L --> M{"¿Se han rechazado<br/>3 candidatos?"}
    M -->|No| G
    M -->|Sí| N



    style E fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style F fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style G fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style H fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style I fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style J fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style K fill:#d9ead3,stroke:#6a9c59,color:#1a1a1a
    style L fill:#f4cccc,stroke:#b45f5f,color:#1a1a1a
    style M fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style N fill:#d9ead3,stroke:#6a9c59,color:#1a1a1a

```

La forma de ver si dos rutas son compatibles es comparar las rutas de ambos vehículos, elemento a elemento. Si coincide alguno en la misma posición no son compatibles. En principio debería funcionar ya que en cada turno los agentes avanzan lo mismo en sus respectivas rutas si no han sido bloqueado antes. El problema es que en la simulación no avanzan los coches todos a la vez sino que tienen un orden dentro de la iteración. Por tanto, puede ser que un coche no pueda avanzar porque el vehículo que está delante todavía no haya realizado su turno en la iteración, por lo que el primer agente vea la siguiente casilla como ocupada aunque posteriormente en el turno se libere. Esto pasa aunque las rutas de ambos agentes sean compatibles. 

Para intentar mitigar esto se ha decidido no barajar los agentes en cada paso de la simulación, de forma que los agentes que entraron primero se muevan primero y dejen el espacio libre a los de detrás. Como esto provocaría una ventaja respecto a los otros dos modelos se ha decidido no barajar los agentes tampoco en los modelos reactivo y con semáforos. 
Esto sólo soluciona algunos de los casos, ya que con dos vehículos que vienen de carriles distintos puede ser que el que esté delante haya entrado más tarde en la simulación. Sin embargo, parece ser suficiente para que, aunque haya algunos bloqueos entre vehículos en la intersección, no colapse completamente. 

Esto trae un nuevo problema: parte de la ventaja de la comunicación es que el coordinador puede decidir a quien darle permiso de paso primero, priorizando a los que llevan más tiempo. Al no barajar los agentes en cada paso de la simulación, el modelo reactivo sin coordinador también se comporta así de forma artificial, por lo que la comunicación pierde parte de su ventaja respecto a la no comunicación.

Aún así, como veremos en el apartado de simulaciones, el modelo de comunicación permite un mayor flujo de coches y menos tiempos de espera, debido a que no se limita a bloquear el paso por el número de vehículos en la intersección sino por la compatibilidad de la ruta.

Arquitecura de un paso del agente:
```mermaid
flowchart TD
    A["PERCEPCIONES"]
    B["CAPA DE NAVEGACIÓN<br/>Propone el paso"]
    C["CAPA DE SEGURIDAD<br/>Bloquea el paso"]
    D["SE MUEVE"]
    E["Comprobar bloqueo"]
    F["NO SE MUEVE"]
    G["CAPA DE NAVEGACIÓN<br/>Recalcula la ruta"]
    H["CAPA DE SEGURIDAD<br/>Comprobar el paso"]
    I["SE MUEVE"]
    J["NO SE MUEVE"]
    K["CAPA DE COMUNICACIÓN<br/> Informa nueva posición"]
    L["CAPA DE COMUNICACIÓN<br/> Informa nueva ruta"]

    A --> B
    B --> C
    C -->|Paso permitido| D
    C -->|Paso bloqueado| E

    E -->|Bloqueo momentáneo| F
    E -->|Bloquo persistente| G

    G --> H
    H -->|Seguro| I
    H -->|No seguro| J

    D --> K
    I --> K
    G --> L

    style A fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style B fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style C fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style D fill:#c9d2dc,stroke:#718096,color:#1a1a1a
    style E fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style F fill:#f4cccc,stroke:#b45f5f,color:#1a1a1a
    style G fill:#e8f1fb,stroke:#4a78a8,color:#1a1a1a
    style H fill:#fff2cc,stroke:#c49a28,color:#1a1a1a
    style I fill:#d9ead3,stroke:#6a9c59,color:#1a1a1a
    style J fill:#f4cccc,stroke:#b45f5f,color:#1a1a1a
    style K fill:#d9c2f0,stroke:#7030a0,color:#1a1a1a
    style L fill:#d9c2f0,stroke:#7030a0,color:#1a1a1a


``` 

## Simulaciones
Se han realizado simulaciones para comparar los tres modelos y en todas ellas se han medido: tiempo de cruce, tiempo de los que no han cruzado todavía, media del percentil 0.9 de ambos tiempos, número de vehículos que han cruzado y que todavía están cruzando, número de choques, mensajes enviados y tiempos de ejecución. Además, en el caso del modelo con comunicación se medirá el número de mensajes total de la red. 

Se han realizado 1.000 simulaciones (de 300 ticks) iniciando la semilla igual para todos los modelos y se medirá tanto la media, como la desviación típica. Se harán pruebas con distintas densidades de tráfico (modificando el `ratio_aparicion`), ya que distintos modelos pueden ser mejores según la misma. En estas gráficas solo se mostrarán el número de vehículos que han cruzado y sus tiempos medios. Todas las métricas se pueden encontrar en la carpeta `resultados_simulaciones` del proyecto en `metricas_1_carril.md`, `metricas_2_carriles.md` y `metricas_3_carriles.md`.


**Simulaciones para 1 carril**
| Modelo | Ratio 0.2 | Ratio 0.3 | Ratio 0.4 | Ratio 0.5 |
|---|---:|---:|---:|---:|
| Semáforos | 55.09 / 25.47 | 82.74 / 25.66 | 109.95 / 25.78 | 136.96 / 25.89 |
| Reactivo | 55.81 / 20.53 | 84.03 / 20.54 | 111.84 / 20.56 | 139.65 / 20.58 |
| Comunicación | 55.81 / 20.53 | 84.03 / 20.54 | 111.84 / 20.56 | 139.65 / 20.58 |

> **Nota:** Cada celda muestra vehículos finalizados / tiempo medio de finalización.

Por lo que se ha comentado del orden de los vehículos, el modelo reactivo y con comunicación se comportan prácticamente igual (en las métricas de la tabla, exactamente igual). Mostrando ambos una mejora tanto en el número de vehículos que cruzan como especialmente en el tiempo medio de cruce respecto al modelo con semáforos. Esta mejora aumenta conforme aumenta la densidad del tráfico.

**Simulaciones para 2 carriles**
| Modelo | Ratio 0.2 | Ratio 0.3 | Ratio 0.4 | Ratio 0.5 |
|---|---:|---:|---:|---:|
| Semáforos | 108.93 / 27.51 | 163.42 / 27.67 | 217.56 / 27.89 | 270.67 / 28.08 |
| Reactivo | 111.35 / 20.37 | 167.67 / 20.44 | 223.67 / 20.54 | 278.77 / 20.68 |
| Comunicación | 111.35 / 20.37 | 167.66 / 20.45 | 223.67 / 20.53 | 278.83 / 20.64 |

> **Nota:** Cada celda muestra vehículos finalizados / tiempo medio de finalización.

De nuevo el modelo de comunicación y el reactivo se comportan muy similar, aunque con densidades altas (0.4 y 0.5) el modelo de comunicación parece que permite más tráfico y menos tiempos de espera, aunque la diferencia es prácticamente 0, más aún teniendo en cuenta que la desviación típica del número de vehículos que han cruzado con ratio de 0.5 es de 11 tanto en un modelo como en otro, por lo que la diferencia no es significativa. 
Al igual que antes, ambos modelos tienen mejores métricas que el modelo con semáforos, más diferenciadas que antes y más diferenciadas (de nuevo) conforme aumenta la densidad del tráfico.

**Simulaciones para 3 carriles**
| Modelo | Ratio 0.2 | Ratio 0.3 | Ratio 0.4 | Ratio 0.5 | Ratio 0.6 |
|---|---:|---:|---:|---:|---:|
| Semáforos | 155.83 / 50.68 | 231.94 / 52.92 | 292.68 / 58.94 | 322.70 / 62.30 | — |
| Reactivo | 167.11 / 20.62 | 250.77 / 20.92 | 333.29 / 21.86 | 390.64 / 30.82 | 397.15 / 49.60 |
| Comunicación | 167.12 / 20.59 | 250.86 / 20.79 | 334.37 / 21.07 | 417.46 / 21.51 | 497.75 / 22.48 |

> **Nota:** Cada celda muestra vehículos finalizados / tiempo medio de finalización.
>
> No se ha realizado la simulación para ratio 0.6 con el modelo de semáforos.

Aquí es donde se ve la diferencia entre el modelo reactivo y el de comunicación. Con densidades de tráfico de  0.2 a 0.4 vuelve a ser como con dos carriles, casi nula, pero a partir de 0.5 hay una gran diferencia.
Con densidades bajas, el tiempo medio de cruce crece lentamente en el modelo reactivo (20.62->20.92->21.86), sin embargo, a partir de densidad de 0.5 se dispara hasta los 30.82 y los 49.60. Por el contrario, el número de vehículos que pasa reduce su crecimiento conforme aumenta la densidad. Parece, por tanto, que este modelo tiene un número máximo de vehículos que puede soportar antes de empezar a colapsar. Mientras tanto, el modelo de comunicación mantiene en densidades altas unos tiempos de paso creciendo ligeramente y el número de vehículos que finalizan no se estanca. Por otra parte, el modelo con semáforos sigue teniendo peores métricas.

**Nota**: Para reproducir estos resultados se puede usar el archivo pruebas.py que se encuentra en el repositorio del proyecto con los valores por defecto. Enlace al repositorio con el código: https://github.com/jaimechavesnavarro-del/trabajoSVRAITrafico.git

## Discusión
En las simulaciones se han obtenido resultados que indican que las estrategias que delegan el control en los agentes, en lugar de en semáforos, producen un mayor flujo de tráfico y menores tiempos de espera en todos los escenarios, por lo que son una buena alterantiva al método tradicional. Además, esta diferencia se va haciendo cada vez más grande conforme aumenta la complejidad de la intersección y la densidad del tráfico.
Por otra parte, la diferencia entre los agentes con comunicación y los reactivos solo es relevante en el modelo con tres carriles y con densidades de tráfico altas. Por tanto, para intersecciones con menos de tres carriles la mejor opción parece ser la de agentes reactivos, ya que consiguen los mismos resultados con un modelo más sencillo (no necesitan un coordinador central) y sin necesidad de crear una red de comunicación. Para las intersecciones de tres carriles habría que estudiar en cada caso si el aumento del flujo de tráfico merece la pena a cambio de un mayor coste en complejidad, lo que depende en gran medida del tráfico que se espera que soporte la intersección

Sin embargo, cabe destacar que en los modelos se han realizado algunas simplificaciones que pueden afectar a los resultados obtenidos. Como se ha comentado, no se ha simulado una red de comunicación, por lo que los mensajes llegan de forma inmediata del emisor al receptor, no hay posibilidades de pérdidas de mensajes, ni de que un agente falsee su identidad, etc. Esto provoca que la comunicación sea 100% eficiente y seguramente el modelo de comunicación tenga métricas bastante optimistas. Por ejemplo, añadir un retraso de 1 tick al envío de información provocaría que desde que el coordinador da la orden de pasar al agente, hasta que este pase se pierda un tick.

Por otra parte, en los modelos no hay aceleración de ningún tipo, por lo que para los agentes es lo mismo intercalar parar un tick y avanzar otro tres veces, que estar parado tres y avanzar otros tres. En la vida real es más eficiente lo segundo, ya que permite alcanzar mayor velocidad al no tener que frenar y acelerar constantemente. Esto provoca que los modelos más "caoticos", el reactivo y el de comunicación, donde los agentes deben estar parando constantemente para evitar chocar en la intersección, sean optimistas, respecto a como se comportarían en la realidad.

Por último, los tiempos de los semáforos de verde y de seguridad no son realistas. Aunque se han intentado optimizar, para 3 carriles el semáforo está en verde 13 ticks y en modo seguridad 8 ticks, más de la mitad que el tiempo que está en verde. En la realidad los semáforos suelen estar en verde unos 30 segundos, con un tiempo donde están todos en rojos de unos 2/3 segundos, es decir, un 10% del total y no un 60%.

Por todo esto, sería interesante realizar modelos más complejos que tengan en cuenta estas limitaciones y comprobar si las métricas obtenidas en este trabajo se mantienen en entornos más realistas.