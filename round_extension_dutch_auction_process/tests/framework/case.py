import contextlib
import inspect
import io
import os
import re
import sys
import time
import unittest
from dataclasses import dataclass
from dataclasses import field
from typing import Generator

from app.auction.client import Client
from app.auction.process import ActionMessage
from app.auction.process import AuctionProcess
from app.auction.process import Bid
from app.auction.processes import DutchAuctionProcess
from app.auction.processes import RoundsAuctionProcess

_GREEN = "\033[92m"
_RED = "\033[91m"
_YELLOW = "\033[93m"
_BOLD = "\033[1m"
_DIM = "\033[2m"
_RESET = "\033[0m"

# 超过这个轮数仍未结束就判失败，避免死循环把测试卡住
MAX_ROUNDS = 1000


def _to_snake(name: str) -> str:
    return re.sub(r"(?<=[a-z])(?=[A-Z])", "_", name).lower()


class Meta(type(unittest.TestCase)):
    def __new__(mcs, name, bases, namespace):
        cls = super().__new__(mcs, name, bases, namespace)
        for attr_name in dir(cls):
            if attr_name.startswith("_") or attr_name in namespace:
                continue
            snake = _to_snake(attr_name)
            if snake == attr_name:
                continue
            if not hasattr(cls, snake):
                setattr(cls, snake, getattr(cls, attr_name))
        return cls


@dataclass
class _Overtake:
    previous: Bid | None
    current: Bid

    def prev_client(self) -> Client | None:
        if self.previous is None:
            return None
        return self.previous.client


@dataclass
class _Round:
    number: int
    bids: list[Bid] = field(default_factory=list)
    overtakes: list[_Overtake] = field(default_factory=list)
    leader_before: Bid | None = None

    @property
    def leader_after(self) -> Bid | None:
        if self.overtakes:
            return self.overtakes[-1].current
        return self.leader_before


class _AuctionSpy(Client):
    def __init__(self, process: AuctionProcess) -> None:
        super().__init__()
        self.rounds: list[_Round] = []
        self._current_round: _Round | None = None
        self._current_leader: Bid | None = None

        original_join = process.join

        def spying_join(participant: Client) -> None:
            original_act = participant.act

            def spying_act() -> list:
                actions = original_act()
                if self._current_round is not None:
                    for action in actions:
                        if (
                            isinstance(action, tuple)
                            and len(action) == 2
                            and action[0] == ActionMessage.BID
                        ):
                            self._current_round.bids.append(action[1])
                return actions

            participant.act = spying_act
            original_join(participant)

        process.join = spying_join

    def notify(self, message: str, data: object) -> None:
        match (message, data):
            case (AuctionProcess.MESSAGE_BID_OVERTAKEN, Bid()):
                if self._current_round is not None:
                    self._current_round.overtakes.append(
                        _Overtake(previous=self._current_leader, current=data)  # type: ignore[arg-type]
                    )
                self._current_leader = data  # type: ignore[assignment]
            case (AuctionProcess.MESSAGE_WINNER, _) | (
                AuctionProcess.MESSAGE_NO_WINNER,
                _,
            ):
                self._finalize_current_round()

    def act(self) -> list:
        self._finalize_current_round()
        if len(self.rounds) >= MAX_ROUNDS:
            raise AssertionError(f"已经跑了 {MAX_ROUNDS} 轮还没结束，可能死循环了")
        self._current_round = _Round(
            number=len(self.rounds),
            leader_before=self._current_leader,
        )
        return []

    def _finalize_current_round(self) -> None:
        if self._current_round is not None:
            self.rounds.append(self._current_round)
            self._current_round = None

    def all_rounds(self) -> list[_Round]:
        # 拍卖结束时没有广播结果的话，最后一轮还没收尾，这里一并算上
        if self._current_round is not None:
            return [*self.rounds, self._current_round]
        return self.rounds


class RoundContext:
    def __init__(self, case: "AuctionCase", round: int) -> None:
        self._case = case
        self._round = round

    def assert_bid(self, client: Client, amount: int | None = None) -> None:
        self._case.assert_bid(self._round, client, amount)

    def assert_winner(self, client: Client) -> None:
        self._case.assert_winner(self._round, client)

    def assert_overtaken_by(self, old: Client | None, new: Client) -> None:
        self._case.assert_overtaken_by(self._round, old, new)

    def assert_no_bids(self, client: Client | None = None) -> None:
        self._case.assert_no_bids(self._round, client)

    def assert_no_overtakes(self) -> None:
        self._case.assert_no_overtakes(self._round)

    def assert_price(self, price: int) -> None:
        self._case.assert_price(self._round, price)


