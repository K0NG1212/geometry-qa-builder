# 族规格：成键网络维度 `network_dimensionality`（F9，2026-11-12，待 L1）

> 生成器与独立检查器的共同依据。检查器由另一个模型只按本文件和题面实现，不读生成器代码。

## 1. 考什么

- **能力**：感知。给出一个晶体常规晶胞的全部原子，按题面写死的成键判据，判断成键网络是 0 维（分子、团簇）、1 维（链）、2 维（层）还是 3 维（骨架）。
- **为什么不是代公式**：判据写在题面上，但要用它得自己做三件事：
  1. 带上周期像找键：晶胞表把分子切在边界上，只看表里的原子会把分子拆碎，也会把穿过晶胞面的键漏掉。
  2. 追连通分量：一个分量是否「无限延伸」，要看它是否连回自己在别的晶胞里的像，而不是看有没有键穿过晶胞面。
  3. 数独立方向：分量连到自己的像所用的平移矢量张成几维。
- **为什么有价值**：维度决定解理、剥离成二维材料、各向异性输运、溶解与插层，是读晶体结构的第一步。三种变体各对一个真实场景：
  - **全部键**：分子晶体、层状、链状与骨架的区分（Larsen et al. 2019；Ashton et al. 2017 用同类判据筛二维材料）。
  - **限定元素子网**：只看指定元素之间的键。对应硅酸盐按 SiO₄ 聚合度分类（岛状、链状、层状、架状）、卤化物钙钛矿按 [BX₆] 连接分 0–3 维、铁基超导体的 FeAs 层、K₂CuF₄ 的 CuF₂ 层。
  - **计入氢键**：分子晶体的氢键网络维度（氢键链、氢键层），晶体工程里的标准描述。
- **适用结构**：`templates/structures.json` 的 `crystals`（COD CIF，按全部对称操作展开，完全占位），每个晶胞 ≤ 600 个原子；两个整胞 XYZ 的 MOF 不用；元素必须都在第 4.1 节的半径表里。

## 2. 题面（英文，逐字固定；检查器按这个模板解析）

```
The table lists every atom of one conventional cell of the crystal {NAME} (cell parameters in its first line).
Bonds: two atoms are bonded when their distance, periodic images of the cell included, is at most 1.2 × (r₁ + r₂),
with these covalent radii r (Å): {RADII}. The criterion applies to covalent, coordination (metal–ligand) and ionic
contacts alike, except that two metal atoms are bonded only in a crystal without non-metal atoms (non-metals here:
H, B, C, N, O, F, Si, P, S, Cl, As, Se, Br, Te, I).{VARIANT} The bonds join atoms into connected components; atoms
with no bond are ignored. The dimensionality of a component is the number of independent lattice directions along
which it extends without end: 0 for a finite molecule or cluster, 1 for a chain, 2 for a layer, 3 for a framework.
All components of this crystal have the same dimensionality. What is it?
```

（实际是一行，句与句之间一个空格。「×」U+00D7，「₁ ₂」U+2081、U+2082，「–」U+2013，「Å」U+00C5。）

- `{NAME}`：结构名，如 `calcite (CaCO3, COD 1547350)`。
- `{RADII}`：表中出现的每种元素一项，按元素符号字母序（Python `sorted`），格式 `元素 r`，r 两位小数，项间 `, `。例（方解石）：`C 0.76, Ca 1.76, O 0.66`。
- `{VARIANT}` 三选一（前面有一个空格；全部键时为空串）：
  - 全部键：空串。
  - 限定元素子网：` Consider only the bonds whose two atoms are both of the elements {LIST}; ignore every other bond.`
    `{LIST}` 是元素集合 S 按字母序：两个写 `X and Y`，三个及以上写 `X, Y and Z`，一个写 `X`（`the elements B`）。
  - 计入氢键：` Hydrogen bonds also count as bonds: an H atom bonded to an N, O or F atom D forms a hydrogen bond to an N, O or F atom A (A not bonded to that H) when H···A ≤ 2.50 Å and the angle D–H···A ≥ 120°.`
    （「···」是三个 U+00B7，「≤」U+2264，「≥」U+2265，「°」U+00B0。）
- 选项四个，值逐字为（顺序由位置均衡决定）：
  - `0 (finite molecules or clusters)`
  - `1 (infinite chains)`
  - `2 (infinite layers)`
  - `3 (three-dimensional framework)`

## 3. 附件

一个输入，`format = fractional-cell-table`，名字 `{id}-cell.txt`。第一行与 F1 相同：

