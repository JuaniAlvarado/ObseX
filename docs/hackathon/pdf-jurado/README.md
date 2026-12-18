# Explicación para el jurado

Dos páginas A4 que acompañaron la presentación del 9/12/2026. `jurado.html` es la fuente; el PDF se genera abriéndola en
Chromium e imprimiendo a PDF sin márgenes y con fondos, o con Playwright:

```python
from playwright.sync_api import sync_playwright
from pathlib import Path
d = Path("docs/hackathon/pdf-jurado").resolve()
with sync_playwright() as pw:
    nav = pw.chromium.launch(); pag = nav.new_page()
    pag.goto((d / "jurado.html").as_uri()); pag.wait_for_load_state("networkidle")
    pag.pdf(path=str(d / "ObseX - Desafio H02 - Explicacion para el jurado.pdf"), format="A4", print_background=True,
            margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
    nav.close()
```

- Las capturas son de la aplicación en modo de prueba y muestran solo la interfaz, sin resultados de la IA.
- El logo es una aproximación del de la presentación; falta reemplazarlo por el archivo del diseñador.
- Si cambia el texto, verificar que cada página siga entrando en una hoja.
