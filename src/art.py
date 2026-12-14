"""Original, schematic vector illustrations. Numerical captions carry the data."""

CAPTIONS = {
    "calls": ("两套系统各完成的题数", "tasks done by each system"),
    "cash": ("整单账面净收益", "net gain on the order"),
    "click": ("首次按下命中", "first-press hits"),
    "renew": ("付费客户的净增幅", "net growth in payers"),
    "stock": ("逐条合格的轨迹", "accepted recordings"),
    "payout": ("两张表各自的净额 · USD", "net per statement · USD"),
    "merge": ("28 天内合并的变更", "changes merged in 28 days"),
    "mix": ("两种策略的严格成功次数", "strict successes by policy"),
    "reach": ("两场读者人数之和", "sum of audience counts"),
    "clock": ("成功却超时的订单", "successful but late jobs"),
    "repeat": ("按执行次数的成功率", "success rate per run"),
    "rank": ("全部配对的 AUC", "AUC across all pairs"),
}
INK = "#133e39"
LEAF = "#d7ef88"
WHITE = "#fcfbf4"
PEACH = "#ff9976"
MINT = "#82d5ba"


def wrap(body, rotate=0):
    return (
        f'<svg viewBox="0 0 180 146" aria-hidden="true" focusable="false"><g stroke="{INK}" '
        f'stroke-linecap="round" stroke-linejoin="round" stroke-width="2.8" fill="none" transform="rotate({rotate} 90 73)">{body}</g></svg>'
    )


def rect(x, y, w, h, fill=WHITE, r=8):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def dot(x, y, r=4, fill=LEAF):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def line(d, c=INK, w=3, fill="none"):
    return f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="{fill}"/>'


def ticket(x, y, color):
    return (
        rect(x, y, 65, 90, color)
        + dot(x + 19, y + 19, 7, INK)
        + line(
            f"M{x + 35} {y + 16}h17m-17 7h10m-32 17h37m-37 11h37m-37 11h25m-25 12h15"
        )
    )


def star(x, y):
    return f'<path d="M{x} {y - 10}q2 8 10 10q-8 2-10 10q-2-8-10-10q8-2 10-10" stroke="none" fill="{LEAF}"/>'


def person(x, y, col):
    return line(f"M{x - 17} {y + 29}v-4a17 17 0 0 1 34 0v4z", fill=col) + dot(
        x, y, 12, col
    )


def box(x, y, col):
    return line(f"M{x} {y}l25-12 25 12v29l-25 12-25-12z", fill=col) + line(
        f"M{x} {y}l25 12 25-12m-25 12v29m-12-47 25 12v10"
    )


