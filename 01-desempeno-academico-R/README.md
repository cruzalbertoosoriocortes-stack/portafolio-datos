# Tablero de desempeño académico y alerta temprana

**Herramienta:** R (dplyr, tidyr, ggplot2)

## Problema
En un grupo en línea de 40 estudiantes es difícil detectar a tiempo quién está dejando de entregar o bajando su desempeño. Cuando se nota, suele ser tarde para recuperarlo.

## Solución
Un script en R que lee las calificaciones por actividad y, para cada estudiante, calcula:

- Promedio (las actividades no entregadas cuentan como 0)
- Número de entregas faltantes
- Tendencia: cuántos puntos sube o baja por actividad (regresión lineal)
- Nivel de riesgo (**alto**, **medio** o **sin riesgo**) y la acción de seguimiento sugerida

| Nivel | Criterio |
|---|---|
| Riesgo alto | Promedio < 6 o 4 o más entregas faltantes |
| Riesgo medio | Promedio < 7.5, 2 o más faltantes, o tendencia ≤ −0.25 puntos por actividad |
| Sin riesgo | Todo lo demás |

## Resultados (con datos de prueba anónimos)
De 40 estudiantes se identificaron **5 en riesgo alto** y **6 en riesgo medio**.

| Gráfica | Para qué sirve |
|---|---|
| `resultados/01_promedio_por_actividad.png` | Ver qué actividades bajan el promedio del grupo o tienen menos entregas |
| `resultados/02_mapa_calor.png` | Ver de un vistazo, por estudiante, dónde dejó de entregar o bajó |
| `resultados/03_alerta_temprana.png` | Ubicar a cada estudiante por su promedio y su tendencia |
| `resultados/reporte_riesgo.csv` | Lista ordenada por riesgo, con la acción sugerida |

![Alerta temprana](resultados/03_alerta_temprana.png)

## Cómo usarlo
1. Instala R y los paquetes: `install.packages(c("dplyr", "tidyr", "ggplot2", "readr"))`
2. Coloca tus datos en `datos/calificaciones.csv` con las columnas `id, actividad, calificacion` (vacío = no entregó).
3. Ejecuta: `Rscript analisis_desempeno.R`

Si no existe el archivo, el script genera datos de prueba para que puedas ver cómo funciona.
