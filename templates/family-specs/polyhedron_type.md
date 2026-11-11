# 族规格：配位多面体类型 `polyhedron_type`（F5）

**状态：未批（2026-11-11 夜间，用户在睡觉）。** 生成器与独立检查器的共同依据；检查器由另一个模型只按本文件实现，不读生成器。

## 1. 考什么

- **能力**：感知。在无限周期晶体里，以指定原子为中心，取它的第一配位层多面体（与 F1 `polyhedron_angle` 同一定义），判断它最接近哪种理想多面体：同样 6 个顶点，是八面体还是三棱柱；同样 4 个顶点，是四面体还是平面正方形。
- **为什么不是代公式**：题面只说「按连续形状度量判，最小者为准」，不给任何数。作答要先认出中心、取周期像、划定多面体，再判断几何形状。几何判断往往一眼可见（八面体对位角约 180°、三棱柱没有对位顶点），并不需要真的把度量算出来；严格的度量只用来让答案无歧义。
- **为什么有价值**：配位几何是晶体化学最基本的结构描述，直接关系到性质。例如 2H-MoS₂ 里 Mo 是三棱柱配位（半导体），1T-MoS₂ 里是八面体配位（金属性）；NiAs 型、ZnS、PtS 等的配位几何是教科书内容。常见错误是按配位数套「最常见的形状」：配位数 6 就说八面体，配位数 4 就说四面体。
- **文献依据**：连续形状度量（continuous shape measure，CShM）：Pinsky & Avnir, *Inorg. Chem.* 37, 5575 (1998)；Alvarez, Alemany, Casanova, Cirera, Llunell, Avnir, *Coord. Chem. Rev.* 249, 1693 (2005)（形状图与 SHAPE 程序的参考多面体）。MoS₂ 两种多型的配位：Wilson & Yoffe, *Adv. Phys.* 18, 193 (1969)。
- **适用结构**：`templates/structures.json` 的 `crystals`（COD CIF，按全部对称操作展开，完全占位），与 F1 相同的晶体与过滤（不取 H；晶胞 ≤ 600 个原子）。

## 2. 题面（英文，逐字固定；实际是一行，句与句之间一个空格；「–」是 U+2013）

```
The table lists every atom of one conventional cell (cell parameters in the first line of the table) of {NAME}.
Treat the crystal as infinite and periodic. Take the {C} atom at fractional ({x}, {y}, {z}) as the centre.
Its coordination polyhedron consists of every {P} atom, periodic images included, whose distance from the
centre is at most 1.2 times the shortest {C}–{P} distance. Which ideal shape best describes this coordination
polyhedron? Judge by the continuous shape measure of Pinsky and Avnir against the ideal shapes listed in the
options that have the same number of vertices; the shape with the smallest measure is the answer.
```

占位符同 F1：`{NAME}` 结构名，`{C}`、`{P}` 元素符号，`{x} {y} {z}` 为中心在表中的分数坐标（`%.4f`）。

选项：四个 `{value: <形状名>}`，形状名只取下表第二列的九个字符串之一（逐字）。

## 3. 附件

与 F1 相同：一个 `fractional-cell-table`，六参数表头，之后每行 `元素 x y z`（`%.8f`），为 CIF 全部对称操作展开、去重后的常规晶胞全部原子。答案键 `input_hashes` 记 CIF 路径与 SHA-256。一律按表格算（晶胞参数取表头精度）。

## 4. 正确答案怎么算

1. 多面体：与 F1 规格第 4 节第 1–3 步完全相同（中心、周期像、d₁、顶点 = ≤ 1.2·d₁ 的 `{P}` 原子）。顶点数记 CN。
2. 参考多面体（顶点坐标，任意单位；计算时各自平移到顶点质心）：

