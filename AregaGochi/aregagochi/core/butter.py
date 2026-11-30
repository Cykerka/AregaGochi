"""Общий тайминг масляного номера для обеих сцен."""

from aregagochi import config


class ButterMeal:
    def __init__(self) -> None:
        self.bites_left = 0
        self.elapsed = 0.0

    @property
    def has_unwrapped(self) -> bool:
        return self.bites_left > 0 and self.elapsed >= config.BUTTER_SIT_SECONDS

    def start(self) -> None:
        self.bites_left = config.BUTTER_BITES
        self.elapsed = 0.0

    def cancel(self) -> None:
        self.bites_left = 0

    def advance(self, dt: float) -> int:
        """Вернуть число укусов за кадр, включая пропущенное при задержке."""
        if not self.bites_left:
            return 0
        self.elapsed += dt
        chewed = max(0, int((self.elapsed - config.BUTTER_SIT_SECONDS) / config.BUTTER_BITE_SECONDS))
        bites = max(0, min(self.bites_left, chewed - (config.BUTTER_BITES - self.bites_left)))
        self.bites_left -= bites
        return bites
