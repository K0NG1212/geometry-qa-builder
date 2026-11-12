# 族规格：层间距与范德华间隙 `layer_gap`（F3）

**状态：规格已批（用户 2026-11-12）；L1 未做。** 生成器与独立检查器的共同依据；检查器由另一个模型只按本文件实现，不读生成器。

## 1. 考什么

- **能力**：感知。从层状晶体的原子坐标读出三个量之一：范德华间隙宽度、单层厚度、层间重复距离（相邻两层的重复间距）。
- **为什么不是代公式**：题面只定义什么是键、层和间隙，给出堆叠面，但不给每晶胞几层、哪些原子属于哪一层、间隙在哪里。作答要自己从坐标认出层（成键连在一起的原子）、找到层间没有键的空隙，再沿法向量出距离。
  2H 结构每晶胞两层、Bi₂Se₃ 类每晶胞三个五重层，常见错误是把晶格常数 c 当层间距，或者拿间隙两侧最短的斜向原子接触当垂直间隙。
- **为什么有价值**：层间距与范德华间隙决定剥离难易、插层（锂离子电池、超导插层）、转角与异质结的层间耦合，是二维材料文献最常引用的结构数（MoS₂ 层间距约 6.15 Å、间隙约 3 Å）。
- **文献依据**：Wilson & Yoffe, *Adv. Phys.* 18, 193 (1969)（层状过渡金属二硫族化合物的结构）；Novoselov, Mishchenko, Carvalho, Castro Neto, *Science* 353, aac9439 (2016)（二维材料与范德华异质结）；Bi₂Se₃ 五重层结构见 Zhang et al., *Nat. Phys.* 5, 438 (2009)。

## 2. 题面（英文，逐字固定；实际一行，句间一个空格；「Å」是 U+00C5）

```
The table lists every atom of one conventional cell (cell parameters in the first line of the table) of {NAME}.
Treat the crystal as infinite and periodic. The shortest distance of an atom is its distance to the nearest other atom;
the first-shell elements of an atom are the elements whose nearest atom lies within 0.001 Å of its shortest distance.
Two atoms are bonded if, for at least one of them, the other atom's element is one of its first-shell elements and
their distance is at most 1.2 times its shortest distance. The crystal is layered along the ({h} {k} {l}) planes
(Miller indices of this conventional cell): a plane of this family can lie between two layers without crossing any
bond, and a layer is the slab of atoms between two such bond-free gaps. Measure along the normal to these planes.
{ASK} Distances are rounded to 0.01 Å.
```

`{ASK}` 是下面三句之一（逐字）：

| `ask` | 句子 |
|---|---|
| `gap` | `What is the width of the van der Waals gap, that is, the distance between the outermost atomic planes of two adjacent layers?` |
| `layer_thickness` | `What is the thickness of one layer, that is, the distance between its two outermost atomic planes?` |
| `interlayer_spacing` | `What is the interlayer spacing, that is, the repeat distance from one layer to the next?` |

占位符：`{NAME}` 结构名；`{h} {k} {l}` 为整数（可为负，写 `-1`），单个空格分隔。
选项：四个 `{value: "x.xx", unit: "angstrom"}`；答案键 `numeric_answer = {value, unit: "angstrom", decimals: 2, tolerance: "0.005"}`。

## 3. 附件

同 F1：一个 `fractional-cell-table`（六参数表头，之后每行 `元素 x y z`，`%.8f`，CIF 全部对称操作展开、去重后的常规晶胞全部原子）。答案键 `input_hashes` 记 CIF 路径与 SHA-256。一律按表格算（晶胞参数取表头印出的精度）。

## 4. 正确答案怎么算

1. **键**：与 F6 `cleavage_plane` 规格第 4.1 节完全相同（即题面第 3–4 句的定义）。
2. **层位**：u = h·x + k·y + l·z（分数坐标），周期 1 对应法向距离 d_hkl（常规晶胞 (h k l) 的面间距）。把所有原子的 u mod 1 排序，合并差 ≤ 1e-6 的为同一层位。
3. **无键间隙**：相邻两个层位之间（含跨周期那一段，从最大层位到最小层位 + 1）的区间，若取其中点 t，没有任何一根键跨过 u = t + 整数（键 i–j′ 跨过当且仅当 u_i 与 u_j′ 之间夹着某个 t + m），则该区间是无键间隙。一个周期里无键间隙的个数记 n（n ≥ 1）。
4. **层**：被无键间隙隔开的每一段层位为一层（一个周期里 n 层）。
5. **三个量**（Å）：
   - `gap`：无键间隙两端层位之差 × d_hkl。
   - `layer_thickness`：一层内最高与最低层位之差 × d_hkl。
   - `interlayer_spacing`：d_hkl / n。
6. **取整**：保留 2 位小数，四舍五入（ROUND_HALF_UP）。

## 5. 生成器保证的前提（检查器独立复核）