| 代号 | 形状名（选项里逐字用这个） | CN | 顶点 |
|---|---|---|---|
| T-4 | `regular tetrahedron (4 vertices)` | 4 | (1,1,1) (1,−1,−1) (−1,1,−1) (−1,−1,1) |
| SP-4 | `square (4 vertices, planar)` | 4 | (1,0,0) (0,1,0) (−1,0,0) (0,−1,0) |
| SS-4 | `seesaw (4 vertices, cis-divacant octahedron)` | 4 | (1,0,0) (−1,0,0) (0,1,0) (0,0,1) |
| TBPY-5 | `trigonal bipyramid (5 vertices)` | 5 | (0,0,1) (0,0,−1) (1,0,0) (−1/2,√3/2,0) (−1/2,−√3/2,0) |
| SPY-5 | `square pyramid (5 vertices, vacant octahedron)` | 5 | (1,0,0) (−1,0,0) (0,1,0) (0,−1,0) (0,0,1) |
| PP-5 | `pentagon (5 vertices, planar)` | 5 | (cos 72°k, sin 72°k, 0)，k = 0…4 |
| OC-6 | `regular octahedron (6 vertices)` | 6 | (±1,0,0) (0,±1,0) (0,0,±1) |
| TPR-6 | `trigonal prism (6 vertices, all edges equal)` | 6 | (r cos 120°k, r sin 120°k, ±1/2)，r = 1/√3，k = 0,1,2（上下两三角形重叠，边长都为 1） |
| HP-6 | `hexagon (6 vertices, planar)` | 6 | (cos 60°k, sin 60°k, 0)，k = 0…5 |

3. 连续形状度量：Q = 多面体顶点的笛卡尔坐标（Å，平移到顶点质心，不含中心原子），P = 参考多面体顶点（平移到其质心）。
   S(Q, P) = 100 × min_{π, R, s} Σᵢ |qᵢ − s·R·p_π(i)|² / Σᵢ |qᵢ|²，π 取遍顶点的全部一一对应，R 取遍真转动（行列式 +1），s > 0 为缩放。
   对固定 π，最优 s 与 R 给出 S = 100 × (1 − M² / (Σ|q|² · Σ|p|²))，M = max_R Σᵢ qᵢ·(R p_π(i))。
4. 答案 = 与多面体顶点数相同的三个参考形状里 S 最小的那个。

## 5. 生成器保证的前提（检查器独立复核）

- F1 的前提全部成立：只问第一配位层（d₁ 与中心到任何非氢原子的最短距离相差 ≤ 0.001 Å）；(1.15·d₁, 1.30·d₁) 内没有配体原子。
- 4 ≤ CN ≤ 6。
- 最小的 S ≤ 5.0，且同 CN 的次小 S 至少比它大 3.0（答案无歧义）。
- 四个选项是第 4 节表里四个不同的形状名，恰好一个是答案。

## 6. 错误选项（生成器用；检查器只验证它们都不是答案）

| 规则名 | 读错的方式 | 可信度 |
|---|---|---|
| `default_shape_for_cn` | 按配位数套最常见的形状（CN 4 → 四面体，CN 5 → 三角双锥，CN 6 → 八面体），没看几何 | 3 |
| `shortest_bonds_only` | 低对称时只取最短那几根键（0.001 Å 内）组多面体，顶点数变少，选了那个顶点数下最像的形状 | 3 |
| `no_periodic_images` | 只用表里这个晶胞内的原子，漏了周期像，顶点数变了 | 2 |
| `missed_one_image_vertex` | 漏数一个周期像顶点（顶点不在表里这个晶胞内的那些里，去掉一个后最像某形状），顶点数少一 | 2 |
| `one_extra_vertex` | 把多面体外最近的那一个配体原子也算成顶点（它须唯一最近），顶点数多一 | 2 |
| `second_best_shape` | 同顶点数里形状度量第二小的那个（看走眼） | 2 |
| `other_same_cn` | 同顶点数的第三个形状 | 1 |

改变顶点数的几条（`shortest_bonds_only`、`no_periodic_images`、`missed_one_image_vertex`、`one_extra_vertex`）只有在得出 4–6 个顶点、且得出的形状名与答案不同时才可用；四个选项必须互不相同。后两条是 2026-11-11 夜间扫描后加的：八面体、四面体答案原先只有两个同顶点数形状可当干扰项，89 个候选因此凑不齐三个选项。

## 7. 枚举与产出预估

- 与 F1 相同的环境（每个晶体 × 每个对称不等价中心 × 第一配位层配体），只保留 CN 4–6。题号 `EN-COD{cod}-PTYPE-{C}-{P}-{row}`。
- 产出等探针；预计材料能到每格 50，物理受物理晶体数限制（F1 物理 36 道，本族只取 CN 4–6，会更少）。
- **答案内容的偏斜**：氧化物里八面体占多数，答案会偏向 `regular octahedron`；探针会报各形状的答案分布。

## 8. 局限

参考形状只用九个（每个 CN 三个），不含 SHAPE 程序里更细的变体（如 Johnson 三角双锥、球面四方锥）；多面体划分沿用 F1 的几何阈值；理想晶胞坐标，不含热振动与无序。
