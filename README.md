# projeto-DPI

## Como rodar o programa

Apenas abrir o terminal e rodar `.\run.bat` (Apenas computadores com S.O. Windows)

## Sobre o projeto

Aplicativo desktop em Python para processamento digital de imagens (disciplina Introdução ao Processamento Digital de Imagens, UFPB-CI-DSC). O usuário carrega um `.png` (cinza 8 bits ou RGB 24 bits), escolhe um processo, ajusta os parâmetros e visualiza a imagem original e o(s) resultado(s), podendo salvar o resultado em um novo `.png`.

## Stack

| Biblioteca | Versão mín. | Uso |
|---|---|---|
| Python | 3.11 | Linguagem |
| PySide6 | 6.6 | Interface gráfica (janela, sliders, abas, `QThread` para não travar a UI) |
| opencv-python | 4.9 | Leitura/escrita PNG, `cvtColor` (HSV), `equalizeHist`, `GaussianBlur`, `medianBlur`, `erode`/`dilate`, `Laplacian`, `Sobel` |
| NumPy | 1.26 | Operações pontuais, máscaras de frequência, mediana adaptativa, ruídos |
| Matplotlib | 3.8 | Histogramas e espectros embutidos na UI |
| pytest | 8 | Testes dos algoritmos sem abrir a interface |
| PyInstaller | 6 | (Opcional) executável para a apresentação |

**Regra de uso:** OpenCV onde já existe a operação pronta (filtros espaciais, Sobel, Laplaciano, HSV, equalização). NumPy onde não existe (filtros Gauss/Butterworth na frequência, mediana adaptativa, ruídos, transformações log e potência).

**Armadilhas do OpenCV:**
- Usa ordem BGR: converter para RGB ao carregar.
- O canal H do HSV em 8 bits vai de 0 a 179: reescalar para 0–255 ao exibir.
- `cv2.imread` falha com acentos no caminho no Windows: usar `cv2.imdecode(np.fromfile(caminho, np.uint8), cv2.IMREAD_UNCHANGED)`.

## Como executar

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pdi
```

Testes:

```bash
pytest
```

> Os scripts `run.sh` / `run.bat` (criam o venv, instalam as dependências e abrem o app com um comando) serão adicionados na fase final.

## Estrutura de pastas

```
pdi-app/
├── README.md
├── requirements.txt
├── pyproject.toml
├── run.sh / run.bat
├── samples/                  # PNGs de teste (cinza, RGB, RGBA, paleta)
├── src/pdi/
│   ├── __main__.py           # python -m pdi
│   ├── core/                 # COMPARTILHADO (fechado na Fase 0)
│   │   ├── types.py          # Param, Operation, Result
│   │   ├── registry.py       # lista global de operações
│   │   ├── image_io.py       # load/save PNG, detecção cinza/RGB
│   │   └── utils.py          # to_uint8, per_channel, image_kind
│   ├── ops/
│   │   ├── color.py          # decomposição RGB e HSV
│   │   ├── intensity.py      # limiar, log, potência, fatiamento, equalização
│   │   ├── frequency.py      # Gauss e Butterworth passa-alta/baixa
│   │   ├── spatial.py        # gaussiano, mediana, mín, máx, aguçamento, Laplaciano, Sobel
│   │   ├── restoration.py    # mediana adaptativa
│   │   └── noise.py          # gaussiano, sal, pimenta, sal e pimenta
│   └── gui/
│       ├── main_window.py    # menu, lista de operações, abrir/salvar
│       ├── param_panel.py    # gera sliders/spinbox a partir de Param
│       ├── image_view.py     # original + resultado(s) com zoom
│       ├── plot_view.py      # histogramas/espectro
│       └── worker.py         # QThread que executa a operação
└── tests/
```

## Arquitetura: operações plugáveis

Cada processo é um objeto `Operation` que declara seus parâmetros; a interface gera os controles sozinha. Quem implementa um processo só escreve uma função que recebe um `ndarray` e devolve um `Result`, e a registra.

```python
# src/pdi/core/types.py
from dataclasses import dataclass, field
from typing import Callable, Literal
import numpy as np

@dataclass
class Param:
    name: str                    # chave passada à função: "sigma"
    label: str                   # texto na UI: "Desvio padrão σ"
    kind: Literal["int", "float", "bool", "choice"]
    default: float | int | bool | str
    min: float | None = None
    max: float | None = None
    step: float | None = None
    choices: list[str] | None = None
    odd_only: bool = False       # tamanho de janela (3, 5, 7...)