- 题面给出的 (h k l) 满足 |h|, |k|, |l| ≤ 2、最大公约数 1，且至少有一个无键间隙；在所有满足这两条的晶面族里，它的 d_hkl 最大，并且没有另一族的 d_hkl 与它相差 < 1e-4 Å（堆叠面唯一）。
- 各无键间隙的宽度彼此相差 < 0.01 Å；各层的厚度彼此相差 < 0.01 Å（题目问的「那个」值唯一）。
- 正确值离取整边界（x.xx5）至少 1e-6 Å。
- `layer_thickness` 只在单层厚度 ≥ 0.5 Å 时出（h-BN 这类单原子层厚度为 0，不问）。
- 四个选项：恰好一个在正确值 ±0.005 Å 内；其余与正确值相差 > 0.10 Å，彼此相差 > 0.05 Å。
- 只取无机晶体（原子位点或 `_chemical_formula_sum` 含 H 的不取）；晶胞 ≤ 120 个原子。
- **键网络无限延伸**（排除分立分子堆成的分子晶体）：从表中第一个原子出发，沿第 4.1 节的键走（每走一步记下到达原子所在的周期像，即整数平移 n = (n₁, n₂, n₃)，起点为 (0, 0, 0)）；只要能走到某个 max(|n₁|, |n₂|, |n₃|) ≥ 2 的周期像，即为延伸；把所有能走到的原子–周期像都走完仍到不了，则是分立分子，不出题。

## 6. 错误选项（生成器用；检查器只验证它们都不对）

| 规则名 | 读错的方式 | 适用 | 可信度 |
|---|---|---|---|
| `lattice_parameter` | 把堆叠方向的晶胞边长（堆叠面为 (0 0 1) 时是 c）当作所问的量 | 三问 | 3 |
| `ignore_layers_per_cell` | 用 d_hkl（一个周期，含 n 层）当层间距 | spacing、gap | 3 |
| `gap_thickness_swap` | 问间隙报了单层厚度，或反过来 | gap、thickness | 3 |
| `shortest_contact_across_gap` | 拿跨间隙的最短原子间距（斜向）当垂直间隙 | gap | 2 |
| `centre_plane_spacing` | 拿相邻两层中心面的距离（= 层间距）当间隙 | gap | 2 |
| `half_thickness` | 只量了中心面到表面（半层） | thickness | 2 |
| `spacing_as_thickness` | 把层间距当单层厚度（忘了扣掉间隙） | thickness | 2 |
| `gap_as_spacing` | 把间隙当层间距 | spacing | 2 |
| `thickness_as_spacing` | 把单层厚度当层间距（忘了加上间隙） | spacing | 2 |
| `adjacent_plane_spacing` | 把相邻两个原子面的距离（间隙面到同层下一个原子面，如 S 面到 Mo 面）当成间隙或层厚 | gap、thickness | 2 |
| `half_gap` | 从间隙中线量到一侧表面（半个间隙） | gap | 2 |
| `two_layer_repeat` | 数成两层的重复距离（每周期不是两层时才用） | spacing | 2 |

后四条是 2026-11-12 扫描后加的：原有错误值（c、d、层间距）都比间隙和层厚大，57 个候选里 35 个够不到批内目标位次。
曾用过「乘错轴长」（层位差乘了面内的最短晶胞边），它给出 0.77 Å 这种一眼能排除的值，用户 2026-11-12 要求去掉，换成 `adjacent_plane_spacing`；
「把层的重复距离 c/n 当成间隙」即 `centre_plane_spacing`。答案若仍少落 A 位，如实报数，由选题时的剪枝与稳定去平衡，不再加一眼能排除的选项。

## 7. 枚举与产出

- **只取键网络无限延伸的晶体**：由分立分子堆成的分子晶体（如 Mn₂(CO)₁₀，CIF 不含 H 所以无机判定挡不住）不算层状——它的「层」是分子，「间隙」0.77 Å 没有意义（2026-11-12 探针发现）。判定见第 5 节（检查器独立复核）。
- 每个晶体（无机、≤ 120 个原子、有唯一堆叠面）出三问（`gap`、`layer_thickness`、`interlayer_spacing`），题号 `EN-COD{cod}-LGAP-{ask}`。
- 2026-11-12 S4 合入、三个坏晶体撤下后：真正层状约 21 个（WS₂ 2H/3R、MoS₂ ×2、MoSe₂、MoTe₂ 2H 与单斜、WSe₂ ×2、WTe₂、TiS₂、TaS₂、NbSe₂、Bi₂Se₃、Bi₂Te₃、Sb₂Te₃、CrBr₃、LaFeAsO、h-BN、FeSe、COD 1541795），全在物理（P3a）。三问 × 21 ≈ 63，每格单族 50 封顶。

## 8. 局限

层的划分依赖 F6 的几何键定义（层间若有离子成键，如云母，则不算层状）；理想晶胞坐标；不含层间滑移、堆垛层错与热膨胀。
