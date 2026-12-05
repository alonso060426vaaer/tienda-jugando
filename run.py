"""Arranque en desarrollo: python run.py"""

import uvicorn

from app.config import DIRECTORIO_RAIZ, config

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=config.debug,
        # Funciona igual aunque se lance desde otra carpeta.
        app_dir=str(DIRECTORIO_RAIZ),
        reload_dirs=[str(DIRECTORIO_RAIZ / "app")],
        log_level="debug" if config.debug else "info",
    )
