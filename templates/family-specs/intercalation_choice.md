# 族规格：插层宿主选择 `intercalation_choice`（F4）

**状态：已批（2026-11-12）：用户同意实现时的两处定稿——改用位点模型、间隙面不平整的宿主不取。L1 未做。**
生成器与独立检查器的共同依据；检查器由另一个模型只按本文件实现，不读生成器。

## 1. 考什么

- **能力**：设计。要把一个给定尺寸的离子（Li⁺、Na⁺、K⁺、Cu⁺、Ag⁺、Mg²⁺）插进层状宿主的范德华间隙，从四个候选宿主里选出层间所需扩张最小的那个。
- **原则 9**：不生成插层后的结构。只用宿主现有结构读出间隙与空穴的几何，加上文献离子半径，算「层要撑开多少」。
- **为什么不是代公式**：题面给了位点和扩张量的定义以及半径，但不给层、间隙、表面原子和空穴位置。作答要按 F3 的定义认出层与间隙，找出间隙两侧的表面原子，找到余量最大的空穴，再算各宿主所需的扩张。
- **为什么有价值**：插层是锂 / 钠离子电池电极、插层超导（CuₓBi₂Se₃、Li–FeSe）、二维材料剥离的核心步骤，选宿主时最先做的就是这种几何估算。本族的模型给出 TiS₂ 插 Li⁺ 需撑开 0.55 Å，与 LiTiS₂ 实测 c 轴 5.70 → 6.19 Å（+0.49 Å）同量级；给出 Bi₂Se₃ 的空穴最大、插 Cu⁺ 只需 0.13 Å，与 CuₓBi₂Se₃ 是常见插层体系一致。
- **文献依据**：Whittingham, *Prog. Solid State Chem.* 12, 41 (1978)（插层化学，LiTiS₂ 的层间扩张）；Hor et al., *Phys. Rev. Lett.* 104, 057001 (2010)（CuₓBi₂Se₃ 插层超导）；Shannon, *Acta Cryst.* A32, 751 (1976)（离子半径）。
- **为什么不用原草案的公式**：原草案 Δ = D + r_上 + r_下 − g 里客体直径 D 对所有宿主是同一常数，宿主排名与客体无关；而且真实间隙的垂直面距总小于两侧原子半径之和（接触是斜向的），按它所有宿主都要撑开、只比 g − 2r。位点模型让客体尺寸真正参与比较。

## 2. 题面（英文，逐字固定；实际一行，句间一个空格；「–」U+2013、「Å」U+00C5、上标 ⁺ U+207A、² U+00B2、⁻ U+207B）

```
Tables 1–4 list every atom of one conventional cell of four layered host crystals (cell parameters in the first line
of each table). Treat each crystal as infinite and periodic. The shortest distance of an atom is its distance to the
nearest other atom; the first-shell elements of an atom are the elements whose nearest atom lies within 0.001 Å of its
shortest distance. Two atoms are bonded if, for at least one of them, the other atom's element is one of its
first-shell elements and their distance is at most 1.2 times its shortest distance. In every host the layers are
stacked along the (0 0 1) planes: a plane of this family can lie between two layers without crossing any bond, and the
van der Waals gap lies between the outermost atomic planes (the gap faces) of two adjacent layers. A {GUEST} ion
(radius {RG} Å) is to be placed on the mid-plane of the gap, at the candidate site with the largest clearance.
Candidate sites are the points of the mid-plane directly above or below any atom, and the centroids of any three atoms
of one gap face whose pairwise distances parallel to the planes are all at most 1.2 times the shortest such distance
between atoms of that face. The clearance of a point is the smallest value, over the atoms of both gap faces, of its
distance to the atom minus the atom's ionic radius ({ANIONS}). The layers then move apart rigidly along the normal,
keeping the site on the mid-plane; the expansion is the smallest increase of the gap width that makes the clearance
at the site at least {RG} Å. Which host needs the smallest expansion?
```

- `{GUEST}` 写作 `Li⁺`、`Na⁺`、`K⁺`、`Cu⁺`、`Ag⁺`、`Mg²⁺`；`{RG}` 为 Shannon 六配位半径，两位或三位小数照第 5 节表写。
- `{ANIONS}`：四个宿主间隙面上出现的阴离子，按 S、Se、Te 顺序列出，如 `S²⁻ 1.84 Å, Se²⁻ 1.98 Å`。
- 选项：`{value: "Table N: {NAME}"}`，N ∈ {1, 2, 3, 4}，四个选项各对应一张表。

## 3. 附件

四个 `fractional-cell-table`，名字 `{id}-host-1.txt` … `-host-4.txt`，格式同 F1（六参数表头，`%.8f`，CIF 全部对称操作展开后的常规晶胞全部原子）。表号按 COD 号从小到大排（与答案位置无关）。答案键 `input_hashes` 记四个 CIF。一律按表格算。

