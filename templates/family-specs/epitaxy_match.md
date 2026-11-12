# 族规格：外延衬底匹配 `epitaxy_match`（F2，2026-11-11，用户已批；超胞不算）

> 生成器与独立检查器的共同依据。检查器由另一个模型只按本文件和题面实现，不读生成器代码（HANDOFF_2026-11-11 第 3 节）。

## 1. 考什么

- **能力**：设计。给定一种薄膜晶体和它要贴在衬底上的晶面，从四个候选「衬底晶体 + 晶面」里选出面内晶格失配最小的那个。
- **为什么不是代公式**：失配怎么比是题面定义好的，但要比的东西（每个晶面上的二维表面网格）题里不给，要从三维结构自己推：
  1. 先认出晶体真正的平移周期，包括面心、体心等**带心平移**。这一点只能从原子坐标看出来，表头的 a、b、c 不够。
  2. 找出落在 (hkl) 面里的全部平移矢量，约化成最短的两条边。
  3. 允许面内转动后，再比较五个网格。
- **为什么有价值**：选衬底是薄膜生长、二维材料转移、异质结设计里最常做的几何判断。最常见的错误是直接拿体相晶格常数 a 比，或者忘了带心。比如 NaCl (001) 面的真实周期是 a/√2 = 3.99 Å，不是 a = 5.64 Å。
  **考的是面内晶格匹配的几何判断，候选晶体不一定是常用衬底**（用户 2026-11-12 定，不把衬底收紧到 SrTiO₃、蓝宝石、MgO、InP 这类常用衬底：探针 83 道里正确答案是常用衬底的只有约 17 道，收紧后低于每格 20 道的停止线）。
- **适用结构**：`templates/structures.json` 的 `crystals`（COD CIF，按全部对称操作展开，完全占位），每个晶胞 ≤ 80 个原子。

## 2. 题面（英文，逐字固定；检查器按这个模板解析）

```
Table 1 lists every atom of one conventional cell of the film crystal {FILM}; tables 2–5 list every atom of one
conventional cell of four candidate substrate crystals (cell parameters in the first line of each table).
The film is to be grown with its ({h} {k} {l}) plane on the substrate surface. Each option names a substrate table
and the plane of that substrate used as the surface (Miller indices of its conventional cell). For each crystal use
its true translational periodicity: every lattice translation of the structure, including centring translations.
The surface mesh of a plane is its two-dimensional lattice of translations, in reduced form (the two shortest
non-parallel translations in the plane; mesh angle taken between 60° and 90°). A film mesh and a substrate mesh are
compatible only if their mesh angles differ by at most 2°; their mismatch is then the larger of |s₁ − f₁|/f₁ and
|s₂ − f₂|/f₂, where f₁ ≤ f₂ and s₁ ≤ s₂ are the two mesh lengths of film and substrate. Meshes are compared one to
one (no supercells), and the film may be rotated within the plane. Which substrate surface gives the smallest mismatch?
```

（实际是一行，句与句之间一个空格；「–」是 U+2013，减号「−」是 U+2212，下标 ₁₂ 是 U+2081、U+2082，≤ 是 U+2264，度号 ° 是 U+00B0。）

- `{FILM}`：薄膜的结构名，如 `halite (NaCl, COD 9008678)`；`{h} {k} {l}`：薄膜晶面的整数 Miller 指数（可为负，写 `-1`）。
- 选项：`{value: "Table N: {NAME}, (h k l)"}`，N ∈ {2, 3, 4, 5}，四个选项各对应一张不同的衬底表。

## 3. 附件

五个输入，`format = fractional-cell-table`，名字 `{id}-film.txt`、`{id}-substrate-2.txt` … `-substrate-5.txt`。
每个文本第一行与 F1 相同：

```
{NAME}; cell a = %.5f b = %.5f c = %.5f angstrom, alpha = %.3f beta = %.3f gamma = %.3f degree; {N} atoms; element x y z (fractional)
```

之后每行 `元素 x y z`（`%.8f`），是 CIF 全部对称操作展开、去重后的常规晶胞全部原子。
答案键的 `input_hashes` 记五个 CIF 资产的路径与 SHA-256；检查器应自己展开每个 CIF，确认表格就是它。

## 4. 正确答案怎么算（定义，不是实现）

一律按表格算：晶胞参数取表头印出的精度，原子取表里的分数坐标。

1. **带心平移**：对一个晶体，分数平移 t（模 1，非零）是带心平移，当且仅当把表里每个原子平移 t 之后，都落在同元素的某个原子上（每个坐标容差 1e-3，模 1）。
   平移格 = 常规格 ℤ³ 加上全部带心平移生成的格。
