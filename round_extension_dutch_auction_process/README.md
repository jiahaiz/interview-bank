## 概述

这是一个按轮次进行的小型拍卖系统，大致模仿 websocket 的推拉模式。客户端加入拍卖进程（`AuctionProcess`），
各自按自己的策略出价，争取赢下拍卖。比如每轮都出满价、只在最后一轮狙击，或者只看不买、把过程打印出来。

要完成的任务见 [TASKS.md](TASKS.md)。

### 目录结构

```
app/
  __main__.py            演示入口：依次跑三个拍卖场景
  auction/
    client.py            客户端抽象基类 Client
    clients.py           具体客户端：AllInClient、OutbidClient、SniperClient、TattlerClient
    process.py           拍卖进程抽象基类 AuctionProcess，以及 Bid、动作类型、消息名
    processes.py         具体拍卖：RoundsAuctionProcess（固定轮数）、DutchAuctionProcess（待实现）

tests/
  __main__.py            自定义测试运行器（基于 unittest）
  framework/             测试基类 AuctionCase，以及监听拍卖过程、做断言的工具
  client_tests.py        原有测试：几种客户端的出价策略
  task1_round_extension_tests.py  任务 1 的测试
  task2_dutch_auction_tests.py    任务 2 的测试
```

### 运行演示

```shell
uv run -m app
```

只跑其中一个场景：

```shell
uv run -m app 固定
uv run -m app 延长
uv run -m app 荷兰
```

## 测试

测试用 `unittest` 编写，通过自定义运行器（`tests/__main__.py`）执行：自动找出所有 `*_tests.py` 文件，
支持只跑某个文件、类、方法或某一行，并彩色显示通过和失败。

运行全部测试：
```shell
bin/test
```

只跑某个文件、类、方法或某一行：
```shell
bin/test tests/client_tests.py
bin/test tests/client_tests.py::ClientTests
bin/test tests/client_tests.py::ClientTests::test_sniper_equal_bid
bin/test tests/client_tests.py:41
```

显示测试里的打印输出：
```shell
bin/test --with-output
```

`bin/test` 只是对 `uv run python -m tests` 的一层包装，直接用后者也可以。