class AuctionCase(unittest.TestCase, metaclass=Meta):
    def __dir__(self) -> list[str]:
        return [name for name in super().__dir__() if name == _to_snake(name)]

    def set_up(self) -> None:
        pass

    def tear_down(self) -> None:
        pass

    def setUp(self) -> None:
        self.set_up()

    def tearDown(self) -> None:
        self.tear_down()

    def add_clients(self, process: AuctionProcess, *clients: Client) -> None:
        self._spy = _AuctionSpy(process)

        process.join(self._spy)

        for client in clients:
            process.join(client)

    def assert_rounds(self, count: int) -> None:
        actual = len(self._spy.all_rounds())
        if actual != count:
            self.fail(f"期望跑 {count} 轮，实际跑了 {actual} 轮")

    def assert_won(
        self,
        process: RoundsAuctionProcess | DutchAuctionProcess,
        client: Client,
        amount: int,
    ) -> None:
        bid = process.highest_bid
        if bid is None:
            self.fail("没有成交")
        if bid.client != client:
            self.fail(f"期望 {client} 成交，实际是 {bid.client}")
        if bid.amount != amount:
            self.fail(f"期望成交价 {amount}，实际是 {bid.amount}")

    def assert_winner(self, round: int, client: Client) -> None:
        leader = self._get_round(round).leader_after
        if leader is None:
            self.fail(f"第 {round} 轮结束时没有领先者")
        if leader.client != client:
            self.fail(f"期望第 {round} 轮由 {client} 领先，实际是 {leader.client}")

    def assert_overtaken_by(self, round: int, old: Client | None, new: Client) -> None:
        for overtake in self._get_round(round).overtakes:
            if overtake.prev_client() == old and overtake.current.client == new:
                return
        self.fail(f"第 {round} 轮没有出现 {new} 超过 {old}")

    def assert_bid(self, round: int, client: Client, amount: int | None = None) -> None:
        for bid in self._get_round(round).bids:
            if bid.client == client:
                if amount is None or bid.amount == amount:
                    return
                self.fail(f"{client} 在第 {round} 轮出价 {bid.amount}，期望 {amount}")
        self.fail(f"{client} 在第 {round} 轮没有出价")

    def assert_no_bids(self, round: int, client: Client | None = None) -> None:
        if client is None:
            bids = self._get_round(round).bids
            if bids:
                self.fail(f"期望第 {round} 轮没人出价，实际有 {bids}")
        else:
            for bid in self._get_round(round).bids:
                if bid.client == client:
                    self.fail(f"{client} 在第 {round} 轮出价了")

    def assert_no_overtakes(self, round: int) -> None:
        overtakes = self._get_round(round).overtakes
        if overtakes:
            self.fail(f"期望第 {round} 轮没有人超过领先者，实际有 {overtakes}")

    @contextlib.contextmanager
    def in_round(self, round: int) -> Generator["RoundContext"]:
        yield RoundContext(self, round)

    def assert_price(self, round: int, price: int) -> None:
        leader = self._get_round(round).leader_after
        if leader is None:
            self.fail(f"第 {round} 轮结束时没有领先者")
        if leader.amount != price:
            self.fail(f"期望第 {round} 轮价格 {price}，实际是 {leader.amount}")

    def _get_round(self, round: int) -> _Round:
        rounds = self._spy.all_rounds()
        for r in rounds:
            if r.number == round:
                return r
        self.fail(f"找不到第 {round} 轮，现有轮次：{[r.number for r in rounds]}")


