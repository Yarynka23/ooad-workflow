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
        if not isinstance(tray, Tray):
            raise TypeError("next tray must be a Tray")
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        if amount < 0:
            raise ValueError("amount must not be negative")
        if amount == 0:
            return {}

        maximum = min(self.count, amount // self.denomination)
        for notes in range(maximum, -1, -1):
            remainder = amount - notes * self.denomination
            try:
                plan = {} if remainder == 0 else (
                    self.next.plan(remainder) if self.next is not None else None
                )
            except CannotDispenseError:
                continue
            if plan is not None:
                if notes:
                    plan = dict(plan)
                    plan[self.denomination] = notes
                return plan
        raise CannotDispenseError(f"cannot dispense {amount}")


class ATM:
    """Builds the chain of trays, largest denomination first.

    Withdrawals are all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        if not isinstance(cash, dict):
            raise TypeError("cash must be a dictionary")
        self._trays = [Tray(denomination, count) for denomination, count in sorted(cash.items(), reverse=True)]
        self._head = self._trays[0] if self._trays else None
        for current, following in zip(self._trays, self._trays[1:]):
            current.set_next(following)

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ValueError("amount must be a positive integer")
        if amount > self.balance:
            raise InsufficientFundsError("ATM does not contain enough funds")
        if self._head is None:
            raise CannotDispenseError(f"cannot dispense {amount}")

        plan = self._head.plan(amount)
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
