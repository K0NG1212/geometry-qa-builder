# 族规格：交联剂位点设计 `crosslink_design`（F11，2026-11-13）

**状态：待审（L1 由跨厂商审查组判）。**

> 生成器与独立检查器的共同依据。检查器由另一个模型只按本文件和题面实现，不读生成器代码。

## 1. 考什么

- **能力**：设计。给出蛋白链上 8 个赖氨酸的 ATOM 记录、一种胺反应性双功能交联剂及其间隔臂长度，从 4 对候选赖氨酸里选出能被它交联的唯一一对。
- **为什么不是代公式**：判据写在题面上（Nζ–Nζ 距离上限与侧链朝向），但要从原样照抄的 PDB 行里认出每个赖氨酸的 Cα 与 Nζ（PDB 原子名 CA、NZ），逐对算两种距离再比较。真实的错误包括：
  - 只看 Cα–Cα、不考虑侧链长度；
  - 把 Nζ 和 Cα 搞混（量成一边的 Nζ 到另一边的 Cα）；
  - 只看序列间隔；
  - 只看 Nζ–Nζ、不管两条侧链是否朝向对方。
- **为什么有价值**：交联质谱（XL-MS）里用 DSS、BS3、DSG 等 NHS 酯交联剂连接两个赖氨酸，是蛋白结构生物学与相互作用组学的常用工具。选位点、核对交联是否与结构相容，都是这一步几何判断（Merkley et al. 2014；Leitner et al. 2016）。
- **适用结构**：`templates/structures.json` 的 `structures` 里 `kind = protein` 的链。残基按 fix-protein-residues 的规则选：编号 ≥ 1，无替代构象，无插入码。

## 2. 题面（英文，逐字固定；实际是一行，句与句之间一个空格）

```
The excerpt contains the ATOM records of the 8 lysine residues involved, from chain {CHAIN} of PDB entry {PDB}
({CONTEXT}), copied unchanged (angstrom). You will crosslink one of the four candidate lysine pairs with {XL}
(spacer arm {L} Å), which joins the two side-chain NZ atoms. Treat a pair as crosslinkable when its NZ–NZ distance is
at most {LIM} Å (the spacer arm plus one 1.35 Å amide C–N bond at each end) and is shorter than its CA–CA distance
(both side chains point toward each other). Exactly one of the four candidate pairs is crosslinkable. Which pair
should you crosslink?
```

- **交联剂**：

  | `{XL}` | `{L}` | `{LIM}` |
  |---|---|---|
  | `DSG` | `7.7` | `10.4` |
  | `DSS` | `11.4` | `14.1` |
  | `BS(PEG)5` | `21.7` | `24.4` |

  `{LIM}` = L + 2 × 1.35，一位小数。
- **选项**：形如 `Lys12–Lys45`，编号小的在前，中间是 en dash（U+2013）。四个选项共 8 个不同的赖氨酸。
- **字符**：「Å」是 U+00C5；「–」是 U+2013。

## 3. 附件

一个输入：
- 名字 `{PDB}-{CHAIN}-design-excerpt.pdb`，`format = pdb-excerpt`，`unit = angstrom`。
- 内容是这 8 个赖氨酸的全部 ATOM 行，从 PDB 文件逐行照抄（按残基编号排序），末尾一行 `END`。

答案键的 `input_hashes` 记 PDB 资产；检查器应确认每一行都原样出现在该文件里。

## 4. 正确答案怎么算（定义，不是实现）

对每个候选对 (i, j)：

- d_N = 两个 NZ 原子之间的距离，d_C = 两个 CA 原子之间的距离（坐标取第 31–54 列）。
- 可交联当且仅当 d_N ≤ LIM 且 d_N < d_C。

答案 = 唯一可交联的那一对。

## 5. 生成器保证的前提（检查器应独立复核，违反即判失败）

1. 8 个残基都是 LYS，互不相同，编号 ≥ 1，都有 CA 与 NZ。附件里没有替代构象（第 17 列）也没有插入码（第 27 列）。
2. **答案有余量**：d_N ≤ LIM − 0.5 Å，且 d_N ≤ d_C − 0.5 Å。
3. **错误选项有余量**：其余三对每一对至少有一条判据以 ≥ 0.5 Å 失败，即 d_N ≥ LIM + 0.5 Å 或 d_N ≥ d_C + 0.5 Å。两条判据都不能卡在 0.5 Å 以内（|d_N − LIM| < 0.5 或 |d_N − d_C| < 0.5 的不出）。
4. 交联剂、L、LIM 是第 2 节表中的一行。

## 6. 错误选项（生成器用；检查器只验证它们都不可交联）

| 规则名 | 读错的方式 | 选法 | 可信度 |
|---|---|---|---|
| `calpha_only` | 只看 Cα、不考虑侧链：d_C ≤ LIM，但 d_N ≥ LIM + 0.5 Å | 按定义 | 3 |
| `side_chains_away` | 只看 NZ–NZ、不管朝向：d_N ≤ LIM − 0.5 Å，但 d_N ≥ d_C + 0.5 Å | 按定义 | 3 |
| `nz_ca_mixed` | 把 Nζ 和 Cα 搞混：min(NZ_i–CA_j, CA_i–NZ_j) ≤ LIM，真实判据不满足 | 按定义 | 2 |
| `sequence_spacing` | 只看序列间隔，以为序列近就能交联：\|i − j\| ≤ 6，且小于答案的 | 按定义 | 2 |
| `not_crosslinkable` | 补位：不属于上面几类 | 按 kit.digest 序 | 1 |

- 按上表顺序每类最多取一个，不足三个再用补位补。同一候选按表中最先满足的类别记。
- 至少两个错误选项来自前四类，否则不出题。

## 7. 枚举与产出

- 每条链、每种交联剂：每个满足第 5.2 条的赖氨酸对作答案出一题，错误选项从同链其余赖氨酸对里按第 6 节取，8 个残基互不相同。
- 题号 `EN-{PDB}-XL-{交联剂}-{i}-{j}`（`BS(PEG)5` 在题号里写作 `PEG5`）。
- 一个结构同族最多 4 道由选题流程限定。
- 原型（2026-11-13）：有可交联对的链数为 DSG 57、DSS 70、BS(PEG)5 85（共 120 条蛋白链）。全在生物 · 设计格。
- 探针 `probe-crosslink_design-v02`（--no-publish）：
  - 875 道，分布在 59 个结构（BS(PEG)5 611、DSS 190、DSG 74）。
  - 独立检查器 875/875，答案位置 A218 B219 C219 D219。
  - 每结构封顶 4 道后 208 道，全在生物 · 设计格（单族上限 50）。
  - v01 曾有 926 道；v02 把 `sequence_spacing` 收紧到 |i − j| ≤ 6（45 对 48 这种不算「序列近」），少了 51 道。

## 8. 局限（写进 `checks.limits` 与 registry）

- 刚性几何判据：不计侧链柔性、溶剂可及性和交联剂构象分布，也不计反应活性（赖氨酸的 pKa）。
- 「朝向」只用 NZ–NZ < CA–CA 近似。
- 真实 XL-MS 常用更宽的 Cα–Cα 上限（如 DSS 24–30 Å）作结构相容性检验，本题定义是更严的设计筛选。
