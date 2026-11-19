# pdi-office

[![CI](https://github.com/j4marcos/pdi-office/actions/workflows/ci.yml/badge.svg)](https://github.com/j4marcos/pdi-office/actions/workflows/ci.yml)

Aplicativo desktop em Python para aplicar processos de processamento digital de imagens (cor, intensidade, frequência, filtros espaciais, ruído e restauração) a imagens `.png`, ajustando os parâmetros e comparando original e resultado. Projeto da disciplina Introdução ao Processamento Digital de Imagens (UFPB-CI-DSC).

## Overview

O usuário carrega um `.png` (cinza 8 bits ou RGB 24 bits), escolhe um processo, ajusta os parâmetros, vê a imagem original e o(s) resultado(s) e salva o resultado em um novo `.png`. A especificação está em [docs/projeto.pdf](docs/projeto.pdf).

### Status

A janela (PySide6) está pronta e usa todas as operações registradas. Hoje o repositório tem o contrato das operações, a leitura e escrita de PNG, o worker em segundo plano, a interface e as 23 operações previstas, todas testadas:

| Pronto (`ops/`) | Pendente |
|---|---|
| Interface (`gui/`), média gaussiana, mediana, mínimo, máximo, aguçamento, Laplaciano, Sobel, mediana adaptativa, ruídos gaussiano, sal, pimenta e sal e pimenta, filtros Gauss e Butterworth passa-baixa e passa-alta, decomposição RGB e HSV, transformações logarítmica e de potência, limiarização, equalização de histograma, fatiamento por intensidade | Nada: as 23 operações e a janela estão prontas |

O que falta, por pessoa e fase, está em [docs/PLANO.md](docs/PLANO.md), junto com a conferência item a item contra a especificação.

Acompanhamento no GitHub: a issue #14 lista tudo o que o enunciado exige e onde cada item está sendo tratado. Em aberto: documentação (#12) e o ensaio da avaliação.

## Quick Start

### Executável (sem instalar Python)

A cada release, a página de [Releases](https://github.com/j4marcos/pdi-office/releases) traz `pdi-office-linux` e `pdi-office-windows.exe`: baixe e abra. No Linux, dê permissão (`chmod +x pdi-office-linux`) e tenha as bibliotecas do Qt da seção abaixo. O arquivo é grande (~190 MB, inclui Qt, OpenCV e NumPy) e a primeira abertura leva alguns segundos. Para gerar o seu: `pip install -r requirements.txt pyinstaller && python scripts/build_exe.py` (resultado em `dist/`).

### Pelo código-fonte

Pré-requisito: Python 3.11 ou superior.

```bash
./run.sh      # Linux/macOS
.\run.bat     # Windows
```

O script (`scripts/bootstrap.py`) cria o ambiente virtual `.venv`, instala as dependências e executa `python -m pdi`. Nas execuções seguintes ele só reinstala se `pyproject.toml` ou `requirements.txt` mudaram, então abre em menos de um segundo. Para só preparar o ambiente, sem abrir o app: `./run.sh --setup-only`.

Arquivos passados na linha de comando abrem direto em abas: `./run.sh imagem.png outra.png`. Para conferir a instalação sem abrir a janela (é o que o CI faz), `./run.sh --smoke-test` monta a interface sem tela, roda a mediana na imagem de exemplo e imprime:

```
PDI OK: numpy 2.5.5 | opencv 5.1.0 | 23 processos
```

### Linux (Debian/Ubuntu)

Duas dependências do sistema podem faltar em instalações mínimas (contêiner, WSL, servidor). Em uma instalação desktop completa normalmente já estão presentes, e o `run.sh` mostra o comando certo se faltar algo.

```bash
sudo apt install python3 python3-venv          # o venv não vem junto com o python3 no Debian/Ubuntu
sudo apt install libgl1 libegl1 libx11-6 libx11-xcb1 libdbus-1-3 libfontconfig1 libfreetype6 libglib2.0-0 libxcb1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-render0 libxcb-shape0 libxcb-shm0 libxcb-sync1 libxcb-util1 libxcb-xfixes0 libxcb-xkb1 libxkbcommon0 libxkbcommon-x11-0
```

A segunda linha são as bibliotecas que o Qt (PySide6) e o OpenCV carregam (OpenGL, EGL, X11/xcb, fontes). Testado em Ubuntu 24.04 e Debian 12 limpos (Docker): `./run.sh` e uma janela Qt real (plugin xcb, em servidor X virtual) funcionando nos dois; o backend Qt do matplotlib foi conferido no Ubuntu. Em Fedora ou Arch os nomes dos pacotes mudam, mas as bibliotecas são as mesmas.

Se o comando falhar por outro motivo, confira a versão do Python (`python3 --version`; precisa ser 3.11 ou superior).

## Project Organization

```
pdi-office/
├── .github/       # CI e release (GitHub Actions)
│   ├── workflows/
│   │   ├── ci.yml
│   │   └── release.yml
│   └── dependabot.yml
├── docs/          # documentation
│   ├── PLANO.md   # plano da equipe e conferência da especificação
│   └── projeto.pdf
├── samples/       # imagens PNG para teste
│   └── TESTE_FORMAS.png
├── scripts/       # bootstrap.py (lançador), build_exe.py (executável) e benchmark.py
│   ├── benchmark.py
│   └── bootstrap.py
├── src/           # source code
│   └── pdi/
│       ├── core/  # contrato compartilhado (Operation, registro, utilitários)
│       ├── gui/   # interface PySide6
│       ├── ops/   # operações de processamento, uma por módulo
│       └── __main__.py
├── tests/         # test suite
│   ├── test_bootstrap.py
│   ├── test_color.py
│   ├── test_frequecy.py
│   ├── test_image_io.py
│   ├── test_intesity.py
│   ├── test_noise.py
│   ├── test_spatial.py
│   ├── test_utils.py
│   └── test_worker.py
├── .gitignore
├── CONTRIBUTING.md
├── pyproject.toml
├── README.md
├── requirements.txt
├── run.bat
└── run.sh
```

### Key modules

- `core/types.py`: `Param`, `Result` e `Operation`. A interface gera os controles a partir dos `Param` de cada operação.
- `core/registry.py`: lista global; cada módulo de `ops/` registra suas operações ao ser importado.
- `core/utils.py`: `to_uint8` e `per_channel` (aplica uma função canal a canal em RGB).
- `core/image_io.py`: `load_image` (cinza ou RGB `uint8`, com avisos para 16 bits, alfa e paleta) e `save_image` (`.png`).
- `gui/worker.py`: `OperationWorker` (QThread) roda uma operação, mede o tempo e emite `succeeded` ou `failed`.
- `gui/main_window.py`: janela (marca e menu, barra de status, abas, prévia em segundo plano, aplicar, desfazer, exportar, arrastar e soltar). As partes ficam em `operation_list.py` (barra esquerda), `param_panel.py` (barra direita, controles gerados dos `Param`), `image_tab.py` (aba: atual × prévia), `image_view.py` (zoom e arrasto sincronizados), `plot_view.py` (gráficos de `Result.plots`), `welcome.py` (aba nova), `theme.py` (tema escuro) e `icons.py` (ícones SVG embutidos).
- `gui/app.py`: importa todos os módulos de `ops/` (cada operação nova aparece na lista sem mexer na interface), aplica o tema e abre a janela.
- `ops/`: `spatial.py`, `noise.py`, `restoration.py`, `frequency.py`, `color.py` e `intensity.py` (log, potência, limiarização, equalização e fatiamento) prontos.

## Main Tools & Stack

As versões mínimas ficam só em [pyproject.toml](pyproject.toml); `requirements.txt` apenas instala o projeto com as ferramentas de teste (`pip install -r requirements.txt`).

| Biblioteca | Versão mín. | Uso |
|---|---|---|
| Python | 3.11 | Linguagem (CI testa 3.11, 3.12 e 3.13) |
| PySide6 | 6.6 | Interface gráfica (no Python 3.11 a 6.12.0 fica de fora: aborta ao disparar um `QTimer`) |
| opencv-python | 4.9 | Filtros espaciais, Sobel, Laplaciano, HSV, leitura e escrita de PNG |
| NumPy | 1.26 | Mediana adaptativa, ruídos, operações pontuais e de frequência |
| Matplotlib | 3.8 | Histogramas, curvas e espectros na prévia |
| pytest | 8 | Testes (extra `dev`) |

### CI

O GitHub Actions roda a cada push na `main` e em cada pull request ([.github/workflows/ci.yml](.github/workflows/ci.yml)): `pytest` em Python 3.11, 3.12 e 3.13 no Linux e em 3.12 no Windows, o lançador (`scripts/bootstrap.py --smoke-test`, janela sem tela) e o build do executável (`scripts/build_exe.py`, também com `--smoke-test`) em Linux e Windows. No Linux o job instala antes as bibliotecas do Qt (libEGL e outras) da lista acima. Ao publicar uma tag `vX.Y.Z`, [release.yml](.github/workflows/release.yml) roda os testes, gera o pacote (sdist e wheel), constrói os executáveis de Linux e Windows e anexa tudo ao release. O Dependabot propõe atualização mensal de dependências e actions.

## Usage

### Interface

Layout no estilo do VS Code:

- **Barra esquerda**: no topo, logo, nome do app, projeto e o menu ☰ (Arquivo, Editar, Exibir). Abaixo, os processos agrupados por categoria, com busca e contador; clicar no grupo recolhe ou expande (a seta e a quantidade mostram quando está recolhido). Os que não valem para o tipo da imagem aberta (cinza ou RGB) ficam desabilitados.
- **Centro**: uma aba por arquivo. À esquerda a imagem de trabalho (a original, ou o resultado dos processos já aplicados); à direita a prévia do processo selecionado. Quando o processo gera mais de uma saída (canais R, G, B; espectro e máscara; curva) elas aparecem numa faixa de abas logo abaixo das abas de arquivo. Roda do mouse aproxima, arrastar move, duplo clique ajusta; os dois lados andam juntos. A aba nova (`+` ou Ctrl+T) tem o botão "Abrir arquivos…", e arquivos `.png` arrastados para qualquer ponto da janela abrem em abas.
- **Barra direita**: parâmetros gerados a partir dos `Param` (slider + campo; o slider pula para o ponto clicado; escolhas viram botões segmentados e booleanos, interruptores), prévia automática (ou manual), **Aplicar** (a prévia vira a imagem de trabalho, permitindo encadear processos), **Exportar PNG**, **Desfazer**, **Original**, métricas de `Result.info` e histórico da aba.
- **Barra de status**: tipo (cinza 8 bits / RGB 24 bits), dimensões, arquivo e tamanho, avisos da leitura, valor do pixel sob o cursor, tempo da última execução e zoom.

Atalhos: Ctrl+O abrir, Ctrl+T nova aba, Ctrl+S exportar, Ctrl+Enter aplicar, Ctrl+Z desfazer, Ctrl+W fechar aba, Ctrl+B / Ctrl+Alt+B mostrar ou esconder as barras laterais, Ctrl+0 ajustar, Ctrl+1 100%.

### Tests

```bash
.venv/bin/python -m pytest                     # todos (Windows: .venv\Scripts\python -m pytest)
.venv/bin/python -m pytest tests/test_spatial.py
```

Depois do `./run.sh` (ou `./run.sh --setup-only`) o `.venv` já existe com o projeto instalado em modo editável.

### Aplicar uma operação por código

Sem a interface, as operações podem ser chamadas direto. A entrada é um `ndarray` `uint8` e a saída é um `Result`:

```python
import cv2, numpy as np
import pdi.ops.spatial                      # o import registra as operações
from pdi.core import registry

img = cv2.imdecode(np.fromfile("samples/TESTE_FORMAS.png", np.uint8), cv2.IMREAD_UNCHANGED)
res = registry.get("median").run(img, ksize=5)
cv2.imwrite("saida.png", res.images[0][1])
```

Execute com o Python do `.venv`. `registry.available_for("gray")` e `registry.available_for("rgb")` listam as operações válidas para cada tipo de imagem. Os parâmetros de cada uma estão em `registry.get(id).params`.

### Benchmark

```bash
.venv/bin/python scripts/benchmark.py     # todas as operações em 1024×1024
```

Imprime o tempo de cada operação em cinza e RGB e sai com código 1 se alguma passar de 2 s (meta do projeto).

### Input format

PNG em cinza 8 bits `(H, W)` ou RGB 24 bits `(H, W, 3)`, sempre `uint8`. Operações definidas sobre intensidade única (por exemplo Sobel) só aceitam cinza.

## Contributing

Mudanças entram na `main` por pull request revisado por outro membro; `core/` exige aprovação dos três, e o CI precisa passar. O padrão de docstrings (estilo Google, em PT-BR) está em [CONTRIBUTING.md](CONTRIBUTING.md). Arquitetura, divisão de tarefas e cronograma estão em [docs/PLANO.md](docs/PLANO.md).
