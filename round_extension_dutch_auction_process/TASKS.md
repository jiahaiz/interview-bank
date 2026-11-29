# 任务 1：轮次延长

`RoundsAuctionProcess` 现在跑完固定的轮数就结束，按最高价成交。可如果几个买家正在互相加价，
拍卖可能在他们加到心理价之前就结束了。

请让 `RoundsAuctionProcess` 支持两种拍卖：

- **固定轮数**：现在的行为，总轮数固定。
- **延长**：多两个参数 `threshold` 和 `round_extension`。剩余轮数低于 `threshold` 时如果有客户出价，
  剩余轮数就增加 `round_extension`。

要改的地方在 `app/auction/processes.py`，已用 `TODO 任务 1` 标出。

---

# 任务 2：荷兰式拍卖

`RoundsAuctionProcess` 是升价拍卖。我们还想要一种降价拍卖，叫荷兰式拍卖：价格从起拍价开始，
每轮下降固定的金额。第一个接受当轮价格的客户成交，拍卖结束；如果价格降到底价仍没人接受，拍卖也结束，流拍。

- 客户端仍然用出价（`ActionMessage.BID`）表示接受：出价金额不低于当轮价格，就算接受。
- 成交价是当轮价格。
- 第一轮的价格就是起拍价；底价那一轮也要挂出来。

`app/auction/processes.py` 里已经给出了 `DutchAuctionProcess` 的类和构造参数，要实现的地方已用 `TODO 任务 2` 标出。

---

# 测试过程

- `bin/test`：运行单元测试
- `uv run -m app`：运行三个拍卖场景的演示
