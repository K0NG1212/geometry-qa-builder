# 出题过程中的常见错误类型

> 由 `tools/error_taxonomy.py` 生成，数据在 `docs/data/error-types.json`。重跑：`python -I tools/error_taxonomy.py`。手改本文件会被下次重跑覆盖。

本文件汇总 GeoBench 出题流程（族生成器 → 独立检查器 → 剪枝 → 选题 → 入库 → 跨厂商审核 → 全量测试与交接闸门）里发现过的错误，按被挡住的阶段分组。每个数字都能追到文件和字段（见 JSON 的 `source`）；数不出来的写「未统计」。

口径：**剪** = 生成时被自动挡住、从未入库（`templates/pruned-instances.json`）；**下线** = 入库后才发现、事后下线（`templates/admission-map.json` 的 `retire_family`，以及 catalog 里旧题的归档原因）；**标记** = 被审计或筛查标出、尚未或无需下线；**revise** = 跨厂商审核包里一家给出的 revise 结论。

## 总结

| 由谁挡住 | 类型数 | 生成时剪除（实例） | 入库后下线（题） | 标记（题次，可重叠） | 审核 revise（次） |
|---|---:|---:|---:|---:|---:|
| 自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计） | 21 | 1660 | 51 | 900 | 0 |
| 跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计） | 7 | 0 | 105 | 0 | 23 |
| 会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查） | 6 | 1 | 45 | 33 | 0 |
| 规则变更（用户决定，整族或整类退出，不是逐题错误） | 1 | 0 | 55 | 0 | 0 |
| **合计** | 35 | 1661 | 256 | 933 | 23 |

## 总表（按阶段）

| 阶段 | 编号 | 类型 | 数量 | 怎么发现 | 怎么处理 | 由谁挡住 |
|---|---|---|---|---|---|---|
| 结构选取 | S1 | 理论或理想化模型结构 | 下线 32 题；6 结构 | Kimi 结构审计（withdraw-plan.md，Sonnet 复核部分见 audit-verify.md）逐条读 CIF 注释 | 撤下结构、下线、剪枝 | 跨厂商审核 |
| 结构选取 | S2 | 非体相晶体或原子不全 | 剪 1 实例；下线 2 题；3 结构 | F5–F8 族会话的密度审计（每原子体积、g/cm³ 与文献值对比） | 撤下结构、下线、剪枝 | 会话/人工 |
| 结构选取 | S3 | 重复登记的结构 | 下线 73 题；10 结构 | Kimi 结构审计（withdraw-plan.md）列出候选重复对 | 撤下结构、下线、剪枝 | 跨厂商审核 |
| 结构选取 | S4 | 撤下表未被读取器执行 | 1 结构 | S10 批次会话（Codex）在撤下 3LZM 时核对读取器代码发现（runs/s10-progress.md 第 11 行） | 改生成器 | 会话/人工 |
| 结构选取 | S5 | 本项目自生成坐标（论文参数模型） | 下线 55 题；18 族 | 导师第 6 次组会提问“换一套坐标结果会不会不一样” | 改规则、下线 | 规则变更 |
| 实例生成 | G1 | 目标答案位置不可达 | 剪 815 实例 | task_families/kit.py 的位置约束（strict_rank）在生成时拒绝 | 剪枝 | 自动 |
| 实例生成 | G2 | 答案由对称性直接决定 | 剪 142 实例 | polyhedron_angle 等族生成器的规格前提（离对称固定角 ≥ 1°），独立检查器复核 | 剪枝 | 自动 |
| 实例生成 | G3 | 配位数越界 | 剪 115 实例 | 配位多面体类族的规格前提 CN 3–12 | 剪枝 | 自动 |
| 实例生成 | G4 | 配位多面体边界模糊 | 剪 24 实例 | 规格前提：(1.15, 1.30)·d₁ 区间内不得有配体，检查器独立复核 | 剪枝 | 自动 |
| 实例生成 | G5 | 干扰项数量不足 | 剪 32 实例 | 族生成器的选项构造检查 | 剪枝 | 自动 |
| 实例生成 | G6 | 干扰项缺少登记误读依据 | 剪 54 实例 | 族规格的“至少 N 个错项由登记误读选出”条款，生成器执行、检查器复核 | 剪枝 | 自动 |
| 实例生成 | G7 | 唯一答案余量不足 | 剪 159 实例 | 各族规格的余量条款（winning margin、runner-up、可辨反射等），生成器执行、检查器复核 | 剪枝 | 自动 |
| 实例生成 | G8 | 数值落在取整或判据边界 | 剪 10 实例 | 规格的边界条款（离取整边界 ≥ 1e-6、离 2° 限 ≥ 0.01° 等） | 剪枝 | 自动 |
| 实例生成 | G9 | 二级结构记录与二面角不符 | 剪 56 实例 | secondary_structure 生成器用两种来源互相核对 | 剪枝 | 自动 |
| 实例生成 | G10 | 立体异构标签与几何或能量不符 | 剪 35 实例 | 立体类族生成器按几何重新判定候选关系并与数据集标签比对 | 剪枝 | 自动 |
| 实例生成 | G11 | 残基窗口缺失或有替代构象 | 剪 28 实例 | 蛋白类族生成器摘录残基窗口时检查 | 剪枝 | 自动 |
| 实例生成 | G12 | 结构不满足题型前提 | 剪 30 实例 | 族生成器的适用性检查 | 剪枝 | 自动 |
| 实例生成 | G13 | 推理尺度越出申报窗口 | 剪 2 实例 | 生成时的尺度窗口检查 | 剪枝 | 自动 |
| 实例生成 | G14 | 推理尺度缺失（reasoning_nm 为 None） | 剪 62 实例 | S10 生成时的尺度检查暴露（L1/L2 审核与族测试都没发现，HANDOFF_2026-11-15 §5 第 4 条） | 剪枝、改生成器 | 自动 |
| 独立检查 | C1 | 生成器与独立检查器不一致（PDB 残基编号） | 剪 1 实例；下线 1 题；探针不一致 15 处 | 容量探针里独立检查器与生成器逐条比对（test_enumeration.PublishedCapacityTests） | 改生成器、剪枝、下线 | 自动 |
| 选题 | P1 | 落在非有意义像素 | 剪 1 实例 | 入库前按 tools/subdomain_map.py 的 Tree.question / scale_of 规则检查 | 剪枝、改规则 | 自动 |
| 入库 | A1 | 近似重复题（U1） | 剪 25 实例；下线 7 题 | review_system/audit.py 的 U1 检查（tests/test_audit.WholeBankTests） | 剪枝、下线、改规则 | 自动 |
| 入库 | A2 | 答案位置族级偏斜 | 剪 67 实例；下线 40 题 | tests/test_admission.AnswerPositionTests（abs(count − n/4) ≤ max(4, 0.15n)） | 剪枝、下线 | 自动 |
| 入库 | A3 | 附件名或题面泄露答案 | 剪 2 实例；下线 4 题；标记 179 题 | tests/test_qa_folders.AttachmentNameTests | 下线、剪枝、仅标记 | 自动 |
| 审核 | R1 | 检查器未复核规格写明的前提 | revise 8 次 | L2 审核（Kimi + Codex）逐条对照规格前提与检查器代码，并构造反例 | 改检查器 | 跨厂商审核 |
| 审核 | R2 | 附件完整性校验不严 | revise 7 次 | L2 审核构造删行、复制行、混链反例实测 | 改检查器 | 跨厂商审核 |
| 审核 | R3 | 配对记录未核对 | revise 6 次 | L2 审核把配对题号改成无关值、自配对 [21,21] 等实测 | 改检查器 | 跨厂商审核 |
| 审核 | R4 | 输入物理量未核验 | revise 1 次 | L2 审核把全部 Z 加倍的反例仍被接受 | 改检查器 | 跨厂商审核 |
| 审核 | R5 | 结构名称泄露答案 | revise 1 次 | L1 审核（Codex）的泄题问题 Q5_leak | 改生成器 | 跨厂商审核 |
| 审核 | E1 | 题目格式不合规 | 下线 39 题 | 格式检查（2026-10-13 起，tools/format_check.py 与人工复核） | 下线、改规则 | 会话/人工 |
| 审核 | E2 | 几何非必要（纯代入或坐标不参与） | 下线 2 题；标记 8 题；5 族 | 2026-10-13 格式检查与 2026-09-22 专项筛查 | 下线、改规则、仅标记 | 会话/人工 |
| 审核 | E3 | 结论超出几何证据或定义不一致 | 标记 17 题 | 2026-09-22 专项筛查（逐题读题面、输入与答案） | 仅标记 | 会话/人工 |
| 审核 | E4 | 旧题规格不全 | 下线 1 题；标记 8 题 | 新版规格上线后的旧题复查 | 仅标记 | 会话/人工 |
| 测试 | T1 | 捷径可答（不看题就能高于随机） | 标记 487 题 | review_system/audit.py 捷径审计（审计码 S1/S2，tests/test_audit） | 改规则 | 自动 |
| 测试 | T2 | 干扰项溯源或多样性不足 | 标记 234 题 | review_system/audit.py 的审计码 D2、D3 | 仅标记 | 自动 |