class Runner:
    def __init__(
        self, stream: io.TextIOBase | None = None, show_output: bool = False
    ) -> None:
        self.stream: io.TextIOBase = stream or sys.stdout  # type: ignore[assignment]
        self.show_output = show_output

    def run(self, suite: unittest.TestSuite) -> unittest.TestResult:
        tests = self._ordered(self._flatten(suite))
        result = unittest.TestResult()

        self._write(f"\n{self._fmt('正在运行测试…', _DIM)}\n")
        total_start = time.monotonic()
        current_group: str | None = None

        for test in tests:
            group = self._group_title(test)
            if group != current_group:
                self._write(f"\n{self._fmt(group, _BOLD)}\n")
                current_group = group

            label = test._testMethodName
            description = test.shortDescription()
            if description:
                label = f"{description}  {self._fmt(label, _DIM)}"

            failures_before = len(result.failures)
            errors_before = len(result.errors)
            skips_before = len(result.skipped)

            t_start = time.monotonic()
            if self.show_output:
                test.run(result)
            else:
                with contextlib.redirect_stdout(io.StringIO()):
                    test.run(result)
            elapsed_ms = (time.monotonic() - t_start) * 1000

            if len(result.errors) > errors_before:
                self._write(f"  {self._fmt('ERR ', _RED + _BOLD)}  {label}\n")
                self._print_traceback(result.errors[-1][1])
            elif len(result.failures) > failures_before:
                self._write(f"  {self._fmt('FAIL', _RED + _BOLD)}  {label}\n")
                self._print_traceback(result.failures[-1][1])
            elif len(result.skipped) > skips_before:
                reason = result.skipped[-1][1]
                self._write(
                    f"  {self._fmt('skip', _YELLOW)}  {label}  {self._fmt(f'({reason})', _DIM)}\n"
                )
            else:
                self._write(
                    f"  {self._fmt('pass', _GREEN)}  {label}  {self._fmt(f'{elapsed_ms:.0f}ms', _DIM)}\n"
                )

        total_elapsed = time.monotonic() - total_start
        self._write("\n")
        self._write_summary(result, total_elapsed)
        self._write("\n")

        return result

    def _write(self, text: str) -> None:
        self.stream.write(text)
        self.stream.flush()

    def _fmt(self, text: str, *codes: str) -> str:
        if hasattr(self.stream, "isatty") and self.stream.isatty():
            return "".join(codes) + text + _RESET
        return text

    def _print_traceback(self, tb: str) -> None:
        lines = tb.splitlines()
        file_re = re.compile(r'^\s+File "(.+)", line (\d+)')
        caret_re = re.compile(r"^[~^ ]+$")

        location = None
        call_source = None
        for i, line in enumerate(lines):
            m = file_re.match(line)
            if m:
                path, lineno = m.group(1), m.group(2)
                if (
                    "framework" not in path
                    and "unittest" not in path
                    and "site-packages" not in path
                ):
                    if i + 1 < len(lines):
                        src = lines[i + 1].strip()
                        if src and not caret_re.fullmatch(src):
                            location = f"{os.path.relpath(path)}:{lineno}"
                            call_source = src

        error_line = next(
            (
                l.strip()
                for l in reversed(lines)
                if l.strip() and not l.startswith(" ") and not l.startswith("Traceback")
            ),
            "",
        )

        if location:
            self._write(f"         {self._fmt(location, _DIM)}\n")
        if call_source:
            self._write(f"         {self._fmt(call_source, _DIM)}\n")
        self._write(f"         {self._fmt(error_line, _RED)}\n")

    def _write_summary(self, result: unittest.TestResult, elapsed: float) -> None:
        total = result.testsRun
        failed = len(result.failures) + len(result.errors)
        skipped = len(result.skipped)
        passed = total - failed - skipped

        if failed == 0:
            summary = self._fmt(f"  共 {total} 条，通过 {passed} 条", _GREEN + _BOLD)
        else:
            summary = (
                self._fmt(f"  共 {total} 条，通过 {passed} 条", _GREEN + _BOLD)
                + "，"
                + self._fmt(f"失败 {failed} 条", _RED + _BOLD)
            )
        if skipped:
            summary += f"，{self._fmt(f'跳过 {skipped} 条', _YELLOW)}"

        self._write(f"{summary}  {self._fmt(f'{elapsed:.2f}s', _DIM)}\n")

    def _group_title(self, test: unittest.TestCase) -> str:
        # 用测试类的 docstring 第一行做分组标题，比如「任务 1：轮次延长」
        if type(test).__name__ == "_FailedTest":
            return "无法导入的测试文件"
        doc = type(test).__doc__
        if doc and doc.strip():
            return doc.strip().splitlines()[0]
        return type(test).__name__

    def _ordered(self, tests: list[unittest.TestCase]) -> list[unittest.TestCase]:
        # 测试类按文件顺序排，类里的方法按书写顺序排
        class_order: dict[type, int] = {}
        for test in tests:
            class_order.setdefault(type(test), len(class_order))

        def line_of(test: unittest.TestCase) -> int:
            try:
                method = getattr(type(test), test._testMethodName)
                return inspect.getsourcelines(method)[1]
            except AttributeError, OSError, TypeError:
                return 0

        return sorted(tests, key=lambda t: (class_order[type(t)], line_of(t)))

    def _flatten(self, suite: unittest.TestSuite) -> list[unittest.TestCase]:
        tests: list[unittest.TestCase] = []
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                tests.extend(self._flatten(item))
            else:
                tests.append(item)
        return tests
