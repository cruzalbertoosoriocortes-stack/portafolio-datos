# Generador automático de retroalimentación con rúbricas

**Herramienta:** Python (pandas, openpyxl)

## Problema
Retroalimentar a cada estudiante con base en una rúbrica toma de 5 a 10 minutos por entrega. En grupos de 30 a 40 estudiantes, eso son varias horas por actividad, y los comentarios tienden a volverse genéricos con el cansancio.

## Solución
Un script que toma un Excel con la rúbrica y el nivel que obtuvo cada estudiante en cada criterio, y produce:

- La **calificación ponderada** (escala 0 a 10)
- Una **retroalimentación personalizada** con lo que hizo bien, lo que debe mejorar y una recomendación final
- Un **Excel del grupo** con calificaciones, retroalimentación y las calificaciones reprobatorias resaltadas
- Un **archivo de texto por estudiante**, listo para pegar en la plataforma

Antes de calcular, el script revisa que las ponderaciones sumen 100 % y que cada nivel capturado exista en la rúbrica.

## Ejemplo de resultado
```
Hola, Bruno:

Gracias por tu entrega; tu trabajo cumple con lo básico y tiene áreas claras para mejorar.

Lo que hiciste bien:
- Contenido: Desarrollas el tema de forma adecuada; puedes profundizar en algunos argumentos.
- Redacción y formato: Tu redacción es clara; cuida algunos detalles de ortografía y puntuación.

Para mejorar:
- Análisis: El trabajo es más descriptivo que analítico; explica el porqué de cada idea.
- Fuentes y citas APA: Incluye más fuentes académicas y cita dentro del texto en formato APA 7.

Aplica estas sugerencias en tu siguiente actividad y verás la diferencia.

Calificación: 7.8
```

## Cómo usarlo
1. Instala las librerías: `pip install pandas openpyxl`
2. Abre `datos/plantilla_rubrica.xlsx`:
   - Hoja **Rubrica**: un renglón por criterio y nivel, con su ponderación, puntaje (0 a 1) y comentario.
   - Hoja **Evaluacion**: un renglón por estudiante con el nivel que obtuvo en cada criterio.
3. Ejecuta: `python generar_retroalimentacion.py` (o `python generar_retroalimentacion.py mi_archivo.xlsx`)
4. Revisa `resultados/retroalimentacion_grupo.xlsx` y la carpeta `resultados/por_estudiante/`.

La misma plantilla sirve para cualquier asignatura: solo cambian los criterios y los comentarios de la rúbrica.