## 结构选取

### S1 理论或理想化模型结构（Theoretical or idealized structure model）

登记的“实测”结构其实是理论计算、理想化坐标或实测依据不足的模型，不能作为从实测结构推理的输入。

- **性质**：源数据问题；**来源**：数据源登记；**由谁挡住**：跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）
- **怎么发现**：Kimi 结构审计（withdraw-plan.md，Sonnet 复核部分见 audit-verify.md）逐条读 CIF 注释；用户 2026-11-14 逐条决定（S10 第 1 步）
- **怎么处理**：撤下结构、下线、剪枝。登记进 templates/withdrawn-structures.json，枚举器不再提出；已入库的题下线，未入库的实例剪除；以撤下结构为设计候选的题整题下线，不替换候选。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 0 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 32 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 6 | templates/withdrawn-structures.json → crystals[] + structures[]（reason 归入本类） |

- **例子**：
  - `MNI053 / EN-COD9017413-EXT`：S10 user decision 2026-11-14: CIF explicitly marks theoretical vaterite model.（templates/pruned-instances.json → batches["s10-withdraw-2026-11-14"].ids）
  - `MNP085 / EN-COD9006318-COORD-Fe-O`：S10 user decision 2026-11-14: Idealized vacancy-ordered maghemite: CIF line 27 says Fe-oct sites 6 and 7 have zero occupancy in the real structure.（templates/pruned-instances.json → batches["s10-withdraw-2026-11-14"].ids）

### S2 非体相晶体或原子不全（Non-bulk crystal or incomplete cell）

COD 条目是表面重构模型，或列出的位点填不满晶胞（展开后密度远低于该物质），不是物理上的体相晶体。

- **性质**：源数据问题；**来源**：数据源登记；**由谁挡住**：会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查）
- **怎么发现**：F5–F8 族会话的密度审计（每原子体积、g/cm³ 与文献值对比）
- **怎么处理**：撤下结构、下线、剪枝。2026-11-12 首次启用撤下表；外延族先在枚举器临时跳过（EPITAXY_SKIP），后由撤下表统一过滤。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 1 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 2 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 3 | templates/withdrawn-structures.json → crystals[] + structures[]（reason 归入本类） |

- **例子**：
  - `MNI071 / EN-COD4124498-EXT`：Built on a crystal withdrawn on 2026-11-12 (templates/withdrawn-structures.json: a surface model or a cell with atoms missing, not a physical bulk crystal).（templates/pruned-instances.json → batches["withdraw-2026-11-12"].ids）
  - `MNI077 / EN-COD2107249-EXT`：Built on a crystal withdrawn on 2026-11-12 (templates/withdrawn-structures.json: a surface model or a cell with atoms missing, not a physical bulk crystal).（templates/pruned-instances.json → batches["withdraw-2026-11-12"].ids）

### S3 重复登记的结构（Duplicate structure registration）

同一实测结构以两个编号登记（COD 两条或 PDB 两条同构建体），会让同一几何出两道题、并虚增来源多样性。

- **性质**：源数据问题；**来源**：数据源登记；**由谁挡住**：跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）
- **怎么发现**：Kimi 结构审计（withdraw-plan.md）列出候选重复对；用户 2026-11-14 核定哪些是真重复、保留哪一条
- **怎么处理**：撤下结构、下线、剪枝。只撤没在用的那一条，保留另一条；SrTiO₃、MoS₂、1SX4、3EBX 等判为非重复的不动。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 0 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 73 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 10 | templates/withdrawn-structures.json → crystals[] + structures[]（reason 归入本类） |

- **例子**：
  - `BND213 / EN-3LZM-FD-25-68-86`：Duplicate PDB 3LZM; retain 2LZM (user decision).（templates/pruned-instances.json → batches["s10-withdraw-2026-11-14"].ids）
  - `MNP087 / EN-COD4320508-COORD-O-O`：S10 user decision 2026-11-14: duplicate measured structure; retain COD 4320505.（templates/pruned-instances.json → batches["s10-withdraw-2026-11-14"].ids）

### S4 撤下表未被读取器执行（Withdrawal table ignored by a structure loader）

撤下表登记了结构，但 PDB 读取器 load_structures 没有读撤下表，撤下的蛋白仍可能被枚举出题。

- **性质**：生成器/检查器/读取器缺陷；**来源**：枚举器代码；**由谁挡住**：会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查）
- **怎么发现**：S10 批次会话（Codex）在撤下 3LZM 时核对读取器代码发现（runs/s10-progress.md 第 11 行）
- **怎么处理**：改生成器。读取器补上撤下过滤；新增回归测试 tests/test_withdrawn_pdb.py；S10 另用 s10-withdraw-references.py 核对 104506 条缓存提案对撤下结构的引用为 0。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 结构 | 1 | templates/withdrawn-structures.json → structures[]（撤下表里的 PDB 条目，即该缺陷会漏过的结构） |

