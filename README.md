# projeto-DPI

Aplicativo desktop em Python para aplicar processos de processamento digital de imagens (cor, intensidade, frequência, filtros espaciais, ruído e restauração) a imagens `.png`, ajustando os parâmetros e comparando original e resultado. Projeto da disciplina Introdução ao Processamento Digital de Imagens (UFPB-CI-DSC).

## Overview

O usuário carrega um `.png` (cinza 8 bits ou RGB 24 bits), escolhe um processo, ajusta os parâmetros, vê a imagem original e o(s) resultado(s) e salva o resultado em um novo `.png`. A especificação está em [docs/projeto.pdf](docs/projeto.pdf).

### Status

A janela ainda não existe. Hoje o repositório tem o contrato das operações e 16 das 23 operações previstas, todas testadas:

| Pronto (`ops/`) | Pendente |
|---|---|
| Média gaussiana, mediana, mínimo, máximo, aguçamento, Laplaciano, Sobel, mediana adaptativa, ruídos gaussiano, sal, pimenta e sal e pimenta, filtros Gauss e Butterworth passa-baixa e passa-alta | Interface (PySide6), abrir/salvar PNG, decomposição RGB e HSV, limiar, log, potência, equalização, fatiamento |

O que falta, por pessoa e fase, está em [docs/PLANO.md](docs/PLANO.md), junto com a conferência item a item contra a especificação.

## Quick Start

Pré-requisito: Python 3.11 ou superior.

```bash
./run.sh      # Linux/macOS
.\run.bat     # Windows
```

O script cria o ambiente virtual `.venv`, instala `requirements.txt` e executa `python -m pdi`. Enquanto a interface não existe, o programa só imprime as versões do NumPy e do OpenCV para confirmar que a instalação funcionou:

```
PDI OK: numpy 2.5.5 | opencv 5.1.0
```

## Project Organization

```
projeto-DPI/
├── docs/          # documentation
│   ├── PLANO.md   # plano da equipe e conferência da especificação
│   └── projeto.pdf
├── samples/       # imagens PNG para teste
│   └── TESTE_FORMAS.png
├── src/           # source code
│   └── pdi/
│       ├── core/  # contrato compartilhado (Operation, registro, utilitários)
│       ├── gui/   # interface PySide6 (a implementar)
│       ├── ops/   # operações de processamento, uma por módulo
│       └── __main__.py
├── scripts/       # utilitários (benchmark)
├── tests/         # test suite
├── CONTRIBUTING.md
├── pyproject.toml
├── requirements.txt
├── run.bat
└── run.sh
```

### Key modules

- `core/types.py`: `Param`, `Result` e `Operation`. A interface gera os controles a partir dos `Param` de cada operação.
- `core/registry.py`: lista global; cada módulo de `ops/` registra suas operações ao ser importado.
- `core/utils.py`: `to_uint8` e `per_channel` (aplica uma função canal a canal em RGB).
- `ops/`: `spatial.py`, `noise.py`, `restoration.py` e `frequency.py` prontos; `color.py` vazio; `intensity.py` ainda não existe.

## Main Tools & Stack

| Biblioteca | Versão mín. | Uso |
|---|---|---|
| Python | 3.11 | Linguagem |
| PySide6 | 6.6 | Interface gráfica (ainda não usada no código) |
| opencv-python | 4.9 | Filtros espaciais, Sobel, Laplaciano, HSV, leitura e escrita de PNG |
| NumPy | 1.26 | Mediana adaptativa, ruídos, operações pontuais e de frequência |
| Matplotlib | 3.8 | Histogramas e espectros na interface (ainda não usada no código) |
| pytest | 8 | Testes |

## Usage

### Tests

```bash
.venv/bin/python -m pytest                     # todos (Windows: .venv\Scripts\python -m pytest)
.venv/bin/python -m pytest tests/test_spatial.py
```

Depois do `./run.sh` o `.venv` já existe. A configuração de `pythonpath` está no `pyproject.toml`.

### Aplicar uma operação por código

Enquanto não há interface, as operações podem ser chamadas direto. A entrada é um `ndarray` `uint8` e a saída é um `Result`:

```python
import cv2, numpy as np
import pdi.ops.spatial                      # o import registra as operações
from pdi.core import registry

img = cv2.imdecode(np.fromfile("samples/TESTE_FORMAS.png", np.uint8), cv2.IMREAD_UNCHANGED)
res = registry.get("median").run(img, ksize=5)
cv2.imwrite("saida.png", res.images[0][1])
```

Execute com `PYTHONPATH=src`. `registry.available_for("gray")` e `registry.available_for("rgb")` listam as operações válidas para cada tipo de imagem. Os parâmetros de cada uma estão em `registry.get(id).params`.

### Benchmark

```bash
PYTHONPATH=src .venv/bin/python scripts/benchmark.py     # todas as operações em 1024×1024
```

Imprime o tempo de cada operação em cinza e RGB e sai com código 1 se alguma passar de 2 s (meta do projeto).

### Input format

PNG em cinza 8 bits `(H, W)` ou RGB 24 bits `(H, W, 3)`, sempre `uint8`. Operações definidas sobre intensidade única (por exemplo Sobel) só aceitam cinza.

## Contributing

Mudanças entram na `main` por pull request revisado por outro membro; `core/` exige aprovação dos três. O padrão de docstrings (estilo Google, em PT-BR) está em [CONTRIBUTING.md](CONTRIBUTING.md). Arquitetura, divisão de tarefas e cronograma estão em [docs/PLANO.md](docs/PLANO.md).
