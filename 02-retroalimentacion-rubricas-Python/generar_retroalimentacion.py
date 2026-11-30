"""
Generador automático de retroalimentación con rúbricas
Autor: Mtro. Cruz Alberto Osorio Cortés
Herramientas: Python (pandas, openpyxl)

Qué hace:
    1. Lee un libro de Excel con dos hojas:
       - "Rubrica": criterios, ponderación, niveles de desempeño, puntaje de cada
         nivel y el comentario que corresponde a cada nivel.
       - "Evaluacion": un renglón por estudiante con el nivel que obtuvo en cada criterio.
    2. Calcula la calificación final ponderada (escala 0-10).
    3. Redacta la retroalimentación personalizada de cada estudiante:
       fortalezas, áreas de mejora y recomendación final.
    4. Guarda un Excel con calificaciones y retroalimentación, y un archivo .txt
       por estudiante listo para pegar en la plataforma (Moodle, Blackboard, etc.).

Uso:
    python generar_retroalimentacion.py                       # usa la plantilla de ejemplo
    python generar_retroalimentacion.py mi_actividad.xlsx     # usa tu propio archivo
"""

import sys
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

BASE = Path(__file__).parent
PLANTILLA = BASE / "datos" / "plantilla_rubrica.xlsx"
SALIDA = BASE / "resultados"

NIVELES_FORTALEZA = {"Excelente", "Bueno"}


# ---------------------------------------------------------------------------
# 1. Plantilla de ejemplo
# ---------------------------------------------------------------------------
def crear_plantilla(ruta: Path) -> None:
    """Crea una rúbrica de ejemplo para un reporte de investigación."""
    rubrica = [
        # criterio, ponderación %, nivel, puntaje (0-1), comentario
        ("Contenido", 40, "Excelente", 1.00, "desarrollas el tema con profundidad y argumentos bien sustentados"),
        ("Contenido", 40, "Bueno", 0.85, "desarrollas el tema de forma adecuada; puedes profundizar en algunos argumentos"),
        ("Contenido", 40, "Suficiente", 0.70, "el contenido es general; incluye ejemplos y datos que respalden cada idea"),
        ("Contenido", 40, "Insuficiente", 0.40, "el contenido no responde a lo solicitado; revisa las instrucciones y los temas de la unidad"),
        ("Análisis", 30, "Excelente", 1.00, "relacionas los conceptos con casos reales y llegas a conclusiones propias"),
        ("Análisis", 30, "Bueno", 0.85, "haces un buen análisis; agrega una conclusión que integre tus hallazgos"),
        ("Análisis", 30, "Suficiente", 0.70, "el trabajo es más descriptivo que analítico; explica el porqué de cada idea"),
        ("Análisis", 30, "Insuficiente", 0.40, "falta el análisis; compara, interpreta y argumenta en lugar de solo describir"),
        ("Fuentes y citas APA", 15, "Excelente", 1.00, "usas fuentes confiables y aplicas correctamente el formato APA 7"),
        ("Fuentes y citas APA", 15, "Bueno", 0.85, "tus fuentes son adecuadas; revisa detalles del formato APA 7"),
        ("Fuentes y citas APA", 15, "Suficiente", 0.70, "incluye más fuentes académicas y cita dentro del texto en formato APA 7"),
        ("Fuentes y citas APA", 15, "Insuficiente", 0.40, "no hay citas ni referencias; todo trabajo debe sustentarse en fuentes citadas"),
        ("Redacción y formato", 15, "Excelente", 1.00, "tu redacción es clara, ordenada y sin errores ortográficos"),
        ("Redacción y formato", 15, "Bueno", 0.85, "tu redacción es clara; cuida algunos detalles de ortografía y puntuación"),
        ("Redacción y formato", 15, "Suficiente", 0.70, "revisa la ortografía y organiza el texto en introducción, desarrollo y conclusión"),
        ("Redacción y formato", 15, "Insuficiente", 0.40, "el texto es difícil de seguir; revisa ortografía, estructura y formato solicitado"),
    ]
    df_rub = pd.DataFrame(rubrica, columns=["Criterio", "Ponderacion", "Nivel", "Puntaje", "Comentario"])

    evaluacion = pd.DataFrame(
        [
            ("A001", "Ana López", "Excelente", "Excelente", "Bueno", "Excelente"),
            ("A002", "Bruno Martínez", "Bueno", "Suficiente", "Suficiente", "Bueno"),
            ("A003", "Carla Hernández", "Suficiente", "Insuficiente", "Insuficiente", "Suficiente"),
            ("A004", "Daniel Ruiz", "Excelente", "Bueno", "Excelente", "Bueno"),
            ("A005", "Elena Sánchez", "Bueno", "Bueno", "Suficiente", "Excelente"),
        ],
        columns=["Matricula", "Nombre", "Contenido", "Análisis", "Fuentes y citas APA", "Redacción y formato"],
    )

    ruta.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(ruta, engine="openpyxl") as xw:
        df_rub.to_excel(xw, sheet_name="Rubrica", index=False)
        evaluacion.to_excel(xw, sheet_name="Evaluacion", index=False)
    print(f"Se creó la plantilla de ejemplo: {ruta}")