- **例子**：
  - `3LZM`：S10 user decision: duplicate measured T4 lysozyme structure and identical construct sequence; retain 2LZM.（templates/withdrawn-structures.json → structures[pdb=3LZM]）

### S5 本项目自生成坐标（论文参数模型）（Self-generated coordinates from paper parameters）

坐标不是实测的，而是本项目按论文里的一个参数摆出的完美晶格；答案只取决于那个参数或我们的构造选择，与“从实测结构推理”的定位矛盾。

- **性质**：规则变更；**来源**：题型族设计；**由谁挡住**：规则变更（用户决定，整族或整类退出，不是逐题错误）
- **怎么发现**：导师第 6 次组会提问“换一套坐标结果会不会不一样”；用户 2026-11-11 决定
- **怎么处理**：改规则、下线。18 个族整族退出（代码与资产保留），同一批论文的证据题不受影响；RUNBOOK 原则 9。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 0 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 55 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 整族 | 18 | templates/pruned-instances.json → batches["retire-2026-11-11-paper-parameter-models"].families |

- **例子**：
  - `CND009 / FA-CH-DES-550`：Paper-parameter model: coordinates generated by this project from a published parameter, not measured coordinates. Retired as a policy (user, 2026-11-11), not as a per-instance failure.（templates/pruned-instances.json → batches["retire-2026-11-11-paper-parameter-models"].ids）
  - `CNI018 / FA-CH-BAND-R5011`：Paper-parameter model: coordinates generated by this project from a published parameter, not measured coordinates. Retired as a policy (user, 2026-11-11), not as a per-instance failure.（templates/pruned-instances.json → batches["retire-2026-11-11-paper-parameter-models"].ids）

## 实例生成

### G1 目标答案位置不可达（Target answer position not reachable）

按批次给每题钉定答案位置（防“永远选 B”类捷径）后，凑不出能把正确答案排到该位置的四个可信选项。

- **性质**：候选未达质量门槛；**来源**：选项构造；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：task_families/kit.py 的位置约束（strict_rank）在生成时拒绝；tools/stabilize_manifest.py 按族逐轮复算：拿掉一条会改同族后续目标位置，可能连带拒绝
- **怎么处理**：剪枝。这是答案位置均衡规则的代价，不是题目错误；剪下的实例记入剪枝表，避免再次提出。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 815 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-1A34-GUIN-05`：Target answer rank not reachable with plausible distractors（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）
  - `EN-1A34-GUIN-09`：Target answer rank not reachable with plausible distractors（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）

### G2 答案由对称性直接决定（Answer fixed by symmetry）

所问键角离 60°、70.53°、90°、109.47°、120°、180° 等对称性固定值不到 1°，不用读几何就能猜中。

- **性质**：候选未达质量门槛；**来源**：选题对象；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：polyhedron_angle 等族生成器的规格前提（离对称固定角 ≥ 1°），独立检查器复核
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 142 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD1200018-PANG-C-C-1-MIN`：Angle 119.86 is within 1.0 degree of the symmetry-fixed angle 120.00（templates/pruned-instances.json → batches["s10-prune-v01"].ids）
  - `EN-COD1523423-PANG-Sn-Nb-7-MAX`：Angle 180.00 is within 1.0 degree of the symmetry-fixed angle 180.00（templates/pruned-instances.json → batches["s1-family-pilot-v59"].ids）

### G3 配位数越界（Coordination number out of range）

中心原子第一配位层的配位数不在 3–12 之间（1、2 构不成多面体，16 等说明截断不合理）。

- **性质**：候选未达质量门槛；**来源**：选题对象；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：配位多面体类族的规格前提 CN 3–12
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 115 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD1539682-PANG-O-Ti-1-MIN`：Coordination number 2 outside 3-12（templates/pruned-instances.json → batches["s1-family-pilot-v59"].ids）
  - `EN-COD1539682-PANG-O-Ti-2-MIN`：Coordination number 2 outside 3-12（templates/pruned-instances.json → batches["s1-family-pilot-v59"].ids）

### G4 配位多面体边界模糊（Ambiguous coordination-shell boundary）

在 1.15–1.30 倍最短键长之间还有原子，第一配位层算不算它没有唯一答案。

- **性质**：候选未达质量门槛；**来源**：选题对象；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：规格前提：(1.15, 1.30)·d₁ 区间内不得有配体，检查器独立复核
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 24 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD1543137-PANG-Al-Al-7-MAX`：A Al atom lies between 1.15 and 1.30 x d1: the polyhedron boundary is ambiguous（templates/pruned-instances.json → batches["s1-family-pilot-v59"].ids）
  - `EN-COD1523423-PANG-Nb-Nb-2-MAX`：A Nb atom lies between 1.15 and 1.30 x d1: the polyhedron boundary is ambiguous（templates/pruned-instances.json → batches["s1-family-pilot-v59"].ids）

### G5 干扰项数量不足（Too few distinct distractors）

凑不出三个彼此可区分的错误选项（数值重合、错误计数重复或误解项挨得太近）。

- **性质**：候选未达质量门槛；**来源**：选项构造；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：族生成器的选项构造检查
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 32 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD2104364-COORD-H-H`：Fewer than three distinct distractors（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）
  - `EN-COD4118591-COORD-C-C`：Fewer than three distinct distractors（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）

### G6 干扰项缺少登记误读依据（Distractors not backed by a registered misreading）

错误选项要来自登记过的常见误读（如按最大 d 间距、最密原子层），够不上规定的个数就是“随手编的错项”。

- **性质**：候选未达质量门槛；**来源**：选项构造；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：族规格的“至少 N 个错项由登记误读选出”条款，生成器执行、检查器复核
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 54 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD1508503-EPI-011`：Fewer than two wrong options are picked by a registered misreading（templates/pruned-instances.json → batches["s8-family-pilot-v62"].ids）
  - `EN-COD1508503-CLV-0`：Fewer than 1 wrong options are picked by a registered misreading（templates/pruned-instances.json → batches["s8-family-pilot-v62"].ids）

### G7 唯一答案余量不足（Insufficient margin for a unique answer）

正确选项与次优选项差得太少（不足规定的百分点、比例或强度门槛），测量噪声或约定差异就能翻转答案。

