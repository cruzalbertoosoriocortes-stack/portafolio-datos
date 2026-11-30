# Pronóstico de demanda con series de tiempo

**Herramienta:** R (forecast, ggplot2, dplyr)

## Problema
Planear producción, compras e inventario "a ojo" con el promedio de meses anteriores provoca faltantes en temporada alta y exceso de inventario en temporada baja.

## Solución
Un script que toma la demanda mensual histórica y:

1. Separa los **últimos 12 meses** para validar los modelos con datos que no vieron.
2. Compara tres modelos:
   - **Ingenuo estacional**: repite lo que pasó el mismo mes del año anterior. Sirve de referencia.
   - **Suavizamiento exponencial (ETS)**
   - **ARIMA**
3. Elige el modelo con menor error porcentual (**MAPE**) y pronostica los **próximos 12 meses**, con intervalos de confianza del 80 % y 95 %.
4. Calcula el **índice estacional** de cada mes para programar producción, personal e inventario de seguridad.

## Resultados (con datos de prueba: 70 meses)
| Modelo | MAPE | RMSE (unidades) |
|---|---|---|
| ARIMA | 2.1 % | 49 |
| Suavizamiento exponencial (ETS) | 2.4 % | 57 |
| Ingenuo estacional | 5.5 % | 114 |

ARIMA reduce el error **a menos de la mitad** frente a repetir el año anterior. El análisis estacional muestra que diciembre vende cerca de **30 % más** que un mes promedio y febrero alrededor de **17 % menos**.

![Pronóstico](resultados/01_pronostico.png)
![Validación](resultados/02_validacion_modelos.png)
![Estacionalidad](resultados/03_estacionalidad.png)

## Cómo usarlo
1. Instala R y los paquetes: `install.packages(c("forecast", "ggplot2", "dplyr", "readr", "scales"))`
2. Coloca tus datos en `datos/demanda_mensual.csv` con las columnas `fecha` (AAAA-MM-01) y `unidades`. Se recomiendan al menos 3 años de historia.
3. Ejecuta: `Rscript pronostico_demanda.R`
4. Revisa `resultados/`: las gráficas, `comparacion_modelos.csv` y `pronostico_12_meses.csv`.
