# 族规格：单键旋转设计 `bond_rotation_design`（2026-11-15）

**状态：待审（L1/L2 由跨厂商审查组判）。**

> 生成器与独立检查器的共同依据。检查器只按本文件和题面复算，不读生成器代码。
> 本族生成器与检查器由同一模型（Claude Code，claude-opus-5-5）在同一会话写成，检查器刻意换了算法（见第 9 节），但不是另一模型重写。

## 1. 考什么

- **能力**：设计（化学 · 设计格，子领域叶子 C2b「构象与能量景观」）。给一个小分子的优化几何、两个指定的重原子 A、B 和一个接触目标 T：只允许绕**一根**键做刚性扭转，从 4 根候选键里选出唯一能把 A 拉到 B 的 T 以内的那根。
- **为什么不是代公式**：判据三层，缺一层就会选错：
  1. **可旋转性**（化学）：环内的键、双键不能转。题面给出操作性规则：不在环内且至少一端是 sp3 碳（四个成键邻居）才算可旋转。要从坐标认出环和双键。
  2. **拓扑**：只有位于 A、B 之间的键（删掉它后 A、B 分处两侧）转动才会改变 A–B 距离；A 或 B 本身就在转轴上时（键的一端就是 A 或 B），A–B 距离恒定。
  3. **几何**：在 A、B 之间的可旋转键至少有两根，转一圈能到的最近距离不同，必须算。
- **为什么有价值**：「转哪根键能让两个基团靠近」是构象分析和合成设计（分子内环化、分子内氢键、预组织）的日常判断；扭转只改二面角、轴上原子不动是构象分析的基本几何事实。
- **适用结构**：`templates/structures.json` 的 `molecules` 中 **QM7-X 中性分子**（DFTB3+MBD 优化几何，CC BY 4.0）。SAMPL9 分子不用（来源与电荷态不同，归属会混）。

## 2. 题面（英文，逐字固定；实际是一行，句与句之间一个空格）

```
{CONTEXT} You want to bring atom A ({A}) to within {T} Å of atom B ({B}) by rotating one part of the molecule about
exactly one bond: every bond length, every bond angle and every other torsion angle stay as in the supplied geometry,
any rotation angle from 0 to 360° is allowed, and steric clashes are ignored. Treat a bond as rotatable only when it
is not part of any ring and at least one of its two atoms is an sp3 carbon (a carbon atom with four bonded
neighbours); bonded atoms follow the covalent-radius rule. Exactly one of the four candidate bonds can achieve the
goal. Which bond should you rotate?
```

- `{CONTEXT}`：该分子在 structures.json 里的 `context`（说明是 QM7-X 第几号分子、分子式、原子数、单位，行号从 1 起算）。
- `{A}`、`{B}`：`<元素><行号>, the <化学名>`，如 `O7, the hydroxyl oxygen (OH)`（`task_families/chem_names.py` 的命名；不认识的原子不出题）。
- `{T}`：2.8、3.0、3.2、3.4、3.6、3.8、4.0 之一（Å，一位小数）。
- **选项**：形如 `C2–C5`，行号小的在前，中间是 en dash（U+2013）。
- **字符**：「Å」U+00C5，「°」U+00B0，「–」U+2013。

## 3. 附件

一个输入：分子资产原样（`docs/assets/families/molecules/QM7X-<编号>.xyz`），名字就是资产文件名，`format = xyz`，`unit = angstrom`。答案键的 `input_hashes` 记该资产。附件名只含分子编号，不含答案。

## 4. 正确答案怎么算（定义，不是实现）

- **成键**：d(i, j) ≤ 1.2 × (r_i + r_j)，共价半径 H 0.31、C 0.76、N 0.71、O 0.66、S 1.05、Cl 1.02 Å。
- **环键**：删去后两端仍连通的键。
- **可旋转**：不是环键，且至少一端是恰有 4 个成键邻居的碳。
- 对每根**可旋转**候选键 x–y：
  - 删去 x–y，若 A、B 在同一侧，或 A、B 之一是 x 或 y（在转轴上）：A–B 距离恒为当前值 d₀。
  - 否则 B 绕 x→y 轴转动、A 不动，最近距离 d_min = √((h_A − h_B)² + (r_A − r_B)²)，h 为沿轴的投影坐标，r 为到轴的距离（等价于对转角 0–360° 求最小）。
- **达成目标** ⇔ 可旋转且 d_min ≤ T。不可旋转的键一律不达成。

答案 = 唯一达成目标的候选键。

## 5. 生成器保证的前提（检查器应独立复核，违反即判失败）