- **性质**：候选未达质量门槛；**来源**：选题对象；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：各族规格的余量条款（winning margin、runner-up、可辨反射等），生成器执行、检查器复核
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 159 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD1001090-EPI-011`：Runner-up within 1.0 percentage point of the answer（templates/pruned-instances.json → batches["s8-family-pilot-v62"].ids）
  - `EN-1WNR-SS-38`：Nearest reference conformation not clear enough（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）

### G8 数值落在取整或判据边界（Value on a rounding or threshold edge）

答案离取整边界或相容判据（如网格角差 2°）太近，取整方式不同就会得到不同答案。

- **性质**：候选未达质量门槛；**来源**：选题对象；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：规格的边界条款（离取整边界 ≥ 1e-6、离 2° 限 ≥ 0.01° 等）
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 10 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD1011330-LGAP-gap`：Value 2.925000000 is within 1e-6 A of a rounding edge（templates/pruned-instances.json → batches["s8-family-pilot-v62"].ids）
  - `EN-COD1011330-LGAP-layer_thickness`：Value 2.925000000 is within 1e-6 A of a rounding edge（templates/pruned-instances.json → batches["s8-family-pilot-v62"].ids）

### G9 二级结构记录与二面角不符（HELIX/SHEET record disagrees with dihedrals）

PDB 文件的 HELIX/SHEET 记录与按 φ/ψ 算出的构象类别不一致（或缺记录），答案键没有可靠依据。

- **性质**：源数据问题；**来源**：源数据注释；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：secondary_structure 生成器用两种来源互相核对
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 56 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-1G31-SS-34`：Dihedral class disagrees with (or lacks) the HELIX/SHEET record（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）
  - `EN-1G31-SS-65`：Dihedral class disagrees with (or lacks) the HELIX/SHEET record（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）

### G10 立体异构标签与几何或能量不符（Stereo label disagrees with geometry or energy）

QM7-X 给的立体异构关系与按几何判定的不一致，或对映体最低能量不相等，题目前提不成立。

- **性质**：源数据问题；**来源**：源数据注释；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：立体类族生成器按几何重新判定候选关系并与数据集标签比对
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 35 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-QM7X4198-SDES-4208`：Candidate D (conformer_only) classified as diastereomer（templates/pruned-instances.json → batches["s8-family-pilot-v62"].ids）
  - `EN-QM7X7111-SDES-7043`：Candidate D (diastereomer_lower) classified as enantiomer（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）

### G11 残基窗口缺失或有替代构象（Residue window missing or with alternate locations）

题目所需的连续残基在 PDB 里缺失、有替代构象（altloc）或扭转角不受支持，附件无法唯一给出几何。

- **性质**：源数据问题；**来源**：源数据；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：蛋白类族生成器摘录残基窗口时检查
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 28 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-1U7G-SS-154`：Residue window missing or has alternate locations（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）
  - `EN-1U7G-TOR-61-PHI`：Residue window missing, has alternate locations or unsupported torsion（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）

### G12 结构不满足题型前提（Structure does not meet the template premise）

该结构根本不适合这类题：缺少所需的非对映体或构象组合、单原子层没有厚度可问等。

- **性质**：候选未达质量门槛；**来源**：选题对象；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：族生成器的适用性检查
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 30 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-QM7X7038-SDES-7110`：No S0 with both a lower diastereomer and a lower same-configuration conformer（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）
  - `EN-QM7X7030-SDES-7029`：Design template expects exactly two stereoisomers（templates/pruned-instances.json → batches["probe-2026-11-03"].ids）

### G13 推理尺度越出申报窗口（Reasoning scale outside the declared window）

题目实际推理所跨的尺度落在该族申报的尺度窗口之外，子领域与尺度标注会错。

- **性质**：候选未达质量门槛；**来源**：尺度标注；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：生成时的尺度窗口检查
- **怎么处理**：剪枝
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 2 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD1515464-COORD-H-C`：推理尺度 0.0951 nm 落在申报窗口 (0.1, 1000) 之外（templates/pruned-instances.json → batches["family-pilot-v43"].ids）
  - `EN-COD7129847-COORD-H-C`：推理尺度 0.0980 nm 落在申报窗口 (0.1, 1000) 之外（templates/pruned-instances.json → batches["family-pilot-v43"].ids）

### G14 推理尺度缺失（reasoning_nm 为 None）（Missing reasoning scale）

新族生成器把 reasoning_nm 写成 None，题目没有推理尺度，无法归入任何尺度像素。

- **性质**：生成器/检查器/读取器缺陷；**来源**：生成器代码；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：S10 生成时的尺度检查暴露（L1/L2 审核与族测试都没发现，HANDOFF_2026-11-15 §5 第 4 条）
- **怎么处理**：剪枝、改生成器。本批剪除；生成器修复（linkage.py、polymorph.py 改为算出的数值）在 s11-prep 线，新增源码扫描测试 tests/test_reasoning_scales.py 兜底。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 62 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-COD9012192-LINK-W-7`：推理尺度缺失（reasoning_nm=None）；2026-11-15 指挥会话决定本批剪除，生成器修复留到下一批（templates/pruned-instances.json → batches["s10-prune-v01-missing-reasoning-scale"].ids）
  - `EN-COD9009147-LINK-Mo-1`：推理尺度缺失（reasoning_nm=None）；2026-11-15 指挥会话决定本批剪除，生成器修复留到下一批（templates/pruned-instances.json → batches["s10-prune-v01-missing-reasoning-scale"].ids）

## 独立检查

### C1 生成器与独立检查器不一致（PDB 残基编号）（Generator–checker disagreement on PDB residue numbering）

残基带插入码（如 184A）或编号 ≤ 0 时，生成器与独立检查器对“第几号残基”的理解不同，同一实例两边算出不同结果。

- **性质**：生成器/检查器/读取器缺陷；**来源**：生成器代码；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：容量探针里独立检查器与生成器逐条比对（test_enumeration.PublishedCapacityTests）；修正后的生成器重跑时拒绝已入库的插入码实例
- **怎么处理**：改生成器、剪枝、下线。生成器改为编号 ≤ 0 不提出、插入码拒绝（enumerators.residues_of）；S10 容量探针 26521/26521 一致。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 1 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 1 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 探针不一致（处） | 15 | PROJECT_STATUS.md → 「S8 跑完（continuation 6）」段第 4 条：容量探针 s8-enum-v41 检查器 26305/26320（其中 11 处在 2ZTD；只在探针抽样里，未入库） |

- **例子**：
  - `BND021 / EN-12E8-FD-25-1-11`：S10 user decision: Insertion-coded residue rejected by corrected generator.（templates/pruned-instances.json → batches["s10-withdraw-2026-11-14"].ids）
  - `EN-2ZTD-DS-127-130`：2ZTD/12E8 已知枚举不一致（templates/pruned-instances.json → batches["s1-checker-prune-v60"].ids）

## 选题

### P1 落在非有意义像素（Outside the meaningful subdomain pixels）

按子领域树的“一级 × 尺度”归类后，题目落在草案未认定为有意义的像素（如 B6 的 0.1–1 nm）。

