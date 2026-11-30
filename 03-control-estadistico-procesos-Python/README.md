# Control estadístico de procesos: gráficas X̄-R y capacidad (Cp, Cpk)

**Herramienta:** Python (numpy, pandas, matplotlib)

## Problema
En una línea de maquinado, el diámetro de un eje debe medir **25.00 ± 0.05 mm**. Revisar las mediciones en una hoja de cálculo no permite saber si el proceso se está desajustando antes de producir piezas fuera de especificación.

## Solución
Un script que, a partir de mediciones en subgrupos:

1. Calcula los límites de control de las gráficas **X̄** (promedio) y **R** (rango), con las constantes A2, D3, D4 y d2 para el tamaño de subgrupo.
2. Detecta señales de causas especiales:
   - Un punto fuera de los límites de control
   - 7 o más puntos seguidos del mismo lado de la línea central
3. Calcula los índices de capacidad **Cp** y **Cpk** y las partes por millón (ppm) estimadas fuera de especificación.
4. Redacta un reporte con la conclusión y la acción recomendada.

## Resultados (con datos de prueba: 25 subgrupos de 5 piezas)
- La gráfica X̄ detecta que **a partir del subgrupo 18 el proceso se desplaza hacia arriba**, un patrón típico de desgaste de herramienta. La gráfica R se mantiene estable, así que la variación no cambió: solo se movió el centro.
- **Cp = 1.59** y **Cpk = 1.35**: la variación cabe en la especificación, pero el proceso está descentrado. Centrar la media en el valor nominal mejora la capacidad sin invertir en equipo nuevo.

![Gráfica X̄-R](resultados/01_grafica_xbar_r.png)
![Capacidad del proceso](resultados/02_capacidad_proceso.png)

## Cómo usarlo
1. Instala las librerías: `pip install numpy pandas matplotlib`
2. Coloca tus mediciones en `datos/mediciones.csv` con las columnas `subgrupo, medicion`.
3. Ejecuta: `python control_estadistico.py --lie 24.95 --lse 25.05` (con tus límites de especificación).
4. Revisa `resultados/`: las dos gráficas y `reporte_cep.txt`.

Funciona con subgrupos de 2 a 10 piezas.
