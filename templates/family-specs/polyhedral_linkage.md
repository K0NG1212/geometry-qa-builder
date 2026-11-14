# 族规格：配位多面体连接方式 `polyhedral_linkage`（F12，2026-11-13）

**状态：待审（L1 由跨厂商审查组判）。**

> 生成器与独立检查器的共同依据。检查器由另一个模型只按本文件和题面实现，不读生成器代码。

## 1. 考什么

- **能力**：感知。给出一个晶体常规晶胞的全部原子，指定一个阳离子 X，数出它的配位多面体与同种阳离子的相邻多面体之间，各有多少个共角、多少个共边、多少个共面。
- **为什么不是代公式**：要自己完成三步。
  1. 按 F1 的第一配位层规则给每个 X 原子划出多面体（带周期像）。
  2. 找出与中心多面体共用顶点的所有其他 X 多面体（含中心原子自己的周期像）。
  3. 按共用顶点数分类：1 个顶点为共角，2 个为共边，3 个及以上为共面。
- **为什么有价值**：多面体怎么连接（共角、共边、共面）是描述氧化物、硅酸盐、钙钛矿与层状化合物结构的基本语言，也和 Pauling 第三规则（共边、共面降低稳定性）直接相关。教科书例子：
  - 金红石 TiO₆：2 个共边、8 个共角。
  - 刚玉 AlO₆：1 个共面、3 个共边、9 个共角。
  - 钙钛矿 TiO₆：6 个共角。
- **适用结构**：`templates/structures.json` 的 `crystals`（通过 `enumerators.load_crystals` 取，已排除下线条目），COD CIF 按全部对称操作展开，每个晶胞 ≤ 120 个原子，不含 H。

## 2. 题面（英文，逐字固定；实际是一行，句与句之间一个空格）

```
The table lists every atom of one conventional cell of {NAME} (cell parameters in the first line of the table).
Treat the crystal as infinite and periodic. For every {X} atom, its coordination polyhedron has as vertices all {P}
atoms (periodic images included) within 1.2 times that atom's shortest {X}–{P} distance. Consider the {X} atom in row
{ROW} of the table. Two {X} polyhedra are linked when they share at least one vertex (the same {P} atom, same periodic
image): through a corner if they share exactly one vertex, an edge if exactly two, a face if three or more. Count the
other {X} polyhedra (periodic images of the same {X} atom included) linked to the polyhedron of this atom through a
corner, through an edge and through a face. Which counts are right?
```

- `{NAME}`：结构名，如 `rutile (TiO2, COD 9004141)`。
- `{ROW}`：表中数据行的行号，表头那一行不算，第一个原子是 row 1。
- `{X}`、`{P}`：元素符号；X 是阳离子，P 是它的第一配位层元素。
- **选项**：形如 `8 through a corner, 2 through an edge, 0 through a face`。四个选项互不相同。
- **字符**：「–」是 U+2013。

## 3. 附件

一个输入：
- 名字 `{id}-cell.txt`，`format = fractional-cell-table`。
- 第一行与 F1 相同：`{NAME}; cell a = %.5f b = %.5f c = %.5f angstrom, alpha = %.3f beta = %.3f gamma = %.3f degree; {N} atoms; element x y z (fractional)`。
- 之后每行 `元素 x y z`（`%.8f`）。

答案键的 `input_hashes` 记 CIF 资产；检查器用公共的 `checkers/cells.same_cell` 确认表格就是该 CIF 的展开。

## 4. 正确答案怎么算（定义，不是实现）

一律按表格算：晶胞参数取表头印出的精度，原子取表里的分数坐标。