- **性质**：候选未达质量门槛；**来源**：尺度与子领域标注；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：入库前按 tools/subdomain_map.py 的 Tree.question / scale_of 规则检查
- **怎么处理**：剪枝、改规则。新增入库前像素控制门；B6 是否纳入 0.1–1 nm 留给用户与导师。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 1 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 0 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `EN-5X4R-SB-326-335`：落在有意义像素之外：B6c→B6，reasoning 0.6295190306893034 nm，尺度 0.1-1 不在 ['1-10', '10-100', '100-1000']；2026-11-16 用户决定本批剪除，B6 是否纳入0.1–1nm留给用户与导师。（templates/pruned-instances.json → batches["s10-prune-outside-meaningful-pixels"].ids）

## 入库

### A1 近似重复题（U1）（Near-duplicate questions (U1)）

同族两题题面重合 ≥ 0.9、附件与四个选项完全相同（如同一晶体的不同元素子网），等于一题算两次。

- **性质**：题目设计缺陷；**来源**：枚举与选题；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：review_system/audit.py 的 U1 检查（tests/test_audit.WholeBankTests）；S10 入库前 U1 闸门
- **怎么处理**：剪枝、下线、改规则。每组留编号最小的一道；规则改为同一晶体的 network_dimensionality 子网题最多一道（test_batch_plan 回归）。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 25 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 7 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类）；docs/data/catalog.json → questions[lifecycle=archived].lifecycleReason（不在 retire_family 的旧题，按原因归类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `MNP180 / EN-COD4107570-NDIM-SUB-As-La-O`：S10 user decision: U1 near duplicate; retain MNP138.（templates/pruned-instances.json → batches["s10-withdraw-2026-11-14"].ids）
  - `EN-COD1537865-ICAL-Li`：Pre-admission U1 near-duplicate: same family, >=0.9 stem overlap, identical input hashes and all four options; retain EN-COD1537865-ICAL-Cu. New instance only; no old retirement.（templates/pruned-instances.json → batches["s10-prune-u1-intercalation"].ids）

### A2 答案位置族级偏斜（Family-level answer-position imbalance）

某族正确答案过多落在同一字母（如 first_diffraction_peak 偏 B），模型可凭位置猜分。

- **性质**：题目设计缺陷；**来源**：选项排序方案；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：tests/test_admission.AnswerPositionTests（abs(count − n/4) ≤ max(4, 0.15n)）
- **怎么处理**：剪枝、下线。first_diffraction_peak 下线 40 道冗余结构的 B 答案题；assembly_extent 一批提案整批退出，等补“高估”干扰项规则；assembly_extent、capsid_architecture 两族基线偏位按用户决定保留。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 67 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 40 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `MNI045 / FA-PEAK-PENTACENE`：S10 step2 answer-position: retire redundant-structure first_diffraction_peak B to satisfy max(4,0.15n) tolerance.（templates/pruned-instances.json → batches["s10-balance-v02"].ids）
  - `EN-10PL-EXT`：Answer position A not reachable: family-level imbalance, not a per-instance failure（templates/pruned-instances.json → batches["hold-2026-11-05-assembly-extent"].ids）

### A3 附件名或题面泄露答案（Answer leaked by attachment name or stem）

附件文件名带出正确选项（cleavage_plane 的“CLV-2”恰是答案晶面指数），或题面原样写出答案。

- **性质**：题目设计缺陷；**来源**：资产命名与题面模板；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：tests/test_qa_folders.AttachmentNameTests；review_system/audit.py 的审计码 L2（附件名带实例 id）与 L4（题面含答案）
- **怎么处理**：下线、剪枝、仅标记。S8 合入后测试发现 4 道 cleavage_plane 题，S10 下线；新候选在入库前剪除；L2 由 exam.py 送题前剥除实例 id，源数据仍标记。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 2 | templates/pruned-instances.json → batches.*.ids（原因归入本类，且实例不在 templates/admission-map.json → retire_family[].instance） |
  | 入库后下线（题） | 4 | templates/admission-map.json → retire_family[]（实例在剪枝表中归入本类） |
  | 标记（题） | 179 | reviews/audit-latest.json → findings[code∈L2/L4].id（去重）；审计快照 family-pilot-v55，988 道题（分项：L2 178，L4 1） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `MNI236 / EN-COD1529926-CLV-2`：S10 user decision: Attachment filename leaks the correct Miller index (CLV-2).（templates/pruned-instances.json → batches["s10-withdraw-2026-11-14"].ids）
  - `CNI019 / FA-CH-HTP-S5011`：L4：题面里只出现了正确答案 107.5，没出现任何干扰项（reviews/audit-latest.json → findings[code=L4]）

## 审核

### R1 检查器未复核规格写明的前提（Checker skips a precondition stated in the spec）

规格写明“生成器保证、检查器独立复核”的前提，检查器却没有实现，违反该前提的坏题会被放行。

- **性质**：生成器/检查器/读取器缺陷；**来源**：检查器代码；**由谁挡住**：跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）
- **怎么发现**：L2 审核（Kimi + Codex）逐条对照规格前提与检查器代码，并构造反例
- **怎么处理**：改检查器。补检查并加反例测试后出新版本包复审，两家都 approved 才写审核记录；first_diffraction_peak_mirror 的首峰振幅条件在镜像族分支修复，等 Codex L2 v3 结论，尚未合入 main。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 审核 revise（次） | 8 | D:/GeoBench-review/{packets/cleavage_plane-L2,packets/substitution_site-L2,packets/layer_gap-L2,packets/intercalation_choice-L2-v4,packets/intercalation_choice-L2-v5,packets/polymorph_comparison-L2,mirror-v2/first_diffraction_peak_mirror-L2-v2}/{review-kin.json,review-gpt-6.1-sol.json} → decision="revise"（按厂商：Codex (GPT-6.1 Sol) 6，Kimi (kimi-k2-thinking) 2；涉及 6 个族） |
  | 涉及审核包 | 7 | 同上，按审核包目录去重 |

- **例子**：
  - `packets/substitution_site-L2`：Kimi (kimi-k2-thinking) L2 revise。Q2_coverage：规格第 6 节『生成器保证的前提（检查器独立复核）』共有六条，检查器复核了五条：第一配位层是 O（d1 与最近非氢原子距离差 ≤0.001，行 137-138）、(1.15·d1, 1.30·d1) 内无 O（行 139-140）、CN∈{4,6,8,12} 且四候选在该 CN 有表值（行 143-145）、四候选同价互异（行 93-96）、最小 misfit ≤0.10 且次小至少大 0.02（行 150-151）、…（D:/GeoBench-review/packets/substitution_site-L2/review-kin.json）
  - `packets/polymorph_comparison-L2`：Codex (GPT-6.1 Sol) L2 revise。Q2_coverage：polymorph.py 的 density_ratio 分支仅检查三位小数、不同数值和唯一等于取整答案，没有执行规格 §6.1 的错误项与正确值至少相差0.010、错误项之间至少相差0.005。（D:/GeoBench-review/packets/polymorph_comparison-L2/review-gpt-6.1-sol.json）

