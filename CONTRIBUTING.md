# Contribuindo

## Ambiente de desenvolvimento

```bash
python3 -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt                        # projeto em modo editável + pytest
pytest
```

As dependências e suas versões mínimas ficam só em `pyproject.toml` (seção `dependencies` e extra `dev`). Para mudar uma versão ou adicionar uma biblioteca, edite lá; `requirements.txt` não tem versões próprias.

## Integração contínua

Todo pull request roda `pytest` (Python 3.11 a 3.13 no Linux e 3.12 no Windows) e testa o lançador `run.sh`/`run.bat` via GitHub Actions; o CI também gera o executável (PyInstaller) nos dois sistemas. O release anexa os executáveis. O PR só deve ser mergeado com o CI verde. Para criar um release, publique uma tag `vX.Y.Z` (ver `.github/workflows/release.yml`); lembre de atualizar `version` em `pyproject.toml` antes.

## Documentation Conventions

### Python

Docstrings no estilo **Google**, em **PT-BR**. Regras:

- Todo módulo tem uma docstring no topo (uma linha, ou título + parágrafo curto).
- Toda função/classe pública tem docstring com `Args:`, `Returns:` e, se levantar exceção, `Raises:`.
- Os tipos ficam nas *type hints*; a docstring descreve o significado, não repete o tipo.
- Helpers privados triviais (`_nome` de uma ou duas linhas) não precisam de docstring.

Modelo:

```python
def salt_pepper_noise(img: np.ndarray, ps: float = 0.05, pp: float = 0.05, seed: int | None = None) -> Result:
    """Aplica ruído sal e pimenta.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        ps: Probabilidade de sal (pixel 255).
        pp: Probabilidade de pimenta (pixel 0).
        seed: Semente do gerador, opcional (testes reprodutíveis).

    Returns:
        Result com a imagem ruidosa.

    Raises:
        ValueError: Se ps + pp > 1.
    """
```
