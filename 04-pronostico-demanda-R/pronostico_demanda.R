# =============================================================================
# Pronóstico de demanda con series de tiempo
# Autor: Mtro. Cruz Alberto Osorio Cortés
# Herramientas: R (forecast, ggplot2, dplyr)
#
# Qué hace:
#   1. Lee la demanda mensual de un producto (datos/demanda_mensual.csv:
#      columnas fecha, unidades). Si no existe, genera 5 años de datos de prueba
#      con tendencia y estacionalidad.
#   2. Separa los últimos 12 meses para probar qué tan bien pronostica cada modelo.
#   3. Compara tres modelos: ingenuo estacional (referencia), suavizamiento
#      exponencial (ETS) y ARIMA. Mide el error con MAPE y RMSE.
#   4. Con el mejor modelo, pronostica los próximos 12 meses con intervalos
#      de confianza del 80 % y 95 %.
#   5. Genera gráficas y tablas para la planeación de producción e inventarios.
#
# Uso:  Rscript pronostico_demanda.R
# =============================================================================

suppressPackageStartupMessages({
  library(forecast)
  library(ggplot2)
  library(dplyr)
  library(readr)
})

dir.create("datos", showWarnings = FALSE)
dir.create("resultados", showWarnings = FALSE)
archivo <- "datos/demanda_mensual.csv"

# -----------------------------------------------------------------------------
# 1. Datos (de prueba si no hay archivo real)
# -----------------------------------------------------------------------------
if (!file.exists(archivo)) {
  set.seed(2026)
  fechas <- seq(as.Date("2021-01-01"), as.Date("2026-10-01"), by = "month")
  t <- seq_along(fechas)
  estacional <- c(0.85, 0.82, 0.92, 0.97, 1.08, 1.02, 0.95, 0.98, 1.00, 1.05, 1.12, 1.30)
  unidades <- round((1200 + 9 * t) * estacional[as.integer(format(fechas, "%m"))] *
                      rnorm(length(t), 1, 0.04))
  write_csv(data.frame(fecha = fechas, unidades = unidades), archivo)
  message("Se generaron datos de prueba en ", archivo)
}

datos <- read_csv(archivo, show_col_types = FALSE) |> arrange(fecha)
inicio <- as.integer(c(format(min(datos$fecha), "%Y"), format(min(datos$fecha), "%m")))
serie <- ts(datos$unidades, start = inicio, frequency = 12)

# -----------------------------------------------------------------------------
# 2. Entrenamiento y prueba
# -----------------------------------------------------------------------------
h <- 12
entrena <- head(serie, length(serie) - h)
prueba  <- tail(serie, h)

modelos <- list(
  "Ingenuo estacional" = snaive(entrena, h = h),
  "Suavizamiento exponencial (ETS)" = forecast(ets(entrena), h = h),
  "ARIMA" = forecast(auto.arima(entrena), h = h)
)

comparacion <- bind_rows(lapply(names(modelos), function(m) {
  a <- accuracy(modelos[[m]], prueba)["Test set", ]
  data.frame(modelo = m, MAPE = round(a["MAPE"], 1), RMSE = round(a["RMSE"], 0))
})) |> arrange(MAPE)
rownames(comparacion) <- NULL
write_csv(comparacion, "resultados/comparacion_modelos.csv")

mejor <- comparacion$modelo[1]
cat("\nComparación de modelos (últimos 12 meses):\n")
print(comparacion)
cat("\nMejor modelo:", mejor, "\n")

# -----------------------------------------------------------------------------
# 3. Pronóstico de los próximos 12 meses con el mejor modelo (serie completa)
# -----------------------------------------------------------------------------
ajuste <- switch(mejor,
  "Ingenuo estacional" = snaive(serie, h = h),
  "Suavizamiento exponencial (ETS)" = forecast(ets(serie), h = h),
  "ARIMA" = forecast(auto.arima(serie), h = h))

fechas_fut <- seq(max(datos$fecha), by = "month", length.out = h + 1)[-1]
pron <- data.frame(
  fecha = fechas_fut,
  pronostico = round(as.numeric(ajuste$mean)),
  li_80 = round(as.numeric(ajuste$lower[, 1])), ls_80 = round(as.numeric(ajuste$upper[, 1])),
  li_95 = round(as.numeric(ajuste$lower[, 2])), ls_95 = round(as.numeric(ajuste$upper[, 2]))
)
write_csv(pron, "resultados/pronostico_12_meses.csv")