### R2 附件完整性校验不严（Weak attachment-integrity check）

检查器只验证附件每行都能在源文件里找到，没有验证一一对应、整残基齐全或同一条链，删行、复制行、混入别链仍通过。

- **性质**：生成器/检查器/读取器缺陷；**来源**：检查器代码；**由谁挡住**：跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）
- **怎么发现**：L2 审核构造删行、复制行、混链反例实测
- **怎么处理**：改检查器。checkers/cells.py 的 same_cell 改为一一匹配（cleavage_plane、intercalation_choice、layer_gap、polyhedron_angle、substitution_site 共用）；checkers/salt_bridge.py 反向核对源残基的全部 ATOM 行；二级结构镜像的混链缺口在镜像族分支修复，等 Codex L2 v3 结论，尚未合入 main。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 审核 revise（次） | 7 | D:/GeoBench-review/{packets/cleavage_plane-L2-v3,packets/intercalation_choice-L2-v3,packets/layer_gap-L2-v3,packets/polyhedron_angle-L2,packets/substitution_site-L2-v3,packets/salt_bridge-L2,mirror-v2/secondary_structure_mirror-L2-v2}/{review-kin.json,review-gpt-6.1-sol.json} → decision="revise"（按厂商：Codex (GPT-6.1 Sol) 7；涉及 7 个族） |
  | 涉及审核包 | 7 | 同上，按审核包目录去重 |

- **例子**：
  - `packets/polyhedron_angle-L2`：Codex (GPT-6.1 Sol) L2 revise。Q2_coverage：polyhedra.py 调用 cells.same_cell，但 same_cell 只按每一行“存在一个 CIF 匹配”验证并检查总行数，没有检查每个 CIF 原子恰好匹配一次；用重复行替换缺失原子可以绕过附件完整性前提。（D:/GeoBench-review/packets/polyhedron_angle-L2/review-gpt-6.1-sol.json）
  - `packets/salt_bridge-L2`：Codex (GPT-6.1 Sol) L2 revise。Q2_coverage：规格§3要求八个残基的全部ATOM行。salt_bridge.py 只检查CA和所需侧链原子存在；migrated.verbatim仅检查每条已有行属于源文件，未反向核对源残基是否有遗漏行。（D:/GeoBench-review/packets/salt_bridge-L2/review-gpt-6.1-sol.json）

### R3 配对记录未核对（Pairing record not verified）

镜像题或设计题记录的配对信息（正向题号、残基对、链前缀、设计候选）不参与任何检查，可被任意篡改而仍通过。

- **性质**：生成器/检查器/读取器缺陷；**来源**：检查器代码；**由谁挡住**：跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）
- **怎么发现**：L2 审核把配对题号改成无关值、自配对 [21,21] 等实测
- **怎么处理**：改检查器。在镜像族分支修复：通用引擎与各适配层补核 forward_instance、pair、design_pairs，并固定窗口（4.4–6.8 Å、W ≤ 60°）；等 Codex L2 v3 结论，尚未合入 main。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 审核 revise（次） | 6 | D:/GeoBench-review/{mirror/first_diffraction_peak_mirror-L2,mirror-crystal/kinematic_extinction_mirror-L2,mirror-crystal/cleavage_plane_mirror-L2,mirror-protein/secondary_structure_mirror-L2,mirror-reverse/disulfide_design_mirror-L2,mirror-v2/disulfide_design_mirror-L2-v2}/{review-kin.json,review-gpt-6.1-sol.json} → decision="revise"（按厂商：Codex (GPT-6.1 Sol) 6；涉及 5 个族） |
  | 涉及审核包 | 6 | 同上，按审核包目录去重 |

- **例子**：
  - `mirror/first_diffraction_peak_mirror-L2`：Codex (GPT-6.1 Sol) L2 revise。Q2_coverage：mirror.py/check未核对候选forward_instance与结构/条件的关系；engine版本、pixel.l1也不核验，不能完整执行MIRROR_FAMILIES规矩5/6。（D:/GeoBench-review/mirror/first_diffraction_peak_mirror-L2/review-gpt-6.1-sol.json）
  - `mirror-v2/disulfide_design_mirror-L2-v2`：Codex (GPT-6.1 Sol) L2 revise。Q2_coverage：新增design_pairs核验只要求四个不同的编号元组、有CA/CB且恰好一对过窗，未证明它们是合法的配对设计题候选。首题把第二候选[43,53]改为同一残基自配对[21,21]仍通过，因此未落实规格§1/§4.1/§6的“确实来自配对设计题”要求。（D:/GeoBench-review/mirror-v2/disulfide_design_mirror-L2-v2/review-gpt-6.1-sol.json）

### R4 输入物理量未核验（Physical input not verified）

题面规定的物理量（如散射权重 = 原子序数 Z）检查器只信题面给的数，不核对元素的真实值。

- **性质**：生成器/检查器/读取器缺陷；**来源**：检查器代码；**由谁挡住**：跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）
- **怎么发现**：L2 审核把全部 Z 加倍的反例仍被接受
- **怎么处理**：改检查器。在镜像族分支新增 checkers/elements.py 核对原子序数，正向消光检查一并调用；等 Codex L2 v3 结论，尚未合入 main。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 审核 revise（次） | 1 | D:/GeoBench-review/{mirror-v2/kinematic_extinction_mirror-L2-v2}/{review-kin.json,review-gpt-6.1-sol.json} → decision="revise"（按厂商：Codex (GPT-6.1 Sol) 1；涉及 1 个族） |
  | 涉及审核包 | 1 | 同上，按审核包目录去重 |

- **例子**：
  - `mirror-v2/kinematic_extinction_mirror-L2-v2`：Codex (GPT-6.1 Sol) L2 revise。Q2_coverage：题面规定使用原子序数Z，但setup及families.extinction只信任题面权重，没有核对元素的真实原子序数。样例EN-COD1000022-MIRROR-EXT-011把题面所有Z加倍后仍被完整检查器接受，违反规格§3的X=Z。（D:/GeoBench-review/mirror-v2/kinematic_extinction_mirror-L2-v2/review-gpt-6.1-sol.json）

### R5 结构名称泄露答案（Structure name leaks the answer）

题面直接写出 2H-MoTe₂、1T-TiS₂ 等多型名，熟悉的人不读附件就能推出所问层序。

- **性质**：题目设计缺陷；**来源**：题面模板；**由谁挡住**：跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）
- **怎么发现**：L1 审核（Codex）的泄题问题 Q5_leak
- **怎么处理**：改生成器。题面改用中性结构编号，L1 v2 两家通过；检查器加非中性名称反例。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 审核 revise（次） | 1 | D:/GeoBench-review/{packets/stacking_sequence-L1}/{review-kin.json,review-gpt-6.1-sol.json} → decision="revise"（按厂商：Codex (GPT-6.1 Sol) 1；涉及 1 个族） |
  | 涉及审核包 | 1 | 同上，按审核包目录去重 |

