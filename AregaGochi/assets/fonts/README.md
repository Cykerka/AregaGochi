# Шрифты

Нужен пиксельный TTF **с кириллицей** — маты должны читаться.

- Простой проверенный вариант: **Press Start 2P** (Google Fonts) — пиксельный,
  кириллица есть. Положи `.ttf` в эту папку.
- Любой другой моноширинный/пиксельный шрифт с кириллицей тоже подойдёт.

Загрузка в pygame:
```python
from aregagochi import config
# import pygame
# font = pygame.font.Font(str(config.FONTS_DIR / "имя.ttf"), 16)
```

Важно: путь в `pygame.font.Font` передавать как `str(path)` — pygame
не всегда дружит с Path. Сам путь собирать через config, не руками.