## 4. 正确答案怎么算

对每个宿主：

1. **层与间隙**：同 F3 规格第 4 节（堆叠面固定为 (0 0 1)，须是 F3 意义下唯一的堆叠面）。取一个无键间隙：下面 u = lo、上面 u = hi（hi 可大于 1）。**间隙面原子** = 层位 u 恰为 lo 或 hi 的全部原子及其周期像。
2. **候选位点**（都在中面 u = (lo + hi)/2 上）：(a) 每个原子（含周期像；层内全部原子，不限于间隙面原子）沿法向投影到中面的点；(b) 同一间隙面里任意三个原子，若它们沿面内方向的两两距离都 ≤ 1.2 × 该面面内最短原子间距，则取三者面内位置的质心，投到中面。
3. **余量**：点 p 的余量 = min over 两个间隙面的全部原子 i（|p − q_i| − r_i），r_i 为该原子元素的离子半径（第 5 节）。**位点** = 余量最大的候选。
4. **扩张**：位点相对每个间隙面原子 i 的面内距离 h_i、法向距离 v_i（= g/2）。层沿法向刚性分开 Δ、位点保持在中面时，距离变为 √(h_i² + (v_i + Δ/2)²)。所需扩张 = 使所有 i 都满足 √(h_i² + (v_i + Δ/2)²) − r_i ≥ r_G 的最小 Δ ≥ 0，即 Δ = max(0, max_i 2·(√((r_G + r_i)² − h_i²) − v_i))（只对 r_G + r_i > h_i 的 i 取）。
5. **答案** = Δ 最小的宿主。

## 5. 半径（Shannon 1976，六配位，Å）

客体：Li⁺ 0.76、Na⁺ 1.02、K⁺ 1.38、Cu⁺ 0.77、Ag⁺ 1.15、Mg²⁺ 0.72。间隙面阴离子：S²⁻ 1.84、Se²⁻ 1.98、Te²⁻ 2.21。

## 6. 生成器保证的前提（检查器独立复核）

- 四个宿主的间隙面原子全是 S、Se 或 Te；每个宿主的堆叠面是 (0 0 1) 且唯一（F3 规则）。
- 四个宿主都满足 F3 规格第 5 节的「键网络无限延伸」（从表中第一个原子沿 F3 第 4.1 节的键能走到至少两个晶胞外），即都是层状晶体而不是分子晶体（L2 第四轮补记：生成器经 layers.analyse 本来就执行这一条，检查器此前未复核）。
- 四个宿主是四种不同化合物（按表的约化组成），只取无机晶体，晶胞 ≤ 120 个原子。
- 答案的 Δ 比其余三个都小至少 0.10 Å。

## 7. 错误选项

| 规则名 | 读错的方式 | 可信度 |
|---|---|---|
| `largest_gap` | 选范德华间隙（面距）最宽的宿主，不看空穴几何与阴离子大小 | 3 |
| `largest_interlayer_spacing` | 选层间距最大的宿主（没扣掉层本身的厚度） | 3 |
| `vertical_only` | 只算正对的两个面原子（h = 0），即比 g − 2r_阴离子，选它最大的 | 2 |
| `largest_lattice_c` | 选晶格常数 c 最大的宿主 | 2 |
| `runner_up` | Δ 第二小 | 2 |
| `larger_expansion` | 其余（补位） | 1 |

每题至少一个错误选项由登记误读（前四条之一）选出。

## 8. 枚举与产出

- 宿主池：现有层状晶体里间隙面全为 S/Se/Te、且**间隙面是平的**——面所在层位与同一层里下一个原子层位相距 ≥ 1.0 Å。
  平整的面这个距离是 1.4–1.8 Å（下面是金属原子面）；畸变相 1T′-MoTe₂ 与 Td-WTe₂ 的表面 Te 分处两个高度、只差约 0.61 Å，
  最外层只含一半 Te，空穴与余量取决于另一半算不算，独立检查器在 1T′-MoTe₂ 作答案的 6 道题上与生成器不一致（2026-11-12），所以不取。
  余下约 15 个结构、11 种化合物，全在物理。
- 每个客体 × 每个宿主作答案：候选从 Δ 至少大 0.10 Å、且化合物不同的宿主里挑（先误读赢家，再按 Δ 补位）。题号 `EN-COD{answer}-ICAL-{guest}`，`cod` 记答案宿主。

## 9. 局限

刚性层、位点固定在中面的硬球模型，不计层滑移、电荷转移造成的层间距变化与客体的极化；离子半径取六配位值；扩张量是几何下限，不等于实验测得的 c 轴变化。
