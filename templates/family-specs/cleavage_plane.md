# 族规格：解理面（断键模型）`cleavage_plane`（F6）

**状态：方向已批（2026-11-12：接受干扰项构成与「至少一个干扰项来自误读」；极性晶体与 bcc 金属整类排除）；L1 未做。** 生成器与独立检查器的共同依据；检查器由另一个模型只按本文件实现，不读生成器。

## 1. 考什么

- **能力**：推断。从晶体的原子结构推断宏观性质：四组晶面里，按断键模型哪一组最容易解理（每单位面积切断的键最少）。
- **为什么不是代公式**：题面给的是模型（什么算键、什么算切口、比什么），没有给任何数。作答要自己找出每组晶面上原子分布在哪些层、层与层之间有哪些键、找哪个位置切断的键最少，再除以面积比较。层状晶体一眼可见（层间没有键），三维晶体要真数。
- **为什么有价值**：解理与表面能的第一近似就是断键数（surface energy ∝ 每单位面积切断的键）。它解释了岩盐 {100}、萤石 {111}、金刚石和硅 {111}、层状晶体的基面解理。常见的错误直觉是「面间距最大的那组面最好切」或「原子最密的面最好切」；这两条有时对、有时错，断键数才是模型里的判据。
- **文献依据**：Gilman, *J. Appl. Phys.* 31, 2208 (1960)（解理与断键表面能）；Galanakis, Papanikolaou, Dederichs, *Surf. Sci.* 511, 1 (2002)（金属表面能的断键规则）；矿物解理（岩盐 {100}、萤石 {111}）见任一矿物学教材，如 Klein & Dutrow, *Manual of Mineral Science*。
- **模型的已知失效**（写进局限，也是本族只说「按断键模型预测」的原因）：极性晶体（闪锌矿、纤锌矿）实际解理面不是断键最少的极性面，例如 ZnS/GaAs 实际在 {110} 解理，模型给 {111}；bcc 金属低温解理在 {100}，模型给 {110}。
- **适用结构**：`templates/structures.json` 的 COD 晶体，只取无机（原子位点或 `_chemical_formula_sum` 含 H 的不取）、晶胞 ≤ 80 个原子。

## 2. 题面（英文，逐字固定；实际一行，句间一个空格；「–」是 U+2013，「Å」是 U+00C5）

```
The table lists every atom of one conventional cell (cell parameters in the first line of the table) of {NAME}.
Treat the crystal as infinite and periodic. Use the broken-bond model of cleavage. The shortest distance of an atom is
its distance to the nearest other atom; the first-shell elements of an atom are the elements whose nearest atom lies
within 0.001 Å of its shortest distance. Two atoms are bonded if, for at least one of them, the other atom's element is
one of its first-shell elements and their distance is at most 1.2 times its shortest distance. For a family of planes
(h k l), with Miller indices of this conventional cell, a cut is one plane of the family that passes through no atom;
its cost is the number of bonds it crosses per unit area, and the family's cost is the cost of its cheapest cut. Which
plane family in the options is predicted to cleave most easily, that is, has the lowest cost?
```

占位符 `{NAME}` 为结构名。选项：四个 `{value: "(h k l)"}`，整数可为负（`-1`），单个空格分隔。

## 3. 附件

与 F1 相同：一个 `fractional-cell-table`（六参数表头，之后每行 `元素 x y z`，`%.8f`，CIF 全部对称操作展开、去重后的常规晶胞全部原子）。答案键 `input_hashes` 记 CIF 路径与 SHA-256。一律按表格算（晶胞参数取表头精度）。

## 4. 正确答案怎么算

1. **键**：对表中每个原子 i 及所有原子的全部周期像 j′（距离 > 1e-6 Å），s_i = i 到任何其他原子（含周期像）的最短距离；i 的第一层元素 = 最近原子与 i 的距离在 s_i + 0.001 Å 以内的那些元素。
   i–j′ 成键 ⇔（j′ 的元素 ∈ i 的第一层元素 且 d ≤ 1.2·s_i）或（i 的元素 ∈ j 的第一层元素 且 d ≤ 1.2·s_j）。
