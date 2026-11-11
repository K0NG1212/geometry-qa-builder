# 族规格：取代位点的离子选择 `substitution_site`（F8）

**状态：未批（2026-11-11 夜间，用户在睡觉）。** 生成器与独立检查器的共同依据；检查器由另一个模型只按本文件实现，不读生成器。

## 1. 考什么

- **能力**：设计。给定一个现有氧化物晶体里的一个阳离子位点，从四个同价的候选掺杂离子里，选出尺寸最匹配、最可能取代该位点的那个。
- **原则 9**：只问现有结构本身，不生成掺杂后的结构。位点的配位数与实际键长全部从现有结构读出；离子半径来自文献表（第 4 节），写在题面里。
- **为什么不是代公式**：题面给了比较规则和半径，但没给位点的配位数和键长。作答要先认出位点、取周期像、按第一配位层数出配位数 CN（决定该用哪一列半径），再算平均 M–O 距离，最后逐个比较。常见错误是不管位点配位数一律用六配位半径，或者拿最短键代替平均键长。
- **为什么有价值**：选掺杂离子（固溶、发光中心、催化剂、电池正极掺杂）的第一步就是尺寸匹配（Goldschmidt 第一规则：半径差 < 15% 才易取代），而半径依赖配位数正是 Shannon 半径表的核心。
- **文献依据**：Shannon, *Acta Cryst.* A32, 751 (1976)（有效离子半径，第 4 节表中数值）；Goldschmidt, *J. Chem. Soc.* 1937, 655（取代规则）。
- **只比尺寸**：价态由「四个候选同价」控制，不比价态与电负性，写进局限。
- **适用结构**：COD 晶体，只取无机（不含 H）、晶胞 ≤ 600 个原子，且该阳离子的第一配位层全部是 O。

## 2. 题面（英文，逐字固定；实际一行，句间一个空格；「–」是 U+2013，「Å」是 U+00C5，「²」「⁺」「⁻」为上标字符 U+00B2、U+207A、U+207B）

```
The table lists every atom of one conventional cell (cell parameters in the first line of the table) of {NAME}.
Treat the crystal as infinite and periodic. Consider the {C} site at fractional ({x}, {y}, {z}). Its coordination
polyhedron consists of every O atom, periodic images included, whose distance from the site is at most 1.2 times the
shortest {C}–O distance; its coordination number is the number of those O atoms and its observed bond length is their
mean distance from the site. One of four candidate dopant ions of the same charge is to replace {C} on this site.
Shannon effective ionic radii (Å) by coordination number: {RADII}. Take O²⁻ as 1.40 Å. A candidate's expected bond length
is its radius at the site's coordination number plus 1.40 Å, and its misfit is |expected − observed| / observed. Which
candidate has the smallest misfit?
```

- `{RADII}`：四个候选按选项里出现的顺序列出，每个写成 `Mg²⁺: CN4 0.57, CN6 0.72, CN8 0.89`。只列第 4 节表里有的配位数，以逗号加空格分隔，离子之间用 `; ` 分隔。
- 选项：四个 `{value: "<离子>"}`，离子写法与第 4 节表的第一列逐字相同（如 `Fe³⁺`、`Mg²⁺`）。

## 3. 附件

同 F1：一个 `fractional-cell-table`（六参数表头，`%.8f`，CIF 全部对称操作展开、去重后的常规晶胞全部原子）。答案键 `input_hashes` 记 CIF 路径与 SHA-256。一律按表格算。

## 4. 离子半径表（Shannon 1976，Å；只用这些）

