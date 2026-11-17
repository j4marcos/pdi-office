# Contribuindo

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