2. **层位**：对晶面族 (h k l)，原子的层位 u = h·x + k·y + l·z（分数坐标）；所有原子的 u mod 1 排序后，相邻两个不同层位（差 > 1e-6）之间的任何 t 都是一个切口（u = t + 整数的那些平面都不过原子）。
3. **切断数**：每根键（i 在表里这个晶胞、j′ 为周期像）只从层位较低的一端数一次；它跨过的切口数 = 满足 u_i < t + m < u_j′ 的整数 m 的个数。切口 t 的切断数 N(t) = 所有键跨过数之和。
4. **代价**：每个晶胞对应的切面面积 A = V / d_hkl（V 为晶胞体积，d_hkl 为常规晶胞 (h k l) 的面间距）；切口代价 = N(t) / A（键 / Å²）。族的代价 = 所有切口里的最小值。
5. **答案** = 四个选项里代价最小的那组。

## 5. 生成器保证的前提（检查器独立复核）

- 答案的代价 ≤ 0.85 × 其余任一选项的代价（领先至少 15%）。
- 四个选项互不相同（作为 ±(h k l) 不相同），|h|、|k|、|l| ≤ 2，三个整数的最大公约数为 1。
- 晶胞 ≤ 80 个原子。

## 6. 错误选项

| 规则名 | 读错的方式 | 可信度 |
|---|---|---|
| `largest_d_spacing` | 取面间距 d 最大的那组面（「层隔得最开的地方好切」） | 3 |
| `count_not_per_area` | 只比每个晶胞切断的键数，没除以切面面积 | 3 |
| `no_periodic_images` | 只数两端都在表里这个晶胞内的键，漏了跨晶胞的键 | 2 |
| `densest_atomic_layer` | 取单层原子面密度最大的那组面（「最密的面最好切」） | 2 |
| `runner_up` | 代价第二低的那组面 | 2 |
| `higher_cost` | 其余代价更高的面（补位） | 1 |

每个干扰项尽量是某种误读下的「赢家」（在四个选项里按那种误读排第一，且比答案更受这种误读青睐），否则按代价从低到高补位。
**每道题至少一个错误选项由登记的误读选出**。2026-11-11 夜间扫描：要求两个时只剩 25 道（材料 20、物理 5）。原因是岩盐、MgO 这类晶体里，
代价最低的面同时也是 d 最大、单层最密、每晶胞切断最少的面，捷径恰好答对，没有误读会选错的面；放宽到一个后 81 道。实际起作用的误读主要是
`largest_d_spacing`（69 次）与 `densest_atomic_layer`（33 次），`no_periodic_images` 与 `count_not_per_area` 各只 2 次。

## 7. 枚举与产出

- 平面集：|h|, |k|, |l| ≤ 2、最大公约数 1、± 只取一个。按代价把平面分层（同一代价、同一 d 的视为同一层，取指数和最小者为代表）。
- 每个晶体最多出 3 道：第 v 道（v = 0, 1, 2）以第 v 低的代价层为答案，干扰项只从比它贵、且代价 ≥ 答案 / 0.85 的层里挑。题号 `EN-COD{cod}-CLV-{v}`。
- 产出等探针。

## 8. 局限

断键模型只数几何上的键，不计键强（离子键与范德华作用一视同仁地「不算」或「算」）、极性、表面重构与终止面；极性晶体、bcc 金属的真实解理面与模型不同（见第 1 节）。题面写明「按断键模型预测」。

**整类排除（用户 2026-11-12 定，不只靠题面说明）**：模型已知会答错真实解理面的两类晶体不出题，生成器与枚举器都按结构判定（`task_families/cleavage.py` 的 `excluded_class`）：
- **闪锌矿 / 纤锌矿类极性晶体**：两种元素的化合物，每个原子的最近邻都是四个另一种元素的原子（1.15 × 最近距离以内），且在 |h|, |k|, |l| ≤ 2、三个整数最大公约数为 1 的晶面族里（± 只取一个，与第 7 节出题的平面集相同），没有任何一族存在不切断任何键的切口（三维网络；切口与切断的定义同第 4 节）。即 ZnS、GaN、InP、ZnO、CdSe、立方 BN 等；真实解理 {110} 或 m 面，模型给极性面。层状的四面体二元化合物（反 PbO 型 FeSe）在范德华间隙解理，与模型一致，保留。
- **bcc 金属**：单质且最近距离上恰好八个原子（真实低温解理 {100}，模型给 {110}）。按最近一层直接数，因为 bcc 的次近邻在 1.155 × 最近距离，落在多面体判定的边界区间里。
金刚石、硅是单质四配位、没有极性，保留（模型给 {111}，与实际一致）。