1. A、B 是两个不同的重原子，图上最短路径 ≥ 4 根键；当前 d₀ ≥ T + 0.5 Å（转之前没达成）。
2. **答案有余量**：d_min ≤ T − 0.3 Å。
3. **错误选项有余量**：其余可旋转候选键的 d_min（或不变的 d₀）≥ T + 0.3 Å。
4. **几何必需**：除答案外，至少还有一根「可旋转、A、B 分处两侧、A、B 都不在轴上」的候选键（只靠拓扑排除不出答案）。
5. 四根候选键互不相同，两端都是重原子且确实成键。
6. **可旋转性无歧义**：不可旋转的候选键要么是环键，要么是无环的 C=C、C=N 或 N=N 双键（两端都是 C/N，键长 ≤ 1.40 Å）；共轭单键、酰胺 C–N、三键等「规则说了算、化学上有争议」的键不出现在选项里。
7. T 是第 2 节列出的值之一。

## 6. 错误选项（生成器用；检查器只验证它们都不达成）

| 规则名 | 读错的方式 | 可信度 |
|---|---|---|
| `insufficient_rotation` | 在 A、B 之间、可旋转，但 d_min ≥ T + 0.3：只看「在路径上」、不算几何 | 3 |
| `double_bond` | 无环双键：当单键转（若能转就够得着时可信度 3，否则 2） | 3 / 2 |
| `axis_bond` | 一端就是 A 或 B：以为「转紧挨着的那根键」能挪动它，实际该原子在轴上、距离不变 | 2 |
| `ring_bond` | 环内键：忽略成环约束 | 2 |
| `off_path_bond` | 可旋转但不在 A、B 之间（A、B 同侧）：不看拓扑 | 1 |

- 每题必含至少一个 `insufficient_rotation`（第 5.4 条）；至少两个错误选项可信度 ≥ 2。
- 选法：每类最多先取一个（按上表顺序），不足三个再按同序补第二个。同类内取最易混的：`insufficient_rotation` 取 d_min 最接近 T 的；其余类优先取和 A–B 路径共用原子的键；再按 `kit.digest` 序。

## 7. 枚举与产出

- 每个 QM7-X 分子：对每对有化学名、相隔 ≥ 4 根键的重原子 (A, B)，若 A、B 之间至少有两根可旋转键，且第 2 节的某个 T 满足第 5.1–5.3 条，就以 d_min 最小的可旋转键为答案出一题；T 在满足条件的值里按 `kit.digest` 取一个。
- 同一分子的选项组（四根键的集合）不重复，避免审核 U1「附件与四个选项全同」。每个分子最多保留 12 个提案（`kit.digest` 序）；选题流程另限同族同来源 ≤ 4 道。
- 题号 `EN-QM7X-<编号>-TOR-<A 行>-<B 行>`（不含答案键）。
- **来源扩充（2026-11-15）**：原登记的 QM7-X 分子只能出 27 个分子、63 道（每分子封顶 4）。按现有流程从本地分片新登记 40 个分子：`tools/build_family_assets.py --molecules`（5000 分片 32 个、7000 分片 8 个）→ `tools/build_molecule_assets.py` → structures.json。选法：未登记、该分子**任何**一个 opt 结构都不在 DupMols.dat 里（S7 的严格规则）、本族能出 ≥ 2 题；其中 ≥ 3 题的 15 个全取，= 2 题的按编号取前 25 个。
- **探针（2026-11-15，--no-publish 等价的脚本）**：121 个提案、58 个分子（其中 40 个新登记），每分子 1–4 个；生成器全部出题，独立检查器 121/121 一致；按族轮换目标位置时答案 A31 B30 C30 D30；`tools/select_batch.py --dry-run --families bond_rotation_design`（基于 main 0b41e33 的清单）：全部归入化学 · 设计，选中 50（族上限），其余只被「格内单族上限 50」挡下。

## 8. 局限（写进 `checks.limits` 与 registry）

- 刚性扭转模型：只绕一根键转，键长、键角与其余二面角不变；不计位阻（转到的构象可能有原子重叠）、扭转能垒与构象能量。
- 「可旋转」用题面的操作性规则；化学上受限的单键（共轭、酰胺）一律不进选项，所以规则与化学直觉不会冲突。
- 单一构象：QM7-X 的 DFTB3+MBD 优化几何，不是实验构象或构象系综。

## 9. 检查器的实现要点（与生成器刻意不同）

- 自己的共价半径表与邻接表；环键用 Tarjan 低链接数求桥（生成器用删键后可达性）。
- 最近距离用 Rodrigues 旋转按 0.1° 扫描再黄金分割细化（生成器用圆柱坐标闭式解）。
- 附件必须与答案键里资产的字节一致；A、B 与选项的元素必须与 XYZ 行一致。