- **例子**：
  - `packets/stacking_sequence-L1`：Codex (GPT-6.1 Sol) L1 revise。Q2_value：EN-COD9009147-STACK-Te 直接给出2H-MoTe₂名称，熟悉二硫族化物多型者可以由2H推断硫族层成对的两位置周期，不必读取附件；EN-COD1537865-STACK-S 的1T-TiS₂也有类似结构回忆捷径。（D:/GeoBench-review/packets/stacking_sequence-L1/review-gpt-6.1-sol.json）

### E1 题目格式不合规（Non-conforming item format）

早期逐题流程的题不是四选一、一题多问、要求文字解释或内含二选一，无法自动评分。

- **性质**：题目设计缺陷；**来源**：早期逐题出题；**由谁挡住**：会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查）
- **怎么发现**：格式检查（2026-10-13 起，tools/format_check.py 与人工复核）
- **怎么处理**：下线、改规则。能改写的改由题型族四选一版本取代（旧记录归档保留追溯，不重复计数），改写不了的直接归档。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 39 | docs/data/catalog.json → questions[lifecycle=archived].lifecycleReason（不在 retire_family 的旧题，按原因归类） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `BNP003`：格式检查（2026-10-13）：DNA 标记路径的长度与端距之比，一题多问并要求文字解释；现有题型族无法改写成合格的四选一，所在子领域已有同类题；保留原始记录以追溯，不再计数。（docs/data/catalog.json → questions[id=BNP003].lifecycleReason）
  - `CNP001`：格式检查（2026-10-13）：主记录仍是旧题干（数值或文字作答），四选一版本只作附属；用户 2026-10-14 决定改由已核验的四选一版本正式取代。 已有新版改写 CNP031（题型族 named_bond_angle，暂计），保留原始版本以追溯，不重复计数。（docs/data/catalog.json → questions[id=CNP001].lifecycleReason）

### E2 几何非必要（纯代入或坐标不参与）（Geometry not needed）

题干已给出公式或所求量，删掉结构坐标仍能作答，考的是代入计算而不是几何推理。

- **性质**：题目设计缺陷；**来源**：题目设计；**由谁挡住**：会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查）
- **怎么发现**：2026-10-13 格式检查与 2026-09-22 专项筛查；导师第 4 次组会否掉纯计算题；用户 2026-11-11 决定 thin_paper 五个子族不进清单
- **怎么处理**：下线、改规则、仅标记。thin_paper 五个子族（代码与资产保留）清单里 0 条，tests/test_admission 盯着它们在题库里必须 0 道。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 2 | docs/data/catalog.json → questions[lifecycle=archived].lifecycleReason（不在 retire_family 的旧题，按原因归类） |
  | 标记（题） | 8 | docs/data/catalog.json → questions[lifecycle=rework].lifecycleReason |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |
  | 整族 | 5 | templates/pruned-instances.json → batches["hold-2026-11-11-thin-paper"].families |

- **例子**：
  - `MNP008`：格式检查（2026-10-13）：题干直接给出晶胞参数 a 与 d = a/√(h²+k²+l²)，只需代入，不需要附件几何；不再计数。ZIF-8 的衍射几何已由 MNI018 覆盖。（docs/data/catalog.json → questions[id=MNP008].lifecycleReason）
  - `MNP009`：格式检查（2026-10-13）：题干直接给出晶胞参数 a 与 d = a/√(h²+k²+l²)，只需代入，不需要附件几何；不再计数。MOF-5 的衍射几何已由 MNI019 覆盖。（docs/data/catalog.json → questions[id=MNP009].lifecycleReason）

### E3 结论超出几何证据或定义不一致（Conclusion beyond the geometric evidence）

答案推出的结论超过所给几何能支持的范围，或题干与输入对所求量的定义不一致。

- **性质**：题目设计缺陷；**来源**：题目设计；**由谁挡住**：会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查）
- **怎么发现**：2026-09-22 专项筛查（逐题读题面、输入与答案）
- **怎么处理**：仅标记。在库标为“待修订/待重构”，不计入当前题数。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 标记（题） | 17 | docs/data/catalog.json → questions[lifecycle=rework].lifecycleReason |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `MNI005`：2026-09-22 专项筛查：题设是理想常数权重模型，答案扩大为真实衍射图存在性直接证明化学对比。（docs/data/catalog.json → questions[id=MNI005].lifecycleReason）
  - `BNP004`：2026-09-22 专项筛查：只提供 CA 位点，却要求由 CA 间距论证侧链对底物的催化可达性与机制，且混合局部和整体任务。（docs/data/catalog.json → questions[id=BNP004].lifecycleReason）

### E4 旧题规格不全（Legacy item under-specified）

旧版数值实例没有写明学科考点、原子身份或推理尺度，旧检查结果不能等同于新版通过。

- **性质**：题目设计缺陷；**来源**：早期逐题出题；**由谁挡住**：会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查）
- **怎么发现**：新版规格上线后的旧题复查
- **怎么处理**：仅标记
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 1 | docs/data/catalog.json → questions[lifecycle=archived].lifecycleReason（不在 retire_family 的旧题，按原因归类） |
  | 标记（题） | 8 | docs/data/catalog.json → questions[lifecycle=rework].lifecycleReason |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `CNM006`：缺少明确考点的旧角度测试；WP6 材料已用于新版题，旧问法归档。（docs/data/catalog.json → questions[id=CNM006].lifecycleReason）
  - `L01`：旧版数值实例未按新版要求明确学科考点、原子身份和推理尺度；旧检查结果不自动等于新版通过。 已知缺口：源坐标长度单位独立核实。（docs/data/catalog.json → questions[id=L01].lifecycleReason）

## 测试

### T1 捷径可答（不看题就能高于随机）（Answerable by a content-free shortcut）

只看选项就能高于四选一下限：选最长的选项、选数值第二小的、永远选 B 等。

- **性质**：题目设计缺陷；**来源**：选项构造与排序；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：review_system/audit.py 捷径审计（审计码 S1/S2，tests/test_audit）
- **怎么处理**：改规则。改为按批次目标位置钉答案、其余选项按 sha256 排序（于是产生 G1 的剪枝）；审计快照 988 道时“数值升序”方案仍有 487 道。
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 标记（题） | 487 | reviews/audit-latest.json → orderings["numeric ascending (label = rank)"].n（答案位置偏斜方案下的题数）（卡方 13.33（3 自由度 95% 临界 7.81）；高于随机的捷径规则 3 条（shortcut_leaks 中 score > 0.25），族内泄漏 8 条（family_leaks）） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `evidence_elimination`：族 evidence_elimination：捷径「选最长的选项」命中 15/15（reviews/audit-latest.json → family_leaks）
  - `coordination_shell`：族 coordination_shell：捷径「选数值第二小的」命中 6/10（reviews/audit-latest.json → family_leaks）

