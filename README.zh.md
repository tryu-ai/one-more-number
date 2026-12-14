# 再问一个数

**两个语音系统都能完成 900 项任务中的 786 项。换系统之前，只能再查一项，你查什么？**

[直接玩第一题](https://tryu-ai.github.io/one-more-number/zh/calls/)　·　[全部 12 题](https://tryu-ai.github.io/one-more-number/zh/#catalog)　·　[课堂版](https://tryu-ai.github.io/one-more-number/zh/class/)　·　[模型实测](https://tryu-ai.github.io/one-more-number/zh/lab/)　·　[English](README.md)

[![再问一个数，同样的数字，相反的决定](preview-zh.png)](https://tryu-ai.github.io/one-more-number/zh/)

## 两个人怎样玩

一个人开 [A 卷](https://tryu-ai.github.io/one-more-number/zh/calls/?round=498926)，另一个人开 [B 卷](https://tryu-ai.github.io/one-more-number/zh/calls/?round=130023)。也可以分享[双人题卡](zh/calls/pair.png)，各扫一个码。先商量最想查哪一项，再各自看记录。最后交换结果，看看在什么条件下会改主意。

每题两分。问对问题得一分，有依据地判断再得一分。如果选错了问题，发现拿到的证据还不够，仍能拿到判断分。只计每题首次作答。试完能同时看两份底稿和计算过程。

<details>
<summary>第一题的解法</summary>

最多允许丢掉旧系统已经会做的 50 项。查两套系统共同完成了多少项。共同完成 755 项，就丢了 31 项，可以换。共同完成 719 项，就丢了 67 项，不能换。后者取自公开语音模拟任务，前者是构造对照。两套系统的汇总一模一样。

</details>

| 想看什么 | 独立入口 |
|---|---|
| 赚钱和花钱 | [现金撑多久](https://tryu-ai.github.io/one-more-number/zh/cash/) · [对账](https://tryu-ai.github.io/one-more-number/zh/payout/) · [老客留存](https://tryu-ai.github.io/one-more-number/zh/renew/) · [投放触达](https://tryu-ai.github.io/one-more-number/zh/reach/) |
| 机器人和模型 | [下一班次](https://tryu-ai.github.io/one-more-number/zh/mix/) · [超时](https://tryu-ai.github.io/one-more-number/zh/clock/) · [预测排名](https://tryu-ai.github.io/one-more-number/zh/rank/) · [连续成功](https://tryu-ai.github.io/one-more-number/zh/repeat/) |
| 产品和项目 | [语音替换](https://tryu-ai.github.io/one-more-number/zh/calls/) · [网页点击](https://tryu-ai.github.io/one-more-number/zh/click/) · [数据交付](https://tryu-ai.github.io/one-more-number/zh/stock/) · [开源贡献](https://tryu-ai.github.io/one-more-number/zh/merge/) |

## 拿去用

- **自己练。** 从游戏页底部下载[中文单文件](zh/index.html)。12 题、底稿和图解均能离线打开。点选或按 1、2、3 键。切换题目保留首答成绩，刷新或离开页面后清空。
- **带小组讨论。** [课堂版](https://tryu-ai.github.io/one-more-number/zh/class/)可按题选或整套打印，学员和主持人各六页。纸上也能玩，主持人只读组员选中的那行。若希望大家看到完全相同的记录，用“分享同一局”。若希望结论不同，发双人题卡。
- **测试 AI。** [下载 144 条请求](bench/requests.jsonl)，每条开新对话，只交最终标签。在[本机评分](https://tryu-ai.github.io/one-more-number/zh/lab/#score)看两次运行中哪些题改对了，哪些题退步了。可以直接载入内置实测。也可以运行 `python3 bench/portable.py score bench/example.jsonl`，仅需 Python 3.11 及以上的标准库。

网页无账号、广告或分析脚本。成绩只留在本页，评分器在浏览器本机读取文件，不上传。二维码、外部参考、另取题卡等链接需要联网，网站托管方可能保留常规访问记录。

## 为什么同一题要准备两个版本

**只看整体排名，能错过影响决策的那一组。** 1,844 次机械臂试验可组成 775,008 对成功与未成功记录，整体得分 568,613，对应 AUC 约 0.734。只比较任务和策略家族都相同的 12,777 对，得分约 0.586。将成功组的分数在成功组里打乱，未成功组也一样，整体得分丝毫不变，同组却能达到约 0.738，跨过练习中的 0.70 门槛。这个构造用了已知结果，不能当预测器。[运行验算](study/proof.py)。

**测试方法也会改变结论。** 固定每题每种语言的一套顺序，4 位量化 Qwen3.5 4B 在短回答贪心生成下，24 对里只有 1 对正反两面都判对。开启思考和采样，并将上限放宽到 32,768 个词元后，正反都对 16 对，其中还选对问题的有 14 对。多项设置一起变化，不能把差异全归给其中一项。 另有穷举选项顺序、限定下一字母的测试，见[完整说明](bench/README.md)。12 道手工设计题的重复展示无法代表通用能力。实际验收应另留未公开的案例。

## 复核与改编

[构建和测试命令](README.md#verify-a-checkout) · [测试原记录](bench/results/totals.csv) · [输入版本和哈希](study/sources.json) · [提交新案例](CONTRIBUTING.md) · [署名、改动与许可](NOTICE)

项目独立制作，使用了 AI 辅助。原创软件与练习适用 [Apache 2.0](LICENSE)。MoRoOp 观测值及相关改编图表保留 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，另见 [Sierra 许可](LICENSE-sierra)。练习里的判据均为教学示例，请勿将游戏成绩直接用于真实验收或付款。