@dataclass
class Result:
    images: list[tuple[str, np.ndarray]]          # [("Equalizada", img), ...] uint8
    plots: list[tuple[str, dict]] = field(default_factory=list)
    # ex.: ("Histograma original", {"type": "hist", "data": h})
    #      ("Espectro + filtro", {"type": "image", "data": espectro})
    info: dict[str, str] = field(default_factory=dict)  # métricas em texto

@dataclass
class Operation:
    id: str
    name: str                    # "Filtro Butterworth passa-baixa"
    category: str                # "Frequência"
    supports: set[str]           # {"gray"}, {"rgb"} ou {"gray", "rgb"}
    params: list[Param]
    run: Callable[..., Result]   # run(img: np.ndarray, **params) -> Result
```

Exemplo de operação registrada:

```python
from pdi.core.registry import register

def log_transform(img, c=1.0):
    r = img.astype(np.float64)
    s = c * np.log1p(r)
    return Result(images=[("Log", to_uint8(s, normalize=True))])

register(Operation(
    id="log", name="Transformação logarítmica", category="Intensidade",
    supports={"gray", "rgb"},
    params=[Param("c", "Ganho c", "float", 1.0, 0.1, 50.0, 0.1)],
    run=log_transform))
```

### Regras do contrato

- Entrada sempre `uint8`: shape `(H, W)` para cinza ou `(H, W, 3)` para RGB. A função **nunca altera** a imagem recebida.
- Saída sempre `uint8` em `Result.images`. A conversão fica em `utils.to_uint8(x, normalize=True|False)` (clip ou reescala para 0–255).
- Operações que valem para RGB usam `utils.per_channel(f)`, que aplica `f` canal a canal. O decorador vale para funções que devolvem `ndarray`, não `Result`.
- Em operações com `normalize=True` em RGB, normalizar **depois** de juntar os canais, para não alterar as cores.
- Toda operação espacial tem o parâmetro `ksize` (ímpar, 3 a 31), como exige o enunciado.
- Nomes de parâmetros padronizados: `ksize`, `sigma`, `c`, `gamma`, `d0`, `order`.
- Padding de borda padrão: `cv2.BORDER_REFLECT`.
- A interface desabilita na lista as operações cujo `supports` não contém o tipo da imagem carregada.

## Operações

A coluna Cinza/RGB corresponde ao campo `supports` e define o que a interface desabilita. Operações definidas sobre intensidade única (limiar, fatiamento, equalização, Sobel) funcionam só em cinza; filtros e transformações pontuais em RGB são aplicados canal a canal.

| # | Operação | Dono | Parâmetros na UI | Cinza | RGB | Saída exibida |
|---|---|---|---|---|---|---|
| 1 | Decomposição RGB | A | — | não | sim | 3 imagens R, G, B |
| 2 | Decomposição HSV | A | — | não | sim | 3 imagens H, S, V |
| 3 | Limiarização | B | k (0–255) | sim | não | binária + histograma com k marcado |
| 4 | Transformação log | B | c | sim | sim | resultado |
| 5 | Transformação de potência | B | c, γ | sim | sim | resultado + curva s = c·r^γ |
| 6 | Equalização de histograma | B | — | sim | não | equalizada + histogramas antes e depois |
| 7 | Fatiamento por intensidade | B | A, B, fundo (preservar/zero) | sim | não | resultado |
| 8 | Gaussiano passa-baixa | B | D₀ | sim | sim | resultado + espectro + máscara |
| 9 | Gaussiano passa-alta | B | D₀ | sim | sim | resultado + espectro + máscara |
| 10 | Butterworth passa-baixa | B | D₀, ordem n | sim | sim | resultado + espectro + máscara |
| 11 | Butterworth passa-alta | B | D₀, ordem n | sim | sim | resultado + espectro + máscara |
| 12 | Média gaussiana | C | σ, janela | sim | sim | resultado |
| 13 | Mediana | C | janela | sim | sim | resultado |
| 14 | Mínimo | C | janela | sim | sim | resultado |
| 15 | Máximo | C | janela | sim | sim | resultado |
| 16 | Máscara de aguçamento | C | ganho k, σ, janela | sim | sim | resultado + máscara |
| 17 | Realce por Laplaciano | C | janela (3 ou 5), vizinhança 4 ou 8 | sim | sim | realçada + Laplaciano ajustado |
| 18 | Gradiente de Sobel | C | janela (3) | sim | não | magnitude (+ Gx, Gy) |
| 19 | Mediana adaptativa | C | S_max | sim | sim | resultado |
| 20 | Ruído gaussiano | C | média, desvio | sim | sim | resultado |
| 21 | Ruído sal | C | probabilidade | sim | sim | resultado |
| 22 | Ruído pimenta | C | probabilidade | sim | sim | resultado |
| 23 | Ruído sal e pimenta | C | Ps, Pp | sim | sim | resultado |

**Pontos a confirmar com o professor:**
- "Intensidade e distribuição" no ruído gaussiano: assumimos média e desvio.
- "Distribuição" no sal e pimenta: assumimos as proporções Ps e Pp.
- Limiarização e fatiamento devem ficar desabilitados em imagens RGB?

## Divisão de tarefas

### Pessoa A: Interface, integração e cor
- Janela principal: abrir `.png`, lista de operações por categoria, salvar resultado em novo `.png`.
- `image_io.py`: detectar cinza 8 bits vs RGB 24 bits (converter paleta/RGBA para um dos dois e avisar).
- Desabilitar operações não suportadas pelo tipo de imagem carregada.
- `param_panel.py`: slider + campo numérico para cada `Param`; botão Aplicar (ou pré-visualização ao soltar o slider).
- Visualização: original sempre visível ao lado do(s) resultado(s), em grade quando houver 3 imagens, com zoom; aba de gráficos; painel de info.
- `worker.py`: execução em `QThread` com indicador de progresso e tempo de execução.
- Operações: decomposição RGB e HSV.
- Empacotamento: `run.sh` / `run.bat`, README, teste em máquina limpa.

### Pessoa B: Transformações de intensidade e domínio da frequência
- Limiarização, log, potência, fatiamento por intensidade.
- Equalização de histograma com histogramas antes/depois em `Result.plots`.
- Filtros gaussianos passa-baixa e passa-alta (D₀).
- Filtros Butterworth passa-baixa e passa-alta (D₀, ordem n).
- Base comum de frequência: padding, FFT, centralização, grade D(u,v), retorno ao espaço; exibir espectro e máscara do filtro como extra.

### Pessoa C: Filtros espaciais, restauração e ruído
- Filtro de média gaussiana, mediana, mínimo e máximo.
- Máscara de aguçamento / high-boost.
- Realce por Laplaciano (imagem realçada + Laplaciano ajustado para 0–255).
- Gradiente de Sobel (magnitude, com Gx e Gy como extra).
- Mediana adaptativa (S_max), vetorizada com `sliding_window_view`.
- Ruído gaussiano aditivo, sal, pimenta e sal e pimenta.

### Em comum
- Fechar `core/` na Fase 0.
- Escrever testes `pytest` das próprias operações.
- Revisar o código de outra pessoa (A revisa B, B revisa C, C revisa A).

## Cronograma

| Fase | Período | Conteúdo |
|---|---|---|
| **0: Contrato** | Dias 1 e 2 | `types.py`, `registry.py`, `utils.py`, regras cinza/RGB, imagens de teste, repositório e pytest |
| **1: Implementação** | Semanas 1 e 2 | A: janela, abrir/salvar, painel de parâmetros, RGB/HSV, operação falsa para testar. B: intensidade, base FFT, Gauss e Butterworth. C: filtros espaciais, Laplaciano, Sobel, mediana adaptativa, ruídos |
| **2: Integração** | Semana 3 | Integrar operações de B e C na GUI, `QThread` + tempo, desabilitar por tipo, testes pytest, otimização, revisão cruzada |
| **3: Polimento e ensaio** | Semana 4 | `run.sh`/`run.bat`, teste em PC limpo, simulado com 4 processos sorteados, todos explicam tudo |

## Fluxo de Git

- Um repositório no GitHub, uma branch por pessoa e merge na `main` só por pull request aprovado por outro membro.
- Branches: `feat/gui` (A), `feat/intensidade-freq` (B), `feat/espacial-ruido` (C).
- Mudança em `core/` exige aprovação dos três.
- PRs pequenos (uma operação ou tela por PR), para a revisão servir de estudo.
- `pytest` precisa passar antes do merge; cada operação tem ao menos um teste (ex.: Butterworth com D₀ enorme devolve a imagem quase igual; mediana remove sal e pimenta de 5%).

## Preparação para a avaliação

A avaliação tem dois eixos: qualidade técnica (4 processos sorteados, cada um vale 1 ponto, mais 1 ponto de experiência de uso) e perguntas individuais sobre qualquer processo. Por isso:

- Cada dono escreve uma ficha de 5 linhas por operação (fórmula, efeito de cada parâmetro, resultado esperado).
- Na Fase 3, cada pessoa apresenta aos outros dois os processos que implementou.
- Simulado: um sorteia 4 processos e parâmetros, outro executa, o terceiro faz perguntas do tipo "o que acontece se γ > 1?".
- Medir o tempo de cada operação em uma imagem 1024×1024; nada acima de ~2 s.