```
{NAME}; cell a = %.5f b = %.5f c = %.5f angstrom, alpha = %.3f beta = %.3f gamma = %.3f degree; {N} atoms; element x y z (fractional)
```

之后每行 `元素 x y z`（`%.8f`），是 CIF 全部对称操作展开、去重后的常规晶胞全部原子。
答案键的 `input_hashes` 记 CIF 资产的路径与 SHA-256；检查器应自己展开 CIF，确认表格就是它。

## 4. 正确答案怎么算（定义，不是实现）

一律按表格算：晶胞参数取表头印出的精度，原子取表里的分数坐标。

### 4.1 共价半径（Å，Cordero et al. 2008；C 取 sp³，Mn、Fe、Co 取高自旋值）

```
H 0.31  Li 1.28  Be 0.96  B 0.84  C 0.76  N 0.71  O 0.66  F 0.57  Na 1.66  Mg 1.41  Al 1.21  Si 1.11  P 1.07
S 1.05  Cl 1.02  K 2.03  Ca 1.76  Sc 1.70  Ti 1.60  V 1.53  Cr 1.39  Mn 1.61  Fe 1.52  Co 1.50  Ni 1.24  Cu 1.32
Zn 1.22  Ga 1.22  Ge 1.20  As 1.19  Se 1.20  Br 1.20  Rb 2.20  Sr 1.95  Y 1.90  Zr 1.75  Nb 1.64  Mo 1.54  Ru 1.46
Rh 1.42  Pd 1.39  Ag 1.45  Cd 1.44  In 1.42  Sn 1.39  Sb 1.39  Te 1.38  I 1.39  Cs 2.44  Ba 2.15  La 2.07  Ce 2.04
Nd 2.01  Sm 1.98  Eu 1.98  Gd 1.96  Er 1.89  Yb 1.87  Lu 1.87  Hf 1.75  Ta 1.70  W 1.62  Re 1.51  Os 1.44  Ir 1.41
Pt 1.36  Au 1.36  Hg 1.32  Tl 1.45  Pb 1.46  Bi 1.48
```

题面只列表中出现的元素；检查器以题面列出的数值为准，并核对它们与本表一致。

### 4.2 键

- 非金属集合 NM = {H, B, C, N, O, F, Si, P, S, Cl, As, Se, Br, Te, I}；其余元素都按金属处理（Ge、Sb、Bi 也是金属）。
- 原子 i 与原子 j 的周期像 j + t（t ∈ ℤ³，i = j 时 t ≠ 0）成键，当且仅当笛卡尔距离 d ≤ 1.2 × (r_i + r_j)，且「i、j 至少一个属于 NM，或整个晶体里没有 NM 元素」。
- 限定元素子网：只保留两端元素都属于 S 的键。
- 计入氢键：在全部键之外再加氢键。H 原子 h 与至少一个 D ∈ {N, O, F} 按上面的判据成键；受体 A ∈ {N, O, F} 的某个像满足 d(h, A) ≤ 2.50 Å、A（这个像）不与 h 成键、且对 h 的某个成键 D 有 ∠D–h···A ≥ 120°，则 h 与 A 之间加一条键。

### 4.3 维度

1. 把键看成周期图：节点是表里的原子，边 (i, j, t) 连 i 与 j 在晶胞 t 里的像。
2. 只看至少有一条键的原子；按边求连通分量（忽略 t）。
3. 对每个分量，从任一原子出发给分量里每个原子一个「所在晶胞」p(i) ∈ ℤ³（沿边走：p(j) = p(i) + t）。分量里每条边给出一个闭合矢量 p(i) + t − p(j)；这些矢量在 ℚ³ 上的秩（0–3）就是该分量的维度。
4. 前提：所有分量维度相同（题面写明）。答案 = 这个维度。

## 5. 生成器保证的前提（检查器应独立复核，违反即判失败）

1. 晶胞 ≤ 600 个原子；元素都在 4.1 表里；题面列出的半径与 4.1 一致。
2. 所有分量维度相同，且至少有一条键。
3. **判据稳健**：把每个原子对的共价上限同时改成 1.2 × (r_i + r_j) − 0.03 Å 和 + 0.03 Å（计入氢键时，严格一侧同时用 H···A ≤ 2.47 Å、角 ≥ 121°，宽松一侧用 2.53 Å、119°），两种情况下前提 2 仍成立且维度与答案相同。印出精度下贴着上限的距离不影响答案。
4. **变体必须有意义**：限定元素子网与计入氢键两种变体，答案必须与同一晶体的「全部键」答案不同（全部键答案也须满足前提 2、3）。否则限定或氢键对答案没有作用，题就是全部键题的重复。
5. 计入氢键变体：表里有 H 原子，且至少有一条氢键。
6. 限定元素子网：S 是晶体元素的非空子集，且 S 内至少有一条键。

