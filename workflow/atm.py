"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        If the rest of the chain fails, try again with one note fewer (backtracking).
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        if amount == 0:
            return {}
        most = min(self.count, amount // self.denomination)
        for take in range(most, -1, -1):  # greedy first: as many notes as possible, then fewer
            rest = amount - take * self.denomination
            if rest == 0:
                return {self.denomination: take}
            if self.next is None:
                continue
            try:
                result = self.next.plan(rest)
            except CannotDispenseError:
                continue  # the rest of the chain cannot make it: try with fewer of our notes
            if take > 0:
                result = {self.denomination: take, **result}
            return result
        raise CannotDispenseError(f"cannot make {amount} from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays = [Tray(denomination, count) for denomination, count in sorted(cash.items(), reverse=True)]
        for tray, next_tray in zip(self._trays, self._trays[1:]):
            tray.set_next(next_tray)
        self._head = self._trays[0] if self._trays else None

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance or self._head is None:
            raise InsufficientFundsError(f"the ATM holds {self.balance}, requested {amount}")
        plan = self._head.plan(amount)  # 1) plan: may raise, nothing is taken yet
        for tray in self._trays:        # 2) dispense: only after the plan succeeded
            tray.count -= plan.get(tray.denomination, 0)
        return plan