1. **多面体**：对每个 X 原子 i，d₁(i) = i 到 P 原子（含周期像）的最短距离。顶点 = 距离 ≤ 1.2 · d₁(i) 的全部 P 原子周期像，每个顶点由「表里第几个 P 原子 + 整数平移」确定。
2. **相邻**：中心原子 c 的多面体与 X 原子 j 在平移 t 下的多面体（j = c 时 t ≠ 0），只要至少共用一个顶点（同一个 P 原子、同一个周期像）就算相邻。
3. **分类**：共用 1 个顶点为共角，2 个为共边，≥ 3 个为共面。
4. **答案**：（共角数，共边数，共面数），即三类相邻多面体各有多少个。

## 5. 生成器保证的前提（检查器应独立复核，违反即判失败）

1. 晶胞 ≤ 120 个原子，表里没有 H。
2. **P 是每个 X 原子的第一配位层元素**：
   - 对表中每个 X 原子，最近的原子（含周期像）属于元素 P；
   - 别的元素的最近距离都比它到 P 的最近距离至少长 0.001 Å。
   - P 属于阴离子集合 {N, O, F, P, S, Cl, As, Se, Br, Te, I}，X 不属于这个集合。
3. **多面体边界清楚**（同 F1）：对每个 X 原子，没有 P 原子（含周期像）的距离落在 (1.15 · d₁, 1.30 · d₁) 区间里。每个 X 多面体至少 3 个顶点。
4. 中心多面体至少有一个相邻多面体。

## 6. 错误选项（生成器用；检查器只验证它们都不等于正确答案）

按下表顺序取前三个互不相同、也不等于正确答案的计数组合；至少两个来自可信度 ≥ 2 的误读，否则不出题。

| 规则名 | 读错的方式 | 可信度 |
|---|---|---|
| `no_periodic_images` | 没考虑周期像：多面体只用表里的 P 原子（d₁ 也只在表内找），相邻多面体只看表里的其他 X 原子 | 3 |
| `edge_as_two_corners` | 把共边数成两个共角：（共角 + 2 × 共边，0，共面） | 3 |
| `second_shell` | 把第二配位层算进来：每个 X 多面体都把断层后面那一组 P（≤ 断层后最近距离 + 0.001 Å）也当成顶点，再按第 4 节数 | 2 |
| `face_as_edges` | 把共面当成共边：（共角，共边 + 共面，0） | 2 |
| `shared_vertices_as_corners` | 数的是共用顶点总数而不是相邻多面体：（共角 + 2 × 共边 + 3 × 共面，0，0） | 2 |
| `corners_edges_swapped` | 把共角数和共边数对调 | 1 |

## 7. 枚举与产出

- **晶体**：按第 1、5 节筛。X 取满足第 5.2、5.3 条的每种阳离子元素。
- **中心**：同一种 X 里答案（三类计数）相同的原子只出一次，取行号最小的。
- **去重**：同型晶体只留 COD 号最小的一个。同型 = 化学计量比模式（各元素原子数除以最大公约数后排序，不看元素符号）、晶胞原子数、轴比 b/a 与 c/a（两位小数）、三个晶胞角（取整到度）、X 的配位数与答案都相同。例：岩盐型 NaCl、MgO、NiO、CoO 只留一道。
- **题号**：`EN-COD{cod}-LINK-{X}-{ROW}`。
- 一个结构同族最多 4 道由选题流程限定。
- 原型（2026-11-13，main `77c1ae2`，去重前）：材料约 64、物理约 66、化学约 2 个（晶体, X, 环境）。
- 探针 `probe-polyhedral_linkage-v01`（--no-publish）：
  - 85 个候选，82 道生成（3 道凑不齐三个不同的错误计数）。独立检查器 82/82，答案位置 A21 B20 C21 D20。
  - 材料 38（30 个结构）、物理 42（36 个结构）、化学 2。
  - 同型去重后，金红石型由斯石英（COD 1544731）代表，刚玉型由赤铁矿（COD 9000139）代表。

## 8. 局限（写进 `checks.limits` 与 registry）

- 多面体按几何的第一配位层规则（1.2 · d₁）划定，不按键价。
- 只数同种阳离子之间的连接，不数与其他阳离子多面体的连接。
- 理想晶胞坐标，完全占位。
