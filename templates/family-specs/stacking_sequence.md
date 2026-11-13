# 族规格：堆垛序列 `stacking_sequence`（F13，2026-11-13）

**状态：待审（L1 由跨厂商审查组判）。**

> 生成器与独立检查器的共同依据。检查器由另一个模型只按本文件和题面实现，不读生成器代码。

## 1. 考什么

- **能力**：感知。给出晶体常规晶胞的全部原子，只看一种元素 E，沿指定方向判断 E 原子层的堆垛序列，例如 …ABAB…（hcp 型）、…ABCABC…（fcc 型）、…AABBAABB…（2H 型二硫族化物的硫族层）。
- **为什么不是代公式**：要自己完成四步。
  1. 按高度把 E 原子分层。
  2. 找出每层在面内的位置。
  3. 判断层与层之间的相对平移是 0、(1/3, 2/3) 还是 (2/3, 1/3)。
  4. 把一个晶胞内的层序约化成最短的重复单元。
  
  真实的错误包括只看一层；把晶胞的重复长度当成堆垛周期（立方 fcc 晶胞沿 c 看只有两层）；把 2H 和 3R、hcp 和 fcc 混为一谈；把位置相同的相邻两层当成一层。
- **为什么有价值**：堆垛序列是金属（fcc / hcp）、纤锌矿 / 闪锌矿、SiC 与过渡金属二硫族化物多型（2H / 3R）结构描述的核心，直接关系到层错、孪晶和多型的物性差别。
- **适用结构**：`templates/structures.json` 的 `crystals`（通过 `enumerators.load_crystals` 取），COD CIF 按全部对称操作展开，每个晶胞 ≤ 120 个原子。

## 2. 题面（英文，逐字固定；实际是一行，句与句之间一个空格）

```
The table lists every atom of one conventional cell of {NAME} (cell parameters in the first line of the table).
Treat the crystal as infinite and periodic, and consider only the {E} atoms. Along the {DIRECTION} they form flat
layers. Give every layer a letter by its position within the layer plane: layers at the same position get the same
letter, and A, B and C are the three positions of a close-packed triangular net. Which sequence describes how the {E}
layers are stacked along this direction?
```

- `{DIRECTION}`：`c axis`（六方或三方晶胞），或 `[1 1 1] direction of the cubic cell`（立方晶胞）。
- **选项**：从下面六个串里取四个不同的，逐字为：
  - `…AAAA…`
  - `…ABAB…`
  - `…ABCABC…`
  - `…AABBAABB…`
  - `…AABBCCAABBCC…`
  - `…ABACABAC…`
  
  「…」是 U+2026。
- `{NAME}`：中性名，只写化学式与 COD 号，形如 `S2W (COD 9012191)`。化学式是表格全部原子的约化组成，按 Hill 顺序（有 C 时 C、H 在前，其余按元素符号字母序；系数 1 不写）。附件第一行的结构名与此相同。
- 题面和选项都不提示答案。**不用 COD 条目的登记名**：登记名里的多型标记（`2H-WS2`、`3R-WS2`、`1T-TiS2`）、相记号（`γ-InSe`、`ε-GaSe`、`α-titanium`）和矿物名（wurtzite、tungstenite）都直接透露堆垛序列（L1 跨厂商意见，2026-11-13）。
- 检查器拒绝题面里任何多型标记：一至两位数字后接 H、R、T、C、O、M（可带 ′），且前面不是字母或数字、后面不是小写字母（如 2H、3R、1T、1T′、4H、6H、15R）；并核对结构名是上面的中性格式、化学式与表格组成一致、COD 号与答案键里的 CIF 一致。

## 3. 附件

一个输入：
- 名字 `{id}-cell.txt`，`format = fractional-cell-table`。
- 第一行与 F1 相同，之后每行 `元素 x y z`（`%.8f`）。

答案键的 `input_hashes` 记 CIF 资产；检查器用公共的 `checkers/cells.same_cell` 核对。

## 4. 正确答案怎么算（定义，不是实现）

一律按表格算，坐标取模 1，容差 0.001（分数坐标）。

### 4.1 六方或三方晶胞（表头 a = b，α = β = 90°，γ = 120°），沿 c

1. **分层**：E 原子按 z 分层，z 相差 ≤ 0.001 的属于同一层。
2. **每层一个原子**：每一层在表里恰好有一个 E 原子，所以它是晶格常数 a 的三角网。
3. **定字母**：最低一层（z 最小）记为 A，它的原子位置记为 (x₀, y₀)。其余每层的原子位置为 (x, y)，取 (x − x₀, y − y₀) 模 1：
   - (0, 0) 记 A；
   - (1/3, 2/3) 记 B；
   - (2/3, 1/3) 记 C；
   - 否则不出题。