def art(name):
    if name == "calls":
        b = line(
            "M36 87V72a52 52 0 1 1 104 0v15h-13V70a39 39 0 1 0-78 0v17Z", fill=WHITE
        )
        b += line("M134 96q0 29-38 29", LEAF, 5) + rect(78, 119, 24, 11, PEACH)
        b += (
            rect(24, 66, 25, 40, LEAF)
            + rect(44, 60, 14, 52, MINT)
            + rect(126, 66, 25, 40, LEAF)
            + rect(117, 60, 14, 52, MINT)
        )
        b += line("M68 84v-4m10 13V70m10 31V60m10 32V71m10 15V77", PEACH, 5)
        return wrap(b + star(148, 32), -9)
    if name == "cash":
        b = rect(20, 25, 117, 94, WHITE) + rect(20, 22, 117, 27, LEAF, 7)
        b += line("M42 15v14m70-14v14", PEACH, 8)
        b += "".join(
            dot(43 + j * 21, 66 + i * 18, 4, INK if i == j else MINT)
            for i in range(3)
            for j in range(4)
        )
        b += (
            dot(123, 97, 32, PEACH)
            + dot(123, 97, 23, LEAF)
            + line("M123 83v28m7-21h-10a4 4 0 0 0 0 8h6a4 4 0 0 1 0 8h-10")
        )
        return wrap(b, -6)
    if name == "click":
        b = (
            rect(18, 17, 130, 99, WHITE)
            + line("M18 41H148")
            + dot(31, 29, 4, PEACH)
            + dot(44, 29, 4, MINT)
        )
        b += "".join(
            rect(29 + j * 37, 52 + i * 28, 29, 20, LEAF if i == j == 1 else MINT, 4)
            for i in range(2)
            for j in range(3)
        )
        b += line("M82 78l66 24-25 6 14 20-13 8-14-22-14 18Z", fill=PEACH)
        return wrap(b + star(156, 50), 3)
    if name == "renew":
        b = person(66, 47, WHITE) + person(116, 48, MINT) + person(91, 73, LEAF)
        b += line(
            "M31 84a63 55 0 0 0 116 12m-21 0 22-1-2 19M148 58a63 55 0 0 0-116-8m21 1-22 1 1-19",
            PEACH,
            5,
        )
        return wrap(b, -5)
    if name == "stock":
        b = "".join(
            box(x, y, c)
            for x, y, c in [
                (62, 51, LEAF),
                (34, 75, MINT),
                (90, 75, PEACH),
                (62, 27, WHITE),
            ]
        )
        return wrap(b + star(31, 42) + star(137, 33), -3)
    if name == "payout":
        b = f'<g transform="rotate(-12 58 64)">{ticket(28, 19, LEAF)}</g>'
        b += f'<g transform="rotate(9 108 73)">{ticket(77, 28, WHITE)}</g>'
        b += (
            dot(103, 89, 22, PEACH)
            + line("M119 106l22 22", MINT, 9)
            + line("M93 86h19m-19 8h19")
        )
        return wrap(b + star(151, 18))
    if name == "merge":
        b = line("M57 25v95M58 38h22q38 0 38 34v36", WHITE, 11)
        b += dot(57, 31, 15, LEAF) + dot(57, 116, 15, MINT) + dot(118, 108, 15, PEACH)
        return wrap(b + star(146, 38), -10)
    if name == "mix":
        b = rect(15, 107, 57, 16, MINT, 5) + line(
            "M32 106l18-63 15 11-12 52z", fill=LEAF
        )
        b += (
            line("M52 31l73 18-3 18L47 52z", fill=WHITE)
            + dot(53, 42, 16, PEACH)
            + dot(53, 42, 5, INK)
        )
        b += line("M108 57v18h25V57Z", fill=LEAF) + line(
            "M109 76l-9 8v12m32-20 9 8v12", MINT, 6
        )
        b += dot(120, 100, 12, PEACH) + line("M93 123h53", WHITE, 4)
        return wrap(b + star(78, 84))
    if name == "reach":
        b = line("M53 78h22l10 43H62z", fill=PEACH) + rect(24, 52, 64, 41, MINT, 14)
        b += line("M62 50l58-31v102L62 94Z", fill=LEAF) + rect(113, 16, 12, 108, WHITE)
        b += line("M139 66h21m-21-17 11-9m-11 43 11 9", PEACH, 6)
        return wrap(b + star(38, 27), -12)
    if name == "clock":
        b = (
            rect(78, 6, 24, 18, PEACH, 4)
            + line("M123 37l9-9m-5-5 10 10", LEAF, 7)
            + dot(90, 78, 56, MINT)
            + dot(90, 78, 46, WHITE)
        )
        b += (
            line("M90 40v38l26 11", INK, 5)
            + dot(90, 78, 6, PEACH)
            + line("M30 55H12m24 24H9m27 23H20", LEAF, 5)
        )
        return wrap(b, 5)
    if name == "repeat":
        b = rect(43, 25, 91, 91, MINT, 14) + rect(54, 35, 91, 91, WHITE, 14)
        b += line(
            "M73 67a28 28 0 0 1 50-1m-2-16 3 18-18-1M124 91a28 28 0 0 1-50 1m0 17-2-18 18 2",
            INK,
            5,
        )
        return wrap(b + star(26, 88) + star(145, 22), -9)
    if name == "rank":
        b = rect(20, 20, 137, 105, WHITE) + line("M39 41v65h100", INK, 4)
        b += line("M43 92l22-20 25 9 40-39", INK, 4)
        b += "".join(
            dot(x, y, 7, c)
            for x, y, c in (
                (43, 92, PEACH),
                (65, 72, LEAF),
                (90, 81, PEACH),
                (130, 42, MINT),
            )
        )
        return wrap(b + star(159, 20), -7)
    raise KeyError(name)
