# 族规格：盐桥识别 `salt_bridge`（F10，2026-11-13）

**状态：待审（L1 由跨厂商审查组判）。**

> 生成器与独立检查器的共同依据。检查器由另一个模型只按本文件和题面实现，不读生成器代码。

## 1. 考什么

- **能力**：感知。给出蛋白链上 8 个残基的 ATOM 记录和 4 对候选「酸性残基–碱性残基」，按题面写死的判据认出唯一构成盐桥的那一对。
- **为什么不是代公式**：判据写在题面上，但要从原样照抄的 PDB 行里自己找到侧链羧基氧（Asp OD1/OD2、Glu OE1/OE2）与侧链氮（Lys NZ、Arg NE/NH1/NH2），逐对算最短的 O–N 距离。只看 Cα 远近、把主链羰基 O 和酰胺 N 也算进来、把截断放宽，都会选错。
- **为什么有价值**：盐桥是蛋白稳定性、蛋白–蛋白界面与酶活性位点分析里最常读的残基相互作用之一。4.0 Å 的 O–N 判据是 Barlow & Thornton (1983) 以来的标准用法（Kumar & Nussinov 2002 综述）。
- **适用结构**：`templates/structures.json` 的 `structures` 里 `kind = protein` 的链（PDB，原样文件）。残基按 fix-protein-residues 的规则选：编号 ≥ 1，无替代构象，无插入码（生成器读残基时把这类编号记为不可用）。

## 2. 题面（英文，逐字固定；实际是一行，句与句之间一个空格）

```
The excerpt contains the ATOM records of the 8 residues involved, from chain {CHAIN} of PDB entry {PDB} ({CONTEXT}),
copied unchanged (angstrom). A salt bridge is a pair of an acidic residue (Asp or Glu) and a basic residue (Lys or Arg)
in which at least one side-chain carboxylate oxygen (Asp OD1 or OD2, Glu OE1 or OE2) lies within 4.0 Å of at least
one side-chain nitrogen (Lys NZ, Arg NE, NH1 or NH2). Exactly one of the four candidate pairs forms a salt bridge.
Which pair is it?
```

- `{CONTEXT}` 是结构登记里的说明（如 `Bovine trypsin at 0.75 resolution (X-RAY DIFFRACTION, 0.75 Å)`），不含任何残基信息。
- **选项**：形如 `Asp52–Lys71`。
  - 残基名是三字母码首字母大写，后接编号；酸性残基在前，中间是 en dash（U+2013）。
  - 四个选项共 8 个不同残基。
- **字符**：「Å」是 U+00C5。

## 3. 附件

一个输入：
- 名字 `{PDB}-{CHAIN}-design-excerpt.pdb`，`format = pdb-excerpt`，`unit = angstrom`。
- 内容是这 8 个残基的全部 ATOM 行，从 PDB 文件逐行照抄（按残基编号排序），末尾一行 `END`。

答案键的 `input_hashes` 记 PDB 资产的路径与 SHA-256。检查器两个方向都要核：附件每一行都原样出现在该文件里；反过来，该文件里这 8 个残基（该链、第一个模型，即第一个 `ENDMDL` 之前）的每一条 ATOM 行都在附件里，一条不少（L2 跨厂商意见，2026-11-13）。

## 4. 正确答案怎么算（定义，不是实现）

对每个候选对（酸性残基 a，碱性残基 b）：

- d_sc = min 距离(a 的侧链羧基氧, b 的侧链氮)，原子名按第 2 节。坐标取 ATOM 行第 31–54 列。
- d_sc ≤ 4.0 Å 即构成盐桥。

答案 = 唯一构成盐桥的那一对。

## 5. 生成器保证的前提（检查器应独立复核，违反即判失败）

1. 每个选项是「Asp 或 Glu」加「Lys 或 Arg」，8 个残基互不相同，题面列出的原子在附件里都有。
2. 附件里没有替代构象（第 17 列为空格），也没有插入码（第 27 列为空格）；残基编号都 ≥ 1。
3. **答案离判据有余量**：答案的 d_sc ≤ 3.8 Å。
4. **错误选项离判据有余量**：其余三对的 d_sc ≥ 4.3 Å。
   所以坐标末位的取舍不会改变结论。

## 6. 错误选项（生成器用；检查器只验证它们都不构成盐桥）

| 规则名 | 读错的方式 | 选法 | 可信度 |
|---|---|---|---|
| `calpha_closer` | 只看 Cα 远近：这一对的 Cα–Cα 比答案的还近 | 不构成盐桥、Cα–Cα 小于答案的 | 3 |
| `backbone_atoms` | 把主链原子也算进来：a 的任一 O 原子（含主链 O）与 b 的任一 N 原子（含主链 N）≤ 4.0 Å，但侧链 d_sc ≥ 4.3 Å | 按定义 | 2 |
| `loose_cutoff` | 截断放宽到 5.0 Å：4.3 ≤ d_sc ≤ 5.0 Å | 按定义 | 2 |
| `no_contact` | 补位：d_sc > 5.0 Å，也不属于上面几类 | 按 kit.digest 序 | 1 |

- 按 `calpha_closer`、`backbone_atoms`、`loose_cutoff` 的顺序，每类最多取一个，不足三个再用 `no_contact` 补。
- 至少两个错误选项来自前三类，否则不出题。
- 同一候选按表中最先满足的类别记。

## 7. 枚举与产出

- 每条链：每个满足第 5.3 条的盐桥对作答案出一题，错误选项从同链其余 Asp/Glu–Lys/Arg 对里按第 6 节取，8 个残基须互不相同。
- 题号 `EN-{PDB}-SB-{a}-{b}`。
- 一个结构同族最多 4 道由选题流程限定。
- 原型（2026-11-13，fix-protein-residues 之后）：120 条蛋白链里 109 条有满足余量的盐桥，可作答案的盐桥对约 720 个。
- 探针 `probe-salt_bridge-v01`（--no-publish）：
  - 能配齐错误选项（8 个残基互不相同、至少两个来自登记误读）的有 503 道，分布在 81 个结构。
  - 独立检查器 503/503，答案位置 A126 B125 C126 D126。
  - 每结构封顶 4 道后 261 道，全在生物 · 感知格（单族上限 50）。

## 8. 局限（写进 `checks.limits` 与 registry）

- 几何判据：只看 O–N 距离，不看质子化状态、溶剂暴露与静电能。
- 晶体结构单一构象，不含动态。
- His 不算碱性残基。
