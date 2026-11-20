"""Error taxonomy of question generation (meeting 2026-11-17: make the data-generation process transparent).

Reads the records the pipeline already keeps and sorts every recorded rejection, retirement, flag and review
"revise" into one error type, with each count traced to the file and field it came from. Read-only: it changes
no question, generator, checker or rule.

    python -I tools/error_taxonomy.py                      # writes docs/data/error-types.json and ERROR_TYPES.md
    python -I tools/error_taxonomy.py --check              # exit 1 if either output is stale

Inputs (repo): templates/pruned-instances.json, templates/withdrawn-structures.json, templates/admission-map.json,
docs/data/catalog.json, reviews/audit-latest.json, PROJECT_STATUS.md.
Inputs (local, not in Git): the cross-vendor review packets under D:/GeoBench-review (review-kin.json is Kimi,
review-gpt-6.1-sol.json is Codex GPT-6.1 Sol). When that folder is missing (a fresh machine) the review counts are
carried over from the previous docs/data/error-types.json and marked as carried over, never re-estimated.

Two counts are kept apart on purpose:
- instances_blocked: pruned before admission, never in the bank (the automatic gates did their job);
- questions_retired: admitted first, retired afterwards (found later; the paper must say so).
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / 'docs/data/error-types.json'
OUT_MD = ROOT / 'ERROR_TYPES.md'
REVIEW_ROOT = Path('D:/GeoBench-review')

PRUNED = 'templates/pruned-instances.json'
WITHDRAWN = 'templates/withdrawn-structures.json'
ADMISSION = 'templates/admission-map.json'
CATALOG = 'docs/data/catalog.json'
AUDIT = 'reviews/audit-latest.json'
STATUS = 'PROJECT_STATUS.md'

STAGES = ['结构选取', '实例生成', '独立检查', '选题', '入库', '审核', '测试']
BUCKETS = OrderedDict([
    ('auto', '自动流程（生成器前提、独立检查器、入库闸门、测试、机器审计）'),
    ('cross_vendor', '跨厂商审核（Kimi + Codex：L1/L2 审核包、Kimi 结构审计）'),
    ('session', '会话审计或人工检查（指挥会话、族会话、格式检查、专项筛查）'),
    ('policy', '规则变更（用户决定，整族或整类退出，不是逐题错误）'),
])
NATURES = {
    'source_data': '源数据问题',
    'code_defect': '生成器/检查器/读取器缺陷',
    'item_design': '题目设计缺陷',
    'quality_gate': '候选未达质量门槛',
    'policy': '规则变更',
}
HANDLING = ['剪枝', '下线', '撤下结构', '改生成器', '改检查器', '改规则', '仅标记']
VENDOR_FILES = {'review-kin.json': 'Kimi (kimi-k2-thinking)', 'review-gpt-6.1-sol.json': 'Codex (GPT-6.1 Sol)'}
REVIEW_GLOBS = ['packets/*', 'mirror/*', 'mirror-*/*', 'chem-design/*', 's11-review/*']

# ---------------------------------------------------------------------------------------------------------------
# Error types. `stage` is the stage where the error was intercepted (the summary table groups by it);
# `introduced` is where it came from. Prune reasons are matched by `prune` regexes in the order of this list.
# ---------------------------------------------------------------------------------------------------------------
CATEGORIES = [
    # --- 结构选取 ---------------------------------------------------------------------------------------------
    dict(id='S1', zh='理论或理想化模型结构', en='Theoretical or idealized structure model',
         definition='登记的“实测”结构其实是理论计算、理想化坐标或实测依据不足的模型，不能作为从实测结构推理的输入。',
         stage='结构选取', introduced='数据源登记', nature='source_data', bucket='cross_vendor',
         detection=['Kimi 结构审计（withdraw-plan.md，Sonnet 复核部分见 audit-verify.md）逐条读 CIF 注释',
                    '用户 2026-11-14 逐条决定（S10 第 1 步）'],
         handling=['撤下结构', '下线', '剪枝'],
         handling_note='登记进 templates/withdrawn-structures.json，枚举器不再提出；已入库的题下线，未入库的实例剪除；'
                       '以撤下结构为设计候选的题整题下线，不替换候选。',
         withdrawn='theoretical', examples=['MNI053', 'EN-COD9006318-COORD-Fe-O']),
    dict(id='S2', zh='非体相晶体或原子不全', en='Non-bulk crystal or incomplete cell',
         definition='COD 条目是表面重构模型，或列出的位点填不满晶胞（展开后密度远低于该物质），不是物理上的体相晶体。',
         stage='结构选取', introduced='数据源登记', nature='source_data', bucket='session',
         detection=['F5–F8 族会话的密度审计（每原子体积、g/cm³ 与文献值对比）'],
         handling=['撤下结构', '下线', '剪枝'],
         handling_note='2026-11-12 首次启用撤下表；外延族先在枚举器临时跳过（EPITAXY_SKIP），后由撤下表统一过滤。',
         withdrawn='non_bulk', prune=[r'^Built on a crystal withdrawn on 2026-11-12'],
         examples=['EN-COD4124498-EXT']),
    dict(id='S3', zh='重复登记的结构', en='Duplicate structure registration',
         definition='同一实测结构以两个编号登记（COD 两条或 PDB 两条同构建体），会让同一几何出两道题、并虚增来源多样性。',
         stage='结构选取', introduced='数据源登记', nature='source_data', bucket='cross_vendor',
         detection=['Kimi 结构审计（withdraw-plan.md）列出候选重复对', '用户 2026-11-14 核定哪些是真重复、保留哪一条'],
         handling=['撤下结构', '下线', '剪枝'],
         handling_note='只撤没在用的那一条，保留另一条；SrTiO₃、MoS₂、1SX4、3EBX 等判为非重复的不动。',
         withdrawn='duplicate', prune=[r'^Duplicate PDB 3LZM'], examples=['EN-3LZM-FD-25-68-86', 'MNP087']),
    dict(id='S4', zh='撤下表未被读取器执行', en='Withdrawal table ignored by a structure loader',
         definition='撤下表登记了结构，但 PDB 读取器 load_structures 没有读撤下表，撤下的蛋白仍可能被枚举出题。',
         stage='结构选取', introduced='枚举器代码', nature='code_defect', bucket='session',
         detection=['S10 批次会话（Codex）在撤下 3LZM 时核对读取器代码发现（runs/s10-progress.md 第 11 行）'],
         handling=['改生成器'],
         handling_note='读取器补上撤下过滤；新增回归测试 tests/test_withdrawn_pdb.py；S10 另用 s10-withdraw-references.py 核对 '
                       '104506 条缓存提案对撤下结构的引用为 0。',
         examples=['3LZM']),
    dict(id='S5', zh='本项目自生成坐标（论文参数模型）', en='Self-generated coordinates from paper parameters',
         definition='坐标不是实测的，而是本项目按论文里的一个参数摆出的完美晶格；答案只取决于那个参数或我们的构造选择，'
                    '与“从实测结构推理”的定位矛盾。',
         stage='结构选取', introduced='题型族设计', nature='policy', bucket='policy',
         detection=['导师第 6 次组会提问“换一套坐标结果会不会不一样”', '用户 2026-11-11 决定'],
         handling=['改规则', '下线'],
         handling_note='18 个族整族退出（代码与资产保留），同一批论文的证据题不受影响；RUNBOOK 原则 9。',
         prune=[r'^Paper-parameter model'], families_from='retire-2026-11-11-paper-parameter-models',
         examples=['CND009']),
    # --- 实例生成：族生成器的前提检查 ---------------------------------------------------------------------------
    dict(id='G1', zh='目标答案位置不可达', en='Target answer position not reachable',
         definition='按批次给每题钉定答案位置（防“永远选 B”类捷径）后，凑不出能把正确答案排到该位置的四个可信选项。',
         stage='实例生成', introduced='选项构造', nature='quality_gate', bucket='auto',
         detection=['task_families/kit.py 的位置约束（strict_rank）在生成时拒绝',
                    'tools/stabilize_manifest.py 按族逐轮复算：拿掉一条会改同族后续目标位置，可能连带拒绝'],
         handling=['剪枝'],
         handling_note='这是答案位置均衡规则的代价，不是题目错误；剪下的实例记入剪枝表，避免再次提出。',
         prune=[r'Target answer rank not reachable'], examples=['EN-1A34-GUIN-05']),
    dict(id='G2', zh='答案由对称性直接决定', en='Answer fixed by symmetry',
         definition='所问键角离 60°、70.53°、90°、109.47°、120°、180° 等对称性固定值不到 1°，不用读几何就能猜中。',
         stage='实例生成', introduced='选题对象', nature='quality_gate', bucket='auto',
         detection=['polyhedron_angle 等族生成器的规格前提（离对称固定角 ≥ 1°），独立检查器复核'],
         handling=['剪枝'], prune=[r'symmetry-fixed angle'], examples=['EN-COD1200018-PANG-C-C-1-MIN']),
    dict(id='G3', zh='配位数越界', en='Coordination number out of range',
         definition='中心原子第一配位层的配位数不在 3–12 之间（1、2 构不成多面体，16 等说明截断不合理）。',
         stage='实例生成', introduced='选题对象', nature='quality_gate', bucket='auto',
         detection=['配位多面体类族的规格前提 CN 3–12'], handling=['剪枝'],
         prune=[r'Coordination number \d+ outside'], examples=['EN-COD1539682-PANG-O-Ti-1-MIN']),
    dict(id='G4', zh='配位多面体边界模糊', en='Ambiguous coordination-shell boundary',
         definition='在 1.15–1.30 倍最短键长之间还有原子，第一配位层算不算它没有唯一答案。',
         stage='实例生成', introduced='选题对象', nature='quality_gate', bucket='auto',
         detection=['规格前提：(1.15, 1.30)·d₁ 区间内不得有配体，检查器独立复核'], handling=['剪枝'],
         prune=[r'the polyhedron boundary is ambiguous'], examples=['EN-COD1543137-PANG-Al-Al-7-MAX']),
    dict(id='G5', zh='干扰项数量不足', en='Too few distinct distractors',
         definition='凑不出三个彼此可区分的错误选项（数值重合、错误计数重复或误解项挨得太近）。',
         stage='实例生成', introduced='选项构造', nature='quality_gate', bucket='auto',
         detection=['族生成器的选项构造检查'], handling=['剪枝'],
         prune=[r'Fewer than three distinct distractors', r'Fewer than three separated misconception',
                r'Fewer than three distinct wrong counts'],
         examples=['EN-COD2104364-COORD-H-H']),
    dict(id='G6', zh='干扰项缺少登记误读依据', en='Distractors not backed by a registered misreading',
         definition='错误选项要来自登记过的常见误读（如按最大 d 间距、最密原子层），够不上规定的个数就是“随手编的错项”。',
         stage='实例生成', introduced='选项构造', nature='quality_gate', bucket='auto',
         detection=['族规格的“至少 N 个错项由登记误读选出”条款，生成器执行、检查器复核'], handling=['剪枝'],
         prune=[r'registered misreading'], examples=['EN-COD1508503-EPI-011']),
    dict(id='G7', zh='唯一答案余量不足', en='Insufficient margin for a unique answer',
         definition='正确选项与次优选项差得太少（不足规定的百分点、比例或强度门槛），测量噪声或约定差异就能翻转答案。',
         stage='实例生成', introduced='选题对象', nature='quality_gate', bucket='auto',
         detection=['各族规格的余量条款（winning margin、runner-up、可辨反射等），生成器执行、检查器复核'],
         handling=['剪枝'],
         prune=[r'Winning margin too small', r'Runner-up within', r'unique best above the margin',
                r'Differences below the stated margins', r'Nearest reference conformation not clear',
                r'First reflection too weak', r'Need at least one extinct and three clearly nonzero'],
         examples=['EN-COD1001090-EPI-011']),
    dict(id='G8', zh='数值落在取整或判据边界', en='Value on a rounding or threshold edge',
         definition='答案离取整边界或相容判据（如网格角差 2°）太近，取整方式不同就会得到不同答案。',
         stage='实例生成', introduced='选题对象', nature='quality_gate', bucket='auto',
         detection=['规格的边界条款（离取整边界 ≥ 1e-6、离 2° 限 ≥ 0.01° 等）'], handling=['剪枝'],
         prune=[r'rounding edge', r'compatibility limit'], examples=['EN-COD1011330-LGAP-gap']),
    dict(id='G9', zh='二级结构记录与二面角不符', en='HELIX/SHEET record disagrees with dihedrals',
         definition='PDB 文件的 HELIX/SHEET 记录与按 φ/ψ 算出的构象类别不一致（或缺记录），答案键没有可靠依据。',
         stage='实例生成', introduced='源数据注释', nature='source_data', bucket='auto',
         detection=['secondary_structure 生成器用两种来源互相核对'], handling=['剪枝'],
         prune=[r'HELIX/SHEET record'], examples=['EN-1G31-SS-34']),
    dict(id='G10', zh='立体异构标签与几何或能量不符', en='Stereo label disagrees with geometry or energy',
         definition='QM7-X 给的立体异构关系与按几何判定的不一致，或对映体最低能量不相等，题目前提不成立。',
         stage='实例生成', introduced='源数据注释', nature='source_data', bucket='auto',
         detection=['立体类族生成器按几何重新判定候选关系并与数据集标签比对'], handling=['剪枝'],
         prune=[r'Candidate [A-D] \([a-z_]+\) classified as', r'Dataset lists different stereoisomers',
                r'Enantiomers must have equal lowest energies'],
         examples=['EN-QM7X4198-SDES-4208']),
    dict(id='G11', zh='残基窗口缺失或有替代构象', en='Residue window missing or with alternate locations',
         definition='题目所需的连续残基在 PDB 里缺失、有替代构象（altloc）或扭转角不受支持，附件无法唯一给出几何。',
         stage='实例生成', introduced='源数据', nature='source_data', bucket='auto',
         detection=['蛋白类族生成器摘录残基窗口时检查'], handling=['剪枝'],
         prune=[r'Residue window missing'], examples=['EN-1U7G-SS-154']),
    dict(id='G12', zh='结构不满足题型前提', en='Structure does not meet the template premise',
         definition='该结构根本不适合这类题：缺少所需的非对映体或构象组合、单原子层没有厚度可问等。',
         stage='实例生成', introduced='选题对象', nature='quality_gate', bucket='auto',
         detection=['族生成器的适用性检查'], handling=['剪枝'],
         prune=[r'No S0 with both', r'Design template expects exactly two', r'Property comparison needs diastereomers',
                r'Monatomic layers'], examples=['EN-QM7X7038-SDES-7110']),
    dict(id='G13', zh='推理尺度越出申报窗口', en='Reasoning scale outside the declared window',
         definition='题目实际推理所跨的尺度落在该族申报的尺度窗口之外，子领域与尺度标注会错。',
         stage='实例生成', introduced='尺度标注', nature='quality_gate', bucket='auto',
         detection=['生成时的尺度窗口检查'], handling=['剪枝'],
         prune=[r'落在申报窗口'], examples=['EN-COD1515464-COORD-H-C']),
    dict(id='G14', zh='推理尺度缺失（reasoning_nm 为 None）', en='Missing reasoning scale',
         definition='新族生成器把 reasoning_nm 写成 None，题目没有推理尺度，无法归入任何尺度像素。',
         stage='实例生成', introduced='生成器代码', nature='code_defect', bucket='auto',
         detection=['S10 生成时的尺度检查暴露（L1/L2 审核与族测试都没发现，HANDOFF_2026-11-15 §5 第 4 条）'],
         handling=['剪枝', '改生成器'],
         handling_note='本批剪除；生成器修复（linkage.py、polymorph.py 改为算出的数值）在 s11-prep 线，新增源码扫描测试 '
                       'tests/test_reasoning_scales.py 兜底。',
         prune=[r'reasoning_nm=None'], examples=['EN-COD9012192-LINK-W-7']),
    # --- 独立检查 -----------------------------------------------------------------------------------------------
    dict(id='C1', zh='生成器与独立检查器不一致（PDB 残基编号）', en='Generator–checker disagreement on PDB residue numbering',
         definition='残基带插入码（如 184A）或编号 ≤ 0 时，生成器与独立检查器对“第几号残基”的理解不同，同一实例两边算出不同结果。',
         stage='独立检查', introduced='生成器代码', nature='code_defect', bucket='auto',
         detection=['容量探针里独立检查器与生成器逐条比对（test_enumeration.PublishedCapacityTests）',
                    '修正后的生成器重跑时拒绝已入库的插入码实例'],
         handling=['改生成器', '剪枝', '下线'],
         handling_note='生成器改为编号 ≤ 0 不提出、插入码拒绝（enumerators.residues_of）；S10 容量探针 26521/26521 一致。',
         prune=[r'已知枚举不一致', r'Insertion-coded residue'],
         examples=['BND021', 'EN-2ZTD-DS-127-130']),
    # --- 选题 ---------------------------------------------------------------------------------------------------
    dict(id='P1', zh='落在非有意义像素', en='Outside the meaningful subdomain pixels',
         definition='按子领域树的“一级 × 尺度”归类后，题目落在草案未认定为有意义的像素（如 B6 的 0.1–1 nm）。',
         stage='选题', introduced='尺度与子领域标注', nature='quality_gate', bucket='auto',
         detection=['入库前按 tools/subdomain_map.py 的 Tree.question / scale_of 规则检查'],
         handling=['剪枝', '改规则'],
         handling_note='新增入库前像素控制门；B6 是否纳入 0.1–1 nm 留给用户与导师。',
         prune=[r'有意义像素'], examples=['EN-5X4R-SB-326-335']),
    # --- 入库 ---------------------------------------------------------------------------------------------------
    dict(id='A1', zh='近似重复题（U1）', en='Near-duplicate questions (U1)',
         definition='同族两题题面重合 ≥ 0.9、附件与四个选项完全相同（如同一晶体的不同元素子网），等于一题算两次。',
         stage='入库', introduced='枚举与选题', nature='item_design', bucket='auto',
         detection=['review_system/audit.py 的 U1 检查（tests/test_audit.WholeBankTests）', 'S10 入库前 U1 闸门'],
         handling=['剪枝', '下线', '改规则'],
         handling_note='每组留编号最小的一道；规则改为同一晶体的 network_dimensionality 子网题最多一道（test_batch_plan 回归）。',
         prune=[r'U1 near[- ]duplicate'], catalog_archived=[r'逐位相同'], examples=['MNP180', 'EN-COD1537865-ICAL-Li']),
    dict(id='A2', zh='答案位置族级偏斜', en='Family-level answer-position imbalance',
         definition='某族正确答案过多落在同一字母（如 first_diffraction_peak 偏 B），模型可凭位置猜分。',
         stage='入库', introduced='选项排序方案', nature='item_design', bucket='auto',
         detection=['tests/test_admission.AnswerPositionTests（abs(count − n/4) ≤ max(4, 0.15n)）'],
         handling=['剪枝', '下线'],
         handling_note='first_diffraction_peak 下线 40 道冗余结构的 B 答案题；assembly_extent 一批提案整批退出，等补“高估”干扰项规则；'
                       'assembly_extent、capsid_architecture 两族基线偏位按用户决定保留。',
         prune=[r'Answer position A not reachable', r'answer-position: retire redundant-structure',
                r'Pre-admission position balance', r'pre-admission answer position excess',
                r'pre-admission baseline position protection', r'prune NEW first_diffraction_peak B'],
         examples=['FA-PEAK-PENTACENE', 'EN-10PL-EXT']),
    dict(id='A3', zh='附件名或题面泄露答案', en='Answer leaked by attachment name or stem',
         definition='附件文件名带出正确选项（cleavage_plane 的“CLV-2”恰是答案晶面指数），或题面原样写出答案。',
         stage='入库', introduced='资产命名与题面模板', nature='item_design', bucket='auto',
         detection=['tests/test_qa_folders.AttachmentNameTests', 'review_system/audit.py 的审计码 L2（附件名带实例 id）与 L4（题面含答案）'],
         handling=['下线', '剪枝', '仅标记'],
         handling_note='S8 合入后测试发现 4 道 cleavage_plane 题，S10 下线；新候选在入库前剪除；L2 由 exam.py 送题前剥除实例 id，'
                       '源数据仍标记。',
         prune=[r'filename leak'], audit_codes=['L2', 'L4'], examples=['MNI236', 'CNI019']),
    # --- 审核：跨厂商 L1/L2 ---------------------------------------------------------------------------------------
    dict(id='R1', zh='检查器未复核规格写明的前提', en='Checker skips a precondition stated in the spec',
         definition='规格写明“生成器保证、检查器独立复核”的前提，检查器却没有实现，违反该前提的坏题会被放行。',
         stage='审核', introduced='检查器代码', nature='code_defect', bucket='cross_vendor',
         detection=['L2 审核（Kimi + Codex）逐条对照规格前提与检查器代码，并构造反例'],
         handling=['改检查器'],
         handling_note='补检查并加反例测试后出新版本包复审，两家都 approved 才写审核记录；first_diffraction_peak_mirror 的首峰振幅条件'
                       '在镜像族分支修复，等 Codex L2 v3 结论，尚未合入 main。',
         review=['packets/cleavage_plane-L2', 'packets/substitution_site-L2', 'packets/layer_gap-L2',
                 'packets/intercalation_choice-L2-v4', 'packets/intercalation_choice-L2-v5',
                 'packets/polymorph_comparison-L2', 'mirror-v2/first_diffraction_peak_mirror-L2-v2'],
         examples=['packets/substitution_site-L2', 'packets/polymorph_comparison-L2']),
    dict(id='R2', zh='附件完整性校验不严', en='Weak attachment-integrity check',
         definition='检查器只验证附件每行都能在源文件里找到，没有验证一一对应、整残基齐全或同一条链，删行、复制行、混入别链仍通过。',
         stage='审核', introduced='检查器代码', nature='code_defect', bucket='cross_vendor',
         detection=['L2 审核构造删行、复制行、混链反例实测'],
         handling=['改检查器'],
         handling_note='checkers/cells.py 的 same_cell 改为一一匹配（cleavage_plane、intercalation_choice、layer_gap、polyhedron_angle、'
                       'substitution_site 共用）；checkers/salt_bridge.py 反向核对源残基的全部 ATOM 行；二级结构镜像的混链缺口在镜像族分支修复，'
                       '等 Codex L2 v3 结论，尚未合入 main。',
         review=['packets/cleavage_plane-L2-v3', 'packets/intercalation_choice-L2-v3', 'packets/layer_gap-L2-v3',
                 'packets/polyhedron_angle-L2', 'packets/substitution_site-L2-v3', 'packets/salt_bridge-L2',
                 'mirror-v2/secondary_structure_mirror-L2-v2'],
         examples=['packets/polyhedron_angle-L2', 'packets/salt_bridge-L2']),
    dict(id='R3', zh='配对记录未核对', en='Pairing record not verified',
         definition='镜像题或设计题记录的配对信息（正向题号、残基对、链前缀、设计候选）不参与任何检查，可被任意篡改而仍通过。',
         stage='审核', introduced='检查器代码', nature='code_defect', bucket='cross_vendor',
         detection=['L2 审核把配对题号改成无关值、自配对 [21,21] 等实测'],
         handling=['改检查器'],
         handling_note='在镜像族分支修复：通用引擎与各适配层补核 forward_instance、pair、design_pairs，并固定窗口（4.4–6.8 Å、W ≤ 60°）；'
                       '等 Codex L2 v3 结论，尚未合入 main。',
         review=['mirror/first_diffraction_peak_mirror-L2', 'mirror-crystal/kinematic_extinction_mirror-L2',
                 'mirror-crystal/cleavage_plane_mirror-L2', 'mirror-protein/secondary_structure_mirror-L2',
                 'mirror-reverse/disulfide_design_mirror-L2', 'mirror-v2/disulfide_design_mirror-L2-v2'],
         examples=['mirror/first_diffraction_peak_mirror-L2', 'mirror-v2/disulfide_design_mirror-L2-v2']),
    dict(id='R4', zh='输入物理量未核验', en='Physical input not verified',
         definition='题面规定的物理量（如散射权重 = 原子序数 Z）检查器只信题面给的数，不核对元素的真实值。',
         stage='审核', introduced='检查器代码', nature='code_defect', bucket='cross_vendor',
         detection=['L2 审核把全部 Z 加倍的反例仍被接受'],
         handling=['改检查器'],
         handling_note='在镜像族分支新增 checkers/elements.py 核对原子序数，正向消光检查一并调用；等 Codex L2 v3 结论，尚未合入 main。',
         review=['mirror-v2/kinematic_extinction_mirror-L2-v2'],
         examples=['mirror-v2/kinematic_extinction_mirror-L2-v2']),
    dict(id='R5', zh='结构名称泄露答案', en='Structure name leaks the answer',
         definition='题面直接写出 2H-MoTe₂、1T-TiS₂ 等多型名，熟悉的人不读附件就能推出所问层序。',
         stage='审核', introduced='题面模板', nature='item_design', bucket='cross_vendor',
         detection=['L1 审核（Codex）的泄题问题 Q5_leak'],
         handling=['改生成器'], handling_note='题面改用中性结构编号，L1 v2 两家通过；检查器加非中性名称反例。',
         review=['packets/stacking_sequence-L1'], examples=['packets/stacking_sequence-L1']),
    # --- 审核：早期逐题流程的格式检查与专项筛查 ----------------------------------------------------------------------
    dict(id='E1', zh='题目格式不合规', en='Non-conforming item format',
         definition='早期逐题流程的题不是四选一、一题多问、要求文字解释或内含二选一，无法自动评分。',
         stage='审核', introduced='早期逐题出题', nature='item_design', bucket='session',
         detection=['格式检查（2026-10-13 起，tools/format_check.py 与人工复核）'],
         handling=['下线', '改规则'],
         handling_note='能改写的改由题型族四选一版本取代（旧记录归档保留追溯，不重复计数），改写不了的直接归档。',
         catalog_archived=[r'格式检查'], examples=['BNP003']),
    dict(id='E2', zh='几何非必要（纯代入或坐标不参与）', en='Geometry not needed',
         definition='题干已给出公式或所求量，删掉结构坐标仍能作答，考的是代入计算而不是几何推理。',
         stage='审核', introduced='题目设计', nature='item_design', bucket='session',
         detection=['2026-10-13 格式检查与 2026-09-22 专项筛查', '导师第 4 次组会否掉纯计算题；用户 2026-11-11 决定 thin_paper 五个子族不进清单'],
         handling=['下线', '改规则', '仅标记'],
         handling_note='thin_paper 五个子族（代码与资产保留）清单里 0 条，tests/test_admission 盯着它们在题库里必须 0 道。',
         catalog_archived=[r'只需代入'], rework=[r'删除分子坐标', r'坐标不参与', r'绕过几何输入'],
         families_from='hold-2026-11-11-thin-paper', examples=['MNP008']),
    dict(id='E3', zh='结论超出几何证据或定义不一致', en='Conclusion beyond the geometric evidence',
         definition='答案推出的结论超过所给几何能支持的范围，或题干与输入对所求量的定义不一致。',
         stage='审核', introduced='题目设计', nature='item_design', bucket='session',
         detection=['2026-09-22 专项筛查（逐题读题面、输入与答案）'],
         handling=['仅标记'], handling_note='在库标为“待修订/待重构”，不计入当前题数。',
         rework=[r'专项筛查'], examples=[]),
    dict(id='E4', zh='旧题规格不全', en='Legacy item under-specified',
         definition='旧版数值实例没有写明学科考点、原子身份或推理尺度，旧检查结果不能等同于新版通过。',
         stage='审核', introduced='早期逐题出题', nature='item_design', bucket='session',
         detection=['新版规格上线后的旧题复查'],
         handling=['仅标记'],
         rework=[r'旧版数值实例未按新版要求'], catalog_archived=[r'缺少明确考点'], examples=[]),
    # --- 测试：全库机器审计 -----------------------------------------------------------------------------------------
    dict(id='T1', zh='捷径可答（不看题就能高于随机）', en='Answerable by a content-free shortcut',
         definition='只看选项就能高于四选一下限：选最长的选项、选数值第二小的、永远选 B 等。',
         stage='测试', introduced='选项构造与排序', nature='item_design', bucket='auto',
         detection=['review_system/audit.py 捷径审计（审计码 S1/S2，tests/test_audit）'],
         handling=['改规则'],
         handling_note='改为按批次目标位置钉答案、其余选项按 sha256 排序（于是产生 G1 的剪枝）；审计快照 988 道时“数值升序”方案仍有 487 道。',
         audit_shortcuts=True, examples=[]),
    dict(id='T2', zh='干扰项溯源或多样性不足', en='Distractor provenance or diversity gap',
         definition='选项没有 rule 字段说明错因（审计码 D2），或两个干扰项是同一种错误方法（审计码 D3），可答性不受影响但考察面变窄。',
         stage='测试', introduced='选项构造', nature='item_design', bucket='auto',
         detection=['review_system/audit.py 的审计码 D2、D3'], handling=['仅标记'],
         audit_codes=['D2', 'D3'], examples=[]),
]

# Archived catalog records that are not error retirements (version replacement, early pipeline tests).
CATALOG_NOT_ERRORS = [
    (r'早期几何计算流程测试', '早期几何计算流程测试记录'),
    (r'与桥连氧键角模板重叠', '与已有模板重叠的历史测试记录'),
    (r'已有新版改写', '被题型族新版本取代（supersede），旧记录保留追溯'),
]


def rel(path):
    return path.relative_to(ROOT).as_posix() if path.is_absolute() and ROOT in path.parents else str(path).replace('\\', '/')


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def count(value, source, note=None):
    out = OrderedDict([('value', value), ('source', source)])
    if note:
        out['note'] = note
    return out


def uncounted(reason):
    return OrderedDict([('value', None), ('status', '未统计'), ('reason', reason)])


def classify_withdrawn(reason):
    low = reason.lower()
    if 'duplicate' in low:
        return 'duplicate'
    if low.startswith('surface model') or low.startswith('atoms missing'):
        return 'non_bulk'
    return 'theoretical'


def classify_prune(reason, withdrawn_by_reason, withdrawn_by_cod):
    """Return the category id of one pruned-instance reason, or None."""
    m = re.search(r'references withdrawn structure\(s\) COD ([\d, ]+)', reason)
    if m:  # a design question whose candidate list uses a withdrawn crystal: same root cause as that crystal
        kind = withdrawn_by_cod[m.group(1).split(',')[0].strip()]
        return {'theoretical': 'S1', 'non_bulk': 'S2', 'duplicate': 'S3'}[kind]
    if reason in withdrawn_by_reason:
        return {'theoretical': 'S1', 'non_bulk': 'S2', 'duplicate': 'S3'}[withdrawn_by_reason[reason]]
    for cat in CATEGORIES:
        for pattern in cat.get('prune', []):
            if re.search(pattern, reason):
                return cat['id']
    return None


def first_match(text, patterns):
    return any(re.search(p, text or '') for p in patterns)


def collect_prunes():
    pruned = load(PRUNED)
    withdrawn = load(WITHDRAWN)
    admission = load(ADMISSION)
    by_reason, by_cod = {}, {}
    for entry in withdrawn['crystals']:
        kind = classify_withdrawn(entry['reason'])
        by_reason[entry['reason']] = kind
        by_cod[entry['cod']] = kind
    for entry in withdrawn['structures']:
        by_reason[entry['reason']] = classify_withdrawn(entry['reason'])
    retired = {r['instance']: r['catalog_id'] for r in admission['retire_family']}
    rows, unclassified = [], []
    for batch, data in pruned['batches'].items():
        for instance, reason in data['ids'].items():
            cat = classify_prune(reason, by_reason, by_cod)
            row = dict(category=cat, batch=batch, instance=instance, reason=reason, catalog_id=retired.get(instance))
            (rows if cat else unclassified).append(row)
    missing = sorted(set(retired) - {r['instance'] for r in rows})
    return rows, unclassified, retired, missing, withdrawn, pruned


def collect_catalog(retired_ids):
    catalog = load(CATALOG)
    archived, rework, not_errors, unclassified = [], [], Counter(), []
    for q in catalog['questions']:
        if q['lifecycle'] == 'archived' and q['id'] not in retired_ids:
            reason = q.get('lifecycleReason') or ''
            cat = None
            for c in CATEGORIES:  # error-specific phrases first, generic "格式检查" last
                if c['id'] != 'E1' and first_match(reason, c.get('catalog_archived', [])):
                    cat = c['id']
                    break
            if cat is None and first_match(reason, CATEGORIES_BY_ID['E1']['catalog_archived']):
                cat = 'E1'
            if cat is None:
                for pattern, label in CATALOG_NOT_ERRORS:
                    if re.search(pattern, reason):
                        not_errors[label] += 1
                        break
                else:
                    unclassified.append(dict(id=q['id'], reason=reason))
                continue
            archived.append(dict(category=cat, id=q['id'], family=q.get('family'), reason=reason))
        elif q['lifecycle'] == 'rework':
            reason = q.get('lifecycleReason') or ''
            for c in CATEGORIES:
                if first_match(reason, c.get('rework', [])):
                    rework.append(dict(category=c['id'], id=q['id'], family=q.get('family'), reason=reason))
                    break
            else:
                unclassified.append(dict(id=q['id'], reason=reason))
    return catalog, archived, rework, not_errors, unclassified


def collect_reviews(review_root):
    """Every review verdict in the local review packets; None when the folder is not on this machine."""
    if not review_root.is_dir():
        return None
    verdicts = []
    for pattern in REVIEW_GLOBS:
        for packet in sorted(review_root.glob(pattern)):
            for fname, vendor in VENDOR_FILES.items():
                f = packet / fname
                if not f.is_file():
                    continue
                data = json.loads(f.read_text(encoding='utf-8'))
                flags = [(q, a.get('reason', '')) for q, a in data.get('answers', {}).items()
                         if a.get('verdict') != 'pass']
                key = packet.relative_to(review_root).as_posix()
                verdicts.append(dict(packet=key, family=re.sub(r'-L[12](-v\d+)?$', '', packet.name),
                                     level=data.get('level'), vendor=vendor, file=fname,
                                     decision=data.get('decision'), flags=flags))
    log = review_root / 'codex-review-log.md'
    log_lines = log.read_text(encoding='utf-8').splitlines() if log.is_file() else []
    log_counts = Counter(m.group(1) for line in log_lines for m in [re.search(r'\| (approved|revise) \|', line)] if m)
    return dict(verdicts=verdicts, log_counts=dict(log_counts))


def capacity_probe_mismatches():
    """S8 capacity probe: the only record of the 15 generator/checker disagreements is the PROJECT_STATUS prose."""
    text = (ROOT / STATUS).read_text(encoding='utf-8')
    m = re.search(r'容量探针 (s8-enum-v\d+) 检查器 (\d+)/(\d+)，(\d+) 处不一致，(\d+) 处在 2ZTD', text)
    if not m:
        return None
    return dict(run=m.group(1), passed=int(m.group(2)), checked=int(m.group(3)), mismatches=int(m.group(4)),
                in_2ztd=int(m.group(5)))


CATEGORIES_BY_ID = {c['id']: c for c in CATEGORIES}


def build(review_root, previous=None):
    rows, prune_unclassified, retired, retired_missing, withdrawn, pruned = collect_prunes()
    retired_ids = set(retired.values())
    catalog, archived, rework, not_errors, catalog_unclassified = collect_catalog(retired_ids)
    reviews = collect_reviews(review_root)
    audit = load(AUDIT)
    probe = capacity_probe_mismatches()
    admission = load(ADMISSION)
    prev_cats = {c['id']: c for c in (previous or {}).get('categories', [])}

    findings_by_code = {}
    for f in audit['findings']:
        findings_by_code.setdefault(f['code'], []).append(f)

    out_cats = []
    for cat in CATEGORIES:
        cid = cat['id']
        mine = [r for r in rows if r['category'] == cid]
        blocked = [r for r in mine if not r['catalog_id']]
        retired_rows = [r for r in mine if r['catalog_id']]
        arch = [r for r in archived if r['category'] == cid]
        rew = [r for r in rework if r['category'] == cid]
        counts = OrderedDict()
        sources = []

        # instances blocked before admission
        if cat.get('prune') or cid in ('S1', 'S2', 'S3'):
            counts['instances_blocked'] = count(
                len(blocked), PRUNED + ' → batches.*.ids（原因归入本类，且实例不在 ' + ADMISSION + ' → retire_family[].instance）')
            sources.append(PRUNED)
        else:
            counts['instances_blocked'] = uncounted('本类不在剪枝表里留记录（发现于审核、审计或代码检查，不是逐实例剪除）')

        # questions retired after admission
        n_ret = len(retired_rows) + len(arch)
        if retired_rows or arch or cat.get('prune') or cat.get('catalog_archived') or cid in ('S1', 'S2', 'S3'):
            parts = []
            if cat.get('prune') or retired_rows or cid in ('S1', 'S2', 'S3'):
                parts.append(ADMISSION + ' → retire_family[]（实例在剪枝表中归入本类）')
                sources.append(ADMISSION)
            if cat.get('catalog_archived'):
                parts.append(CATALOG + ' → questions[lifecycle=archived].lifecycleReason（不在 retire_family 的旧题，按原因归类）')
                sources.append(CATALOG)
            counts['questions_retired'] = count(n_ret, '；'.join(parts))
            # retire_family entries were found the way this category says; legacy catalog retirements all came
            # from the 2026-10-13 format check (a session audit), whatever their category
            counts['questions_retired']['breakdown'] = OrderedDict([('retire_family', len(retired_rows)),
                                                                    ('legacy_archived', len(arch))])
        else:
            counts['questions_retired'] = uncounted('本类发现时没有题因此下线，或下线记录不按本类区分')

        # questions still in the bank but flagged
        if cat.get('rework'):
            counts['questions_flagged'] = count(len(rew), CATALOG + ' → questions[lifecycle=rework].lifecycleReason')
            sources.append(CATALOG)
        elif cat.get('audit_codes'):
            ids = {f['id'] for code in cat['audit_codes'] for f in findings_by_code.get(code, [])}
            per = {code: len(findings_by_code.get(code, [])) for code in cat['audit_codes']}
            counts['questions_flagged'] = count(
                len(ids), AUDIT + ' → findings[code∈%s].id（去重）；审计快照 %s，%d 道题' % (
                    '/'.join(cat['audit_codes']), audit['bank_run'], audit['questions']),
                '分项：' + '，'.join('%s %d' % kv for kv in per.items()))
            sources.append(AUDIT)
        elif cat.get('audit_shortcuts'):
            asc = audit['orderings']['numeric ascending (label = rank)']
            counts['questions_flagged'] = count(
                asc['n'], AUDIT + ' → orderings["numeric ascending (label = rank)"].n（答案位置偏斜方案下的题数）',
                '卡方 %.2f（3 自由度 95%% 临界 7.81）；高于随机的捷径规则 %d 条（shortcut_leaks 中 score > 0.25），族内泄漏 %d 条（family_leaks）' % (
                    asc['chi_square'], sum(1 for s in audit['shortcut_leaks'] if s['score'] > 0.25),
                    len(audit['family_leaks'])))
            sources.append(AUDIT)

        # structures
        if cat.get('withdrawn'):
            n = sum(1 for e in withdrawn['crystals'] if classify_withdrawn(e['reason']) == cat['withdrawn'])
            n += sum(1 for e in withdrawn['structures'] if classify_withdrawn(e['reason']) == cat['withdrawn'])
            counts['structures'] = count(n, WITHDRAWN + ' → crystals[] + structures[]（reason 归入本类）')
            sources.append(WITHDRAWN)
        elif cid == 'S4':
            counts['structures'] = count(len(withdrawn['structures']),
                                         WITHDRAWN + ' → structures[]（撤下表里的 PDB 条目，即该缺陷会漏过的结构）')
            sources.append(WITHDRAWN)
        else:
            counts['structures'] = uncounted('剪枝表与下线表按实例/题号记录，未逐条映射到结构编号')

        # families (policy holds)
        if cat.get('families_from'):
            batch = pruned['batches'][cat['families_from']]
            counts['families'] = count(len(batch['families']), PRUNED + ' → batches["%s"].families' % cat['families_from'])

        # S8 capacity probe disagreements
        if cid == 'C1':
            if probe:
                counts['probe_mismatches'] = count(
                    probe['mismatches'], STATUS + ' → 「S8 跑完（continuation 6）」段第 4 条：容量探针 %s 检查器 %d/%d' % (
                        probe['run'], probe['passed'], probe['checked']),
                    '其中 %d 处在 2ZTD；只在探针抽样里，未入库' % probe['in_2ztd'])
                sources.append(STATUS)
            else:
                counts['probe_mismatches'] = uncounted('PROJECT_STATUS.md 里找不到容量探针的原句')

        # cross-vendor review verdicts
        review_verdicts, review_examples = [], []
        if cat.get('review'):
            if reviews is not None:
                review_verdicts = [v for v in reviews['verdicts'] if v['packet'] in cat['review'] and v['decision'] == 'revise']
                by_vendor = Counter(v['vendor'] for v in review_verdicts)
                counts['review_revise_verdicts'] = count(
                    len(review_verdicts),
                    'D:/GeoBench-review/{%s}/{review-kin.json,review-gpt-6.1-sol.json} → decision="revise"' % ','.join(cat['review']),
                    '按厂商：' + '，'.join('%s %d' % kv for kv in sorted(by_vendor.items())) + '；涉及 %d 个族' % len(
                        {v['family'] for v in review_verdicts}))
                counts['review_packets'] = count(len({v['packet'] for v in review_verdicts}),
                                                 '同上，按审核包目录去重')
            elif cid in prev_cats:
                for key in ('review_revise_verdicts', 'review_packets'):
                    carried = OrderedDict(prev_cats[cid]['counts'][key])
                    carried['note'] = (carried.get('note', '') + '；' if carried.get('note') else '') + \
                        '审核目录不在本机，沿用上一次生成的数字'
                    counts[key] = carried
            else:
                counts['review_revise_verdicts'] = uncounted('审核目录 D:/GeoBench-review 不在本机，且没有上一次的输出可沿用')

        # examples
        examples = []
        wanted = cat.get('examples', [])
        pool = []
        for r in mine:
            pool.append(dict(id=r['catalog_id'] or r['instance'], instance=r['instance'], catalog_id=r['catalog_id'],
                             note=r['reason'], source=PRUNED + ' → batches["%s"].ids' % r['batch']))
        for r in arch:
            pool.append(dict(id=r['id'], catalog_id=r['id'], note=r['reason'],
                             source=CATALOG + ' → questions[id=%s].lifecycleReason' % r['id']))
        for r in rew:
            pool.append(dict(id=r['id'], catalog_id=r['id'], note=r['reason'],
                             source=CATALOG + ' → questions[id=%s].lifecycleReason' % r['id']))
        for code in cat.get('audit_codes', []):
            for f in findings_by_code.get(code, [])[:3]:
                pool.append(dict(id=f['id'], catalog_id=f['id'], instance=f.get('instance'),
                                 note='%s：%s' % (code, f['detail']), source=AUDIT + ' → findings[code=%s]' % code))
        if cat.get('audit_shortcuts'):
            for s in audit['family_leaks'][:2]:
                pool.append(dict(id=s['family'], note='族 %s：捷径「%s」命中 %d/%d' % (
                    s['family'], s['shortcut'], s['hits'], s['decided']), source=AUDIT + ' → family_leaks'))
        if cat.get('withdrawn') or cid == 'S4':
            for e in withdrawn['crystals'] + withdrawn['structures']:
                key = e.get('cod') or e.get('pdb')
                if cid == 'S4' and 'pdb' not in e:
                    continue
                if cid == 'S4' or classify_withdrawn(e['reason']) == cat['withdrawn']:
                    # a bare repo path reads as a docs/-relative link to tests/test_docs_links; name the record like the other sources
                    field = 'crystals[cod=%s]' % key if 'cod' in e else 'structures[pdb=%s]' % key
                    pool.append(dict(id=key, note=e['reason'], source=WITHDRAWN + ' → ' + field))
        for v in review_verdicts:
            text = '；'.join('%s：%s' % (q, r) for q, r in v['flags'][:1])
            pool.append(dict(id=v['packet'], note='%s %s revise。%s' % (v['vendor'], v['level'], text),
                             source='D:/GeoBench-review/%s/%s' % (v['packet'], v['file'])))
        if not pool and cid in prev_cats:
            pool = prev_cats[cid].get('examples', [])
        for w in wanted:
            hit = next((p for p in pool if w in (p.get('id'), p.get('instance'), p.get('catalog_id'))), None)
            if hit and hit not in examples:
                examples.append(hit)
        for p in pool:
            if len(examples) >= 2:
                break
            if p not in examples:
                examples.append(p)
        for e in examples:
            if len(e.get('note', '')) > 260:
                e['note'] = e['note'][:257] + '…'

        out_cats.append(OrderedDict([
            ('id', cid), ('name_zh', cat['zh']), ('name_en', cat['en']), ('definition', cat['definition']),
            ('stage', cat['stage']), ('introduced_in', cat['introduced']),
            ('nature', cat['nature']), ('nature_zh', NATURES[cat['nature']]),
            ('caught_by', cat['bucket']), ('caught_by_zh', BUCKETS[cat['bucket']]),
            ('detection', cat['detection']), ('handling', cat['handling']),
            ('handling_note', cat.get('handling_note', '')),
            ('counts', counts), ('examples', [OrderedDict((k, e[k]) for k in ('id', 'instance', 'catalog_id', 'note', 'source')
                                                           if e.get(k)) for e in examples]),
            ('sources', sorted(set(sources))),
        ]))

    def total(bucket, key):
        if key == 'questions_retired':
            n = 0
            for c in out_cats:
                b = (c['counts'].get(key) or {}).get('breakdown') or {}
                if bucket in (None, c['caught_by']):
                    n += b.get('retire_family', 0)
                if bucket in (None, 'session'):
                    n += b.get('legacy_archived', 0)
            return n
        return sum((c['counts'].get(key) or {}).get('value') or 0 for c in out_cats if bucket in (None, c['caught_by']))

    summary = OrderedDict()
    for b, label in BUCKETS.items():
        summary[b] = OrderedDict([
            ('label', label),
            ('categories', [c['id'] for c in out_cats if c['caught_by'] == b]),
            ('instances_blocked', total(b, 'instances_blocked')),
            ('questions_retired', total(b, 'questions_retired')),
            ('questions_flagged', total(b, 'questions_flagged')),
            ('review_revise_verdicts', total(b, 'review_revise_verdicts')),
        ])
    summary['all'] = OrderedDict([
        ('instances_blocked', total(None, 'instances_blocked')),
        ('questions_retired', total(None, 'questions_retired')),
        ('questions_flagged', total(None, 'questions_flagged')),
        ('review_revise_verdicts', total(None, 'review_revise_verdicts')),
    ])

    review_overview = None
    if reviews is not None:
        v = reviews['verdicts']
        review_overview = OrderedDict([
            ('verdicts', len(v)), ('packets', len({x['packet'] for x in v})), ('families', len({x['family'] for x in v})),
            ('by_vendor', OrderedDict(sorted(Counter('%s %s' % (x['vendor'], x['decision']) for x in v).items()))),
            ('codex_log_lines', reviews['log_counts']),
            ('source', 'D:/GeoBench-review/{%s}/review-*.json → decision；D:/GeoBench-review/codex-review-log.md' % ','.join(REVIEW_GLOBS)),
        ])
    elif previous and previous.get('review_overview'):
        review_overview = OrderedDict(previous['review_overview'])
        review_overview['note'] = '审核目录不在本机，沿用上一次生成的数字'

    archived_total = sum(1 for q in catalog['questions'] if q['lifecycle'] == 'archived')
    reconciliation = OrderedDict([
        ('pruned_entries', OrderedDict([
            ('total', len(rows) + len(prune_unclassified)), ('classified', len(rows)),
            ('unclassified', len(prune_unclassified)),
            ('source', PRUNED + ' → batches.*.ids（全部批次的全部实例）')])),
        ('catalog_archived', OrderedDict([
            ('total', archived_total),
            ('retire_family', len(retired_ids)),
            ('legacy_error_retirements', len(archived)),
            ('not_errors', OrderedDict(not_errors)),
            ('unclassified', len([u for u in catalog_unclassified if u['id'] not in {r['id'] for r in rework}])),
            ('source', CATALOG + ' → questions[lifecycle=archived]；' + ADMISSION + ' → retire_family[]、retire[]')])),
        ('catalog_rework', OrderedDict([
            ('total', sum(1 for q in catalog['questions'] if q['lifecycle'] == 'rework')), ('classified', len(rework)),
            ('source', CATALOG + ' → questions[lifecycle=rework]')])),
        ('retire_family_not_in_pruned', retired_missing),
        ('legacy_retire_entries', len(admission['retire'])),
    ])

    recheck = review_root / 'mirror-v3/recheck-published-forward-families.json'
    if recheck.is_file():
        rc = json.loads(recheck.read_text(encoding='utf-8'))
        recheck_note = ('唯一的回查记录：镜像 L2 v3 修改正向检查器后，用新检查器重查了 %s 的 %d 道已发布题，失败 %d 道'
                        '（D:/GeoBench-review/mirror-v3/recheck-published-forward-families.json → checked、failed）；其他族没有同类记录' % (
                            '、'.join(k.rsplit(' ', 1)[0] for k in rc['by_family']), rc['checked'], len(rc['failed'])))
    else:
        recheck_note = '其他族没有回查记录'
    not_counted = [
        OrderedDict([('what', '2026-11-03 之前逐题流程（Builder v0.x）里被否掉、从未入库的题'),
                     ('why', '旧流程没有剪枝表，templates/pruned-instances.json 从 probe-2026-11-03 才开始记')]),
        OrderedDict([('what', '各类错误涉及的结构数（S1–S4 以外）'),
                     ('why', '剪枝表与 retire_family 按实例和题号记录，没有结构字段；从实例号前缀反推结构不可靠（FA- 开头的实例号不含结构）')]),
        OrderedDict([('what', '跨厂商审核（R1–R5）发现的缺口影响了多少道已入库题'),
                     ('why', '审核找的是检查器或题面模板的缺口，修复后没有逐题回溯记录“修复前会放过哪几道”。' + recheck_note)]),
        OrderedDict([('what', '近似重复（A1）在 S10 新候选里的“对数”'),
                     ('why', '剪枝表只记被剪的 15 条实例；PROJECT_STATUS 写有 18 对，但对的清单在本机 runs/s10-u1-prune-plan.json，不在仓库')]),
        OrderedDict([('what', 'Codex 镜像四族 L2 v3 的结论'),
                     ('why', '截至生成时 codex-review-log.md 最后一行是 v2，v3 包还没有结论')]),
        OrderedDict([('what', '机器审计（T1、T2，以及 A3 的审计码 L2/L4）在当前 2091 道题上的数字'),
                     ('why', 'reviews/audit-latest.json 是 2026-11-05 family-pilot-v55（988 道）的快照，之后没有重跑审计')]),
    ]

    inputs = OrderedDict()
    for name in (PRUNED, WITHDRAWN, ADMISSION, CATALOG, AUDIT, STATUS):
        inputs[name] = sha(ROOT / name)
    inputs['D:/GeoBench-review'] = 'present' if reviews is not None else 'missing (review counts carried over)'

    return OrderedDict([
        ('kind', 'geobench_error_taxonomy'),
        ('version', '1.0.0'),
        ('generated_by', 'tools/error_taxonomy.py'),
        ('note', '每个错误类型的数字都写明出处（文件 → 字段 → 筛选条件）；数不出来的写“未统计”和原因，不估算。'
                 'instances_blocked = 生成时被自动挡住、从未入库；questions_retired = 入库后才发现、事后下线；'
                 'questions_flagged = 被审计或筛查标出、尚未或无需下线的题（不同类型之间可能重叠，汇总里是题次）。'
                 'summary 按记录的发现方式分桶：retire_family 的下线随类型的 caught_by，catalog 里旧题的归档（2026-10-13 格式检查）一律记入 session。'),
        ('inputs', inputs),
        ('stages', STAGES), ('buckets', BUCKETS), ('natures', NATURES), ('handling_vocabulary', HANDLING),
        ('categories', out_cats),
        ('summary', summary),
        ('review_overview', review_overview),
        ('reconciliation', reconciliation),
        ('not_counted', not_counted),
        ('unclassified', OrderedDict([('pruned', prune_unclassified), ('catalog', catalog_unclassified)])),
    ])


# ---------------------------------------------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------------------------------------------
def fmt(c):
    if c is None:
        return '—'
    return '未统计' if c.get('value') is None else str(c['value'])


def amount(cat):
    k = cat['counts']
    parts = []
    for key, label in (('instances_blocked', '剪 %s 实例'), ('questions_retired', '下线 %s 题'),
                       ('questions_flagged', '标记 %s 题'), ('structures', '%s 结构'), ('families', '%s 族'),
                       ('probe_mismatches', '探针不一致 %s 处'), ('review_revise_verdicts', 'revise %s 次')):
        v = (k.get(key) or {}).get('value')
        if v:
            parts.append(label % v)
    return '；'.join(parts) or '0'


def render_md(data):
    cats = data['categories']
    s = data['summary']
    lines = ['# 出题过程中的常见错误类型', '',
             '> 由 `tools/error_taxonomy.py` 生成，数据在 `docs/data/error-types.json`。重跑：`python -I tools/error_taxonomy.py`。'
             '手改本文件会被下次重跑覆盖。', '',
             '本文件汇总 GeoBench 出题流程（族生成器 → 独立检查器 → 剪枝 → 选题 → 入库 → 跨厂商审核 → 全量测试与交接闸门）'
             '里发现过的错误，按被挡住的阶段分组。每个数字都能追到文件和字段（见 JSON 的 `source`）；数不出来的写「未统计」。', '',
             '口径：**剪** = 生成时被自动挡住、从未入库（`templates/pruned-instances.json`）；'
             '**下线** = 入库后才发现、事后下线（`templates/admission-map.json` 的 `retire_family`，以及 catalog 里旧题的归档原因）；'
             '**标记** = 被审计或筛查标出、尚未或无需下线；**revise** = 跨厂商审核包里一家给出的 revise 结论。', '',
             '## 总结', '',
             '| 由谁挡住 | 类型数 | 生成时剪除（实例） | 入库后下线（题） | 标记（题次，可重叠） | 审核 revise（次） |',
             '|---|---:|---:|---:|---:|---:|']
    for b, label in data['buckets'].items():
        x = s[b]
        lines.append('| %s | %d | %d | %d | %d | %d |' % (label, len(x['categories']), x['instances_blocked'],
                                                         x['questions_retired'], x['questions_flagged'],
                                                         x['review_revise_verdicts']))
    a = s['all']
    lines += ['| **合计** | %d | %d | %d | %d | %d |' % (len(cats), a['instances_blocked'], a['questions_retired'],
                                                         a['questions_flagged'], a['review_revise_verdicts']), '']
    lines += ['## 总表（按阶段）', '',
              '| 阶段 | 编号 | 类型 | 数量 | 怎么发现 | 怎么处理 | 由谁挡住 |', '|---|---|---|---|---|---|---|']
    bucket_short = {'auto': '自动', 'cross_vendor': '跨厂商审核', 'session': '会话/人工', 'policy': '规则变更'}
    for stage in data['stages']:
        for c in [c for c in cats if c['stage'] == stage]:
            lines.append('| %s | %s | %s | %s | %s | %s | %s |' % (
                stage, c['id'], c['name_zh'], amount(c), c['detection'][0], '、'.join(c['handling']),
                bucket_short[c['caught_by']]))
    lines.append('')
    for stage in data['stages']:
        group = [c for c in cats if c['stage'] == stage]
        if not group:
            continue
        lines += ['## %s' % stage, '']
        for c in group:
            lines += ['### %s %s（%s）' % (c['id'], c['name_zh'], c['name_en']), '', c['definition'], '',
                      '- **性质**：%s；**来源**：%s；**由谁挡住**：%s' % (c['nature_zh'], c['introduced_in'], c['caught_by_zh']),
                      '- **怎么发现**：' + '；'.join(c['detection']),
                      '- **怎么处理**：' + '、'.join(c['handling']) + ('。' + c['handling_note'] if c['handling_note'] else ''),
                      '- **数量**：', '']
            lines += ['  | 计数 | 数 | 出处 |', '  |---|---:|---|']
            names = {'instances_blocked': '生成时剪除（实例）', 'questions_retired': '入库后下线（题）',
                     'questions_flagged': '标记（题）', 'structures': '结构', 'families': '整族',
                     'probe_mismatches': '探针不一致（处）', 'review_revise_verdicts': '审核 revise（次）',
                     'review_packets': '涉及审核包'}
            for key, cnt in c['counts'].items():
                where = cnt.get('source') or ('未统计：' + cnt.get('reason', ''))
                if cnt.get('note'):
                    where += '（' + cnt['note'] + '）'
                lines.append('  | %s | %s | %s |' % (names.get(key, key), fmt(cnt), where.replace('|', '/')))
            lines.append('')
            if c['examples']:
                lines.append('- **例子**：')
                for e in c['examples']:
                    label = e['id'] + (' / ' + e['instance'] if e.get('instance') and e['instance'] != e['id'] else '')
                    lines.append('  - `%s`：%s（%s）' % (label, e['note'].replace('|', '/'), e['source']))
                lines.append('')

    lines += ['## 未统计的数及原因', '', '| 什么 | 为什么没数 |', '|---|---|']
    for n in data['not_counted']:
        lines.append('| %s | %s |' % (n['what'], n['why']))
    lines.append('')
    r = data['reconciliation']
    lines += ['## 对账', '',
              '- 剪枝表全部 %d 条实例记录，归类 %d 条，未归类 %d 条。' % (
                  r['pruned_entries']['total'], r['pruned_entries']['classified'], r['pruned_entries']['unclassified']),
              '- catalog 归档 %d 题 = retire_family %d + 旧题按错误归档 %d + 非错误归档 %s；未归类 %d。' % (
                  r['catalog_archived']['total'], r['catalog_archived']['retire_family'],
                  r['catalog_archived']['legacy_error_retirements'],
                  '、'.join('%s %d' % kv for kv in r['catalog_archived']['not_errors'].items()),
                  r['catalog_archived']['unclassified']),
              '- catalog 待修订/待重构 %d 题，归类 %d 题。' % (r['catalog_rework']['total'], r['catalog_rework']['classified'])]
    ro = data.get('review_overview')
    if ro:
        lines.append('- 跨厂商审核：%d 份结论、%d 个审核包、%d 个族；%s。Codex 审核日志行：%s。' % (
            ro['verdicts'], ro['packets'], ro['families'],
            '，'.join('%s %d' % kv for kv in ro['by_vendor'].items()),
            '，'.join('%s %d' % kv for kv in sorted(ro['codex_log_lines'].items()))))
    lines.append('')
    lines += paper_section(data)
    return '\n'.join(lines) + '\n'


def paper_section(data):
    s, cats = data['summary'], data['categories']
    by = {c['id']: c for c in cats}
    auto, cv, se, po = s['auto'], s['cross_vendor'], s['session'], s['policy']
    blocked_all, retired_all = s['all']['instances_blocked'], s['all']['questions_retired']
    pruned_total = data['reconciliation']['pruned_entries']['total']

    def v(cid, key):
        return ((by[cid]['counts'].get(key) or {}).get('value')) or 0

    def rf(cid):
        return ((by[cid]['counts'].get('questions_retired') or {}).get('breakdown') or {}).get('retire_family', 0)

    def ids(b):
        return '、'.join(c['id'] for c in cats if c['caught_by'] == b)

    auto_retired = [c['id'] for c in cats if c['caught_by'] == 'auto' and rf(c['id'])]
    ro = data.get('review_overview') or {}
    revise = [(k[:-len(' revise')], n) for k, n in ro.get('by_vendor', {}).items() if k.endswith(' revise')]
    pct = lambda a, b: 100.0 * a / b if b else 0.0
    return [
        '## 对论文的意义', '',
        '| 由谁挡住 | 类型 | 生成时剪除（实例） | 入库后下线（题） | 审核 revise（次） |', '|---|---|---:|---:|---:|',
        '| 自动流程 | %s | %d | %d | — |' % (ids('auto'), auto['instances_blocked'], auto['questions_retired']),
        '| 跨厂商审核 | %s | %d | %d | %d |' % (ids('cross_vendor'), cv['instances_blocked'], cv['questions_retired'],
                                          cv['review_revise_verdicts']),
        '| 会话或人工检查 | %s | %d | %d | — |' % (ids('session'), se['instances_blocked'], se['questions_retired']),
        '| 规则变更 | %s | %d | %d | — |' % (ids('policy'), po['instances_blocked'], po['questions_retired']),
        '| 合计 | | %d | %d | %d |' % (blocked_all, retired_all, s['all']['review_revise_verdicts']),
        '',
        '1. **入库前挡住的远多于入库后发现的。** 剪枝表记录的 %d 条实例里，%d 条在生成时就被挡下、从未入库（%.1f%%），'
        '其中 %d 条由自动流程（族生成器的前提检查、独立检查器、入库前闸门）挡下。最大的一类 G1「目标答案位置不可达」%d 条'
        '（占剪除的 %.1f%%）是为消除位置捷径（T1）而钉定答案位置的代价，不是题目错误；论文里应和真正的错误分开报。' % (
            pruned_total, blocked_all, pct(blocked_all, pruned_total), auto['instances_blocked'], v('G1', 'instances_blocked'),
            pct(v('G1', 'instances_blocked'), blocked_all)),
        '2. **入库后才发现、事后下线的共 %d 题**：自动流程 %d 题、跨厂商审核 %d 题、会话或人工检查 %d 题、规则变更 %d 题。'
        '自动流程事后下线的是 %s——这些在当批的生成与检查里没拦住，是合入后的全量测试（答案位置、附件名、U1 近似重复）'
        '或修正后的生成器重跑才暴露的，应如实写成“事后发现”，而不是“生成时挡住”。' % (
            retired_all, auto['questions_retired'], cv['questions_retired'], se['questions_retired'], po['questions_retired'],
            '、'.join('%s（%d）' % (cid, rf(cid)) for cid in auto_retired)),
        '3. **跨厂商审核挡住的主要是“检查器自身的缺口”。** L1/L2 审核共 %d 次 revise（%s），分属 R1–R5：'
        '检查器漏复核规格前提、附件完整性校验不严、配对记录未核对、输入物理量未核验、名称泄露答案。'
        '这些缺口在正常数据上检查器照样通过，只有审核者构造反例（删行、复制行、篡改配对题号、Z 加倍）才暴露，'
        '所以自动测试替代不了它。Kimi 的结构审计另找出理论模型与重复登记（S1、S3），撤下 %d 个结构、下线 %d 题。' % (
            cv['review_revise_verdicts'], '，'.join('%s %d' % kv for kv in revise),
            v('S1', 'structures') + v('S3', 'structures'), v('S1', 'questions_retired') + v('S3', 'questions_retired')),
        '4. **两道防线互补。** G14「推理尺度缺失」%d 条，L1/L2 审核与族测试都没发现，是 S10 生成时的尺度检查挡住的；'
        '反过来 R1–R4 的检查器缺口，自动测试永远测不出。' % v('G14', 'instances_blocked'),
        '5. **规则变更要和错误分开报。** S5（论文参数模型，%d 个族、%d 题）与 E2 里的 thin_paper（%d 个族、0 题入库）是用户按'
        '“只从实测结构推理”和“否掉纯计算题”的原则整类退出，不是逐题质量问题。' % (
            v('S5', 'families'), v('S5', 'questions_retired'), v('E2', 'families')),
        '6. **跨厂商审核的总量**：%d 份结论（%d 个审核包、%d 个族）中 revise %d 份。revise 后按意见修改并出新版本包复审，'
        '两家都 approved 才写进 `reviews/L1`、`reviews/L2`；镜像四族 L2 的 v3 包截至生成时还没有 Codex 结论，'
        '对应族尚无 L2 审核记录。' % (
            ro.get('verdicts', 0), ro.get('packets', 0), ro.get('families', 0), sum(n for _, n in revise)),
    ]


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--review-root', default=str(REVIEW_ROOT))
    ap.add_argument('--check', action='store_true', help='exit 1 if the outputs are stale')
    args = ap.parse_args(argv)
    previous = json.loads(OUT_JSON.read_text(encoding='utf-8')) if OUT_JSON.exists() else None
    data = build(Path(args.review_root), previous)
    if data['unclassified']['pruned'] or data['unclassified']['catalog'] or data['reconciliation']['retire_family_not_in_pruned']:
        print('unclassified records:', json.dumps(data['unclassified'], ensure_ascii=False)[:2000], file=sys.stderr)
        print('retire_family not in pruned:', data['reconciliation']['retire_family_not_in_pruned'], file=sys.stderr)
        return 2
    js, md = dumps(data), render_md(data)
    if args.check:
        stale = [p for p, text in ((OUT_JSON, js), (OUT_MD, md))
                 if not p.exists() or p.read_text(encoding='utf-8') != text]
        for p in stale:
            print('stale:', rel(p), file=sys.stderr)
        return 1 if stale else 0
    OUT_JSON.write_text(js, encoding='utf-8', newline='\n')
    OUT_MD.write_text(md, encoding='utf-8', newline='\n')
    s = data['summary']['all']
    print('categories %d; blocked %d; retired %d; flagged %d; revise %d' % (
        len(data['categories']), s['instances_blocked'], s['questions_retired'], s['questions_flagged'],
        s['review_revise_verdicts']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