## 6. 错误选项（生成器用；检查器只验证它们的值不是答案）

四个选项固定是 0、1、2、3 四个维度，错误选项就是另外三个维度。每个错误选项在审计里记下「哪种读错方式会得到它」：按下表顺序，第一个给出该维度的误读（误读下各分量维度不同时取最大值）；都给不出的记为补位。

| 规则名 | 读错的方式 | 适用 | 可信度 |
|---|---|---|---|
| `restriction_ignored` | 忽略「只看元素 S」，用全部键 | 限定元素子网 | 3 |
| `hydrogen_bonds_ignored` | 忘了把氢键算进去 | 计入氢键 | 3 |
| `hydrogen_bonds_as_bonds` | 把氢键当成键（判据同 4.2） | 全部键、限定子网，且存在氢键 | 3 |
| `metal_ligand_bonds_missed` | 漏掉配位键：金属与非金属之间的键都不算 | 有这类键时 | 3 |
| `single_cell` | 不考虑周期像，只连表里同一晶胞内的原子（结果总是 0） | 全部 | 3 |
| `boundary_crossing` | 有键穿过哪几个方向的晶胞面就算在哪几个方向延伸（不检查是否连回自己的像） | 全部 | 2 |
| `loose_cutoff` | 判据放宽到 1.35 × (r₁ + r₂) | 全部 | 2 |
| `tight_cutoff` | 判据收紧到 1.05 × (r₁ + r₂) | 全部 | 1 |
| `other_dimension` | 补位：不是任何误读的结果 | — | 1 |

至少一个错误选项由可信度 ≥ 2 的误读给出，否则不出题。

## 7. 枚举与产出预估

- 每个晶体：
  - 全部键一题。
  - 限定元素子网：晶体同时含金属与非金属时，S = 全部非金属元素；晶体含两种及以上金属元素时，另加每种金属 M 的 S = {M} ∪ 全部非金属元素。
  - 计入氢键一题（表里有 H）。
- 各变体都过第 5 节前提才出题。
- 题号：`EN-COD{cod}-NDIM-ALL`、`EN-COD{cod}-NDIM-SUB-{元素用 - 连}`、`EN-COD{cod}-NDIM-HB`。
- **去重**（只留 COD 号最小的一个）：
  - 全部键：同型晶体只留一个。同型 = 化学计量比模式（各元素原子数除以最大公约数后排序，不看元素符号）、晶胞原子数、轴比 b/a 与 c/a（两位小数）、三个晶胞角（取整到度）与答案都相同。例：岩盐型 NaCl、MgO、NiO、CoO 只留一个；五个 Al₂₀XV₂ 只留一个。换了元素符号的同一道题不重复出。
  - 限定元素子网与计入氢键：组成（各元素原子数除以最大公约数）、晶胞原子数、变体（含 S）与答案都相同的只留一个。
- 探针 `probe-network_dimensionality-v01`（2026-11-12，--no-publish）：126 道全部生成，独立检查器 126/126，答案位置 A31 B31 C32 D32。
  - 材料 44（0 维 16、1 维 1、2 维 2、3 维 25；34 个结构）。
  - 物理 45（2 维 30、3 维 13、0、1 维各 1；35 个结构）。
  - 化学 37（0 维 23、3 维 8、2 维 4、1 维 2；24 个结构）。
  - 变体：全部键 93、限定元素子网 21、计入氢键 12。错误选项 378 个里，登记误读给出 170 个，补位 208 个（四个维度固定，补位不可避免）。
- 典型题：方解石只看 C、O → 0 维（CO₃ 岛）；瓦兹利石只看 Si、O → 0 维（Si₂O₇ 双四面体）；BaFe₂As₂ 只看 Fe、As → 2 维；K₂CuF₄ 只看 Cu、F → 2 维；聚合 C₇₀（Science 2001）→ 1 维；α-甘氨酸计入氢键 → 2 维；MoS₂ → 2 维。

## 8. 局限（写进 `checks.limits` 与 registry）

- 键按共价半径和 1.2 倍容差的几何判据判定，不按键价、电子密度或能量。离子接触也按同一判据算键，所以 NaCl 是 3 维，不是「无键」。
- 理想晶胞坐标，不含热振动与无序；不计 CIF 里没有给出的 H 原子（部分有机 CIF 省略 H，对全部键的维度没有影响）。
- 维度是题面判据下的拓扑结论；换判据（如按范德华接触）可以得出不同维度。