| 离子 | CN4 | CN6 | CN8 | CN12 |
|---|---|---|---|---|
| Li⁺ | 0.59 | 0.76 | 0.92 | |
| Na⁺ | | 1.02 | 1.18 | 1.39 |
| Mg²⁺ | 0.57 | 0.72 | 0.89 | |
| Ca²⁺ | | 1.00 | 1.12 | 1.34 |
| Sr²⁺ | | 1.18 | 1.26 | 1.44 |
| Ba²⁺ | | 1.35 | 1.42 | 1.61 |
| Mn²⁺ | 0.66 | 0.83 | 0.96 | |
| Fe²⁺ | 0.63 | 0.78 | 0.92 | |
| Co²⁺ | 0.58 | 0.745 | 0.90 | |
| Ni²⁺ | 0.55 | 0.69 | | |
| Zn²⁺ | 0.60 | 0.74 | 0.90 | |
| Cd²⁺ | 0.78 | 0.95 | 1.10 | |
| Al³⁺ | 0.39 | 0.535 | | |
| Ga³⁺ | 0.47 | 0.62 | | |
| Cr³⁺ | | 0.615 | | |
| Fe³⁺ | 0.49 | 0.645 | 0.78 | |
| Sc³⁺ | | 0.745 | 0.87 | |
| Y³⁺ | | 0.90 | 1.019 | |
| La³⁺ | | 1.032 | 1.16 | 1.36 |
| Nd³⁺ | | 0.983 | 1.109 | |
| Eu³⁺ | | 0.947 | 1.066 | |
| Si⁴⁺ | 0.26 | 0.40 | | |
| Ge⁴⁺ | 0.39 | 0.53 | | |
| Ti⁴⁺ | 0.42 | 0.605 | 0.74 | |
| Zr⁴⁺ | 0.59 | 0.72 | 0.84 | |

（Mn²⁺、Fe²⁺、Fe³⁺、Co²⁺ 取高自旋值。）

## 5. 正确答案怎么算

1. 位点 = 表中与题面坐标重合（1e-4 内）的那个 `{C}` 原子。
2. 多面体同 F1（只看 O）：d₁ = 最短 `{C}`–O 距离（含周期像），顶点 = 距离 ≤ 1.2·d₁ 的 O；CN = 顶点数；observed = 顶点距离的平均值。
3. 对每个候选：取它在该 CN 的半径 r（第 4 节表），expected = r + 1.40，misfit = |expected − observed| / observed。
4. 答案 = misfit 最小的候选。

## 6. 生成器保证的前提（检查器独立复核）

- 位点的第一配位层是 O：d₁ 与该原子到任何非氢原子的最短距离相差 ≤ 0.001 Å；(1.15·d₁, 1.30·d₁) 内没有 O。
- CN ∈ {4, 6, 8, 12}，四个候选在该 CN 都有表值，且同价、互不相同。
- 最小 misfit ≤ 0.10；次小 misfit 至少比它大 0.02（两个百分点）。
- 候选里不含位点本身的元素（掺杂离子按定义是外来的）。2026-11-11 检查器发现：金红石 Ti 位点上，按本规则 Ge⁴⁺（预期 1.93 Å）比 Ti⁴⁺（2.005 Å）更贴近实测 1.959 Å，
  尺寸规则只准到百分之几；若把 Ti⁴⁺ 放进候选，题目会给出「Ti 位点最配的不是 Ti」这种荒谬结论。
- 题面里列出的半径与第 4 节表逐值一致。

## 7. 错误选项

| 规则名 | 读错的方式 | 可信度 |
|---|---|---|
| `cn6_radius_always` | 不管位点配位数，一律用六配位半径 | 3 |
| `shortest_bond_not_mean` | 用最短的 M–O 键代替平均键长 | 2 |
| `no_periodic_images` | 只用表里这个晶胞内的 O，配位数与平均键长都变了 | 2 |
| `forgot_anion_radius` | 拿离子半径直接和整根 M–O 键长比（忘了加 O²⁻ 半径），于是总选最大的离子 | 1 |
| `runner_up` | misfit 第二小 | 2 |

误读的「赢家」只有在它在四个候选里唯一、且不是答案时才算；每道题至少一个错误选项由登记误读选出，其余按 misfit 从小到大补位。

## 8. 枚举与产出

- 位点：与 F1 相同的对称不等价中心，只取第一配位层全是 O 的阳离子。每个位点、每种价态（1+、2+、3+、4+）出一道（候选从该价态在该 CN 有表值的离子里挑）。题号 `EN-COD{cod}-SUB-{C}-{row}-Q{n}`。
- 产出等探针。

## 9. 局限

只比尺寸，不比价态、电负性与晶体场（Cr³⁺ 偏好八面体之类不计）；O²⁻ 半径固定取 1.40 Å（实际随 O 的配位数在 1.35–1.42 Å 之间变）；位点取对称不等价中心中的一个，不考虑缺陷与电荷补偿。答案是题面规则下的尺寸匹配，不等于实验上一定是这个离子。
