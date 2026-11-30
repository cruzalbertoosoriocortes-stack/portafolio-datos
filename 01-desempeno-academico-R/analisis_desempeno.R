# =============================================================================
# Tablero de desempeño académico y alerta temprana de estudiantes en riesgo
# Autor: Mtro. Cruz Alberto Osorio Cortés
# Herramientas: R (dplyr, tidyr, ggplot2)
#
# Qué hace:
#   1. Lee las calificaciones por actividad de un grupo (datos/calificaciones.csv).
#      Si el archivo no existe, genera datos de prueba anónimos.
#   2. Calcula el promedio, las entregas faltantes y la tendencia de cada estudiante.
#   3. Clasifica a cada estudiante en Riesgo alto / Riesgo medio / Sin riesgo.
#   4. Genera gráficas y un reporte CSV para dar seguimiento.
#
# Uso:  Rscript analisis_desempeno.R
# =============================================================================

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(ggplot2)
  library(readr)
})

dir.create("datos", showWarnings = FALSE)
dir.create("resultados", showWarnings = FALSE)

# -----------------------------------------------------------------------------
# 1. Datos (de prueba si no hay archivo real)
# -----------------------------------------------------------------------------
archivo <- "datos/calificaciones.csv"

if (!file.exists(archivo)) {
  set.seed(2026)
  n_est <- 40
  actividades <- paste0("A", 1:10)
  perfil <- sample(c("constante", "en_descenso", "bajo"), n_est,
                   replace = TRUE, prob = c(0.65, 0.2, 0.15))
  datos <- expand.grid(id = sprintf("EST-%02d", 1:n_est),
                       actividad = actividades,
                       stringsAsFactors = FALSE) |>
    mutate(num = as.integer(sub("A", "", actividad)),
           perfil = perfil[as.integer(sub("EST-", "", id))],
           base = case_when(perfil == "constante" ~ rnorm(n(), 8.6, 0.8),
                            perfil == "en_descenso" ~ 9 - 0.35 * num + rnorm(n(), 0, 0.7),
                            TRUE ~ rnorm(n(), 6.0, 1.0)),
           p_falta = case_when(perfil == "constante" ~ 0.04,
                               perfil == "en_descenso" ~ 0.05 + 0.03 * num,
                               TRUE ~ 0.30),
           calificacion = ifelse(runif(n()) < p_falta, NA,
                                 round(pmin(10, pmax(0, base)), 1))) |>
    select(id, actividad, calificacion)
  write_csv(datos, archivo)
  message("Se generaron datos de prueba en ", archivo)
}

calif <- read_csv(archivo, show_col_types = FALSE) |>
  mutate(num = as.integer(sub("A", "", actividad)),
         actividad = factor(actividad, levels = unique(actividad[order(num)])))

# -----------------------------------------------------------------------------
# 2. Indicadores por estudiante
# -----------------------------------------------------------------------------
pendiente <- function(x, y) {
  ok <- !is.na(y)
  if (sum(ok) < 3) return(NA_real_)
  unname(coef(lm(y[ok] ~ x[ok]))[2])
}

resumen <- calif |>
  group_by(id) |>
  summarise(
    promedio      = round(mean(replace_na(calificacion, 0)), 2),  # sin entrega = 0
    entregas      = sum(!is.na(calificacion)),
    faltantes     = sum(is.na(calificacion)),
    tendencia     = round(pendiente(num, calificacion), 2),       # puntos por actividad
    ultimas_3     = round(mean(replace_na(calificacion[num >= max(num) - 2], 0)), 2),
    .groups = "drop"
  ) |>
  mutate(
    riesgo = case_when(
      promedio < 6 | faltantes >= 4                         ~ "Riesgo alto",
      promedio < 7.5 | faltantes >= 2 | tendencia <= -0.25  ~ "Riesgo medio",
      TRUE                                                  ~ "Sin riesgo"),
    riesgo = factor(riesgo, levels = c("Riesgo alto", "Riesgo medio", "Sin riesgo")),
    accion = case_when(
      riesgo == "Riesgo alto"  ~ "Contacto individual y plan de recuperación",
      riesgo == "Riesgo medio" ~ "Mensaje de seguimiento e invitación a asesoría",
      TRUE                     ~ "Retroalimentación regular")
  ) |>
  arrange(riesgo, promedio)