### T2 干扰项溯源或多样性不足（Distractor provenance or diversity gap）

选项没有 rule 字段说明错因（审计码 D2），或两个干扰项是同一种错误方法（审计码 D3），可答性不受影响但考察面变窄。

- **性质**：题目设计缺陷；**来源**：选项构造；**由谁挡住**：自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）
- **怎么发现**：review_system/audit.py 的审计码 D2、D3
- **怎么处理**：仅标记
- **数量**：

  | 计数 | 数 | 出处 |
  |---|---:|---|
  | 生成时剪除（实例） | 未统计 | 未统计：本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除） |
  | 入库后下线（题） | 未统计 | 未统计：本类发现时没有题因此下线，或下线记录不按本类区分 |
  | 标记（题） | 234 | reviews/audit-latest.json → findings[code∈D2/D3].id（去重）；审计快照 family-pilot-v55，988 道题（分项：D2 25，D3 209） |
  | 结构 | 未统计 | 未统计：剪枝表与下线表按实例/题号记录，未逐条映射到结构编号 |

- **例子**：
  - `CND001 / FA-SDES-7029`：D2：四个选项都没有 rule 字段（reviews/audit-latest.json → findings[code=D2]）
  - `CND002 / FA-SDES-7033`：D2：四个选项都没有 rule 字段（reviews/audit-latest.json → findings[code=D2]）

## 未统计的数及原因

| 什么 | 为什么没数 |
|---|---|
| 2026-11-03 之前逐题流程（Builder v0.x）里被否掉、从未入库的题 | 旧流程没有剪枝表，templates/pruned-instances.json 从 probe-2026-11-03 才开始记 |
| 各类错误涉及的结构数（S1–S4 以外） | 剪枝表与 retire_family 按实例和题号记录，没有结构字段；从实例号前缀反推结构不可靠（FA- 开头的实例号不含结构） |
| 跨厂商审核（R1–R5）发现的缺口影响了多少道已入库题 | 审核找的是检查器或题面模板的缺口，修复后没有逐题回溯记录“修复前会放过哪几道”。唯一的回查记录：镜像 L2 v3 修改正向检查器后，用新检查器重查了 first_diffraction_peak、kinematic_extinction、secondary_structure 的 307 道已发布题，失败 0 道（D:/GeoBench-review/mirror-v3/recheck-published-forward-families.json → checked、failed）；其他族没有同类记录 |
| 近似重复（A1）在 S10 新候选里的“对数” | 剪枝表只记被剪的 15 条实例；PROJECT_STATUS 写有 18 对，但对的清单在本机 runs/s10-u1-prune-plan.json，不在仓库 |
| Codex 镜像四族 L2 v3 的结论 | 截至生成时 codex-review-log.md 最后一行是 v2，v3 包还没有结论 |
| 机器审计（T1、T2，以及 A3 的审计码 L2/L4）在当前 2091 道题上的数字 | reviews/audit-latest.json 是 2026-11-05 family-pilot-v55（988 道）的快照，之后没有重跑审计 |

## 对账

- 剪枝表全部 1874 条实例记录，归类 1874 条，未归类 0 条。
- catalog 归档 275 题 = retire_family 213 + 旧题按错误归档 43 + 非错误归档 早期几何计算流程测试记录 3、被题型族新版本取代（supersede），旧记录保留追溯 15、与已有模板重叠的历史测试记录 1；未归类 0。
- catalog 待修订/待重构 33 题，归类 33 题。
- 跨厂商审核：124 份结论、62 个审核包、18 个族；Codex (GPT-6.1 Sol) approved 41，Codex (GPT-6.1 Sol) revise 21，Kimi (kimi-k2-thinking) approved 60，Kimi (kimi-k2-thinking) revise 2。Codex 审核日志行：approved 23，revise 13。

## 对论文的意义

| 由谁挡住 | 类型 | 生成时剪除（实例） | 入库后下线（题） | 审核 revise（次） |
|---|---|---:|---:|---:|
| 自动流程 | G1、G2、G3、G4、G5、G6、G7、G8、G9、G10、G11、G12、G13、G14、C1、P1、A1、A2、A3、T1、T2 | 1660 | 51 | — |
| 跨厂商审核 | S1、S3、R1、R2、R3、R4、R5 | 0 | 105 | 23 |
| 会话或人工检查 | S2、S4、E1、E2、E3、E4 | 1 | 45 | — |
| 规则变更 | S5 | 0 | 55 | — |
| 合计 | | 1661 | 256 | 23 |

1. **入库前挡住的远多于入库后发现的。** 剪枝表记录的 1874 条实例里，1661 条在生成时就被挡下、从未入库（88.6%），其中 1660 条由自动流程（族生成器的前提检查、独立检查器、入库前闸门）挡下。最大的一类 G1「目标答案位置不可达」815 条（占剪除的 49.1%）是为消除位置捷径（T1）而钉定答案位置的代价，不是题目错误；论文里应和真正的错误分开报。
2. **入库后才发现、事后下线的共 256 题**：自动流程 51 题、跨厂商审核 105 题、会话或人工检查 45 题、规则变更 55 题。自动流程事后下线的是 C1（1）、A1（6）、A2（40）、A3（4）——这些在当批的生成与检查里没拦住，是合入后的全量测试（答案位置、附件名、U1 近似重复）或修正后的生成器重跑才暴露的，应如实写成“事后发现”，而不是“生成时挡住”。
3. **跨厂商审核挡住的主要是“检查器自身的缺口”。** L1/L2 审核共 23 次 revise（Codex (GPT-6.1 Sol) 21，Kimi (kimi-k2-thinking) 2），分属 R1–R5：检查器漏复核规格前提、附件完整性校验不严、配对记录未核对、输入物理量未核验、名称泄露答案。这些缺口在正常数据上检查器照样通过，只有审核者构造反例（删行、复制行、篡改配对题号、Z 加倍）才暴露，所以自动测试替代不了它。Kimi 的结构审计另找出理论模型与重复登记（S1、S3），撤下 16 个结构、下线 105 题。
4. **两道防线互补。** G14「推理尺度缺失」62 条，L1/L2 审核与族测试都没发现，是 S10 生成时的尺度检查挡住的；反过来 R1–R4 的检查器缺口，自动测试永远测不出。
5. **规则变更要和错误分开报。** S5（论文参数模型，18 个族、55 题）与 E2 里的 thin_paper（5 个族、0 题入库）是用户按“只从实测结构推理”和“否掉纯计算题”的原则整类退出，不是逐题质量问题。
6. **跨厂商审核的总量**：124 份结论（62 个审核包、18 个族）中 revise 23 份。revise 后按意见修改并出新版本包复审，两家都 approved 才写进 `reviews/L1`、`reviews/L2`；镜像四族 L2 的 v3 包截至生成时还没有 Codex 结论，对应族尚无 L2 审核记录。