4. **层序**：按 z 从小到大排出一个晶胞内的字母串 S。

### 4.2 立方晶胞（表头 a = b = c，三个角都是 90°），沿 [1 1 1]

1. E 子格须是面心立方：表里恰好 4 个 E 原子，两两分数坐标差（模 1）恰为 {(0, 0, 0), (0, ½, ½), (½, 0, ½), (½, ½, 0)} 这四种平移。
2. 满足时 S = ABC（面心立方沿 [1 1 1] 的三层周期）；不满足不出题。

### 4.3 约化

1. **最短重复单元**：把 S 看成循环串，取最短的 u，使 S 是 u 的整数次重复。
2. **规范写法**：在 u 的所有循环移位及其逆序中，按字母首次出现的顺序重新标成 A、B、C，取字典序最小的结果。
   例：S = BC → u = BC → AB；S = BACBACBACBAC → u = BAC → ABC；S = CCBB → AABB。
3. **答案**：规范 u 必须是 A、AB、ABC、AABB、AABBCC 之一（否则不出题），对应选项分别为 `…AAAA…`、`…ABAB…`、`…ABCABC…`、`…AABBAABB…`、`…AABBCCAABBCC…`。

## 5. 生成器保证的前提（检查器应独立复核，违反即判失败）

1. 晶胞 ≤ 120 个原子；晶胞形状属于 4.1 或 4.2，与 `{DIRECTION}` 一致。
2. 4.1：E 原子分层后每层恰好一个原子；所有层的相对位置都是三种之一（每个坐标容差 0.001）；相邻两层的 z 至少差 0.01。
3. 4.2：E 子格恰为面心立方。
4. 规范 u 在第 4.3 节的五种之内。

## 6. 错误选项（生成器用；检查器只验证它们都不等于正确答案）

按下表顺序取前三个互不相同、也不等于正确答案的选项；不足三个时，从第 2 节的六个串里按 `kit.digest` 序补位。至少两个错误选项来自前四条误读，否则不出题。

| 规则名 | 读错的方式 | 得到的选项 | 可信度 |
|---|---|---|---|
| `two_three_layer_confused` | 把 2H 和 3R（hcp 和 fcc）混为一谈 | AB ↔ ABC，AABB ↔ AABBCC | 3 |
| `cell_axis_as_stacking` | 立方晶胞：沿晶胞 c 轴而不是 [1 1 1] 看，常规晶胞里只有两层，读成两层周期 | `…ABAB…` | 3 |
| `single_layer` | 只看一层，以为每层都一样 | `…AAAA…` | 2 |
| `pairs_merged` | 把位置相同的相邻两层当成一层（AABB → AB，AABBCC → ABC）；没有成对层时反过来把每层数成两层（AB → AABB，ABC → AABBCC） | 见左 | 2 |
| `other_sequence` | 补位 | 其余串 | 1 |

## 7. 枚举与产出

- **晶体与元素**：每个晶体、每种元素 E 都按第 4 节试一遍。同一晶体里答案相同的元素只出一道，取元素符号字母序第一个。
- **去重**：同型晶体只留 COD 号最小的一个。同型的判法与 F12 相同（化学计量比模式、原子数、轴比、晶胞角、答案）。
- **题号**：`EN-COD{cod}-STACK-{E}`。
- 原型（2026-11-13，去重前）：立方 fcc 子格（岩盐、闪锌矿、萤石、Cu）与六方晶体（纤锌矿、hcp Mg、2H / 3R 二硫族化物、刚玉、方解石、Bi₂Se₃ 类）都有。去重后的数见探针。
- 探针 `probe-stacking_sequence-v01`（--no-publish）：
  - 51 个候选，45 道生成；6 道凑不齐两个登记误读，例如答案为 …AAAA… 的。
  - 独立检查器 45/45，答案位置 A11 B12 C12 D10。
  - 物理 33（26 个结构）、材料 12（12 个结构）。
  - 答案分布：AB 16、ABC 13、AABB 10、AABBCC 6。

## 8. 局限（写进 `checks.limits` 与 registry）

- 只处理两类晶胞：六方 / 三方晶胞沿 c 且每层一个原子，立方晶胞的面心立方子格。
- 不处理多原子层、非密堆层和其他方向。
- 字母是相对位置，按 4.3 规范化，与文献里具体选哪一层作 A 无关。