# -----------------------------------------------------------------------------
# 4. Gráficas
# -----------------------------------------------------------------------------
meses_es <- c("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")
mes_anio <- function(x) paste(meses_es[as.integer(format(x, "%m"))], format(x, "%Y"))

tema <- theme_minimal(base_size = 12) +
  theme(plot.title = element_text(face = "bold"), legend.position = "top",
        panel.grid.minor = element_blank())

# 4.1 Histórico + pronóstico con intervalos
g1 <- ggplot() +
  geom_ribbon(data = pron, aes(fecha, ymin = li_95, ymax = ls_95), fill = "#D6EAF8") +
  geom_ribbon(data = pron, aes(fecha, ymin = li_80, ymax = ls_80), fill = "#85C1E9") +
  geom_line(data = datos, aes(fecha, unidades), color = "grey30", linewidth = 0.7) +
  geom_line(data = pron, aes(fecha, pronostico), color = "#1F618D", linewidth = 1) +
  geom_vline(xintercept = max(datos$fecha), linetype = "dashed", color = "grey60") +
  scale_y_continuous(labels = scales::comma) +
  labs(title = "Demanda mensual y pronóstico a 12 meses",
       subtitle = paste0("Modelo: ", mejor, ". Bandas: intervalos de confianza del 80 % y 95 %"),
       x = NULL, y = "Unidades") + tema
ggsave("resultados/01_pronostico.png", g1, width = 9, height = 4.8, dpi = 150)

# 4.2 Prueba: real vs. pronóstico de cada modelo en los últimos 12 meses
fechas_prueba <- tail(datos$fecha, h)
df_prueba <- bind_rows(
  data.frame(fecha = fechas_prueba, unidades = as.numeric(prueba), serie = "Demanda real"),
  bind_rows(lapply(names(modelos), function(m)
    data.frame(fecha = fechas_prueba, unidades = as.numeric(modelos[[m]]$mean),
               serie = paste0(m, " (MAPE ", comparacion$MAPE[comparacion$modelo == m], " %)"))))
)
df_prueba$serie <- factor(df_prueba$serie, levels = unique(df_prueba$serie))
colores <- setNames(c("grey20", "#C0392B", "#E6A23C", "#1F618D"), levels(df_prueba$serie))

g2 <- ggplot(df_prueba, aes(fecha, unidades, color = serie, linewidth = serie == "Demanda real")) +
  geom_line() +
  scale_linewidth_manual(values = c(0.8, 1.4), guide = "none") +
  scale_color_manual(values = colores, name = NULL) +
  scale_y_continuous(labels = scales::comma) +
  scale_x_date(date_breaks = "2 months", labels = mes_anio) +
  guides(color = guide_legend(nrow = 2)) +
  labs(title = "Validación: ¿qué modelo se acerca más a la demanda real?",
       subtitle = "Los modelos se ajustaron sin ver estos 12 meses", x = NULL, y = "Unidades") + tema
ggsave("resultados/02_validacion_modelos.png", g2, width = 9, height = 5, dpi = 150)

# 4.3 Patrón estacional: índice promedio por mes
indice <- datos |>
  mutate(mes = as.integer(format(fecha, "%m")),
         tendencia = as.numeric(stats::filter(unidades, rep(1 / 12, 12), sides = 2)),
         ratio = unidades / tendencia) |>
  filter(!is.na(ratio)) |>
  group_by(mes) |>
  summarise(indice = mean(ratio), .groups = "drop") |>
  mutate(indice = indice / mean(indice),
         mes_nombre = factor(c("Ene", "Feb", "Mar", "Abr", "May", "Jun",
                               "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")[mes],
                             levels = c("Ene", "Feb", "Mar", "Abr", "May", "Jun",
                                        "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")))
g3 <- ggplot(indice, aes(mes_nombre, indice - 1, fill = indice >= 1)) +
  geom_col(width = 0.7) +
  geom_hline(yintercept = 0, color = "grey40") +
  scale_fill_manual(values = c("TRUE" = "#1F618D", "FALSE" = "#C0392B"), guide = "none") +
  scale_y_continuous(labels = scales::percent) +
  labs(title = "Estacionalidad: cuánto se aleja cada mes de un mes promedio",
       subtitle = "Útil para programar producción, personal e inventario de seguridad",
       x = NULL, y = "Diferencia vs. mes promedio") + tema
ggsave("resultados/03_estacionalidad.png", g3, width = 9, height = 4.5, dpi = 150)

cat("\nPronóstico guardado en resultados/pronostico_12_meses.csv\n")
print(head(pron, 12))