2. **面内平移**：平移格里满足 h·v₁ + k·v₂ + l·v₃ = 0 的矢量 v（分数坐标）。
3. **约化网格**：取面内最短的非零平移 u，再取不与 u 平行的最短平移 w，做二维高斯约化，得到长度 f₁ ≤ f₂（Å），网格角取 u、w 夹角与其补角中不超过 90° 的那个（落在 60°–90°）。
4. **失配**：薄膜网格 (f₁, f₂, γ_f)、衬底网格 (s₁, s₂, γ_s)；|γ_f − γ_s| > 2° 视为不相容（失配 = ∞）；否则失配 = max(|s₁ − f₁|/f₁, |s₂ − f₂|/f₂)。
5. 答案 = 失配最小的选项。

## 5. 生成器保证的前提（检查器应独立复核，违反即判失败）

- 正确选项失配 ≤ 10%。
- 正确选项比次小的选项至少小 1.0 个百分点（不相容的算 ∞）。
- 四张衬底表是四种不同化合物，也都与薄膜不同。「化合物」按表里的组成判：各元素原子数除以它们的最大公约数后的元素→个数映射（如 NaCl 表 4 Na + 4 Cl → {Na: 1, Cl: 1}）。
- 每个晶胞 ≤ 80 个原子。
- 任何选项与薄膜的网格角差都不落在 2° ± 0.01° 内（检查器提出：在印出的精度下，正好贴着 2° 的无法判定）。

## 6. 错误选项（生成器用；检查器只验证它们失配都更大）

三个错误选项尽量是某种读错方式下会「赢」的那个候选：

| 规则名 | 读错的方式 | 可信度 |
|---|---|---|
| `conventional_cell_mesh` | 忘了带心平移，用常规晶胞的面内格子算网格（NaCl (001) 当成 5.64 Å 而不是 3.99 Å） | 3 |
| `bulk_lattice_parameter` | 不看晶面，直接比体相晶格常数 a | 3 |
| `ignore_mesh_angle` | 只比两条边长，不管网格角是否相容（方格贴到六角格上） | 2 |
| `d_spacing_match` | 拿 (hkl) 的晶面间距 d 当面内周期来比 | 2 |
| `runner_up` | 按正确规则排第二的候选（失配只差一点） | 2 |
| `larger_mismatch` | 补位：不是任何误读的赢家、也不是次优，只是按正确规则失配更大（或网格角不相容）的候选。不算错误机制，只在误读赢家不足三个时出现（审查补记，2026-11-11） | 2 |

某种误读下的赢家如果恰好就是正确答案，或者与已选的重复，就跳过，用下一条补位。一种误读只有在它自己的赢家「看起来够好」（按该误读算的失配 ≤ 10%）时才算数；至少两个错误选项要由误读选出，否则不出题。

## 7. 枚举与产出预估

- 薄膜：每个晶体 × 七个低指数面 {(001), (010), (100), (110), (101), (011), (111)}；同一晶体网格相同的面只出一次。
- 衬底候选：其余晶体 × 同样七个面。生成器挑出正确答案与三个误读赢家，候选集写进实例规格（`candidates`）。
- 题号 `EN-COD{film}-EPI-{h}{k}{l}`。
- 排除三个坏 COD 条目（原子不全或非体相模型，展开后密度 0.67–1.87 g/cm³，物理上不可能）：TiO₂ 1539682、Fe₃O₄ 2107249、TiO₂ 4124498，既不作薄膜也不作衬底。
  目前由枚举器临时跳过；正式机制（`templates/withdrawn-structures.json`，`enumerators.load_crystals` 读到即跳过）落地后改用它。
- 薄膜与衬底都只取无机晶体：含 H 的（分子晶体，如对乙酰氨基酚）不作薄膜也不作衬底——几何上可算，但没人拿它做外延衬底（2026-11-11 扫描后定）。
- 原型（2026-11-11，scratchpad，未入库）：61 个小晶胞里，有 80 个「薄膜晶面」存在 ≤ 10% 的匹配且至少两种误读赢家不同于正确答案：材料 68、物理 12、化学 3。
  例：NaCl (001) → SrTiO₃ (001)，失配 2.07%（NaCl 面心，(001) 真实周期 a/√2 = 3.99 Å，SrTiO₃ a = 3.905 Å）。

## 8. 局限（写进 `checks.limits` 与 registry）

只比几何网格：一对一、不考虑超胞重合（真实外延常用的 √3×√3 等超胞关系不在本题定义内）、不考虑热膨胀、界面化学、表面重构与终止面。
「失配最小」是题面定义下的几何判断，不等于真实生长一定成功。
