"""After the verdict, plot only the quantities the record establishes."""

from html import escape


def segments(values, labels, title):
    allv = sum(values)
    assert allv > 0 and len(values) == len(labels) and min(values) >= 0
    sub = "".join(
        f'<span class="seg s{j}" style="flex:{v}"></span>' for j, v in enumerate(values)
    )
    key = "".join(
        f'<span><i class="s{j}"></i>{escape(label)} <b>{v:,}</b></span>'
        for j, (v, label) in enumerate(zip(values, labels))
    )
    return f'<div class="plot"><b>{escape(title)}</b><div class="segments" aria-hidden="true">{sub}</div><div class="legend">{key}</div></div>'


def cells(columns, values, title):
    return (
        f'<div class="plot"><b>{escape(title)}</b><div class="units">'
        + "".join(
            f"<div><small>{escape(lbl)}</small><strong>{value}</strong></div>"
            for lbl, value in zip(columns, values)
        )
        + "</div></div>"
    )


def grid(rows, headers, title):
    return (
        '<div class="plot"><table><caption>'
        + escape(title)
        + "</caption><thead><tr>"
        + "".join(f'<th scope="col">{k}</th>' for k in headers)
        + "</tr></thead><tbody>"
        + "".join(
            '<tr><th scope="row">'
            + a
            + "</th>"
            + "".join(f"<td>{v}</td>" for v in ns)
            + "</tr>"
            for a, *ns in rows
        )
        + "</tbody></table></div>"
    )


def cash(v, i):
    values = ([2960, 1520, 80, 560, 960, 1200], [2960, 1520, 80, -1360, -2800, -4240])[
        v
    ]
    cols = [("第 " + str(j) + " 天", "Day " + str(j))[i] for j in range(1, 7)]
    label = ("每天刚付完款，尚未收当日回款", "Balance after paying, before receipts")[i]
    bars = ""
    for k, n in zip(cols, values):
        pos = "pos" if n >= 0 else "neg"
        bars += f'<span>{k}</span><div aria-hidden="true"><i class="{pos}" style="width:{abs(n) / 86:.4f}%"></i></div><b>{n:,}</b>'
    return (
        f'<div class="plot"><b>{label}</b><div class="balancebars">{bars}</div></div>'
    )


def chart(name, i, v):
    def t(z, e):
        return (z, e)[i]

    if name == "cash":
        return cash(v, i)
    if name == "calls":
        k = (755, 719)[v]
        return grid(
            [
                [t("甲完成", "A done"), k, 786 - k],
                [t("甲没完成", "A missed"), 786 - k, k - 672],
            ],
            [
                t("900 题", "900 calls"),
                t("乙完成", "B done"),
                t("乙没完成", "B missed"),
            ],
            t("按同一道题配对", "Call-by-call overlap"),
        )
    if name == "stock":
        return grid(
            [
                [t("一", "S1"), *([0, 20, 0], [20, 0, 0])[v]],
                [t("二", "S2"), 20, 0, 0],
                [t("三", "S3"), *([20, 0, 20], [0, 20, 20])[v]],
            ],
            t(["场地", "甲", "乙", "丙"], ["Site", "A", "B", "C"]),
            t("库存按场地和采集员拆开", "Inventory by site and operator"),
        )
    if name == "click":
        return cells(
            ["I", "II", "III", "IV"],
            ([10, 11, 11, 11], [8, 12, 11, 12])[v],
            t("各布局命中数 · 每种 12 次", "Hits by layout · 12 attempts each"),
        )
    if name == "mix":
        counts = ([20, 80], [80, 20])[v]
        return grid(
            [
                [t("套环", "Ring"), counts[0], "14 / 30", "18 / 30"],
                [t("堆叠", "Stack"), counts[1], "13 / 30", "8 / 30"],
            ],
            t(["任务", "订单", "甲", "乙"], ["Task", "Orders", "A", "B"]),
            t("订单组合和试验结果", "Order mix and historical trials"),
        )
    if name == "rank":
        return grid(
            [
                [t("全部", "All"), "568,613", "775,008"],
                [t("同组", "Same"), ("9,433", "7,482")[v], "12,777"],
            ],
            t(["范围", "计分", "配对数"], ["Set", "Points", "Pairs"]),
            t("成功分高得 1 分，同分得半分", "One point per win, half for a tie"),
        )
    if name == "payout":
        return grid(
            [
                [t("表一", "Sheet 1"), "T1", "T2", "T3"],
                [t("表二", "Sheet 2"), "T1", ("T2", "T4")[v], "T3"],
            ],
            ["USD", "72.50", "24.00", "−4.00"],
            t("逐个金额配回交易号", "Transaction IDs by amount"),
        )
    if name == "renew":
        m = (25, 45)[v]
        return segments(
            [120 - m, m],
            t(["在原名单", "不在原名单"], ["Original", "Other"]),
            t("120 位月底客户", "All 120 end-of-month payers"),
        )
    if name == "merge":
        late = (0, 21)[v]
        return segments(
            [139 - late, late, 3],
            t(
                ["首周内", "其后三周", "截至 28 天未合并"],
                ["Week 1", "Weeks 2–4", "Unmerged by day 28"],
            ),
            t("142 份变更", "All 142 changes"),
        )
    if name == "reach":
        k = (4000, 1000)[v]
        return segments(
            [k, 5000 - k, k],
            t(
                ["仅第一场", "两场都看", "仅第二场"],
                ["First only", "Both", "Second only"],
            ),
            t("按读者去重", "Distinct readers"),
        )
    if name == "clock":
        m = (120, 144)[v]
        return segments(
            [190 - m, m],
            t(["期限内开工", "开工已过期"], ["Started on time", "Started late"]),
            t("190 单成功但超时", "190 late successes"),
        )
    if name == "repeat":
        return segments(
            ([18, 2], [15, 5])[v],
            t(["五次全过", "至少失败一次"], ["All five", "At least one miss"]),
            t("按 20 项流程计", "All 20 workflows"),
        )
    raise ValueError(name)