# ---------------------------------------------------------------------------
# 2. Validación
# ---------------------------------------------------------------------------
def validar(rubrica: pd.DataFrame, evaluacion: pd.DataFrame) -> list[str]:
    criterios = rubrica["Criterio"].unique().tolist()
    errores = []
    pond = rubrica.drop_duplicates("Criterio")["Ponderacion"].sum()
    if abs(pond - 100) > 0.01:
        errores.append(f"Las ponderaciones suman {pond}%, deben sumar 100%.")
    faltan = [c for c in criterios if c not in evaluacion.columns]
    if faltan:
        errores.append(f"En la hoja Evaluacion faltan columnas para: {', '.join(faltan)}")
    validos = set(zip(rubrica["Criterio"], rubrica["Nivel"]))
    for _, fila in evaluacion.iterrows():
        for c in criterios:
            if c in evaluacion.columns and (c, fila[c]) not in validos:
                errores.append(f"{fila['Nombre']}: el nivel '{fila[c]}' no existe en el criterio '{c}'.")
    return errores


# ---------------------------------------------------------------------------
# 3. Redacción de la retroalimentación
# ---------------------------------------------------------------------------
def viñetas(items: list) -> str:
    """Una línea por criterio: '- Criterio: Comentario.'"""
    lineas = []
    for criterio, texto in items:
        texto = texto.strip().rstrip(".")
        lineas.append(f"- {criterio}: {texto[0].upper() + texto[1:]}.")
    return "\n".join(lineas)


def redactar(nombre: str, calificacion: float, fortalezas: list, mejoras: list) -> str:
    primer_nombre = nombre.split()[0]
    partes = [f"Hola, {primer_nombre}:"]

    if calificacion >= 9:
        partes.append("Entregaste un trabajo muy completo, ¡felicidades!")
    elif calificacion >= 8:
        partes.append("Entregaste un buen trabajo.")
    elif calificacion >= 7:
        partes.append("Gracias por tu entrega; tu trabajo cumple con lo básico y tiene áreas claras para mejorar.")
    else:
        partes.append("Gracias por tu entrega. Tu trabajo todavía no alcanza lo esperado, pero puedes mejorarlo con los siguientes puntos.")

    if fortalezas:
        partes.append("Lo que hiciste bien:\n" + viñetas(fortalezas))
    if mejoras:
        partes.append("Para mejorar:\n" + viñetas(mejoras))

    if calificacion < 7:
        partes.append("Te invito a la asesoría de esta semana para revisar juntos tu trabajo.")
    elif mejoras:
        partes.append("Aplica estas sugerencias en tu siguiente actividad y verás la diferencia.")
    else:
        partes.append("Sigue con ese nivel de compromiso.")

    partes.append(f"Calificación: {calificacion:.1f}")
    partes.append("Saludos.")
    return "\n\n".join(partes)


def procesar(ruta: Path) -> pd.DataFrame:
    rubrica = pd.read_excel(ruta, sheet_name="Rubrica")
    evaluacion = pd.read_excel(ruta, sheet_name="Evaluacion")

    errores = validar(rubrica, evaluacion)
    if errores:
        print("Revisa tu archivo antes de continuar:")
        for e in errores:
            print("  -", e)
        sys.exit(1)

    criterios = rubrica["Criterio"].unique().tolist()
    pond = rubrica.drop_duplicates("Criterio").set_index("Criterio")["Ponderacion"]
    tabla = rubrica.set_index(["Criterio", "Nivel"])

    resultados = []
    for _, fila in evaluacion.iterrows():
        total, fortalezas, mejoras = 0.0, [], []
        for c in criterios:
            nivel = fila[c]
            puntaje = tabla.loc[(c, nivel), "Puntaje"]
            comentario = tabla.loc[(c, nivel), "Comentario"]
            total += pond[c] * puntaje
            (fortalezas if nivel in NIVELES_FORTALEZA else mejoras).append((c, comentario))
        calificacion = round(total / 10, 1)
        resultados.append({
            **fila.to_dict(),
            "Calificacion": calificacion,
            "Retroalimentacion": redactar(fila["Nombre"], calificacion, fortalezas, mejoras),
        })
    return pd.DataFrame(resultados)


# ---------------------------------------------------------------------------
# 4. Salida
# ---------------------------------------------------------------------------
def guardar(df: pd.DataFrame) -> None:
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / "por_estudiante").mkdir(exist_ok=True)

    archivo = SALIDA / "retroalimentacion_grupo.xlsx"
    df.to_excel(archivo, index=False, sheet_name="Retroalimentacion")

    wb = load_workbook(archivo)
    ws = wb.active
    encabezado = PatternFill("solid", fgColor="1F618D")
    for celda in ws[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = encabezado
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    anchos = {"A": 11, "B": 20}
    for col in ws.iter_cols(min_row=1, max_row=1):
        letra = col[0].column_letter
        ws.column_dimensions[letra].width = anchos.get(letra, 15)
    col_retro = ws.max_column
    ws.column_dimensions[ws.cell(1, col_retro).column_letter].width = 90
    rojo = PatternFill("solid", fgColor="FADBD8")
    for fila in ws.iter_rows(min_row=2):
        for celda in fila:
            celda.alignment = Alignment(vertical="top", wrap_text=True)
        cal = fila[col_retro - 2]
        if cal.value is not None and cal.value < 7:
            cal.fill = rojo
    ws.freeze_panes = "C2"
    wb.save(archivo)

    for _, fila in df.iterrows():
        nombre_archivo = f"{fila['Matricula']}_{fila['Nombre'].replace(' ', '_')}.txt"
        (SALIDA / "por_estudiante" / nombre_archivo).write_text(fila["Retroalimentacion"], encoding="utf-8")

    print(f"Listo: {len(df)} retroalimentaciones generadas.")
    print(f"  Excel del grupo: {archivo}")
    print(f"  Archivos individuales: {SALIDA / 'por_estudiante'}")
    print(f"  Promedio del grupo: {df['Calificacion'].mean():.1f}")


if __name__ == "__main__":
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else PLANTILLA
    if not ruta.exists():
        crear_plantilla(ruta)
    guardar(procesar(ruta))
