"""Gráficos en matplotlib. Cada función recibe datos ya calculados y devuelve una Figure."""
import textwrap

import matplotlib

matplotlib.use("Agg")  # sin ventana: Streamlit Cloud no tiene pantalla
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# Colores fijos por entidad: "Trabajo" es siempre azul aunque se filtre el trayecto.
COLORES = {
    "Trabajo": "#257de0",
    "Trayecto": "#f47230",
    "Mujeres": "#00b894",
    "Hombres": "#6a4ce2",
}
COLOR_UNICO = "#257de0"
TEXTO = "#333333"
TEXTO_SUAVE = "#666666"
GRILLA = "#e6e6e6"

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.labelcolor": TEXTO_SUAVE,
    "xtick.color": TEXTO_SUAVE,
    "ytick.color": TEXTO_SUAVE,
    "axes.edgecolor": "#bbbbbb",
    "figure.dpi": 110,
})

miles = FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", "."))


def _fmt(n):
    return f"{n:,.0f}".replace(",", ".")


def _pct(x):
    return f"{x:.1f}%".replace(".", ",")


def _base(figsize=(9, 4.4)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    return fig, ax


def _fuente(fig, texto="Fuente: SUSESO vía datos.gob.cl"):
    fig.text(0.01, 0.01, texto, fontsize=8, color=TEXTO_SUAVE, ha="left")


def linea_mensual(serie, titulo):
    fig, ax = _base()
    for col in serie.columns:
        ax.plot(serie.index, serie[col], lw=2, color=COLORES.get(col, COLOR_UNICO), label=col)
        # etiqueta al final de la línea en vez de depender solo de la leyenda
        ax.annotate(col, (serie.index[-1], serie[col].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9,
                    color=TEXTO)
    ax.set_title(titulo)
    ax.set_ylabel("Accidentes por mes (n.º)")
    ax.yaxis.set_major_formatter(miles)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color=GRILLA)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 7, 10]))
    if len(serie.columns) > 1:
        ax.legend(frameon=False, loc="lower left", ncols=len(serie.columns))
    fig.subplots_adjust(right=0.9, bottom=0.14)
    _fuente(fig)
    return fig


def barras_anuales(tabla, completos, titulo):
    """Barras apiladas trabajo + trayecto por año. Los años incompletos quedan con trama."""
    origenes = [c for c in ["Trabajo", "Trayecto"] if c in tabla.columns]
    fig, ax = _base()
    anios = tabla.index.astype(int).tolist()
    base = [0] * len(anios)
    for col in origenes:
        valores = tabla[col].tolist()
        bars = ax.bar(anios, valores, bottom=base, width=0.62, color=COLORES[col],
                      label=col, edgecolor="white", linewidth=1.5)
        for b, a in zip(bars, anios):
            if a not in completos:
                b.set_hatch("///")
                b.set_alpha(0.55)
        base = [x + y for x, y in zip(base, valores)]
    for a, tot in zip(anios, base):
        etiqueta = _fmt(tot) if a in completos else f"{_fmt(tot)}\n(parcial)"
        ax.text(a, tot, etiqueta, ha="center", va="bottom", fontsize=9, color=TEXTO)
    ax.set_title(titulo)
    ax.set_ylabel("Accidentes (n.º)")
    ax.yaxis.set_major_formatter(miles)
    ax.set_xticks(anios)
    ax.set_ylim(0, max(base) * 1.18)
    ax.grid(axis="y", color=GRILLA)
    ax.legend(frameon=False, loc="upper left", ncols=2)
    fig.subplots_adjust(bottom=0.14)
    _fuente(fig)
    return fig


def barras_ranking(rank, titulo, xlabel="Accidentes (n.º)", ancho_etiqueta=34):
    """Barras horizontales: los nombres de categorías CIIU son largos y no caben en el eje X."""
    rank = rank.iloc[::-1]  # la mayor arriba
    etiquetas = [textwrap.fill(str(i), ancho_etiqueta) for i in rank.index]
    alto = max(3.2, 0.48 * len(rank) + 1.2)
    fig, ax = _base(figsize=(9, alto))
    bars = ax.barh(etiquetas, rank["accidentes"], color=COLOR_UNICO, height=0.65)
    tope = rank["accidentes"].max()
    for b, n, p in zip(bars, rank["accidentes"], rank["pct"]):
        ax.text(b.get_width() + tope * 0.01, b.get_y() + b.get_height() / 2,
                f"{_fmt(n)}  ({_pct(p)})", va="center", fontsize=9, color=TEXTO)
    ax.set_title(titulo)
    ax.set_xlabel(xlabel)
    ax.xaxis.set_major_formatter(miles)
    ax.set_xlim(0, tope * 1.22)
    ax.grid(axis="x", color=GRILLA)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    _fuente(fig)
    return fig


def barras_edad_sexo(tabla, titulo):
    fig, ax = _base()
    x = range(len(tabla))
    ancho = 0.38
    for i, col in enumerate(["Mujeres", "Hombres"]):
        pos = [p + (i - 0.5) * ancho for p in x]
        bars = ax.bar(pos, tabla[col], width=ancho, color=COLORES[col], label=col,
                      edgecolor="white", linewidth=1)
        ax.bar_label(bars, labels=[_fmt(v) for v in tabla[col]], fontsize=8,
                     color=TEXTO, padding=2)
    ax.set_xticks(list(x))
    ax.set_xticklabels([t.replace("Entre ", "") for t in tabla.index.astype(str)])
    ax.set_xlabel("Tramo de edad (años)")
    ax.set_ylabel("Accidentes (n.º)")
    ax.yaxis.set_major_formatter(miles)
    ax.set_ylim(0, tabla.values.max() * 1.15)
    ax.grid(axis="y", color=GRILLA)
    ax.set_title(titulo)
    ax.legend(frameon=False, ncols=2)
    fig.subplots_adjust(bottom=0.16)
    _fuente(fig)
    return fig


def barras_tamano(serie, titulo):
    """Tamaño de empresa en su orden natural (1-9 ... 1000 y más), no por ranking."""
    fig, ax = _base()
    etiquetas = [str(i) for i in serie.index]
    bars = ax.bar(etiquetas, serie.values, color=COLOR_UNICO, width=0.62)
    ax.bar_label(bars, labels=[_fmt(v) for v in serie.values], fontsize=8,
                 color=TEXTO, padding=2)
    ax.set_title(titulo)
    ax.set_xlabel("Trabajadores en la empresa")
    ax.set_ylabel("Accidentes (n.º)")
    ax.yaxis.set_major_formatter(miles)
    ax.set_ylim(0, serie.max() * 1.15)
    ax.grid(axis="y", color=GRILLA)
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    fig.subplots_adjust(bottom=0.24)
    _fuente(fig)
    return fig


def linea_pct_mujeres(serie, titulo):
    fig, ax = _base(figsize=(9, 3.6))
    ax.plot(serie.index, serie.values, lw=2, marker="o", ms=7,
            color=COLORES["Mujeres"])
    for a, v in serie.items():
        ax.annotate(_pct(v), (a, v), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=9, color=TEXTO)
    ax.set_title(titulo)
    ax.set_ylabel("Mujeres (% de accidentes)")
    ax.set_xticks(serie.index.tolist())
    ax.set_ylim(0, max(60, serie.max() + 10))
    ax.grid(axis="y", color=GRILLA)
    fig.subplots_adjust(bottom=0.18)
    _fuente(fig)
    return fig
