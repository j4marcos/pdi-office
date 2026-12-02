"""Desenho dos gráficos de ``Result.plots`` (histograma, curva, imagem) com Matplotlib."""

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from pdi.gui import theme


class PlotView(FigureCanvasQTAgg):
    """Área de um gráfico no tema escuro; ``show_plot`` troca o conteúdo."""

    def __init__(self, parent=None) -> None:
        self._fig = Figure(figsize=(5, 4), facecolor=theme.BG, layout="constrained")
        super().__init__(self._fig)
        self.setParent(parent)

    def show_plot(self, title: str, plot: dict) -> None:
        """Desenha um item de ``Result.plots``.

        Args:
            title: Título exibido acima do gráfico.
            plot: ``{"type": "hist" | "curve" | "image", "data": ..., "mark": int | None}``.

        Raises:
            ValueError: Se o tipo do gráfico não for conhecido.
        """
        self._fig.clear()
        ax = self._fig.add_subplot(111)
        _estilo(ax)
        ax.set_title(title, color=theme.FG, fontsize=10)
        tipo, dados = plot.get("type"), plot.get("data")
        if tipo == "hist":
            h = np.asarray(dados)
            ax.bar(np.arange(h.size), h, width=1.0, color=theme.ACCENT, linewidth=0)
            ax.set_xlim(-0.5, h.size - 0.5)
            if plot.get("mark") is not None:
                ax.axvline(plot["mark"], color=theme.ERROR, linewidth=1.2)
            ax.set_xlabel("Intensidade", color=theme.FG_MUTED, fontsize=9)
        elif tipo == "curve":
            x, y = dados
            ax.plot(x, y, color=theme.ACCENT, linewidth=1.6)
            ax.plot([0, 255], [0, 255], color=theme.FG_DISABLED, linewidth=0.8, linestyle="--")
            ax.set_xlim(0, 255)
            ax.set_ylim(0, 255)
            ax.set_aspect("equal")
            ax.set_xlabel("r (entrada)", color=theme.FG_MUTED, fontsize=9)
            ax.set_ylabel("s (saída)", color=theme.FG_MUTED, fontsize=9)
        elif tipo == "image":
            img = np.asarray(dados)
            ax.imshow(img, cmap="gray" if img.ndim == 2 else None, vmin=0, vmax=255, interpolation="nearest")
            ax.set_xticks([])
            ax.set_yticks([])
        else:
            raise ValueError(f"Tipo de gráfico desconhecido: {tipo}")
        self.draw_idle()


def _estilo(ax) -> None:
    ax.set_facecolor(theme.BG)
    ax.tick_params(colors=theme.FG_MUTED, labelsize=8)
    for lado in ax.spines.values():
        lado.set_color(theme.BORDER)