write_csv(resumen, "resultados/reporte_riesgo.csv")

# -----------------------------------------------------------------------------
# 3. Gráficas
# -----------------------------------------------------------------------------
colores <- c("Riesgo alto" = "#C0392B", "Riesgo medio" = "#E6A23C", "Sin riesgo" = "#2E86AB")
tema <- theme_minimal(base_size = 12) +
  theme(plot.title = element_text(face = "bold"), legend.position = "top")

# 3.1 Promedio del grupo por actividad (con entregas faltantes)
por_act <- calif |>
  group_by(actividad) |>
  summarise(promedio = mean(calificacion, na.rm = TRUE),
            entrega = mean(!is.na(calificacion)) * 100, .groups = "drop")

g1 <- ggplot(por_act, aes(actividad, promedio, group = 1)) +
  geom_line(color = "#2E86AB", linewidth = 1) +
  geom_point(aes(size = entrega), color = "#2E86AB") +
  geom_hline(yintercept = 7, linetype = "dashed", color = "grey50") +
  scale_y_continuous(limits = c(5, 10)) +
  scale_size_continuous(name = "% de entrega", range = c(2, 6)) +
  labs(title = "Promedio del grupo por actividad",
       subtitle = "El tamaño del punto indica el porcentaje de estudiantes que entregó",
       x = NULL, y = "Calificación promedio (entregas)") + tema
ggsave("resultados/01_promedio_por_actividad.png", g1, width = 8, height = 4.5, dpi = 150)

# 3.2 Mapa de calor estudiante x actividad
orden <- resumen$id
g2 <- calif |>
  mutate(id = factor(id, levels = rev(orden))) |>
  ggplot(aes(actividad, id, fill = calificacion)) +
  geom_tile(color = "white") +
  scale_fill_gradientn(colours = c("#C0392B", "#F0A04B", "#F9E79F", "#7FB3D5", "#1F618D"),
                       values = scales::rescale(c(5, 6, 7, 8.5, 10)),
                       limits = c(5, 10), oob = scales::squish, na.value = "grey85",
                       name = "Calificación") +
  labs(title = "Calificaciones por estudiante y actividad",
       subtitle = "Gris = sin entrega. Ordenado de mayor a menor riesgo",
       x = NULL, y = NULL) +
  tema + theme(axis.text.y = element_text(size = 7), legend.position = "right")
ggsave("resultados/02_mapa_calor.png", g2, width = 8, height = 9, dpi = 150)

# 3.3 Promedio vs. tendencia, coloreado por nivel de riesgo
g3 <- ggplot(resumen, aes(promedio, tendencia, color = riesgo)) +
  geom_hline(yintercept = 0, color = "grey70") +
  geom_vline(xintercept = 7, color = "grey70", linetype = "dashed") +
  geom_point(size = 3, alpha = 0.85) +
  scale_color_manual(values = colores, name = NULL) +
  labs(title = "Alerta temprana: nivel y dirección del desempeño",
       subtitle = "Abajo a la izquierda: promedio bajo y calificaciones que van a la baja",
       x = "Promedio (sin entrega = 0)", y = "Tendencia (puntos por actividad)") + tema
ggsave("resultados/03_alerta_temprana.png", g3, width = 8, height = 5, dpi = 150)

# -----------------------------------------------------------------------------
# 4. Resumen en consola
# -----------------------------------------------------------------------------
cat("\nEstudiantes por nivel de riesgo:\n")
print(table(resumen$riesgo))
cat("\nReporte guardado en resultados/reporte_riesgo.csv\n")
