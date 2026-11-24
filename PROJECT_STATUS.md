# 当前交接状态

## 第 13 次组会（2026-11-24；指挥会话 Claude Code，claude-opus-5-5）

- **结论**：
  - 原版（2295 道）保留，另开分支基于现有来源出难题，题量翻倍；
  - 出题依据改为跨模型错题分析，分三组：免费模型、带 harness 的系统、限制 harness 的一组；
  - 不看 token 用量；
  - MedChemBench 下次组会用作者视角做 slides。
- **当天已做**：DeepSeek v4.1 Flash 的评测结果已传到 HF 私有数据集 `_evaluation_results/2026-11-23-deepseek-v4.1-flash/`，题目没改。
- 详见 [HANDOFF_2026-11-24.md](HANDOFF_2026-11-24.md)。

## 首次真实模型评测（2026-11-23；指挥会话 Claude Code，claude-opus-5-5）

- **题库未变**：2295。导师侧 v3 已复核；替换题 46 道采用 v3、475 道保留原题；正式导入未做。
- **DeepSeek v4.1 Flash**：在 v3 学生包（2291 道）上跑完 2071 道。导师 Token Plan 本月额度用完，剩 220 道物理题等 12-02 续跑。
  - 严格分 87.0%，核心几何 87.3%，去掉截断后 95.1%；
  - 177 道截断（同位素设计 58 道全部截断）；
  - 22 / 46 个族 ≥ 97%。
- **结论**：题面给出判据的单步计算族已饱和；失分来自计算量，不是几何理解。难题集提议与 D1–D6 待 11-24 组会拍板，详见 [HANDOFF_2026-11-23.md](HANDOFF_2026-11-23.md)。

## S11：本批补题与收尾（2026-11-17；Codex，GPT-6.1 Sol，精确服务模型名 unknown）

- **当前状态**：S11 DONE；修复后的授权r2单次全量测试仅余原批准的答案位置基线失败；handoff②–⑤通过，①范围例外已逐路径解释，待指挥会话审查合入。基线 `1aebb75`，分支 s11；不做 Git 写操作、不下载、不操作共享审核树。
- **题库**：2091 → 2295，新增 204；旧题不退役，新题保持 `pending_human_audit`。最终运行 `s11-family-pilot-v05`。

| 领域 × 能力 | 本批前 | 本批后 |
|---|---:|---:|
| physics perception | 135 | 161 |
| physics inference | 187 | 193 |
| physics design | 171 | 182 |
| chemistry perception | 200 | 217 |
| chemistry inference | 159 | 167 |
| chemistry design | 138 | 189 |
| materials perception | 123 | 159 |
| materials inference | 162 | 172 |
| materials design | 198 | 202 |
| biology perception | 177 | 203 |
| biology inference | 209 | 209 |
| biology design | 232 | 241 |

- **像素 × 能力小格**：160 → 169 /243；三类能力都有题的像素 41 → 47 /81。选题日志是预测，以上为成题后的实际尺度。
- **新增按族**：assembly_extent +4；backbone_torsion +2；bond_rotation_design +50；cleavage_plane +1；coordination_shell +2；diffraction_design +1；disulfide_design +2；epitaxy_match +10；extent_choice_v2 +1；first_diffraction_peak +9；intercalation_choice +5；kinematic_extinction +5；network_dimensionality +21；polyhedral_linkage +52；polyhedron_angle +1；polymorph_comparison +7；salt_bridge +20；scattering_q_design +7；secondary_structure +2；stacking_sequence +2。
- **选题例外**：选中阶段空小格例外 47、薄像素例外 17；全部仍受来源与族×来源上限约束。详细名单及预测见 `templates/batch-selection-2026-11-17-s11.json`；最终结果按实际尺度检查。
- **结论配额**：{}。
- **有容量但不足10的像素**：P4 10-100：4题，容量估计3；C6 0.1-1：8题，容量估计49；M7 1-10：2题，容量估计2；M8 1-10：4题，容量估计1；B3 10-100：9题，容量估计19；B7 10-100：8题，容量估计18；B8 1-10：8题，容量估计2716；B9 10-100：6题，容量估计14。来源、族×来源、可达答案位置和唯一性仍约束新增；未填满如实保留，具体候选挡下原因见选题批次及本机日志。

**放回登记71条逐项结果**（62条推理尺度修复及9条Guinier；未选中与生成失败分别记录；BNP166未放回）：

| 实例 | 结果 |
|---|---|
| EN-6JOB-GUIN-05 | 选中后失败/剪除：[{'batch': 's11-prune-v01', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-6JOB-GUIN-09 | 选中后失败/剪除：[{'batch': 's11-prune-v01-stabilize', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-6JOB-GUIN-12 | 选中后失败/剪除：[{'batch': 's11-prune-v01-stabilize', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-7DQO-GUIN-05 | 选中后失败/剪除：[{'batch': 's11-prune-v01-stabilize', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-7DQO-GUIN-09 | 选中后失败/剪除：[{'batch': 's11-prune-v01', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-7DQO-GUIN-12 | 选中后失败/剪除：[{'batch': 's11-prune-v01', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-9BKX-GUIN-05 | 选中后失败/剪除：[{'batch': 's11-prune-v01', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-9BKX-GUIN-09 | 选中后失败/剪除：[{'batch': 's11-prune-v01', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-9BKX-GUIN-12 | 选中后失败/剪除：[{'batch': 's11-prune-v01-stabilize', 'reason': 'Target answer rank not reachable with plausible distractors'}] |
| EN-COD9012192-LINK-W-7 | 本轮未选中（规则/上限挡下） |
| EN-COD9009147-LINK-Mo-1 | 本轮未选中（规则/上限挡下） |
| EN-COD2310945-LINK-Mo-1 | 本轮未选中（规则/上限挡下） |
| EN-COD1011330-LINK-Sn-3 | 本轮未选中（规则/上限挡下） |
| EN-COD1537865-LINK-Ti-3 | 本轮未选中（规则/上限挡下） |
| EN-COD1010151-LINK-Cr-19 | 生成成功并入库 |
| EN-COD9012191-LINK-W-5 | 本轮未选中（规则/上限挡下） |
| EN-COD2310356-LINK-Mo-1 | 本轮未选中（规则/上限挡下） |
| EN-COD9016374-LINK-Sr-9 | 生成成功并入库 |
| EN-COD9007590-LINK-Sb-1 | 本轮未选中（规则/上限挡下） |
| EN-COD9011965-LINK-Bi-1 | 本轮未选中（规则/上限挡下） |
| EN-COD9008997-LINK-B-1 | 生成成功并入库 |
| EN-COD1539310-LINK-Nb-1 | 生成成功并入库 |
| EN-COD1011148-LINK-Cu-1 | 生成成功并入库 |
| EN-COD9007536-LINK-Fe-5 | 生成成功并入库 |
| EN-COD1526905-LINK-Ru-9 | 生成成功并入库 |
| EN-COD1010062-LINK-Pb-3 | 生成成功并入库 |
| EN-COD1526905-LINK-Sr-11 | 生成成功并入库 |
| EN-COD9012064-LINK-Bi-1 | 本轮未选中（规则/上限挡下） |
| EN-COD9016374-LINK-Fe-5 | 生成成功并入库 |
| EN-COD9000139-LINK-Fe-1 | 生成成功并入库 |
| EN-COD1530081-LINK-Mn-5 | 生成成功并入库 |
| EN-COD9013412-LINK-Zn-3 | 生成成功并入库 |
| EN-COD7234259-LINK-Ga-1 | 生成成功并入库 |
| EN-COD1507756-LINK-Ba-1 | 生成成功并入库 |
| EN-COD9004137-LINK-Ti-17 | 生成成功并入库 |
| EN-COD1507756-LINK-Ti-5 | 生成成功并入库 |
| EN-COD7108304-LINK-Si-49 | 生成成功并入库 |
| EN-COD4127358-LINK-Pb-17 | 生成成功并入库 |
| EN-COD4127358-LINK-Cs-1 | 生成成功并入库 |
| EN-COD4127359-LINK-Pb-17 | 生成成功并入库 |
| EN-COD2310687-LINK-Ti-17 | 生成成功并入库 |
| EN-COD9007060-LINK-Ca-1 | 生成成功并入库 |
| EN-COD2310687-LINK-Sr-13 | 生成成功并入库 |
| EN-COD4112882-LINK-Si-49 | 生成成功并入库 |
| EN-COD1000053-LINK-Mg-1 | 生成成功并入库 |
| EN-COD5000035-LINK-Si-7 | 生成成功并入库 |
| EN-COD1508503-LINK-Al-1 | 生成成功并入库 |
| EN-COD1508503-LINK-La-7 | 生成成功并入库 |
| EN-COD1547350-LINK-Ca-7 | 生成成功并入库 |
| EN-COD9001578-LINK-Si-9 | 生成成功并入库 |
| EN-COD2100187-LINK-Ca-5 | 生成成功并入库 |
| EN-COD2300112-LINK-Zn-3 | 生成成功并入库 |
| EN-COD1544731-LINK-Si-5 | 生成成功并入库 |
| EN-COD9008789-LINK-Cs-2 | 生成成功并入库 |
| EN-COD9003985-LINK-Al-1 | 生成成功并入库 |
| EN-COD9001573-LINK-Mg-1 | 生成成功并入库 |
| EN-COD9000802-LINK-Si-33 | 生成成功并入库 |
| EN-COD1100043-LINK-Zn-5 | 生成成功并入库 |
| EN-COD9014501-LINK-Mg-5 | 生成成功并入库 |
| EN-COD1000022-LINK-Ti-17 | 生成成功并入库 |
| EN-COD7206075-LINK-Ti-9 | 生成成功并入库 |
| EN-COD9014501-LINK-Mg-1 | 生成成功并入库 |
| EN-COD1008755-LINK-Al-2 | 生成成功并入库 |
| EN-COD1540676-POLY-1544731-CN-Si | 生成成功并入库 |
| EN-COD1544731-POLY-4112882-CN-Si | 生成成功并入库 |
| EN-COD1547350-POLY-2100187-CN-Ca | 生成成功并入库 |
| EN-COD1544731-POLY-5000035-CN-Si | 生成成功并入库 |
| EN-COD9008564-POLY-9011577-CN-C | 生成成功并入库 |
| EN-COD1536825-POLY-7234259-CN-Ga | 生成成功并入库 |
| EN-COD1008755-POLY-9003985-CN-Al | 生成成功并入库 |
| EN-COD1200018-POLY-9008564-CN-C | 本轮未选中（规则/上限挡下） |

- **FDP位置修复（2026-11-19授权）**：v02原始139道；控制器尚未持久化的13道新增A/C剪枝另记s11-balance-v02-pending；新增授权7道B单列s11-balance-fdp。剪后A42/B22/C43/D12,n119,最大偏离17.75≤17.85；7道各晶体仍有同族题，像素/小格清空0。旧题不动，v02既有目标经官方pin工具固定后重新生成复核。全族逐个检查，基线两族偏位保留。详细实例和覆盖证据在本机runs/s11-balance-fdp-proof.json。
- **入库前闸门**：有意义像素失败0；U1近似重复0；附件名泄露0；全部族按 `max(4,0.15*n)` 逐个检查。assembly_extent仅允许新增A/C/D，capsid_architecture仅允许B/D；两族原偏位保留。全部新答案经代码与独立检查器复算；不冒称专家抽审或难度验证。
- **容量**：{"proposals": 103660, "sampled": 33587, "accepted": 27594, "checker_pass": 27594, "checker_checked": 27594, "estimated_admissible": 86077, "positions": {"A": 6694, "B": 6993, "C": 7306, "D": 6601}, "position_balance_ok": false}；PublishedCapacityTests已通过；测试仅按2026-11-18授权移除named_bond_distance过期例外，其他断言与容差不变。
- **handoff**：① 不通过（9 处）  改动都在白名单里; ② 通过  旧题逐字节不变  — s10-family-pilot-v04-pixel-subset → s11-family-pilot-v05：逐字节相同 7085 项，退役 0 项; ③ 通过  独立复核全过  — 2295 个实例，重新跑了 2295 个; ④ 通过  计数咬合  — 清单、运行、工作台、目录、入库表、容量文件、差距分析; ⑤ 通过  行尾没被翻  — 504 个改动的文件; ; 不能合并：9 处 FAIL。
- **structures**：{'INFO': 2}。
- **links**：links found 23774: internal 17749 (broken 0), fragment resolved by the page itself 7, external 6018。
- **qa**：{'ran': 2295, 'reproduced': 2295, 'failed': []}; folders 2295。
- **full-tests**：Ran 973 tests in 91 modules, wall 7368s; failures 1。
- **check_handoff五条**：① FAIL9/WARN0；② FAIL0/WARN0；③ FAIL0/WARN0；④ FAIL0/WARN0；⑤ FAIL0/WARN0。③ 2295 个实例，重新跑了 2295 个。基线为未改变的HEAD `1aebb75`；预期清单见本机 `runs/s11-expected-changes.json`，原报告保留。
- **许可缓存**：无inputs，49张未改动证据卡及原出版方声明按字节核对后复用历史缓存；本批只重算题库用量，不声称重读全文。16张待改写卡及原许可待决事项保留；无下载。
- **遗留与下一步**：两族基线答案位置偏位、B6是否收0.1–1nm、L3审核与评测pipeline另行处理；本批完成后停止扩题。任何新增失败见进度文件及原始日志；未提交、推送或发布。

- **许可审计数值**：来源37；clear 30、recheck 6；发布物 {'upstream_coordinates': 2253, 'our_text': 42}；合计2295。本次修复仅移除学生可见构象编号和rule关键词；原子坐标与素材原始哈希不变，生成器/检查器绑定变更如实留待复审，未伪造审核。授权修复重跑的完整原日志为s11-full-tests-par-r2.log。
- **本地界面复核**：安装版Chrome实际DOM检查通过：4个新族工作台、4选项/评分、附件HTTP200、目录筛选/重置及390px手机无横向溢出；截图已保存，未声称逐图人工视觉审核。本批已停止扩题，待指挥会话审查。


## S10：撤下不可信与重复结构、下线已知问题题并补题（2026-11-14 批次；Codex，GPT-6.1 Sol，精确服务模型名 unknown）

- **当前状态**：本批收尾已完成；单次16进程并行全量原记录含6个失败条目，5项已定向修复验证，剩余1项为用户确认保留的两族基线偏位。基线 `0b41e33`；仅在 s10 工作区操作，未做 Git 写操作或下载。
- **题库**：1959 → 2091（退役 156，补入 288）；新题保持 `pending_human_audit`。最终运行 `s10-family-pilot-v04-pixel-subset`。
- **12 格（领域 × 能力）**：不足 200 的格如实保留；未放宽检查或多样性上限。

| 格子 | 本批前 | 本批后 |
|---|---:|---:|
| physics perception | 116 | 135 |
| physics inference | 200 | 187 |
| physics design | 134 | 171 |
| chemistry perception | 200 | 200 |
| chemistry inference | 152 | 159 |
| chemistry design | 122 | 138 |
| materials perception | 104 | 123 |
| materials inference | 150 | 162 |
| materials design | 210 | 198 |
| biology perception | 128 | 177 |
| biology inference | 209 | 209 |
| biology design | 234 | 232 |

- **撤下结构**：COD 9017412、9017413、9012594、1534648（实测依据不足，保守撤下，未声称已证明为计算结构）、9011664、9006318；重复登记 COD 2003066、1526507、9011267、2104122、9008852、9006482、9015274、4320508、9012193；PDB 3LZM。原始文件与来源记录保留。包括候选材料字段的引用均清理。COD 1523423 / MNI133、9002806 / 2310687、4124624 / 9009148、PDB 1SX4、3EBX 保留。
- **退役题号**：BND021、MNI053、MNP066、MNI137、MNP082、MNP084、MNP085、MNP087、MNP088、MNP089、MNP091、MNP092、MNP093、MNP094、MNP096、MNP100、MNP101、MNP103、MNP104、MNP105、MNP106、MNP107、MNP108、MNP109、MNP110、MNP112、MNP123、MNP124、MNP127、MNP128、MND072、MND076、MND077、MND082、MNI181、MNI185、MNI189、MNI193、MNI194、MNI195、MNI196、MNI198、MNI199、MNI200、MNI201、MNI204、MNI206、MNI207、MNI208、MNI210、MNI212、MNI215、MNI216、MNI224、MNI225、MNI228、MNI230、MNP157、MNP177、MNP179、MNP180、MNP181、MNP182、MNP185、MNP221、MNP228、MNP231、MNP232、MND113、MND260、MND261、MND262、MND263、MND264、MND266、MND267、MND268、MND270、MND272、MND276、MND277、MND278、MND279、MND284、MNI236、MNI246、MNI276、MNI293、BND213、MNI300、MNI309、MNI330、MNI351、MND285、MND286、MND287、MND288、MND289、MND290、MND291、MND105、MND107、MND116、MND121、MND138、MND172、MND173、MND188、MND195、MND197、MND202、MND236、MND240、MND298、MND299、MND304、MNI045、MNI044、MNI017、CNI033、MNI039、CNI032、MNI179、MNI183、MNI113、MNI116、MNI365、MNI364、MNI087、MNI155、MNI163、MNI140、MNI167、MNI203、MNI180、MNI209、MNI149、MNI148、MNI178、MNI095、MNI159、MNI157、MNI160、MNI173、MNI174、MNI187、MNI191、MNI146、MNI144、MNI145、MNI119、MNI115、MNI175、MNI123、MNI223、MNI171。逐题原因见本机 `runs/s10-expected-changes.json`；除题目下线外不改旧题。
- **本批剪枝与遗留**：polyhedral_linkage 54 条、polymorph_comparison 配位数分支 8 条缺失 reasoning_nm（共 62 条），按 2026-11-15 指挥会话决定剪除；本批未改生成器、检查器或 tools/prune_manifest.py，生成器修复留到下一批。
- **新题 U1 剪枝**：intercalation_choice 新候选有 18 对同族近似重复（题面重合≥0.9、附件哈希与四个选项相同）；剪去 15 条新实例，保留 34 条及全部来源，位置 A9/B8/C8/D9。未下线旧题、未放宽 U1 或测试；实际最终入库前再核 U1=0。
- **有意义像素剪枝与遗留**：EN-5X4R-SB-326-335（临时编号 BNP166，salt_bridge，5X4R 病毒蛋白，reasoning 0.63nm）落在 B6c→B6 的非有意义尺度0.1–1nm；2026-11-16 用户决定移出本批清单，不计入新题。子领域草案未改；B6 是否纳入此尺度留给用户与导师。入库前新增按 tools/subdomain_map.py 的 Tree.question / scale_of 规则检查的控制门。最终发布为原生 v04 已完成生成/导出/复核的可追溯成员子集，原始运行和哈希均保留，未重跑生成；目录由入库工具从本批基线重建，未手改 catalog。
- **crosslink_design 本批 0 条**：869 条提案全部落在 biology design；选题前该格已持有 232 道，超过 200 上限，全部被格子上限挡住。探针样本 666 条全部生成并独立复算通过；不是生成器或检查器失败。
- **补入按族**：cleavage_plane +5；conformer_target_selection +3；coordination_shell +22；diffraction_design +3；disulfide_design +5；epitaxy_match +24；first_diffraction_peak +23；fret_design +9；fret_efficiency +14；intercalation_choice +34；kinematic_extinction +8；network_dimensionality +6；polyhedron_angle +16；polymorph_comparison +20；salt_bridge +49；secondary_structure +9；stacking_sequence +32；substitution_site +6。已有 L1/L2 approved 记录已核对；本次程序复核不冒称新的独立专家审查。
- **检查**：结构闸门 FAIL 0 / WARN 0 / INFO 2；PDB 撤下、插入码拒绝、NDIM 选题与容量的定向检查通过。旧白名单不包括 S10 的撤下表、代码与必要测试修改，① 的这些标记保留并逐路径解释；未改白名单。本批收尾已完成；单次16进程并行全量原记录含6个失败条目，5项已定向修复验证，剩余1项为用户确认保留的两族基线偏位。
  五条闸门：① FAIL 17 / WARN 0；② FAIL 0 / WARN 0；③ FAIL 0 / WARN 0；④ FAIL 0 / WARN 0；⑤ FAIL 0 / WARN 0。② 逐题变化见 `runs/s10-expected-changes.json`；③ 2091 个实例，重新跑了 2091 个。
  tests：并行跑法（16 workers；各 tests/test_*.py 模块分别 discover；仅此一次全量）; launcher exit 0; Ran 919 tests in 89 modules, wall 6918s; failures 6。 实际失败 6；失败模块 test_license、test_admission、test_polymorph、test_task_families。
  links：launcher exit 0; links found 21957: internal 16391 (broken 0), fragment resolved by the page itself 7, external 5559。
- **容量探针**：`s10-enum-v01`，checker_pass / checker_checked / accepted = 26521 / 26521 / 26521。位置未达标族：first_diffraction_peak、polyhedron_angle、layer_gap、named_bond_distance、assembly_extent、assembly_rg、guinier_intensity、stereo_relationship；原因及目标位置、回退与拒绝计数在本机 `runs/s10-capacity-imbalance.json`；2026-11-15 经指挥会话授权，`PublishedCapacityTests` 改为显式原因字典并逐项断言机制证据；`AnswerPositionTests` 与生产容差不变。
- **答案位置逐族核算**：按 `max(abs(count[label]-n/4)) <= max(4,0.15*n)` 检查全部 44 个族；超限族为 assembly_extent、capsid_architecture，详见本机 `runs/s10-all-family-positions.json`。
  `assembly_extent`：基线 {'A': 2, 'B': 24, 'C': 15, 'D': 14}；本批后 {'A': 2, 'B': 24, 'C': 15, 'D': 14}；最大偏离 11.75，容差 8.25。2026-11-15 用户明确决定保留这两族旧题并照常入库，作为基线遗留，不改 `test_no_family_leans_on_one_position`；本批两族新增均为 0。本批若新增只许 assembly_extent 的 A/C/D、capsid_architecture 的 B/D。
  `capsid_architecture`：基线 {'A': 14, 'B': 6, 'C': 15, 'D': 1}；本批后 {'A': 14, 'B': 6, 'C': 15, 'D': 1}；最大偏离 8.0，容差 5.4。2026-11-15 用户明确决定保留这两族旧题并照常入库，作为基线遗留，不改 `test_no_family_leans_on_one_position`；本批两族新增均为 0。本批若新增只许 assembly_extent 的 A/C/D、capsid_architecture 的 B/D。
  `first_diffraction_peak`：本批后 {'A': 41, 'B': 15, 'C': 43, 'D': 11}；n=110，最大偏离 16.5，容差 16.5，达标。
- **授权统计与派生文件**：来源 37 个，clear 30、recheck 6；发布物计数 {'upstream_coordinates': 2049, 'our_text': 42}。batch-plan、source-coverage、license-audit、system、卡片、审核队列与审核表已重建。11-04 规模表保持冻结。
- **许可审计缓存**：本工作区无 inputs；49 张卡片、来源记录和规则逐字节与基线0b41e33核对未变，复用2026-11-14已有原文比对/出版方声明；未在本批重读或下载原文。缓存来源另列 docs/data/license-audit-cache.json，原标准审计结构保持兼容，16 张待改写卡和6项复核、1项许可决定仍保留。
- **并行报告后的定向修复**：原始并行日志保留，不重跑全量。许可3项失败源于无inputs重算抹去旧核验，已按哈希匹配缓存恢复；许可模块28项通过（2跳过）。多晶型负例从已过滤生产列表读取撤下COD4320508导致KeyError，改为仅从原登记表读取同一NiO负例，原ValueError断言保留且1项通过；系统页面4项通过。未修改生成器、检查器或测试阈值。
- **最终MgO回归修复**：并行原报告最后一项失败源于已退役MNI004/FA-PEAK-MGO不再在生产清单；仅以基线原spec冻结为测试夹具，五种晶体反射期望与NaCl消光/Bragg断言全部保留，定向1项通过。原始全量报告6项失败中的5项已修复验证；位置测试基线遗留1项保留，未重跑全量。
- **收尾结构检查**：`--baseline HEAD`，FAIL 0 / WARN 0 / INFO 2；未联网。
- **本地逐题核查包**：`runs/s10-qa-folders`，导出 2091 道；重算 2091、一致 2091、失败 0（无）。工作区无 inputs，未复制论文全文或下载文件；不覆盖共享 QA 目录。
- **本地界面预览**：已用本机已安装 Chrome 离屏渲染及 DOM 交互核对四个新族工作台、四选项/评分反馈、附件链接HTTP200、目录2091→生物664→重置2091；桌面和390px手机的4张截图已实际目视复核，工作台可读、选项按钮完整、页面无横向溢出。CUA/node环境故障后采用此备用方式，未下载安装工具。
- **下一步**：交指挥会话审查本批变更；后续另批处理两族基线位置偏位、62条推理尺度缺失与B6尺度定义。未提交、未推送、未发布，不声称线上已更新。

- **并行全量最终结果**：919个测试、89个模块、6918秒；原始失败条目6个（4个模块），原始日志保留。许可3项与多晶型负例1项及MgO消光回归1项已修复并定向通过；剩余位置测试按用户决定保留，两个超限族计数见上。没有再次跑全量，也不声称全量通过。最慢模块：test_task_families 6825s, test_enumeration 6457s, test_checkers 1655s, test_qa_folders 573s, test_polymorph 295s, test_noncubic 259s, test_intercalation 250s, test_datasources 250s。


> 交接入口：[HANDOFF_2026-11-03.md](HANDOFF_2026-11-03.md)（现状、第 9 次组会定的四周排程、两个 agent 的分工、必读经验）；[HANDOFF_2026-10-24.md](HANDOFF_2026-10-24.md)（10-24 的现状与候选清单）；[HANDOFF_2026-10-21.md](HANDOFF_2026-10-21.md)（10-20 → 10-24 八条线的细节）；[HANDOFF_2026-10-19.md](HANDOFF_2026-10-19.md)（现状数字与待决事项）；[HANDOFF_2026-10-18.md](HANDOFF_2026-10-18.md)（证据题两族与子领域/旭日图）；[HANDOFF_2026-10-06.md](HANDOFF_2026-10-06.md)（协作方式与判断原则、批量选题规则、第六次会议记录）；[HANDOFF_2026-09-30.md](HANDOFF_2026-09-30.md)（来源路线、代码地图、流程与经验）；[HANDOFF_2026-09-24.md](HANDOFF_2026-09-24.md) 保留历史。

## 化学 × 设计新族 `bond_rotation_design`「单键旋转设计」：写完，待 L1/L2（2026-11-15，Claude Code 写族会话，模型 claude-opus-5-5，分支 `claude/festive-pascal-d304ec`）

- **为什么**：S10 选题后化学 × 设计只有 153 道，缺 47；现有族被来源上限与容量挡住。本族单独可供 50（族上限）。设计说明与放弃的两个候选（反式共平面消除位点 31 道、双齿螯合供体对 1 个分子）见 `D:\GeoBench-review\chem-design\design-note.md`。
- **问什么**：QM7-X 分子、两个相隔 ≥ 4 根键的重原子 A、B、接触目标 T（2.8–4.0 Å）：只绕一根键刚性扭转，从 4 根候选键里选唯一能把 A–B 拉到 T 以内的。要同时判可旋转性（环、sp3 碳，题面规则）、拓扑（轴上原子不动、A/B 是否分处两侧）和几何（绕轴转动的最近距离）。规格 `templates/family-specs/bond_rotation_design.md`。
- **代码**：`task_families/torsion_design.py`、`checkers/torsion_design.py`（同一作者，换算法：Tarjan 求桥、转角数值扫描；**不是**另一模型重写）、`enumerators.py`（ENUMERATORS、`signature` 加 `ends`/`bonds`）、`tests/test_torsion_design.py`；登记 registry、`checkers/families.py`、`task_families/__init__.py`、admission-map（domain chemistry）、subdomain-draft（族默认叶子 C2b）。
- **新登记 40 个 QM7-X 分子**（`optgeom/` + `molecules/*.xyz` + `sources.json` 只增 + structures.json 追加 40 条）：原登记分子只能出 63 道。来自本地 5000/7000 分片，S7 的严格 DupMols 规则（任一 opt 结构在表里就整个不要），没有新下载。其它分子族也会枚举到它们。
- **自检**：121 个提案 / 58 个分子，生成 121/121，独立检查器 121/121，全部落在化学 · 设计；按族轮换位置 A31 B30 C30 D30；`select_batch --dry-run --families bond_rotation_design` 选中 50、其余只被族上限挡；附件名为 `QM7X-<编号>.xyz`，telltale 为空；U1 近重复 0；`scales.reasoning_nm` 为 A–B 当前距离 / 10（0.33–1 nm）。试跑 `D:\GeoBench-review\chem-design\pilot-run-v01` 8/8，`verify_all` 8/8。
- **审核包**：`D:\GeoBench-review\chem-design\bond_rotation_design-L1`、`-L2`（`tools/review.py agent-packet`）；Kimi 任务追加在 `kimi-queue.md` 末尾（Q9）。审核记录由指挥会话在两家返回后写。

## S8 合入 main：题库 946 → 1959；合入时修了 7 处；11-04 组会规模表冻结为历史（2026-11-14，指挥会话 Claude Code，模型 claude-opus-5-5）

- **合入方式**：S8 工作区（基于 f2a17e3）的 2641 个改动文件按 `git status` 清单复制进 main（脚本 `D:\GeoBench-review\merge_s8.py`），复制前逐条断言：RUNBOOK、family_engine、stabilize_manifest、pin_positions、test_pinned_positions 与 main 字节相同；PROJECT_STATUS 只多了顶部一段；main 已有的 944 条 `pinned_position` 在 S8 清单里一条未变；未跟踪文件无撞名。
- **check_handoff**（S8 continuation 6 跑、指挥会话复核）：② 旧题 83 处变化全部在 `runs/s8-expected-changes.json` 里；① 73 处附件变化属于预期的 36 个实例，另有 pin 修复 5 个文件、`tools/review.py`、structures.json 第 97 行（9BKX physics → quantum）、subdomain-draft 2 个键；③ 独立复算 1959/1959；④ manifest_hash 只因 `pinned_position` 不同；⑤ 换行符通过。
- **子领域**：用户 11-13 决定的方案（21 个 PDB 重新归叶、C7 补 0.1-1、B6 补 1-10、16 条实例覆盖）随 S8 进 main，落在无效格子的题 87 → 0。
- **合入时修的 7 处**（S8 工作区里没有，main 上才暴露）：
  1. `templates/pruned-instances.json`：withdraw-2026-11-12 批次的键 `families` 改名 `families_touched`。原名被 FamilyHold 测试当成整族下线（f2a17e3 引入的错）。
  2. `tests/test_admission.py`：下线题数 55 → 57（MNI071、MNI077，2026-11-12）。
  3. `tests/test_check_handoff.py`：「真实 v58」测试固定读 fd658d5（v58 入库那次提交）而不是 HEAD；当时的 batch-plan 用提交里的那份代替现场重算；「过期」用例改为改动 `max_selectable`（v58 的计划里没有 `held`）。
  4. `tests/test_check_structures.py`：1UBQ 的来源记录已在 66974f1 补登，测试里临时去掉它的记录，以重建「新结构没有来源记录必须拒」的情形。
  5. `tools/review_sheet.py`：agent panel 记录没有 `name`，按 `reviewer` 比对（与 S8 修的 `tools/review.py` 同类）。
  6. 重新生成 `docs/data/source-coverage.json`、`license-audit.json`、`system.json` 与 LICENSING.md 的表格；手写的数字跟着改：`evaluation/exam.py`（794/1959、969/1959）、DATA_SOURCES.md（PDB 667 题 / 86 条目，COD 859 / 177 CIF，QM7-X 220 / 72 分子）、LICENSING.md 第 4 条（850 道里 9 道）、`docs/content/gap-reasons.json`（S8 补上的 7 格去掉；M7|1-10 记为 gap/uncollected：MNI071 下线后 COD 4124498 是 SrTiO₃(001) 重构模型，不再用）。
  7. **11-04 组会规模表冻结**（用户决定）：`MEETING_2026-11-04.md` 与 `docs/data/scale-plan.json` 恢复为 77c1ae2 的内容，不再随题库重算；`tools/export_scale_plan.py` 运行即退出；`tests/test_scale_plan.py` 从 77c1ae2 读这些文件，检查「冻结的记录没被改写」「工具拒绝重写」；`tests/test_license.py` 的标题数字检查不再包括 MEETING。今天的缺口看 `docs/data/batch-plan.json`。
- **授权统计**（`docs/data/license-audit.json`）：1959 道里引用上游坐标 1917、只用我们自己文字 42；来源判定 clear 30、recheck 6、待决 1；来源 37 个。
- **检查**：`check_structures --baseline HEAD` FAIL 0、INFO 2。全量测试 861 项（主仓库有 `inputs/`，S8 跳过的 23 项这里大多真跑，用时 9291 秒），失败 7 项，修掉 2 项（第 4 条、system.json），这一段写进来后授权数字那项通过；**剩 4 项是已知的内容问题，留给 S10**：
  1. `test_admission.AnswerPositionTests`：first_diffraction_peak 答案位置偏 B（A33 B63 C33 D13）。
  2. `test_audit.WholeBankTests`：network_dimensionality 7 对近似重复（MNP138/180、MNP145/157/181、MNP155/179、MNP156/185、MNP165/182）。
  3. `test_qa_folders.AttachmentNameTests`：cleavage_plane 4 道附件名泄露答案（MNI236、MNI246、MNI276、MNI300，「CLV-2」）。
  4. `test_enumeration.PublishedCapacityTests`：容量探针 15 处检查器不一致，主要是 2ZTD（只在探针里，未入库）。
- **S10 待办**（另有 Kimi 撤下清单 `withdraw-plan.md`）：撤 COD 9017412、9017413、9012594、1534648、9011664、9006318 与核实的真重复；下线 MNI053、MNP066、MNI137、EN-12E8-FD-25-1-11 及上面 1–3 条；合入 F4 修复、F7、F10–F13 与残基修复（L1/L2 均已由 Kimi + Codex 两家通过）；补题。

## S8 跑完（continuation 6）：题库 946 → 1959，关卡失败项全部有解释，待指挥会话审后合入（2026-11-13；生成到 v66 为 Codex GPT-6，精确服务模型名 unknown；入库与收尾为 Claude Code「补题 族」会话，模型 claude-opus-5-5）

- **结果**：最终运行 `s8-family-pilot-v66`（`runs/s8-final-run.txt`）。入库新增 1015 道，在库 1959；1015 条 `pinned_position` 全部等于运行的 target_position（65 条与 correct_label 不同，是按数值排序的族，设计如此）。
  12 格见 `docs/data/batch-plan.json`：满 5 格、可补满 3 格、补不满 4 格（材料感知 104、材料推断 150、物理感知 116、生物感知 128）。卡片 1959 张，全部四选一。
- **收尾时修的四处**（全在 S8 工作区，未提交）：
  1. `templates/admission-map.json` 补 6 个族条目（polyhedron_angle、network_dimensionality、layer_gap、epitaxy_match、substitution_site、cleavage_plane），否则 `extend_admission_map` 报 KeyError。**main 合这几族时漏了，合 S8 时须一起进 main。**
  2. 9BKX 的 domain `physics` → `quantum`（structures.json 与 admission-map 四条），否则 `export_admission_audit` 断言 1959 ≠ 1955。
  3. `tools/review.py` 加 `reviewer_label()`：L1/L2 记录的审查者是 agent panel 时没有 `name`，`review.py queue` 报 KeyError。main 有同样的 bug；`tools/review_sheet.py:219` 同类写法未改。
  4. `templates/subdomain-draft.json`：用户 2026-11-13 晚决定（备份 `runs/s8-subdomain-before-decision.json`）——21 个 PDB 重新归叶、C7 补尺度 0.1-1、B6 补 1-10、16 个纳米笼材料题实例归 B3b/B8d，状态仍为 draft。重跑 subdomain_map：exit 0，落在无效格子的题 87 → 0，「materials → biology」16、「biology → chemistry」160 → 59，其余不变。
- **check_handoff**（`runs/s8-handoff-c6.json`）166 处 FAIL，逐条核过，都在下列已知类别里，**没有清单外的旧题变化**：
  - ② 83 处：全在 `runs/s8-expected-changes.json`（36 条预期改动 + 2 条退役）。
  - ① 73 处 modified_existing：恰好是这 36 条的附件；5 处 not_whitelisted 是 main 77c1ae2 的钉位修复文件（相对基点 f2a17e3 显示为改动）；1 处 review.py；1 处 structures.json 第 97 条（9BKX）；2 处 subdomain-draft 的 domains 与 status_note（用户决定）。
  - ④ 1 处 manifest_hash：清单 = v66 运行清单 + 1015 个 pinned_position，去掉后哈希与运行记录一致。batch_plan 过期那条重跑后已消失。③ 1959/1959 复核通过，⑤ 行尾通过。
- **check_structures --stage used**：437 条，FAIL 0。**check_links**：内部链接 14758，坏链 0。
- **全量测试**：860 项，24 失败、1 错误、23 跳过（约 77 分钟）。分三类：
  - **基线就有、与 S8 无关（6）**：test_admission 的 FamilyHold 三项——`withdraw-2026-11-12` 剪枝记录把 coordination_shell、kinematic_extinction 写进了 `families`，测试按整族退出读，于是 222 道在库题都算违规（本意只撤 3 条）；retire_family 55 → 57（MNI071、MNI077）的硬编码；test_check_handoff 三项钉着 v57 → v58 的真实状态。
  - **派生文件随题库变大而过期（14）**：scale-plan（5）、datasources（2）、license-audit（2）、`evaluation/exam.py` 文档串与 renders 拒绝信息里的「593/946」（应为 969/1959，3 项）、`docs/content/gap-reasons.json` 没跟上子领域尺度变化（legend 3 项，含 KeyError `B3|10-100`）。要重跑或手改，未在本步做。
  - **S8 新引入、需要处理的内容问题（5）**：
    1. first_diffraction_peak 答案位置偏 B：A33 B63 C33 D13（142 道，容差 21.3，超 27.5）；新增 82 道里 A18 B42 C18 D4。
    2. network_dimensionality 7 对近重复（同一晶体、不同元素子集，附件与四个选项全同）：MNP138/180、MNP145/157/181、MNP155/179、MNP156/185、MNP165/182。
    3. cleavage_plane 4 道附件名带答案（`EN-COD…-CLV-2-cell.txt`，答案为 2）：MNI236、MNI246、MNI276、MNI300。
    4. 容量探针 s8-enum-v41 检查器 26305/26320，15 处不一致，11 处在 2ZTD（backbone_torsion、fret_efficiency、disulfide_design、fret_design），其余 3P73、12E8、1EL1、4I8H。入库题 ③ 全过，这些只在探针抽样里。
    5. EN-COD9006318（磁赤铁矿，已知数据问题）被 S8 选进 COORD 题，S10 应撤。
- **下一步（指挥会话）**：审上面三类后决定合入；合入时带上 admission-map 6 族条目与 review.py 修复；第三类 1–3 建议 S10 剪枝或重选，第二类派生文件随合入重跑。全过程见 `runs/s8-progress.md`（continuation 1–6），控制脚本 `runs/s8-resume-controller-*.py`。

## F2 新族「外延衬底匹配」epitaxy_match：L1 通过，可批量（2026-11-12，Claude Code 会话「补题 族」，模型 claude-opus-5-5）

- **问什么**：给薄膜晶体与要贴的晶面、四个候选「衬底晶体 + 晶面」，选面内晶格失配最小者（设计）。网格按真实平移周期（含带心平移）约化，
  网格角差 ≤ 2° 才相容，失配取两边相对差的较大者，一对一、允许面内转动、不算超胞（用户 2026-11-11 定）。规格 `templates/family-specs/epitaxy_match.md`。
- **独立检查器** `checkers/epitaxy.py` 由子代理只按规格写成（整数 Hermite 约化求平移格、整数核求面内格、度规张量），与穷举法在 427 个网格上零差异。
- **过程中定的规则**：只取无机晶体（按原子位点与 `_chemical_formula_sum` 判 H）；网格角差贴近 2°（± 0.01°）的不出；误读选出的错误选项要「看着像对」
  （按该误读算失配 ≤ 10%），每题至少两个；**衬底不收紧**到常用衬底（用户 2026-11-12：常用衬底作答案的只有约 17/83，收紧后低于停止线），
  规格写明「考的是几何判断，候选晶体不一定是常用衬底」，题面不改。
- **排除三个坏 COD 条目** TiO₂ 1539682、Fe₃O₄ 2107249、TiO₂ 4124498（原子不全或非体相模型，展开后密度 0.67–1.87 g/cm³）：
  目前在枚举器里临时跳过（`EPITAXY_SKIP`），正式机制 `templates/withdrawn-structures.json` 由指挥会话实现后替换。
- **探针** `runs/enum-epitaxy-v04`（`--no-publish`，含 S4 的 22 个物理晶体）：292 个候选，收 133 道，**检查器 133/133 一致**，答案位置 A34 B33 C31 D35；
  物理 74（24 个晶体）、材料 57（23 个）、化学 2；没有一个候选碰到三个坏条目。
- **L1**：用户 2026-11-12 通过 S4 之后的三道样题：NaCl (001) → BaFe₂As₂ (001) 0.69%、Cr₂O₃ (1 0 1) → 赤铁矿 (1 0 1) 1.56%、GaN (1 1 1) → NiO (1 1 1) 5.39%。
- **测试**：`tests/test_epitaxy.py` 5 项（NaCl (001) 那项改为核对规则：S4 加入 BaFe₂As₂ 后它比 SrTiO₃ 更配，答案随之变了）；`test_polyhedra` 一并跑过。
- **已知问题（不属本族）**：S4 新晶体的结构名带中文（如「单斜 MoTe2（与 2H 成多晶型对）」），会原样进英文题面与选项，所有晶体族都受影响，需在 `templates/structures.json` 统一改名。

## F1 新族「配位多面体键角」polyhedron_angle：L1 通过，可批量（2026-11-11，Claude Code 会话「补题 族」，模型 claude-opus-5-5）

- **分工**：族线（本会话）与结构线（[补题 结构] 会话）同仓库并行，族线只动族代码、检查器、枚举器、registry、族测试与 `templates/family-specs/`，不碰清单与入库（HANDOFF_2026-11-11 第 2 节）。
- **规格** `templates/family-specs/polyhedron_angle.md`：晶体里以指定原子为中心、第一配位层配体（≤ 1.2 × 最短距离，含周期像）构成的多面体，问最小或最大的配体–中心–配体角。
  答案离 60°/70.53°/90°/109.47°/120°/180° 都 ≥ 1°（对称性能单独决定的角不出），边界区间 (1.15, 1.30)·d₁ 内不许有配体，CN 3–12。
- **独立检查器** `checkers/polyhedra.py` 由子代理**只看规格写成**（用户选的方案 A），度规张量算距离与夹角、自己展开 CIF。它提出的两点已采纳进规格：按表格印出的晶胞精度算；答案离取整边界 ≥ 1e-6°。
- **探针**（`tools/enumerate_instances.py --no-publish`，只写 `runs/enum-polyhedron-v01…v06`，不覆盖结构线用的 `docs/data/enumeration-capacity.json`）：
  v06 收 138 道，**检查器 138 / 138 一致**；物理 36、材料 87、化学 15。过程中改了三次规格：加「最大角」问法（只问最小角时答案几乎从不在 D）、
  收紧成「离对称特殊角 ≥ 1°」（MgB₂ 硼层正好 120°、MoS₂ 金属层正好 60°）、只问第一配位层（用户 L1 定）。
- **答案位置**：逐题可达 A 98、B 348、C 385、D 52，平衡后约 200 道上限，够每格 50；批量时须走剪枝与稳定（RUNBOOK 6b）。
- **物理格缺结构**：物理领域只有约 12 个晶体出得了这族题，单靠它物理感知到不了 50，要结构线补物理晶体（S4）。
- `enumerators.signature` 只为新字段扩展（字符串型 centre/partner、`centre_row`），清单里已有 947 条的签名逐条不变。
- **测试**：新增 `tests/test_polyhedra.py` 7 项（已知晶体答案、对称特殊角与非第一配位层被拒、对称等价中心只提一次、生成器与检查器在三个晶体上一致、错键被抓）；
  「每族都有检查器」「registry 是覆盖主表」「检查器不引生成代码」三条也跑过，全绿。

## 结构检查脚本 `tools/check_structures.py`（2026-11-11，Claude Code 会话，模型 claude-sonnet-5-5）

- **为什么要写**：补到 2400 道要大批扩结构，计划由弱一点的模型下载、验证、登记（见 `HANDOFF_2026-11-11.md`）。
  `fetch_a1.py` 与 `validate_a1.py` 的记录都是做这件事的人自己写的：id 写错、或文件与记录一起被改过，哈希照样对得上。
  所以检查必须独立，不能信记录。
- **它问三件事**：① 真实存在——文件头的 id 与登记一致、实验方法不是理论模型、分辨率/化学式/晶胞与记录一致；
  `--online` 时自己去 RCSB / COD 重新下载，逐字节比对，并查 RCSB 条目接口（已撤销、方法、分辨率）。
  ② 符合需求——读取器读得进、有 CC0 许可与来源链接、在子领域树里有归属（否则进不了任何报告格子）、没有重复登记或两个 id 同一个文件。
  ③ 能用——`--stage probed` 要容量探针里这个结构出得了至少一道；`--stage used` 还要清单里有、已入库的题有。
- **「新」的定义**：不在 git HEAD 的 `templates/structures.json` 里（`--baseline` 可换成别的引用或文件）。新结构一条不放过；
  旧结构上无法核对的只记 INFO，所以没人为了那 43 条从没登记过来源的老结构去补记录。退出码：有 FAIL 就是 1。
- **跑在现状上的结果**：256 条登记（结构 66、晶体 91、组装体 99）零 FAIL。INFO 里有三件值得知道的事：
  ① **35 个组装体条目不在子领域树里**（3DKT、5GOU、7DQO、8IKA、8TL7、9SQR、9UOL、1TYF、2ANE、1IBL、1NKW 等），
  子领域图把它们落到族的默认叶子上，没有人为它们选过叶子；② **2 个晶体登记的是派生的 xyz 而不是 COD 的原始 CIF**
  （MOF-5、ZIF-8），无法与 COD 直接比对；③ 按现有容量文件，138 个条目「容量探针里没有」——主要是 11-07 之后下的那批，
  要重跑容量探针才有数字。
- **联网抽查**：7 个条目（3C02、9MMZ、1UBQ、1A34、1543139、9011580、1000053）对 RCSB / COD 重新下载核对，零差异。
  COD 的 https 端点会随机断连（`EOF occurred in violation of protocol`），脚本在重试后退回 http。
- **测试**：`tests/test_check_structures.py` 27 项（文件头、方法类别、来源链接、坐标点计数；真实注册表零 FAIL；
  同一条目作为新结构时被拒；改一个字节后被抓到；联网路径用替换的 `fetch`，包括「档案说它是理论模型」「分辨率对不上」「已撤销」）。
  **这个模块单跑约 38 秒，全部通过**；全量套件还没重跑（上次 13:19 起的那次被会话中断，只留下一行 start）。
- **还没做**：HANDOFF 第 5 节的 2–5 条（旧题逐字节不变、独立复核、计数咬合、行尾）还没写成脚本，计划叫 `tools/check_handoff.py`；
  组装体的派生坐标（CA 点）也没法逐点重算，只核了点数与哈希。

## 选题规则 v0.2：12 格 × 200 = 2400 道（2026-11-11，Claude Code 会话，模型 claude-opus-5-5）

- **用户定的**：不卡死 3000；报告格子 = 4 个领域（子领域树的物理/化学/材料/生物）× 3 类能力，**每格 200、合计 2400**，
  低于 100 不报单格结论；论文题约 20%（480 道）单独报告；尺度不再均衡，子领域 × 尺度像素只报覆盖（约 10 道/像素，出不了标 N/A）。
- **规则文件** `templates/batch-selection-rule.json` 0.1.0 → **0.2.0**：去掉 A/B/C 三档、16 个「领域 × 尺度」格、能力比例、
  全局每族 60；新的上限是 **一格里一个族 ≤ 25%（50 道）**、族 × 来源 ≤ 4、来源 ≤ 15，「有分量的族」= ≥ 10%（20 道），每格 ≥ 4 个。
  **上限只约束新增**：已超上限的族（如 named_bond_angle 60、backbone_torsion 60）保留现有题、不再加。入库三条（原则 9、不收代公式纯计算、新族先 3 道样题过 L1）写进规则。
- **改了的工具**：`tools/batch_plan.py` 重写（12 格；最大流里已有题固定、只给新增分配剩余额度；分「每格单独」与「十二格一起」两个数）；
  `tools/select_batch.py` 改成按格选（离目标最远的格先选、满 200 即停、格内单族 50），选题逻辑抽成可测的 `select()`；
  `tools/export_scale_plan.py` 是 11-04 组会那张 3000 道的账，**改为钉住 v0.1 的三个上限**（`RULE_AT_MEETING`）而不是去读已删的字段；
  网站「批量选题规则与差距」一节按 12 格重画（`docs/system.js`、`docs/system.html`）；RUNBOOK 5c 与第 60 行的上限描述。
- **现状（`docs/data/batch-plan.json`）**：现有 946，满的只有化学 × 感知 200；**9 格低于 100**（物理感知只有 9）。
  按旧的枚举容量文件，现有结构 + 枚举器最多到 1165。
- **真实演练**（`select_batch.py --dry-run`，未写入）：从 39 210 个候选里能进清单 **259 道**（不含 FRET 两族，它们要 `--include-slow`），
  主要挡在「格内单族 50」（28 033 次）。选后：物理感知 9 → 51、物理推断 87 → 142、化学推断 42 → 107、化学设计 35 → 67，其余几格几乎不动。
  **演练比计划文件多**（物理感知 +42 而计划只算出 +18）：`docs/data/enumeration-capacity.json`（enum-v35 + v39）没覆盖 11-07 之后的新结构，要重跑一次容量探针。
  另有 133 个候选归不进格子（子领域树里查不到它的结构），还没查。
- **测试**：`tests/test_batch_plan.py` 按新规则重写（17 项：规则算术、来源键归一、最大流四条含「已有题固定」与「格子争同一来源」、
  选题五条含「已满的格不选」「单族上限按格算」「超额的族不再加」）；`test_scale_plan` 改 1 条（对照 v0.1 常量）。两个模块 25 项全绿。
  **更正**：上一段的提交说明写「252 项」，实际当时仓库是 280 项。全量跑（13:19 起，在本段改动之前开始）结果待记。

## 相关工作 baseline 表 + 骨架设计（导师书面第 5、4 条，2026-11-10，Claude Code 会话，模型 claude-opus-5）

### 第 5 条 相关工作 → [RELATED_WORK.md](RELATED_WORK.md) + 读图指南第 08 节

- **调研本体是用户 2026-11-09 自己做的**（原稿 `D:\BAK\桌面\GeoBench\Geobench-related-work.md`）：
  21 篇、五个分组、稳定的本地文献 ID、每条都标了证据层级。文件里写明了哪几节是用户原文。
- **本会话补的是组会 D1 点名要的那张 baseline 表**：逐篇拉 arXiv 摘要页核对，
  **摘要写了才填，没写就标「摘要未写」**，不从正文推断也不靠记忆。核到 5 篇，3 篇（xCrysAlloys、
  SSI-Bench、SciReasoner 不在 arXiv）标未核对。
- **human baseline 只有 MiSI-Bench 明确有**（SOTA 显著低于人类；微调 7B 在空间变换任务上反超）。
  所以「同类工作都做了人类线」不成立。
- **最该学的一条**：ProteinGeoBench 把评测配置本身当研究对象 —— **以每题跑一次计，
  23.9% 的 bootstrap 重采样会把另一个模型排在第一**（4,249 + 4,486 次试验）。
- **四条硬要求**已落进 SCAFFOLD 的函数签名：`repeats`、`control`（捷径对照）、`by`（分层报告）、`ci`。

### 第 4 条 骨架设计 → [SCAFFOLD.md](SCAFFOLD.md)

- **按他规定的三步走，这份只走到第二步**：① 人设计（第 1–5 节）② 人自己挑毛病（第 7 节）
  ③ 定稿后才让 LLM 实现（第 8 节是清单，**现在一行代码都没写**）。
- **真正要定的是四条边界**，不是目录名：出题↔核验、手写↔生成、教师侧↔被测侧、在用↔退役。
- **评测侧的函数契约**：`main / run / report / baseline / budget`，其中 `repeats`、`control`、
  `by`、`ci` 四项**现在的 `evaluation/run.py` 都没有**（它跑一遍就完）。
- **"delete those not important"** 的回答是**不删、归档**：8 个 `HANDOFF_*.md` + 13 个一次性脚本
  → `archive/` 与 `oneoff/`；根目录 29 个 `.md` 可降到 9 个。
  `modules/` 与 `builder_modules/` **各被引用 19 处**，动之前要先改引用。
- **自己挑出来的 6 个毛病**写在第 7 节，其中第 1 条是**反对自己**：纯改名（`task_families/` →
  `generate/families/`）收益只有"看起来整齐"，代价是所有 import、路径、链接、测试全要动，
  **可能不值**；建议只做低风险的两件，改名那批先不动。
- **测试**：新增 `tests/test_related_work.py` 19 项。盯的不是腐烂而是**编造** —— baseline 这一列
  很容易凭记忆填，填错了会进论文，所以每格必须带「来源写了/没写/未核对」标记，
  未核对的行不许有内容；另外盯 SCAFFOLD 是否真的把四条要求落成了函数参数。
  全仓库 670 → **689**，相关 90 项全绿。

## 下线论文参数模型题，题库 1001 → 946（2026-11-11，Claude Code 会话，模型 claude-opus-5-5）

- **先合并了 Codex 工作区**（`D:\GeoBench-codex\geometry-qa`，11-03 建的副本 + 它之后的工作）：合入 155 个文件（新增 116、更新 39），
  包括 11-07 那批新下载的 34 个 PDB、32 个 COD、9 个组装体，反应路径两族的枚举器，以及 13 道新题。
  逐文件判断方向：Codex 那份已过时的 34 个保留仓库版，Codex 新改的 40 个里关键清单（实例清单、入库表、结构表）都是仓库版的严格超集。
  8 个文件被翻成 CRLF，已改回 LF；`templates/structures.json` 的缩进从 2 格变成 1 格，这是 `tools/validate_a1.py` 的输出格式，
  核实已有条目一字未改、只新增 75 个结构。`PROJECT_STATUS.md` 里 Codex 写的 4 行原样搬过来。
- **用户决定：题库不收本项目自己生成的坐标**（RUNBOOK 新增原则 9，METHODOLOGY 新增一节）。理由两条：
  ① `DATA_SOURCES.md` 排除 AlphaFold DB、Materials Project 的理由正是「不是实测结构」，自己按公式摆的完美晶格更不是；
  ② 导师第 6 次组会问「换一套坐标结果会不会变」——若不变，坐标只是论文那一个数的包装，题目退化成纯计算；若变，考的是构造方式。
- **下线 55 道、18 个整族**（超晶格、蛋白石、莫尔、量子点、涡旋、胆甾，各三个能力）。按「整族修改并重新生成」做：
  清单 1002 → 947，原因记进 `templates/pruned-instances.json` 的 `retire-2026-11-11-paper-parameter-models`；
  新生成 **family-pilot-v58：947 次尝试、946 道通过**（唯一失败仍是固定保留的 `FA-CONF-7063-max_dipole`），
  **946 道与 v57 在学生题包、参考答案、数值题包、生成记录四个文件里逐字节一致，零误伤**；独立复核 **946 / 946**。
  入库工具新增 `retire_family` 路径（原来的 retire 只认旧模板题）：55 条目录记录改为已归档、写明原因、去掉指向工作台的链接，
  保留附件与 `familyInstance` 以便追溯。目录：**active 946**、archived 117。族的代码与资产留在仓库里，只是不再进清单。
- **每题文件夹重导**：946 道，`recompute.py` **946 / 946 重算一致**；清单与磁盘 0 处不符；标为构造的 0 道。
  下线那 55 道的旧文件夹打包到 `D:\GeoBench-data\retired\paper-parameter-qa-folders-2026-11-11.tar.gz`（748 KB）后移出。
- **`thin_paper` 五个子族不收**（Codex 11-07 起草，0 道）：没有结构附件，题干直接写出公式，只考代入计算
  （胆甾那个就是两个数取平均）。它没违反原则 9，违反的是第 4 次组会就否掉的「纯计算题」。
  记在剪枝记录的 `hold-2026-11-11-thin-paper`，代码保留。
- **代价**：细坐标图上 P4 纳米与介观物理 1–10 nm、M6 纳米材料与组装 10–100 nm 变成空格，空白格理由更新（新增 2 条，
  另改 4 条原来会变成假话或暗示「造结构」的），现在 71 格。旧 16 格总览里材料 10–100 nm 变成 0 道，另有 5 格不足 10 道。
  按现有规则，`export_scale_plan` 算出的理论上限变成**每族 60 × 34 族 = 2040 道**，到不了 3000——这是接下来讨论「怎么出题」的起点。
- **同步改的数字**：`DATA_SOURCES.md` 27 处（PDB 53 个条目、≤2 Å 29/53，COD 89 个 CIF、46/230 个空间群，论文题 25 篇 58 道；
  EC 2/6/7 仍是空缺）；RCSB 事实缓存重新查过（Codex 新增的 4 个蛋白结构此前没算进去）；网站数据源一节的缺口文案；
  `evaluation/exam.py` 里写死的两处题库数字（514/946、593/946，Codex 加 13 道时也没改）。
- **测试**：新增 4 项（原则 9：题库里不能有构造题，并用 6 个资产组验证判定没失效；整族退出的族在题库与清单里都是 0 道；
  退役记录已归档、有原因、无死链）。改了 3 条旧测试，理由写在测试里：「至少要有一道构造题」按新规则反过来；
  `test_scale_plan` 拿显示用的两位小数去除导致差 1；`test_review` 要求旧 16 格每格都选满 10 道，不够的格子改为全选并写明缺口。

## Codex 工作区的增量（2026-11-09，Codex 会话，模型 unknown；2026-11-11 由 Claude Code 合入仓库）

> 以下 4 条是 Codex 在 `D:\GeoBench-codex\geometry-qa` 的 PROJECT_STATUS 里写的原文，合并时原样搬过来，只加了这一行出处说明。

- 活跃题 **1001**：在 988 道基础上新增 13 道；本批 57 条选择规格经 6b 九轮稳定剪枝淘汰 44 条，余下 13 条构题与独立复核均通过。`assembly_extent` 本轮新增 0。
- 许可审计按当前题库重算：**上游坐标 904 道**、本项目坐标 55 道、本项目转述 42 道；37 个来源中 clear 30、recheck 6、decision_open 1。
- 最终答案位置 A 234 / B 273 / C 267 / D 227；逐族位置分布与剪枝原因见 `runs/codex-progress.md`。R1 九族上限证据见 `D:/GeoBench-codex/night-2026-11-08/r1-evidence.md`。
- 下文 11-04 至 11-05 的 988 道表是历史记录，保留当时口径。

## 数据源选择与覆盖率（C1，2026-11-09，Claude Code 会话，模型 claude-opus-5）

- **回答导师书面第 1 条**（*why choose this source, e.g., PDB, whether this source cover the structure
  space for a particular data object as much as possible*）。新文件 **[DATA_SOURCES.md](DATA_SOURCES.md)**
  是论文面向的那一份；许可那一轴仍在 `LICENSING.md`，两份互相引用不重叠。
- **覆盖率按「分层」算，不按条目总数算**：49 / 262 513 = 0.02%，这个数字没有意义也做不上去。
  子领域树本来就写明了挑选口径（B1 按 EC 大类、B2 按 CATH、M2 按结构原型、C2 按元素组成与大小），
  所以按这些口径报，并把**空的层直接列出来**。
- **分母全部带出处**：`docs/content/external-counts.json`，每个数字标 `api`（查了对方检索接口，查询语句
  记在文件里可重跑）或 `cited`（引论文/官网公布数字，附出处与读取日期）。按 11-04 的下载授权，
  **只查了 RCSB PDB 与 COD**；PubChem 与各量子化学数据集不在名单内，只引不查（有测试盯着这条）。
- **分子由程序算**：`review_system/datasources.py` → `docs/data/source-coverage.json`。
  RCSB 的逐条目事实（方法、分辨率、EC 号）缓存在 `docs/content/pdb-entry-facts.json`，
  所以平时运行和测试都不需要联网。
- **988 道题的来源**：PDB 331 · COD 237 · QM7-X 152 · SAMPL9 150 · 单篇论文 113（28 篇）· OE62 5。
  用到的不同结构：**49 个 PDB 条目、57 个 CIF、23 个 QM7-X 分子、3 个 SAMPL9 主体 + 17 个复合物**。
  （PDB 号是从我们自己元数据里抽出 168 个「像 PDB 号」的字符串交 RCSB 裁定的，它只认 68 个，
  其中 49 个被当前题目实际引用；被否掉的 100 个是 arXiv 编号、QM7-X 序号、`00WT` 这类变体标签。）
- **查出来四个真缺口，都写进文档和网站了**：
  1. **EC 2 / 6 / 7 三个大类没有酶题**，其中 EC 2 是 PDB 第二大类（45 156 条）。
     子领域树 B1 写的是「按 EC 大类各取代表」，**实际只覆盖 4 / 7 类**；49 个条目里只有 9 个带 EC 号。
  2. **B1 还声明「分辨率 ≤ 2 Å」，49 个条目里 22 个不满足**（最差 10.0 Å）。
  3. **QM7-X 的 23 个分子全在尺寸上限（7 个重原子）、全部含硫、无氯、无纯 C/N/O** —— 纯 C/N/O 正是
     有机小分子里最常见的一类。
  4. **COD 的 38 / 230 个空间群偏高对称**（立方高对称 15 / 57），低对称零星，导致 M 系列题偏容易。
- **网站**：读图指南新增第 07 节「数据源与覆盖」，双语，逐层覆盖表 + 逐源「为什么选它 / 覆盖什么 /
  不覆盖什么 / 替代与为什么没用」+ 四个缺口；完整论证一键跳到 GitHub 上的 DATA_SOURCES.md。
- **测试**：新增 `tests/test_datasources.py` 16 项。盯的是两种腐烂方向：数字不重跑（所以重新 build 一遍
  和已发布的比）、文档引旧数字（所以文档里的关键数字和生成文件对账），以及**没有出处的分母**。
  全仓库 654 → **670**。相关 111 项全绿。
- **改了一条昨天写的测试并在 commit 里说明了理由**：原来断言 legend.js 不读 `data/` 下任何东西，
  现在它必须读生成的覆盖率数字；改成「只许读 `data/source-coverage.json` 这一个生成文件」。
- **未做**：四个缺口只是查出来并写明补法，**没有补题**（补题要动题库，是另一条线）。
  `DATA_SOURCES.md` 的论证未经导师确认，文件头标了依据与取数日期。

## 网站 B1–B6：坐标表分色统一、空白格逐格给理由、读图指南页（2026-11-09，Claude Code 会话，模型 claude-opus-5）

- **第 10 次组会（11-05）B 组六条全部做完**，都在 `docs/`，明天（11-10）组会可直接演示。
- **B1 一个题型一种颜色，贯穿全站**：`docs/styles.css` 的 `:root` 新增 `--ab-p/-i/-d`（各带 `-tint`、`-line`）
  作为唯一来源；原先同一个能力在 `styles.css` 与 `framework.css` 里有六个不同的硬编码色值，已全部清掉
  （`tests/test_legend.py` 盯着不许再出现）。4×4 坐标表每格的三个数字现在**按占比画一条分色比例条**，
  数字本身也上色，**悬停显示能力全名与占比**；细坐标图每格的 `感知·推断·设计` 同样上色加比例条。
  `docs/subdomains.js` 把 inference 的中文从「推理」改成全站统一的「推断」。
- **B2 每个空白格都写了原因**：细坐标图 69 个空白格逐格一条理由，存 `docs/content/gap-reasons.json`
  （中英双语，手写）。分四种：**∅ 现实不存在 41 · → 归在别的格子 8 · ? 不好出题 1 · ○ 没收集到 19**。
  第四种不是导师列的三种之一，是写的时候发现必须区分——大量空白格根本不是缺口，而是同一种题按
  「一题一个叶子」记在了别的子领域。**真正的缺口只有 20 个**（19 + 1），图上用红色标出。
  鼠标悬停看一句话，下面有一张列全 69 条的表。`tests/test_legend.py` 把理由和坐标图逐格对齐：
  空白格必须有理由，理由不得指向非空白格，NA 格不许标「没收集到」，有意义的格不许标「不存在」。
- **B3 尺度边界有理由**：下界 0.1 nm = 1 Å = 共价键长量级，再低一个十倍只剩原子核与内层电子；
  上界 1000 nm = 1 µm，是可见光波长往上第一个十倍，本库最大的对象（光子晶体、胆甾相）周期正好在此格，
  再高一个十倍没有原子坐标可推理；按十倍分格是因为整个范围跨四个数量级，等分会把几乎所有题挤进第一格。
  写进 `docs/legend.html#scales`、概览页坐标定义块与 `METHODOLOGY.md`。
- **B4 编号与所有缩写都解释了**：新页 `docs/legend.html`（读图指南，已进四个主页面的导航）。
  讲清三套互不相同的编号：题目编号（`BNI042` = 领域字母 + **固定的 N，代码里写死、不编码任何信息** +
  能力字母 + 序号；**序号只在同一前缀里唯一，不是全局唯一**；**首字母是建题时的领域，分类改过之后
  QNP 系列里有 64 道现在归化学**）、题型实例编号（FA- 手写 303 / EN- 枚举 671 / FC- 格式修正 15）、
  子领域编号（P/C/M/B + 数字 + 叶子字母；这里的 P 是物理，不是能力里的感知）。
  另有 5 组共 40 条缩写（结构库、量子化学数据集、分类体系、科学术语、本项目术语），含 L0–L4 的真实状态
  （**全部只到 L0，L1–L4 的工具已建但一次没运行**）。
- **B5 分类依据写下来了**：**只有物理那一支参照 arXiv**（cond-mat / physics 子类），化学按学科分支、
  材料按材料类别、生物按功能与 EC / CATH / SCOP。四条归属规则一并列出，并写明子领域树本身仍是 draft。
  在 `docs/legend.html#taxonomy` 与 `METHODOLOGY.md`，依据取自 `templates/subdomain-draft.json` 的 `scheme` 字段。
- **B6 概览页能折叠**：概览页顶部加了本页分区列表；细坐标图默认展开（这是真正用来规划覆盖的那张），
  问题池与「每道题的来处」默认折起。markup 全部保留在 DOM 里，所有脚本和深链照常；
  指向折叠区的链接会自动展开（`framework.js` 的 `openFold`）。
- **新加的中文一律同时写了英文**：站点默认英文，新字符串要么进 `docs/i18n.js`（27 条），
  要么在脚本里按语言分支生成（带数字的句子）。`tests/test_legend.py` 盯着读图指南页和概览页折叠
  不许出现没翻译的中文。
- **测试**：新增 `tests/test_legend.py` 31 项，全绿；连同 `test_page_scripts`、`test_docs_links`、
  `test_subdomains`、`test_asset_stamps`、`test_cards`、`test_system_page` 共 67 项全绿。
  全仓库测试数 623 → 654。
- **未做**：理由文本、尺度边界理由与分类依据都是本项目手写，**未经导师确认**，文件里都标了 draft。
  本机没有 Node，无法在本地做 JS 语法/运行检查，改动是**推上 GitHub Pages 后在浏览器里实测核对的**：
  概览页无控制台报错，16 个格子各有比例条（48 段）、悬停文字如 "Perception: 70 of 132 questions in this cell (53%)"；
  细坐标图 128 格里 69 格带理由（41 / 8 / 1 / 19，与文件一致），59 格有比例条，理由表 69 行；
  三个折叠区状态正确（细坐标图展开、另两个折起）；读图指南页三套编号、4 条分类依据、4 条归属规则、
  4 种空白格、5 组 40 条缩写全部渲染，中英两种语言都试过。
  顺带发现一个**旧 bug**：原 `framework.js` 在 index.html 上执行到 `$('#method-scale').innerHTML` 会抛异常
  （这个元素只在别的页面有），IIFE 后面的代码全部不执行。现在那一句加了存在性判断。

## 每题 folder 按导师板书重做：可复现的 source + instruction + QA.json（2026-11-09，Claude Code 会话，模型 claude-opus-5）

- **第 10 次组会（11-05）的板书**：`source/`（paper/doc/fullData、data、instruction、.py）+ `QA.json` + `info.json`，
  **QA 不单独建文件夹**，**`student/` 不进这个文件夹**（导师原话：这个文件夹只用于质量核查，
  不包含真正测试模型时用的那一份）。整理稿见 `inputs/meetings/第10次-2026-11-05-整理稿.md`（本地）。
- **988 道全部重导**，`tools/export_qa_folders.py` 重写。每道题现在是：
  `info.json`（文件清单 + 出处）、`QA.json`（题目与答案）、
  `source/{SOURCE.txt, instruction.md, data/, 论文原件, recompute.py, recompute.out.txt}`。
  旧的 `student/` 与 `reviewer/` 共 1976 个目录已删除。
- **可复现是真跑出来的，不是声称的**：每道题的 `source/recompute.py` 读 `QA.json` 与 `data/`、
  调独立检查器重算，导出时逐条执行并把输出存成 `recompute.out.txt`。
  **988 / 988 重算与 QA.json 一致，0 道对不上。**
  脚本依赖题库根目录的 `_toolkit/`（检查器代码 + 它要核哈希的 292 个附件原件，全树一份），不需要本仓库。
- **本项目构造的数据必须自报家门**（用户 2026-11-09 要求）：55 道题的 `data/` 是按论文参数构造的模型
  （理想三角涡旋点阵、理想 FCC 超晶格、从闪锌矿切出的量子点等）。这些题的 `instruction.md` 开头有警告，
  第 2 节写明构造规则、参数取自哪篇论文的哪一处、本文件用的参数值；`info.json` 有机器可读的 `data_origin`。
  其余各类也都写明是"原样照抄/只换格式/约简/对称展开/刚性变换/论文事实转述"中的哪一种。
- **整棵树 111 MB**（论文用硬链接，不重复占盘），仍然只在 `D:\GeoBench-data\qa`，不进 Git。
- 另有 **13 个文件夹的题目已不在目录里**（BNI111-114、MNI132-137、QNP160-162），仍是旧版式；
  导出工具现在会把它们列出来，**删不删由用户定**。
- 测试：`tests/test_qa_folders.py` 重写为 15 项，新增的三条分别钉住
  「`info.json` 的文件清单必须和磁盘完全一致」「构造出来的数据必须有警告和构造规则，没构造的不许挂警告」
  「评测侧不读这些文件夹」。

## 证据链回到原文 + 第 10 次组会改了方向（2026-11-05，Claude Code 会话，模型 claude-opus-5）

- **最新交接文件是 [HANDOFF_2026-11-05.md](HANDOFF_2026-11-05.md)**，接手请先读它，再看下面这些历史段落。
- 27 张证据卡引用的 13 篇论文，**12 篇已下到本地并记 sha256**（1 篇付费墙如实记为未取得）；
  100 条事实里 **83 条在原文里核到并记了页码/小节号、0 条对不上、17 条没有可核验的词**（判 `no_tokens`，
  不计入"核到"——早先"100 条全部核到"的说法是错的）。
- **25 / 27 道题的文件夹里放进了论文原件**（硬链接，不多占空间）和 `论文核对.html`
  （逐条事实 + 在原文第几页 + 原文高亮，点页码直接跳 PDF）。工具：`review_system/stock.py`。
- **第 10 次组会（11-05）把重心改了**：每题 folder 要重构成"别人只看这个文件夹就能把题重做出来"的结构
  （`source/` + `instruction` + `QA.json` + `info.json`，删 `student/`）。
  整理稿在 `inputs/meetings/第10次-2026-11-05-整理稿.md`（本地）。
  **`student/` 怎么处理还没定**，见 HANDOFF_2026-11-05 第 4 节——没定之前不要动那块。
- 本节写完时题库是 984（本会话的数字）；同一天另一个会话把它扩到了 **988**，见下一节。
  证据链那 27 道题不在扩题范围内，两边不冲突。

## 扩题这一批入库 + 一个族因答案位置退出（2026-11-04 夜至 11-05 晨，Claude Code 会话，模型 claude-opus-5）

- **用户授权**（11-04 夜去睡前）：「跑完了就直接开始吧，质量没啥问题了之后合并到现有的库里吧，今晚交给你了」，
  并要求早上报告里给出最终题数、还要不要审核。
- 另一个 agent（Codex，模型身份未经本会话确认，记为 unknown）11-04 把扩题跑到第 6b 步后停住，
  这一节是本会话从第 6b 步接手跑到推送的结果。

### 最终题数与一个必须说清的取舍

| | 11-03 已发布 | 这一批生成 | **入库** |
|---|---|---|---|
| 题数 | 871 | 1026 | **988** |
| 其中新增 | — | +155 | **+117** |

扩题本身没问题，**退出的是一个族**：`assembly_extent` 这一批的 38 条枚举提案没有入库。

原因是族级的，不是逐题的毛病：**Dmax 是极大值，所以这个族 11 条干扰项规则里有 9 条必然低于真值**，
算错的做法几乎都给出更小的数。60 道里只有 9 道凑得出 3 个高于真值的可信候选，
答案位置因此落在 **A2 / B20 / C23 / D15**——`tests/test_admission.AnswerPositionTests` 在 n=60 时容差是 9，判红。
它在 22 道时能过，只是因为容差有个绝对下限 4，**偏斜一直在，只是那时统计上看不见**。

开 `strict_rank` 实测也救不了（仍是 A2、46 道）。`assembly_extent` 是**唯一**没开这个开关的组装体枚举器，
同胞 `assembly_rg`、`guinier_intensity`、`debye_intensity` 都开了；而 `enumerators.py` 对 `debye_intensity`
早就留下同一条先例——「即使开了 strict_rank 答案也堆在 A/B……等族的 L1 审核」。本次按同一条处理。

**代价**：这 38 道里 26 道是其结构的唯一一道题，**18 个新组装体因此一道题也没有**。

**这一刀只让测试变绿，没有修掉偏斜。** 真正的修法是给这个族补一条可信的「高估」干扰项规则
（例如把原子中心间距当成外缘间距、或把两段最长链首尾相加），那会改写已发布的 22 道题的选项，
所以**留给用户定**。退出的记录在 `templates/pruned-instances.json` 的 `hold-2026-11-05-assembly-extent`，
清单、枚举器注释、`REVIEW_ISSUES.md` 的手写决定表三处都写了原因；复原只需把那 38 条加回清单重跑第 6 步。

### 顺手查出并修掉的两个真错误

| 错误 | 怎么被发现的 | 怎么修的 |
|---|---|---|
| 两个新分子有未命名的重原子：QM7X-7001（5 元噻唑环的 3 个碳 + 环硫）、SAMPL9-bCD-CPZ（氯丙嗪的芳基氯） | `tests/test_chem_names` 那条「每个分子的每个重原子都要有名字」 | 给 `task_families/chem_names.py` 补三条规则：5 元离域环碳、允许离域键的环硫、卤素（此前**压根没有卤素规则**）。改完逐原子比对全部 43 个分子：**已有名字 0 处变、键级 0 处变**，只有那 5 个原子从 None 变成有名 |
| 许可审计说 hbond2021「发布了它的坐标，而许可只有我们自己的记录」 | `tests/test_license` 那条「已发布坐标的来源不能只凭本项目记录」 | 不是许可问题：出版方副本 11-03 就下好了（`inputs/papers/altun2021/altun2021-PMC8124485.xml`，`SOURCES.md` 第 38 行有记），只是 `tools/export_license_audit.py` 里的路径还指着一台旧机器上的目录。改成真路径后判定回到 **clear 30 / recheck 6**，findings 5→4，未检卡 4→0；校验和补进 `inputs/papers/SHA256SUMS.txt` |

第二条值得单独说：**三份文档里原本「对不上」的数字，改完路径自己就对上了**——文档没写错，是审计的路径错了。
先改文档就会把一个真缺陷盖掉。

### 第三类改动：三个写死的数字，改成程序数出来

这三处都是「文档里写着一个数，但没有任何东西去重数它」，和上面 hbond2021 那条是同一个毛病的另一面
（那条是路径错了，这几条是数字旧了）。只改数字，下一次扩题还会旧，所以每条都配了一条会响的测试：

| 哪里 | 原来写的 | 实际 | 现在由什么保证 |
|---|---|---|---|
| `evaluation/exam.py` 的 `renders` 拒绝信息 | 497/871 | **602/988** | `tests/test_audit` 早就按题库数过（它的注释记着：这个数曾被「凭记忆」写成 507，实际 497）。`tests/test_eval` 里那句 `assertIn('497', ...)` 是同一检查的硬编码副本，每次扩题都报红却不多说一句话——改成同样按库计数 |
| `evaluation/exam.py` 模块 docstring「数值题覆盖多少」 | 464 of the 871 | **547 of the 988** | 新增 `tests/test_audit` 一条：按 `exam.load(form='numeric')` 数，和 docstring 比 |
| COD 引用要求：「N 道 COD 题里只有 9 道记了原始文献」 | 52 道 | **228 道**（「9 道」本来就是对的） | `tools/export_license_audit.py` 现在从题库算这两个数再填进去；`LICENSING.md` 第 4 条 findings 在生成区之外，另加 `tests/test_license` 一条把手写的那份和生成的那份绑在一起 |

第三条的毛病最值得记：**挨着的两个数,一个旧了一个没旧**。「9 道」一直是对的（就是 noncubic 那 9 道），
所以读起来毫无破绽，只是把「17% 的题记了原始文献」讲成了事实，真实是 4%。

三条新测试都单独验过**会响**（把数字改错后确认报红，再还原），不是加了不会失败的摆设。

### 全套测试到底要跑多久（RUNBOOK 写的 6–9 分钟早就不对了）

逐模块计时（56 个模块，各自独立进程）：`test_enumeration` 3.5 小时、`test_task_families` 29 分钟、
`test_checkers` 6 分钟，**其余 53 个模块合计不到 3 分钟**。按 RUNBOOK 的跑法（`discover -s tests` 单进程共享缓存）
实测 **8,665 秒 ≈ 2.4 小时**。RUNBOOK 第 11 步的「约 6–9 分钟」已按实测改掉。

逐模块跑还会出 **10 个假红**：`test_m0`–`test_m6`、`test_pipeline`、`test_geometry_audit` 都 `from test_builder import fixtures`，
只有 `discover -s tests` 会把 `tests/` 放进 `sys.path`。**判断绿红只能用 RUNBOOK 那条命令**，别用 `python -m unittest tests.test_x`。

### 本批没有产出的那部分，要如实说

**用户 11-04 批准下载的 20 个坐标（核糖体 / 转录 / 膜转运 / 复制修复）一道题也没出。**
其中 17 个进了枚举，共 65 条提案，**全部被剪**（`templates/pruned-instances.json`，原因一律是
「排不出可信的干扰项」）；另 3 个（7CZ9、9HNP、8QSR）连提案都没进来。
实际入库的 +117 道来自分子类族：`rotational_line` 36、`named_bond_distance` 24、`secondary_structure` 23、
`scattering_q_design` 16、`coordination_shell` 8，其余零星。

**结论：扩题的瓶颈不是来源数，是干扰项构造。** 再批下载不会提高产出，除非先把族的干扰项规则补厚。
这一条和第 1 节「产能被来源数卡住」的旧判断相反，以本节为准。

### 许可与规模（本次重算，`tools/export_license_audit.py` / `tools/export_scale_plan.py`）

| | |
|---|---|
| 来源 | 37 个 |
| 判定 | 可直接发布 30 个 / 上传前复核 6 个 / 要先做决定 1 个（OE62）/ 不可发布 **0 个** |
| 许可由来源自己确认 | 31 个（出版方本机副本 21 + 来源许可页面 10） |
| 三类发布物 | 上游坐标 891 道 + 本项目按论文数值造的坐标 55 道 + 本项目转述 42 道 = 988 道 |
| 逐词重合扫描 | 49 张卡全部比对，0 张未检，16 张要改写（8 张优先） |
| 规模 | 988 / 3000，差 2012；`max_per_source=8` 封顶 977，改 15 则 1631 |
| 答案位置（全库） | A 230 / B 269 / C 264 / D 225——「永远选 B」= 27.2% |
| 子领域像素 | 有题 59 / 有意义 79，空的有意义像素 20（hold 之前是 62 / 17：退出那 38 道空了 3 格、4 个叶子） |
| 可直接渲染 | 602 / 988 道带原子级三维坐标附件 |

## T1 机械审核：捷径审计、问题清单、已审标注（2026-11-03 夜，Claude Code 会话，模型 claude-opus-5）

- **用户授权**（2026-11-03 夜，用户去睡前）：「今晚做 T1 的机械半，可以 push，早上我看清单」，
  并补了一条要求：「**审完的标注一下吧，防止后面重复工作**」。
- **导师 T1 的原话**（第 9 次组会）：「你做这个 benchmark 最重要的问题不就是 review 吗？」
  「你 1000 个题目一个一个 link 去看吗？」「把审查出来的问题记下来，**列一个单独的文档**……
  你把这个东西标准化之后，后面才有好处；**你现在完全没标准化**。」
  这一节做的是 T1 里**不需要 API 密钥**的那一半：机械可判的检查。读原文、判题目是否忠实于来源的那一半
  （多模型交叉验证）仍然等用户配 key。
- **为什么是机械审计而不是别的**：871 道题一道一道点开看要 15 小时，而下周题库要扩到 1230 道，
  这个办法不 scale。机械检查一遍 6 秒，可以每批都跑。

### 最重要的一个数字

**这个题库真实的下限是 0.297，不是四选一的 0.25。** 「选数值第二小的那个选项」这条规则不看题目内容，
在它敢作答的 626 道题上命中 0.315；配上种子猜测补足弃权的题，全库能拿 **0.297**。
**以后报模型分数必须和这个数一起报**：一个模型拿到 0.35，高出真实下限只有 5.3 个百分点，不是 10 个。

同一套捷径基线已经接进 `evaluation/providers.py`，所以每张「模型 × 学科」表都会自带这条地板
（全库 871 道，`runs/eval/2026-11-03-benchmark-choice-coords.md`）：

| 作答者 | 总分 | biology | chemistry | materials | quantum |
|---|---|---|---|---|---|
| baseline-seeded（随机标签） | 0.233 | 0.203 | 0.306 | 0.241 | 0.231 |
| baseline-always-b | 0.274 | 0.285 | 0.265 | 0.265 | 0.275 |
| **baseline-shortcut-2nd-smallest** | **0.297** | 0.306 | 0.316 | 0.290 | 0.287 |
| baseline-shortcut-longest | 0.261 | 0.267 | 0.296 | 0.249 | 0.251 |
| baseline-shortcut-stem-overlap | 0.235 | 0.210 | 0.337 | 0.237 | 0.223 |

审计里的「命中率」（分母是规则敢作答的题）与表里的「总分」（分母是全库 871）是两个不同的数，
前者诊断泄漏，后者是模型要跨过的线。两条路各自独立算出同样的 0.297 / 0.261 / 0.235，互相对上了。

### 查出来的 16 条问题（红 12 条），全部进 `REVIEW_ISSUES.md`

| 问题 | 数字 | 怎么改 |
|---|---|---|
| **`evidence_elimination` 族：选最长的选项 15/15 全对** | 正确答案 134/190/201 字符，干扰项 56–115 字符 | 给干扰项补齐同样完整的措辞，不必改答案 |
| `secondary_structure` 族：选最长的选项 18/32 | 「right-handed α-helix」比「β-strand」长 | 同上 |
| `disulfide_design` 族：选最长的选项 7/14 | — | 同上 |
| 全库「选最长的选项」0.397（184 道敢答） | — | 同上 |
| 全库「选与题干用词重合最多的」0.460（37 道敢答） | — | 干扰项也要用题干里的词 |
| 全库「选数值第二小的」0.315（626 道敢答） | 见下 | 打乱数值题选项顺序，或控制真值排位均匀 |
| `coordination_shell` 0.60、`guinier_intensity` 0.50、`fret_efficiency` 0.50 | 各 10/12/8 道 | 同上 |
| **CNI019 题面已经把答案说出来了** | 条件里写「helical twisting power (107.5 μm⁻¹)」，然后问 HTP，答案 C = 107.5 | 改问别的量，或把这个条件删掉 |
| 184 道题有两个干扰项标同一个错误方法 | isotopologue_design 43、diffraction_design 41、disulfide_design 32、secondary_structure 30 | **这条是干扰项多样性，不影响可答性**：查过了，同方法的两个干扰项取值都不同、正确答案从不在共享组里（有测试钉着），每道题仍是四个互不相同的选项。要不要改看各族生成器，是出题侧的事 |
| 169 道附件名带实例 id | `exam.py` 送题前会剥掉，不泄漏给模型 | 源数据和网站上的名字仍带着，审稿人下载就看得到 |
| 25 道题的选项没有 `rule` 字段 | — | 补上，否则「干扰项为什么错」无从检查 |

**位置偏倚的根因找到了**：407 道题的选项顺序是「numeric ascending (label = rank)」——
**标签就是数值排位，所以位置根本无法平衡**。干扰项通常落在真值两侧，于是真值偏中间：
A 84 / B 126 / C 115 / D 82，卡方 14.44（三自由度 95% 临界值 7.81），「永远选 B」在这 407 道上拿 0.310。
另外 378 道用「correct at batch-balanced target」的方案是干净的（0.257，卡方 0.22）——
**同一个题库里一个方案漏、一个方案不漏，说明这是可修的，不是四选一的宿命。**

### 查过并且没问题的（这些也要记下来）

| 检查 | 结果 |
|---|---|
| 选项结构（标签齐全、正好一个正确、正确值与数值答案一致、无重复值） | **0 道有问题** |
| 干扰项落进正确答案容差内（= 两个正确答案） | **0 道** |
| 题面泄漏实例 id 或教师侧字段名 | **0 道** |
| 来源与许可字段、附件文件存在 | **0 道缺** |
| 附件 SHA-256 | **1030 个附件全部与记录一致** |
| 同族近重复题（题面、附件、四个选项三者同时相同才算） | **0 对** |
| 独立检查器（L0，此前已有） | **871 / 871 pass** |

两条检查第一版误报过，已经收紧，这件事值得记住：
**一个会误报的检查比没有检查更糟**，因为它会让人学会忽略清单。
① 「正确答案出现在题面里」原本报 39 道，其中 38 道是题面列举了整个分类（四个选项都在题面里出现），
不泄漏任何东西——改成「只有正确答案出现、任何干扰项都不出现」才算，于是只剩 CNI019 一道，而那一道是真的。
② 「同族近重复题」原本报 95 对，全是同一个模板套不同结构——题型族本来就是模板，题面当然像。
改成题面、附件哈希、四个选项三者同时相同才算重复，于是 0 对。

### 已审标注（用户要求的「防止后面重复工作」）

`reviews/audit-ledger.jsonl`，871 行，每道题一行：

```
{"id": "BND001", "instance": "FA-QDES-6CGR", "family": "scattering_q_design",
 "content": "e81d382a6299270c", "audit": "0.1.0", "audited_on": "2026-11-03", "findings": []}
```

`content` 是这道题的内容指纹，覆盖题面、scope、四个选项、附件哈希、正确答案、数值答案与选项审计。
**下次重跑只有指纹变了的题（或审计版本升级了）才会被重新标注**，已审未变的直接跳过——
实测第二次跑写入 0 行，而且**原有行的 `audited_on` 日期不动**，否则这个日期就会变成「命令跑过几次」
而不是「这道题什么时候审过」。扩到 1230 道之后，只有新增的 359 道和改过的题需要再看。

### 新增与改动的文件

| 文件 | 是什么 |
|---|---|
| `review_system/audit.py` | 审计引擎：12 条捷径规则 + 6 组结构检查 + 台账 + 清单生成。独立性与 `checkers/` 同规矩：**不许 import 出题侧代码**，有测试用 AST 扫着 |
| `REVIEW_ISSUES.md` | 问题清单。标记之间是生成的，**文末「决定」那张表是手写的，重跑不动它** |
| `reviews/audit-ledger.jsonl` | 已审标注，871 行 |
| `reviews/audit-latest.json` | 逐题发现（379 条），给交叉验证和 Codex 消费 |
| `evaluation/providers.py` | 加 `always-b`、`shortcut-2nd-smallest`、`shortcut-longest`、`shortcut-stem-overlap` 四条基线；捷径规则从 `review_system.audit` 导入而不是重写一遍，这样表里的地板和审计报的泄漏不会各说各话 |
| `tests/test_audit.py` | 46 项，含两条误报的回归测试、台账语义、以及「捷径规则拿到的对象里没有答案」 |
| `evaluation/exam.py`、`RUNBOOK.md`、`tests/test_eval.py` | **纠正一个数字**：可渲染的题之前写 507 道，实际是 **497** 道（带原子级三维坐标附件，即 `xyz` 或 `pdb` 片段）。新加一条测试直接从题库数出这个数并与 `exam.py` 的提示比对，防止再凭记忆写数字 |

### 没做的（以及为什么）

- **多模型交叉验证**：要 API 密钥，只有用户能配。审计产出的 `reviews/audit-latest.json` 就是它的输入。
- **184 道重复 `rule` 的逐族判断**：需要看每个族的生成器，那是出题侧（Codex）的文件，这一侧不动。
- **按清单修题**：排程里是 W3，而且「改哪些、不改哪些」是用户和导师的决定，不是审计的。
- **渲染器**：本会话评估后判断**现在不该做**——感知类题里最多的三个族（`named_bond_angle` 57、
  `backbone_torsion` 57、`named_bond_distance` 29）要求 0.1° / 0.01 Å 的精度、还要按行号定位原子，
  渲染图上根本答不出来，跑出来只会得到「图上读不出数字」这个没有信息量的结论。
  真正适合给图的只有约 161 道（`stereo_relationship`、`coordination_shell`、`extent_choice_v2`、
  `assembly_extent`/`assembly_rg`），而第 2 次组会导师要的「image / text 两个 variant」
  前提是**题目本身从一开始就为图设计**，那是新题型族（出题侧），不是渲染器。
  已登记到候选池，等有了为图设计的族再做。

## 更正：`f04b86c` 的提交信息只说了它一半的内容（2026-11-03，Claude Code 会话，模型 claude-opus-5）

- **事实**：`f04b86c` 的标题是 "Say who owns tests/ and the three shared documents"，正文只讲交接规则。
  它实际包含 **19 个文件**，除了 `HANDOFF_2026-11-03.md`，还带着**下面那一节「W1 评测 pipeline」的全部代码**
  ——`evaluation/benchmark.py`、`budget.py`、`remote.py`、`models.json`、`tools/benchmark.py`、
  `tests/test_benchmark.py`（421 行）、`PROJECT_STATUS.md` 的 W1 段落，以及 `RUNBOOK.md`、`tools/` 四个文件的改动。
  **那批是上一个会话写的**，当时还没提交，躺在共享工作区里。
- **怎么发生的**：本会话在共享工作区里用了 `git add -A`，它分不清哪些文件是谁的。
- **后果有多大**：代码本身是完整的，`tests/test_benchmark.py` 23 项全绿，`main` 没有被弄坏。
  损失是**一条提交信息与内容不符的 commit**，以及推了没有审过的代码。
- **为什么不改历史**：已经推到 GitHub，按本项目规矩不 force-push。记录写在这里，
  以后查 `evaluation/` 的来历时以本节为准，不要以 `f04b86c` 的提交信息为准。
- **已经做的防再犯**：两个 agent 分到各自的工作目录，只有 Claude 这一侧碰 git，且**不许再用 `git add -A`**
  （见 `HANDOFF_2026-11-03.md` 第 0 节）。

## W1 评测 pipeline：接上真模型、估价、模型 × 学科表（2026-11-03，Claude Code 会话，模型 claude-opus-5）

> 这一节的代码由 `f04b86c` 带入，而那条 commit 的信息没有提到它——原因见上一节的更正。

- **导师 T2 的原话**：「不要、不要，你现在已经可以跑模型了……先搞几个简单的 DeepSeek、Flash，把 pipeline
  搭起来，这是最重要的」。11-02 已有 harness（出卷、按规则评分、三个基线），这次补的是**真模型那一段**。
- **先量了一遍题库的 token，结果决定了设计**（tiktoken cl100k_base 实测，不是按字符估——按字符估会偏一倍，
  坐标文本 1.71 字符/token，散文 2.73）：871 道提示词合计 **9.97 M token**，**中位数只有 1 203**，
  而带坐标倾倒的 **137 道（16%）占掉 88% 的 token**；最大一道 **154 887 token**。按学科：
  biology 7.46M / materials 1.16M / chemistry 0.85M / quantum 0.51M。
- **因此 `oversize` 必须是独立结局**：64k 窗口的模型有 **53 道根本送不进去，其中 45 道是生物**。
  若按答错计，生物那一列会因为 harness 的原因而难看。现在四种结局分三种分母待遇：
  `correct`/`wrong` 进分母；`unparsed` **也进**（模型被问到了，格式是它的问题）；
  `error`（重试完仍失败）与 `oversize`（没发出去）**不进分母**，但逐条记下来并在表里单列。
- **新增 `evaluation/budget.py`**：逐题 token 计数、按模型窗口切分「问得了 / 问不了」（留 1 024 token 给
  聊天封装与回复）、按 `models.json` 的价格给出**上界**报价（按配置的回复上限算，不是按乐观值）。
  `python tools/benchmark.py --estimate` 一个请求都不发就给出：DeepSeek（64k）问得了 818 道、3.89 M token、
  **≤ US$1.51**；Gemini 2.5 Flash（1M）问得了 871 道、9.97 M token、**≤ US$4.11**。
- **新增 `evaluation/remote.py`**：OpenAI 兼容的 `/chat/completions`（DeepSeek 与 Gemini 都是这个形状，
  所以加第三个模型是往表里加一行、不是改代码）。三条硬规矩，每条都有测试钉住：
  ① **密钥只从环境变量读**，不写进任何记录/日志/报错（报错里连提示词都不带，因为厂商会在报错里回显请求）；
  ② **模型自己报名字**——`answerer` 取回包的 `model` 字段，不是配置文件写的；回包没报就 `named_itself: false`；
  ③ **调用失败不是答错**，重试用尽后抛 `CallFailed`，上层记 `error`。429/5xx 退避重试，400/401 不重试。
- **新增 `evaluation/benchmark.py` 与 `tools/benchmark.py`**：多个作答者跑同一张卷并出「模型 × 学科」表。
  **不重复花钱**：每个回答追加到 `runs/eval/cache/<作答者>-<form>-<setting>.jsonl`，并盖上**这道题提示词的
  哈希**——同一条命令再跑 0 个请求，断在第 700 道就从 700 接着跑，`--sample 30` 试过的 30 道在全量跑时直接
  取缓存不再付钱，题库重跑后**只有提示词真的变了的那几道**重问。并发 `--workers`，计数器加锁。
  **`--sample 30`**：四学科均摊、按题号等距、每次同一批（含一道 11.9 万 token 的，正好验超窗那条路），
  约 35 万 token / US$0.1，用来在花 871 个请求之前发现 model_id 或窗口填错。
  表格**每格带自己的分母**（`0.412 <sub>236/281</sub>`）与该列题数，
  因为窗口不同的两个模型没考同一张卷。同时输出 `.json` 与可直接贴的 `.md`。
- **全库跑通（基线，871 道 × 3 个作答者）**：seeded **0.233**、always-a **0.232**、blank 0.000；
  按学科 seeded 给出 biology 0.203 / chemistry 0.306 / materials 0.241 / quantum 0.231。
  四选一的白给分就是这条线，真模型的数字必须贴着它读。
- **真模型那条路验到了 urllib 这一层**：测试里起一个本地 HTTP 服务器说同一套协议，实打实发请求、
  真的被 429 退避重试一次、按回包自报的名字记录、按回包 usage 算钱；另一条端到端测试用真题库跑
  「3 道小题 + 1 道 15 万 token 的」，确认超窗那道**一个请求都没发**、线上没有教师侧字段、分母是 3 不是 4。
- **测试 `tests/test_benchmark.py`（22 项，总数 502 → 524）**，全部离线。
- **还差用户一步**：真跑要 API 密钥（`DEEPSEEK_API_KEY` / `GEMINI_API_KEY`）与额度，并且**价格与上下文窗口
  要对着厂商当前页面核一遍**（`models.json` 的 `verified_by_user_on` 现在是 null，测试钉住它为 null，
  核完填日期即可）。密钥配好后 `python tools/benchmark.py deepseek-chat gemini-2.5-flash seeded --workers 8`
  就是 W1 的判据那张表，预计总花费 ≤ US$5.62。

## 证据包、论文与网页留证、网站 v2（2026-11-03，Claude Code 会话，模型 claude-opus-5）

- **用户要的**：第 9 次组会（11-03）之后，先把每题文件夹和网站改了；所有要下载的东西全部批准。
- **每题一份可读的证据包**：`D:\GeoBench-data\qa\<题号>\reviewer\EVIDENCE.txt`。
  一份文件从头读到尾：答案 → 附件原样引用（长附件保留前 40 行与后 5 行并标明省略了多少）→ 上游文件与 sha256 →
  来源、许可、原文位置（论文题精确到 Table/row/column）→ 程序算出来的量（浮点截到有效位：`21.535119868514066` → `21.5351`）
  → 四个选项为什么对或错 → 独立检查器用什么方法、它自己算出来的值 → 这题保证不了什么。
  **证据本来就在文件夹里，但分散在四个 JSON 里**，要同时开四个文件才能把推导拼出来；这份文件把它们按阅读顺序合成一页，
  人和另一个模型都能直接读。871 道全部重跑：写入 2454 个文件、4730 个未变。
- **顺带修掉两处「证据到不了读者手里」**：
  ① `review_system/__init__.py:239` 的审核包只带 `checks['limits']`，把重算出来的中间量（四条谱线各自的 2θ、裕度、
  论文题的 per-candidate locator）全丢了——L3 审核 prompt 因此只能让模型同意或不同意一句话，没法逐步核对。
  ② `tools/export_qa_folders.py:207` 的 `recomputed` 把所有 dict / list 值丢掉，`locators.json` 比 `answer.json` 说得还少。
- **论文与网页留证（用户批准下载）**：102 道论文题来自 27 篇，逐题比对发现 **33 道的论文本地没有全文**。
  补下 10 篇：9 篇走 Europe PMC REST（含 Altun 2021 的 SI 坐标表 zip），Hill 2008 是 NIH 作者稿（`isOpenAccess=N`，
  REST 500），存了 PMC 文章页 HTML，**不可再分发，只本地留证**。**Yu 2003 仍然没有**（ACS 付费墙，5 道题只用它公开的
  定径多项式与消光定律）。清单与许可记在 `inputs/papers/SOURCES.md`。
  **网页快照 110 / 111**：59 个 COD 条目页、31 + 15 个 RCSB 条目页、数据集页与 7 个许可页，存进 `inputs/snapshots/`
  （7.1 MB，带 sha256 与抓取日期；用的是普通请求，没有伪装请求头，被拒的如实记录）。只差 figshare 的 Landscape17 页（返回 202）。
- **已推送、线上已核**（11-03，commit `7de7e06` + `cb33b6d`）：完整套件 **502 项全绿**（9207 s），
  GitHub Pages 现在服务 **871 道 active**（线上原来只有 336 道，导师此前看到的是三分之一）。
  浏览器逐项验过线上页面：像素图 128 格（57 有题 / 20 缺 / 51 不适用）、点格子列题号、点题号开详情框、
  详情框里 6 个链接全部 200、无控制台报错、英文界面与一键切回中文都对。
  **题目文件夹仍只在本地**（`D:\GeoBench-data\qa\`，871 / 871 都有 `reviewer/EVIDENCE.txt`，中位 4.2 KB），
  按用户 11-03 的要求不发到网站上。
- **网站 v2 第一批**（导师 11-03 的原话见本地 `inputs/meetings/第9次-2026-11-03-整理稿.md`）：
  - 删掉「资源」视图——它和问题池完全重复（导师原话）；资源数据保留，详情框还要用它解析论文名。
  - **逐题的许可长句收成页脚一句**（导师：「你不需要在每个题都列这种东西」），完整归属仍在 info.json 与 LICENSING.md。
  - **新增细到子领域的坐标系** `docs/pixelmap.js`：32 个一级子领域 × 4 个推理尺度 = 128 格，
    **57 有题 / 20 空缺（「缺」）/ 51 格这个尺度上做不出题（「·」，不算缺口）**；点格子列出该像素的题号，点题号开详情框。
    原来的 4×4 图保留作总览，但去掉了「每格 10 道、超额 180」这类 160 道原型期的框架（导师说的「坐标系太老了」）。
  - **英文化**：`docs/i18n.js`，页面自身的文字（导航、标题、筛选器、表头、脚注、按钮、32 个子领域名）默认英文，
    右上角一键切回中文，选择记在 localStorage。**题目数据里的中文没有动**——`docs/data/*.json` 有 86 万汉字，
    其中 `policyReview`/`missing`/`lifecycleReason` 这类 871 道只有 1 种，`rubric` 24 种、`validation` 51 种、
    `modelInput` 521 种，**正确做法是翻生成器里的约 250 条格式串再重跑，不是翻输出**，那是题目侧（Codex）的活。
  - 删掉首页那条 2026-09-22 的筛查横幅（80 道时期的旧信息）；页脚版本号与日期改成从 catalog 读；静态资源加版本号，
    避免浏览器拿旧的 JS（这次自己就被缓存坑了一次）。

## 扩题：336 → 871 道（2026-11-03，Claude Code 会话，模型 claude-opus-5）

- **用户要的**：按「1230–1550 扎实」那条路走，先出 A1 下载清单，再做 E1，然后把这 1230 道扩出来。
- **结果：871 道入库，离 1230 还差 359 道。** 生成 872 尝试 → 871 通过（唯一失败是测试里钉住的
  `FA-CONF-7063-max_dipole`），独立检查器 871 / 871 一致，全站 8876 条链接内部坏链 0。

| | 11-02 之前 | 现在 |
|---|---|---|
| 入库题数 | 336 | **871** |
| 来源结构 | 93 | **141**（晶体 59、蛋白 31、分子 36、组装体 15） |
| 有题的像素（一级子领域 × 推理尺度） | 44 / 74 | **57 / 77** |
| 空的有意义像素 | 30 | **20** |
| 有题的二级子领域（叶子） | — | 57 / 89 |
| 答案位置 | — | A 202 / B 239 / C 234 / D 196 |
| 发布物三类（许可审计） | 上游坐标 239 / 本项目造 55 / 本项目转述 42 | **上游坐标 774** / 本项目造 55 / 本项目转述 42 |
| 每题一个文件夹 | 336 个、2517 文件、14.3 MB | **871 个、6325 文件、26.5 MB**（`D:\GeoBench-data\qa\`） |
| 测试 | 495 | **498** |

- **流程里补上的两步**（RUNBOOK 第 5b、5c、6b）：按空像素点名下载并用读取器验收
  （`tools/plan_a1.py`、`tools/fetch_a1.py`、`tools/validate_a1.py`：下 80 个留 48 个，读不进来的当场丢掉并记原因）；
  正式选题（`tools/select_batch.py`，稀缺优先）；剪枝与稳定（`tools/prune_manifest.py` + `tools/stabilize_manifest.py`）。
- **剪掉 164 条，原因全部留痕**在 `templates/pruned-instances.json`：排不出可信干扰项、二面角与 HELIX/SHEET 记录不符、
  找不到同时满足两个条件的候选等。枚举只是提案，能不能成题由族判定。
- **「剪一次不收敛」是真机制**：目标答案位置按族内清单次序分配（`family_engine.py:60`），拿掉一条会把同族后面每一条挪一格，
  `strict_rank` 的实例于是换一条被拒。`tools/stabilize_manifest.py` 按族逐轮复算，6 轮 98 秒收敛（整批重跑要 28 分钟）。
- **查出并修掉的五个真错误**：
  ① CIF 元素读取把 Nb 读成 N、Cr 读成 C（Nb₃Sn 被读成 N₆Sn₂），由独立检查器 `checkers/cells.py` 的另一套读法对出来；
  修 `task_families/cell.py` 的元素表到 92 个元素，并按修好的读取器重算清单里全部权重（新测试
  `test_manifest_weights_name_the_elements_the_reader_finds`）。已发布的 29 个晶体不受影响。
  ② `templates/structures.json` 里 16 个 SAMPL9 分子的许可一直写成 MIT，以前没人读所以没暴露，E1 枚举器一读，
  105 道新题全继承了；本项目自己的记录（`sampl9-readme`，11-02 读的 README）写的是「代码 MIT，其余材料 CC BY 4.0」。
  注册表与清单都改正，59 个晶体行也补上缺失的来源与许可（新测试
  `test_the_structure_registry_states_the_licence_the_enumerators_will_copy`）。
  ③ `extent_choice_v2` 的族级 attribution 是占位符「见各题来源。」，手写的 15 道各有自己的一行，枚举出的 45 道继承了占位符，
  于是每题文件夹说不出附件里的坐标是什么。改成多来源的族按实例自己的来源与许可生成（`tools/admit_family_instances.py`）。
  ④ **24 道衍射设计题的附件名就是答案**：`diffraction_design` 的 anode 模式按实例号命名晶胞表，而枚举实例号结尾
  正是答案那条特征线（`EN-COD9008789-XD-ANODE-Cu` 的答案就是 Cu Kα）。生成器改成按 COD 号命名（crystal 模式本来就是
  这个约定），重跑时把 54 个旧名文件删掉，新增回归测试
  `test_the_fixed_generator_names_the_cell_table_after_the_crystal`。**这是 11-01 那条「附件名不能单指正确选项」的
  测试第二次响**——同一个机制换了一个族；能查出来，是因为 11-01 当时把泄露写成了可重复的测试，而不是只改那八道题。
  ⑤ `force_path_derivative` 的枚举 id 只用分子号，而 QM7-X 7040 有两个位移对（`c1-d1`、`c1-d2`），两个资产撞成
  同一个 id；改成 id 里带上位移对本身（`EN-QM7X7040-FP-C1-D2-A_to_B`），由枚举器自己的「id 必须唯一」测试查出。
- **推理尺度窗口写进剪枝**：两道 C–H 配位壳层题的答案是 0.951 / 0.980 Å，低于申报窗口 0.1–1000 nm 的下界，
  `tools/export_admission_audit.py` 因此和 16 格统计对不上。按尺度丢掉，并加测试
  `test_every_admitted_question_is_inside_the_declared_scale_window`。
- **像素图**：新增 48 个结构逐个指到二级子领域（`templates/subdomain-draft.json` v0.2.2，PDB TITLE 与化学式逐个读过，
  不是按下载计划照抄）；单晶题改为按 COD 号定位叶子，不再靠 20 个物质名匹配（`diffraction_design` 除外，它的四个选项
  本身就是四个晶体）。B8 / C6 / P1 三个一级子领域补上 0.1-1 nm：机器内部的单个二面角、单体晶体里的键长、
  超导体晶胞的消光条件都是 0.1-1 nm 的推理。
- **顺手把 13 个旧附件删掉**：protein_design 以前按实例号尾部命名附件，而枚举出的实例号结尾就是正确答案的残基号
  （`1A6M-6-design-excerpt.pdb` 里那个 6 就是答案）。生成器 11-01 已改成按链命名，但旧文件还在仓库里、还在线上，
  内容与新文件逐字节相同，只有名字泄题，已 `git rm`。`tests/test_qa_folders.py` 的 `PENDING_RERUN` 因此清空，
  改成 `FORMERLY_LEAKING`：这八个实例仍然每次重建，回归会正好落在它们身上。
- **离 1230 的三条缺口**：12 个多链 PDB 组装体要先做链约简、约 19 个 C 层论文参数体系要手工卡、
  20 个空像素里 7 个在 100-1000 nm（下载解决不了，只能按论文数值建模）。

## 论文参数题的原文位置：30 道补齐（2026-11-02，Claude Code 会话，模型 claude-opus-5）

- **起因**：用户看一道 PDB 题和一道 QM7-X 题的页面，问「设计题的来源要精确到文中哪个部分，我们做了吗」。
  查下来：论文来源的 **42 道**（`design_choice` 15 + `evidence_quantity` 12 + `evidence_elimination` 15）**覆盖率 100%**，
  精确到表/行/列，`checkers/paper_design.py` 缺 locator 直接判失败；数据库/数据集驱动的 294 道本来就没有「文中位置」这回事。
  **真正的缺口是 55 道「按论文数值造坐标」的题**：opal（Table 3）、superlattice（Table 1）、qdot（eqs. 2 and 6）记了位置，
  **cholesteric / moire / vortex 共 30 道只写到「按论文…」，没有表号图号**。
- **做了什么**：读本机全文（两篇 JATS XML、四篇 arXiv PDF，**没有下载任何新文件**），把每个取用的数字定位到节号、式号、图号，
  写进新模块 [tools/paper_locators.py](tools/paper_locators.py)，由三个 `tools/build_*_assets.py` 写进各自的 `sources.json`。
  六篇全文的 SHA-256 与 `inputs/papers/SHA256SUMS.txt` 下载时记的逐个一致，说明读的就是当时下载的那一份。
- **位置举例**：HTP 107.5 μm⁻¹ → Shaban §2.1；ne/no → §2.2（λ = 589 nm，20 °C）；λc 585 ± 1 / 593 ± 3 nm → §3.5 与 Figure 9a,b；
  M1 1.16° / M2 1.05° → Cao Fig. 1b 图注，**D1 1.08° → Extended Data Fig. 2 图注**；1.10° / 0.79° → Kerelsky Fig. 1 图注 (d–f)；
  50.8–188.7 G → Cottet Figure 3 与 Figure 4A/4B 图注；a ≈ 0.855 μm → Schäfermeier 正文 Results（f = 1.35 μm⁻¹，a = 2/(√3 f)）。
- **顺手查出三件事**：
  ① `tools/build_vortex_assets.py` 的说明把三角点阵 d = 1.075 的出处写成 Fig. 5B，实际在 **Fig. 4B 图注**（Fig. 5 讲的是 |ψ6|），已改；
  ② vortex 资产文件名 `508G / 561G / 1173G / 1887G` 是省掉小数点的写法，实际场是 **50.8 / 56.1 / 117.3 / 188.7 G**——
  `field_T` 与间距都按实际值算，只有名字误导；改名会动已发布资产的哈希，留到下次重跑；
  ③ cholesteric 的 5 个「model concentration」（2.20/2.40/2.90/3.00/3.40 wt%）**是本库在论文给的 0.5–4.0 wt% 范围内另取的设计候选**，
  论文没有给这五个值——这一条现在写在 locators 里，不再只存在于代码注释。
- **修掉一个自己刚埋的缺陷**：11-02 上午把许可原话手工抄进了 4 个 `sources.json`，而这 4 个文件是
  `tools/build_{assembly,molecule,reaction,vortex}_assets.py` 生成的——**下次重跑资产会把手工改的覆盖掉**。
  现在改成生成器从 [docs/data/license-statements.json](docs/data/license-statements.json) 读（新模块 `tools/license_note.py`），
  重跑四个生成器后 `sources.json` 与手工版逐字节一致、资产一字未动，并加测试
  `test_a_generated_sources_file_gets_its_statement_from_the_builder` 盯住这条规矩。
- **还没做（页面上看不到）**：`docs/app.js` 的「3 · 来源与依据」只印出设计卡的文件名，不印 locator 本身，也没做成链接——
  原文位置是**发布了的**（例如 `docs/assets/families/design/resolved/wilde2017-ceue-linker-ptr.json`，
  站点上是 `assets/families/design/resolved/…`），但要自己拼 URL 才打得开。把 locator 显示在题目页上要改 `catalog.json` 的字段，
  得跟 11/05–11/08 的重跑一起做。
- **测试**：`tests/test_license.py` 22 → **26 项**（新增 `LocatorTests` 3 项 + 生成器那 1 项），全库 491 → 495。

## W2：许可审计 + 逐来源许可页面核对 + 3000 道的算术（2026-11-02，Claude Code 会话，模型 claude-opus-5）

### 许可审计（上传 Hugging Face 的前置）

- **做了什么**：新增 `tools/export_license_audit.py` → [docs/data/license-audit.json](docs/data/license-audit.json)，
  结论写成 [LICENSING.md](LICENSING.md)，规则由 `tests/test_license.py`（22 项）钉住。逐来源核了 **37 个来源**
  （336 道在库题 + 1 张已发布但未用的卡）。
- **结论**：**不可发布 0 个**；可直接发布 30 个；上传前要复核 6 个（都不阻塞，全是「来源不许转载原文 + 卡里有逐词相同短句」）；**要先做决定的 1 个：OE62**。
- **三类发布物分开看**，只有第一类是转载问题：上游坐标 239 道、本项目按论文数值造的坐标 55 道、本项目转述的事实 42 道。
- **许可只从记录读，不替来源断定**，四层证据（出版方本机副本 > 来源许可页面 > 仅本项目记录 > 不依赖）：
  21 个来源的本机副本里有出版方自己的声明（JATS `<permissions>` 块或 PDF 许可行）；
  **10 个来源的许可页面在 11-02 逐页读过**，原话、网址与日期记在
  [docs/data/license-statements.json](docs/data/license-statements.json) 和各自的 `sources.json`
  （PDB、COD、QM7-X、SAMPL9、Landscape17、OE62、Schäfermeier 2026）；只剩 **4 个**（四篇 arXiv 预印本）
  仅凭本项目记录，而它们都不发布坐标、只用数值，不是阻塞项；另有 2 个来源的许可本审计不依赖。**凡是本库发布其坐标的来源，许可现在都由来源自己确认。**
  有一页打不开（`https://www.wwpdb.org/about/usage-policies`，本会话浏览器被拒），改以 RCSB 使用政策页为证——
  该页正是转述 wwPDB 政策，两处同指 CC0 1.0；读不到这件事本身也记在 findings 里，没有当成读到了。
- **OE62 是 CC BY-SA 4.0（相同方式共享）**，QNP023–QNP027 这 5 道发布了它的 `xyz_pbe_relaxed` 坐标原样。
  这一条 11-02 在 mediaTUM 的权利栏确认过（原话 `by-sa, http://creativecommons.org/licenses/by-sa/4.0`），不是记录有误。
  相同方式共享会和整库许可相互作用，**必须先定**：① 整库 CC BY-SA；② 主库 CC BY 4.0 + 这 5 道单列 CC BY-SA 子集（建议）；
  ③ 撤掉这 5 道（量子 × 1–10 nm 格从 10 掉到 5）。已记入 findings，测试会盯着这个决定不许悄悄消失。
- **查出并已修（25 条，`templates/family-manifest.json`）**：12 道题的许可字段是空的（OE62 5、COD MOF 3、PDB 1AA5 4）；
  **13 道 SAMPL9 题记成了 MIT**——MIT 只覆盖代码，主客体结构与 ITC 实测表属"其余材料"，是 CC BY 4.0
  （SAMPL9 的 README 原话：代码 MIT、其余材料 CC BY 4.0；本仓库 `docs/pilot-chem.html` 早就写对了，是族实例的字段记反了。
  同样把 5 条还写着「(MIT License)」的来源说明一并改了）。**已发布数据要等 11/05–11/08 重跑才生效**，
  `tests/test_license.py` 里按 `PENDING_RERUN` 的老办法列着这 25 个实例号，重跑后会变红、提醒删名单。
- **逐词比对**：49 张证据／设计卡在考生那里可见的句子，全部与论文全文逐词比过（**0 张未检**）。
  最长连续相同 **12 词**（`filip2014-rbcs.json`），没有一张到整句。≥8 词的 **16 张**进 L1 改写清单，
  其中 **8 张来自不允许转载原文的来源**（Filip 2014 版权归出版方、Jiang 2015 / Rasmussen 2011 作者稿、
  Cao / Kerelsky / Cottet 的 arXiv 非独占）优先。
- **一处许可对不上**：Rando 2025（Chem. Sci.）仓库记作 CC BY 4.0，论文自带的 JATS 许可块写的是 CC BY 3.0。
  以出版方页面为准，上传前确认后统一改（改卡片会变动已发布资产哈希，和重跑一起做）。
  11-02 没有顺手"修"它：两个版本都允许再分发，差别在署名条款措辞，选哪个是人的判断。
- **四个 arXiv 预印本说清楚了一件事**：arXiv 非独占许可是作者授权 arXiv 分发，**不是**授权第三方转载。
  这四篇一个字都没转载，依据是"事实与数值不受版权保护"，不是依据许可。

- **许可记录放在没被哈希固定的文件里**：`docs/data/family-workbench.json` 的 `input_hashes` 覆盖 208 个已发布资产，
  改它们会让 `evaluation/exam.py` 的附件校验失败，所以每条许可原话抄在资产旁边的 `sources.json`（不被哈希覆盖），
  资产与 trace 一个字没动。原先没有 `sources.json` 的三处新建了：`docs/assets/families/conformers/`（QM7-X）、
  `docs/assets/families/hostguest/`（SAMPL9）、`docs/assets/qa/sources-oe62.json`（OE62，逐题对到 CSD 代号）。
  一条测试强制这些抄录与 `license-statements.json` **逐词一致**——写测试当天就抓到一处漂移（QM7-X 的格式转换说法）。
- **LICENSING.md 的四张表改成生成的**：`<!-- audit-summary -->`、`<!-- audit-classes -->`、`<!-- audit-sources -->`、
  `<!-- audit-statements -->` 四个标记区间由 `tools/export_license_audit.py` 重写，一条测试把表钉在生成结果上，
  手改表格会变红。沿用 MEETING_2026-11-04.md 里 `scale-plan` 标记块的办法，防数字漂移。

### 本线收尾（2026-11-02）

- **已提交推送**：`df0474f`（审计 + 3000 道算术）与 `fbf6c77`（逐来源许可页面核对），都在 `origin/main`，没有 force。
- **验证**：完整测试 **491 项 OK**（2568 秒）；因为后台跑启动后又改过 LICENSING.md 的散文，`tests.test_license` 单独复跑 22 项 OK；
  `tools/check_links.py` 4509 条链接、内部 3553、坏链 0。
- **这条线不再有可程序化推进的部分**，剩下的四件事都要人或外部批准，不要在没有这些答复的情况下接着改许可代码：

  | 待决 | 卡在谁 | 什么时候 |
  |---|---|---|
  | OE62 的 CC BY-SA 4.0 路线（① 整库 / ② 主库 CC BY + 5 道子集（建议）/ ③ 撤掉 5 道） | 导师 | 11/04 组会 |
  | Rando 2025 的 CC BY 3.0 vs 4.0（两版都允许再分发，差别在署名措辞） | 人 | 上传前，和重跑一起改 |
  | COD 的引用要求（52 道里 43 道受影响），数据卡怎么写 | 人 | 冻结前 |
  | 16 张 ≥8 词逐词相同的卡改写（其中 8 张来源不许转载，优先） | 用户（L1 审核） | 11/05 起每天 30 分钟 |

- **等 11/05–11/08 的 A1 重跑才生效的**：25 条许可修正进已发布数据（之后删 `PENDING_RERUN_BLANK` / `PENDING_RERUN_MIT`）；
  SAMPL9 / QM7-X 题的 `asset_record` 字段会新增指向这三个新 `sources.json`（本次只改仓库记录，已发布数据未重跑，这是预期差异，没有测试钉它）。

### 3000 道的算术

- **做了什么**：新增 `tools/export_scale_plan.py` → [docs/data/scale-plan.json](docs/data/scale-plan.json)，
  并把表写进 [MEETING_2026-11-04.md](MEETING_2026-11-04.md) 的标记区间（手写数字会被 `tests/test_scale_plan.py` 的 8 项测试查出来）。
- **结论不变：按现在的规则和来源，3000 道达不到。** 三处上限：来源数（`max_per_source` 8 → **557** 道；15 → 978）、
  每族 60 × 52 族 = **3120**（3000 道等于每族做满 57.7，没有余量）、论文族每篇只出 **3.78** 道。
- **修正了 10-24 交接文件里两个已经漂掉的数**：结构分组是 pdb 10 + cod 17 + **molecules 36** + assemblies 12（不是 39），
  枚举行里共 **78** 个结构；3000 道按今天每结构 7.14 道的产出要 **≈ 420 个结构**（不是 ≈330），改 cap 15 则 ≈ 239 个。
- **族的分组**（52 = 19 + 10 + 23）：可枚举 19 族、数据库驱动但没写枚举器 **10 族**、论文驱动 23 族。
  那 10 族写了枚举器就能跟结构一起扩，等于提高每个结构的产出——这是除下载之外第二条能动的杠杆（记作 E1）。
- **论文题 30% 的代价**：900 道论文题 ≈ **238 篇**论文的手工卡（现有 27 篇）。
- **选题规则本身还是旧目标**：`docs/data/batch-plan.json` 的目标仍是 1230 道，R1 必须按新目标重写。

## W3：评测骨架（2026-11-02，Claude Code 会话，模型 claude-opus-5）

- **做了什么**：新增 `evaluation/`（`exam.py` 出卷、`scoring.py` 判分、`providers.py` 作答者、`run.py` 一次运行）与 `tools/run_eval.py`。**没有跑任何真模型**，也没有接任何 API。
- **只给考生包**：题干、范围、附件内容、四个选项或数值作答要求。**实例号不进提示词**——`FA-SREL-7029-SAME` 这类实例号本身就是答案。发现 **56 道题的附件名就是实例号**（`FA-PEAK-B5H9-cell.txt`，来自 `crystal.py` / `extinction.py` / `diffraction_design.py` 用 `spec['id']` 命名），harness 在提示词里改成普通名字（`cell.txt`）；已核实没有任何题干引用这些名字，改名也不重名，所以不必重跑运行。答案只在 `scoring.py` 里加载。
- **两个维度，每次只变一个**：form（`choice` 336 道 / `numeric` 186 道）、setting（`coords` 不许跑代码 / `coords+code` 可跑代码 / `renders` **未实现，调用即报错并说明只有 169 道有坐标文件可渲染**）。X1 那个"三种证据模式"对照因此不用改骨架就能做。
- **判分按规则，不用模型当裁判**：选择题比字母，数值题按记录的容差比数；**读不出的回答记 `unparsed`，不计入错误**。报告按能力、族、领域和公布的 16 格汇总（格的归属直接取 `prototype-progress.json`，不另算，免得和覆盖页对不上）。
- **基线（白给分的量尺，已跑）**：

  | 作答者 | form | 题数 | 答对 | 读不出 | 得分 |
  |---|---|---|---|---|---|
  | seeded（按题号定死的随机字母） | choice | 336 | 83 | 0 | **0.247** |
  | always-a | choice | 336 | 74 | 0 | 0.220 |
  | blank | choice | 336 | 0 | 336 | 0.0 |
  | seeded | numeric | 186 | 0 | 0 | **0.0** |

  **四选一有 22%–25% 是白送的，数值题是 0%。** 这是"我们是四选一、别人是开放作答"这条弱点的直接答案：同一批题的 186 道有数值版，可以两种一起报。
- **防把基线当成绩**：记录里写 `answerer`（作答者自报的名字）、`answerer_is_a_model`、`model_calls`；基线三项分别是 `baseline-*`、`false`、`0`，CLI 也会额外提示一行。要跑真模型得先接 provider（要 API 密钥与预算，仓库不内置密钥、不自己联网）。
- **测试 `tests/test_eval.py`（13 项，总数 448 → 461）**：提示词不含实例号与任何教师侧字段；336 道全部出卷且附件哈希逐个核过；被改名的附件不得在题干里被引用；`renders` 必须报错而不是降级；读不出记 unparsed；满分卷判 1.0、随机基线落在 0.15–0.35；数值题容差边界两侧判定相反；每道题都落在公布的 16 格里；**`evaluation/` 不得 import 出题代码**（与独立检查器同一条规矩，AST 扫描）。
- **记录写到 `runs/eval/`**（不进 Git）。题库未改动：active 仍 336，最新运行仍 `runs/family-pilot-v42`。

## 附件名里写着答案：8 道（2026-11-01，Claude Code 会话，模型 claude-opus-5）

- **怎么发现的**：用户翻 W1 文件夹时问"`1EHZ-1EHZ-design-excerpt.pdb` 这种文件是什么"。那个名字本身只是难看（生成器拿实例号尾巴当第二段，`FA-FD-1EHZ` 的尾巴还是 `1EHZ`），但顺着查下去发现**枚举实例的尾巴是正确答案的残基号**。
- **缺陷**：`disulfide_design` 与 `fret_design` 共 8 道（BND016–BND023）。`EN-1A6M-DS-2-6` → 附件 `1A6M-6-design-excerpt.pdb`，正确答案 `Leu2–Glu6`；8 道全中。文件名还印在题干的"附件："行里，**模型不打开文件、只读题干挑含这个数的选项就能全对**。这些资产也已经发布在网站上。
- **改了什么**：`task_families/protein_design.py` 改用链号命名（`1A6M-A-design-excerpt.pdb`），不再碰实例号。**已发布的资产仍是旧名，要等下一次重跑（11/05–11/08 的 A1 扩充）才真正消失**，这次没有重跑。
- **补了 3 项测试**（`tests/test_qa_folders.py`，总数 445 → 448）：① 已发布数据里不得出现新的"只属于正确项、又出现在附件名里"的词或数（"四个候选各一个文件"的 34 道按规则排除）；② `PENDING_RERUN` 里这 8 个必须**仍在泄露**——重跑修好后这条会红，提醒把名单删掉，名单活不过问题本身；③ 用修好的生成器重建这 8 道，名字必须是 `<PDB>-<链>-design-excerpt.pdb` 且不泄露。
- **另查出 QNP022 题干自带答案**：问"涡旋晶格间距是多少 nm"，题干写着实测晶格常数 0.855 μm，正确项 855.0 nm，附件里 97 个涡旋坐标用不上。**这是题目设计问题，改名没用**，留到重跑那次改题。
- **审计还不完整，别当已经查干净**：只扫了"附件名里的数字/词"和"题干里的数字"两类；QNP022 那种跨单位的是手工发现的，脚本抓不到。要查干净得写专门的检查器（题干 + 附件名 + 附件内容对四个选项，含单位换算），**还没写**。
- 题库未改动：active 仍 336，最新运行仍 `runs/family-pilot-v42`。

## W1：每题一个本地文件夹，336 个（2026-10-30，Claude Code 会话，模型 claude-opus-5）

- **导师原话**："每一个题目就是你做一个 folder"，里面放 `info.json`（怎么抽的、原创性、locator、evidence）、论文原文、target 结构、source 文件。动机是第 25 条："你现在什么都没有，然后不知道题怎么来的，这个审核不了。"
- **放在本地 `D:\GeoBench-data\qa\`**（用户 2026-10-30 定，不进 Git）：仓库只放生成工具 `tools/export_qa_folders.py`，可重复跑、幂等（只在内容变化时落盘，第二遍写 0 个文件）。已生成 **336 个文件夹 / 2517 个文件 / 14.3 MB**，另有 `index.json` 总表。
- **每个文件夹**：`info.json`（导师要的四个字段 + 分类 + 未审核状态 + 站点链接）、`source/SOURCE.txt`（引文、可点链接、许可、归属、附件哈希）+ 论文全文副本（**15 道指针卡题有本地 XML**，其余题的来源是数据库或 arXiv/期刊，本机没有全文）、`student/`（`question.txt` 与 **485 个附件副本**，与考生看到的一致）、`reviewer/`（`answer.json`、`locators.json`、`limits.txt`）。
- **答案不进 `info.json` 和 `student/`**：`info.json` 只写"值在 `reviewer/locators.json`"、"答案在 `reviewer/answer.json`"，实测值、重算量与答案位置都移到 `reviewer/`。原因是整个文件夹若被整包喂给模型，根目录的文件会被读到。
- **发现一个评测时必须避开的坑**：部分实例号本身编码了答案（如 `FA-SREL-7029-SAME` 的正确答案就是 "same"），而实例号出现在 `info.json` 与公开的工作台链接里。**W3 跑模型时只能给 `student/`，不能给实例号**，已写进测试注释与交接文件。
- **originality 如实分档**（按归属说明里的原话判，不猜；先按更具体的变换措辞判，再看是否点名数据库）：原样照抄 94、按说明约简 63、**本项目生成坐标 55**、点名数据库但未写变换 39、论文证据无坐标 27、CIF 对称操作展开 17、刚性旋转平移 15、论文实测值无坐标 15、格式转为 XYZ 11。其中"本项目生成坐标 55 道"正是导师第 6 次会质疑的那一类，现在每题的 `info.json` 都写明。
- **测试 `tests/test_qa_folders.py`（5 项）**：每道题都有文件夹与四个字段、`coordinates` 不得是 `see_statement`、独立检查必须 pass；`info.json` 与 `student/` 不得出现 `is_correct`/`correct_label`/`option_audit`/`measured`/`excluded_candidates`，也不得有任何字段等于某个选项的值；目录里每个附件都在 `student/`；第二遍跑写 0 个文件。测试把文件夹建在临时目录，不碰 D 盘。
- **仍缺的**：① 29 道题的 `checks` 里没有逐题的 `limits` 说明（`extent_choice_v2` 15、`named_bond_angle` 7、`backbone_torsion` 7）——族级 limits 在 `reviewer/limits.txt` 里有，逐题说明要改三个族的生成代码并重跑运行，留到下一批；② 非指针卡题没有本地论文副本（arXiv/期刊 PDF 未下载，**要用户批准**）；③ 5 道 SAMPL9 题缺行级 locator。
- **题库未改动**：active 仍 336，最新运行仍 `runs/family-pilot-v42`；本次只加工具与测试（出题系统页公布的测试数 440 → 445）。

## W0：修掉"点开链接是空的"，并把全站 4486 条链接查了一遍（2026-10-30，Claude Code 会话，模型 claude-opus-5）

- **第 8 次会议现场的问题**：导师点开 CND022 / CND023 的"题型工作台记录"链接，页面是空的（报错条"记录加载失败：Cannot read properties of undefined (reading 'ability')"）。当场怀疑是"推送后没更新"，实际不是。
- **真因**：`docs/families.js` 里有一份**手写的 49 个族名列表**当下拉选项用；10-19 新增的 3 个族（`design_choice`、`reaction_geometry_target`、`reaction_mechanism_choice`）没写进去，所以 `fam-select.value = 'design_choice'` 赋值无效（没有这个 option），渲染到 0 个实例时 `teacher.ability` 抛错。**受影响 20 道题**（design_choice 15、reaction_mechanism_choice 3、reaction_geometry_target 2），Excel 审核表里写的是同样的链接。
- **改法**：族下拉改为**从运行数据推导**（按 感知→推断→设计、再按名称排序），页面里不再出现任何族名；`?instance=` 找不到时在题头明确写"链接请求的实例 X 不在本次运行里……下方显示的是另一个实例，不是你点进来的那一道"，不再静默显示别的题。RUNBOOK 第 5 步删掉"网页族顺序加名"，第 11 步加链接检查与 localhost 预览。
- **新工具 `tools/check_links.py`**：把网站给审核人的链接全查一遍——目标文件存在（**按大小写逐段核对**，Windows 不区分大小写但 GitHub Pages 区分）、`?instance=` 在本次运行里、`?qa=` 在目录里、`?unit=` 在审核队列里、`#片段` 在目标页上有对应 `id`/`data-view`、GitHub blob 链接的路径在仓库里存在。坏链返回非 0。
- **结果**：扫到 4486 条链接——内部 3548 条**坏链 0**（修前 20 道题的工作台链接无效）、页面自己按 hash 路由的 1 条（`builder.html#M5`）、外部 937 条（去重 128 条）。Excel 审核表里的 502 条链接逐条验过，全部可解析。
- **外部链接 `--online` 实查 128 条**：14 条取不到，逐条看过都不是坏链——9 条是 doi.org / iucr.org 对 HEAD 请求返 403（浏览器能开）、2 条是本机证书库验不过 wwpdb.org、1 条超时但改 GET 返 200、1 条（`PMC22352/fullTextXML`）是 `bio-batch-sources.json` 里**早就记着 `"error": "HTTP Error 500"`** 的失败下载记录，属于如实留痕。
- **顺着"所有题都检查一遍"又抓到两个坏链，比原来那个影响更广**（都不是生成的题有错，是页面把数据当链接用）：
  - ① **151 道题的"原始来源 ↗"是死链**。`docs/app.js` 写的是 `href="${esc(q.source)}"`，而 423 道里有 151 道的 `source` 是**引文字符串**（`Blom …, doi:10.3390/molecules21010016 (Europe PMC PMC6274253)`），整段被当成相对 URL，点了必然 404。新增 `docs/sources.js`：只有真 URL 才做链接，否则从引文里取——内嵌 URL → `doi:`／`DOI` → PMCID → arXiv id → 该来源的资源页；引文全文照常显示在下方。改完**336 道在题池里每一道都有可点的来源链接**（原来 151 道点了是 404），题目卡片页同样加上（卡片页原来只是显示文字，不算坏链）。
  - ② **346 道题的"许可文本"链接指向 SAMPL9 的许可**。模板写了 `q.attributionLicenseUrl||'data/SAMPL9-LICENSE.txt'`，只有 77 道题有自己的许可 URL，其余（PDB CC0、COD 公有领域、QM7-X CC BY、论文 CC BY）全都落到这个兜底，等于对外宣称了错的许可。改为**只有有许可 URL 时才给链接**，没有就只显示归属文字，不编。
- **另记一处不算坏但容易误解的**：`cards.html#<题号>` 只在**整页加载**时生效（`cards.js` 读 `location.hash` 一次，不监听 `hashchange`），同页改哈希不会换卡。链接检查器把这类"页面自己按 hash 路由"的片段单列，不当坏链。
- **逐题实点验过**：`python -m http.server 8765 --directory docs` 起本地站，在浏览器里打开导师点的那条 `templates.html?instance=FA-DES-TWZ-DABCO#workbench`——族下拉 **52 个选项**（修前 49）、题干/选项/答案/独立检查结果/来源与许可/附件都在；再在页面里把 **52 个族 × 336 个实例**全部切过一遍，无异常、无控制台报错、每道题都有题干、答案和干扰项审核表。
- **回归测试 `tests/test_docs_links.py`（6 项）**：钉住"下拉由数据推导"、"页面里不得写族名列表"、"目录里每道题的 `?instance=` 都在运行数据里"、"内部链接 0 坏链"，并反向验证检查器真能抓到不存在的实例、文件、锚点和大小写不符。
- **完整测试套件暴露的一个连带项**：出题系统页会公布"N 项自动测试"，这个数由 `tools/export_system.py` 数 `tests/` 里的 `def test_`。新增 10 项测试后 `tests/test_system_page.py` 立刻失败（430 ≠ 440）——**加测试必须重跑 `tools/export_system.py`**。顺手把 `tools/check_links.py` 与 `tests/test_docs_links.py` 登记进 `templates/system-pipeline.json` 第 12 步（保证、命令、文件哈希都在页面上），已在本地页面点开第 12 步确认显示。
- **题库未改动**：active 仍 336，最新运行仍 `runs/family-pilot-v42`；本次只改页面脚本、文档与新增工具/测试。
- **顺带记下、留给 W1**：论文类题的 `source` 里只有 `doi:10.3390/...` 和 `PMC…` 文本，**没有可点的链接**；导师明确要"原始文档的 link 肯定要给的"，这条并进 W1（每题一个文件夹 + `SOURCE.txt`）一起做。

## B1e：设计族支持对数量与温度量的绝对裕度（2026-10-24，Claude Code 会话，模型 claude-opus-5）

- **为什么**：`design_choice` 原来只有"候选与阈值至少差 1.2 **倍**"一种裕度。对有真实零点的量（结合常数、吸附量、分离因子、通量）合理，但对**对数量**（log K：对数之比不是常数之比）与**摄氏温度**（53 °C 与 46 °C 只因零点位置而差 1.16 倍）毫无意义，卡住了好几篇已分拣为可用的论文。
- **做法**：约束上新增 `margin_kind`，默认 `ratio`（向后兼容，16 张已有卡不受影响）；`absolute` 按性质本身的单位判 \|value − threshold\| ≥ margin，适用于 log K、Tm（°C）、能量 kJ/mol、可为负的 ΔTm。出题端 `clear_of()` 与独立检查器 `far_enough()` **两端各自实现**；非法裕度（绝对 ≤ 0、倍数 ≤ 1、倍数配零阈值、未知种类）两端都报错。
- **测试** `tests/test_paper_design.py:MarginKindTests`（7 项）：每个数例都要求两端判定一致；并钉住"倍数裕度在摄氏温度上尺度相关"——同样 1.2 倍，在 59 °C 上拒绝 1.5 K 的间隔却接受 10 K 的间隔。登记表 `templates/registry.json` 的 `four_choice_validation` 与 `limits` 已写明两种裕度的适用范围。
- **真实论文验证用例（已写卡，未入库）**：`kim2024-ace2-disulfide-ptr`（Kim 等，*Int. J. Mol. Sci.* 2024，PMC11432317，CC BY）。可溶性 ACE2 引入二硫键，表 1 同时给 Cα 距离与实测 Tm；目标 **Tm ≥ 59 °C、绝对裕度 2 °C**，答案 I54C/K341C（61.2 °C），四个候选与阈值相差 2.2 / 3.6 / 9.7 / 13.2 °C。四个候选的 Cα 距离都落在原文的 4.5–7.0 Å 窗口内，所以答案由"钉住柔性长环还是本已刚硬的螺旋"决定；天真启发式"钉两段螺旋最稳"会选错，与原文实测结论一致。4 个答案位置均可出题、答案唯一、独立检查通过、无泄漏词；**是生物域设计题**（现有设计题几乎都在化学域）。
- **未入库**：入库需跑整条流水线（新运行 + 导出 + 第 9–10 步 + 完整测试，约 1.5–2 小时），攒到下一批一起做。**题库未改动**，active 仍为 336，最新运行仍为 `runs/family-pilot-v42`。
- **B1e 解锁的论文（下一批可用）**：PMC9570233（磷脂酶 D，t1/2 与 Tm）、PMC4935852（碳酸酐酶 Tm）、PMC8911665（杯[4]芳烃 log K）、PMC7418101（咔唑大环环大小 × log Kass，17 受体 × 5 羧酸根）、PMC12153104（18 元大环 log K 与镧系离子半径）、PMC12879178（杯[4]芳烃构象异构体 log K°）、PMC9064442（柱芳烃 log K）。其中 PMC7418101 与 PMC12153104 的"环大小/离子半径"判据最接近纯几何。

## B3 第二段：再写 6 张卡，9 道新设计题入库，active 336（2026-10-23，Claude Code 会话，模型 claude-opus-5）

- **用户 2026-10-23 决定**：先不做人工审核，先把题量做够，审核留到后面。依据是入库从来不要求人工审核——336 道的 status 全是 `pending_human_audit`，网站显示"待独立人工审核 336 · 正式审核通过 0"。原则 3 限制的是"批量生成前先过 L1/L2"，用户明确选择承担该风险（若导师否掉题型形式，写卡的时间要重花；代码返工是自动的）。
- **新写 6 张卡**（与第一段 3 张合计 9 张）：CeuE 铁载体连接链长、合成凝集素糖环取代基取向、棱柱芳烃自填充空腔、双卟啉分子钳 ×2（同表同四主体、换客体后答案反转）、沸石膜孔径、柱[5]芳烃链长、半葫芦[8]脲客体体积、封闭空腔二肽。九张都通过解析与独立检查，4 个答案位置都能出题且答案唯一；逐张的几何判据、目标与保留意见见 [HANDOFF_2026-10-21.md](HANDOFF_2026-10-21.md) 第 1 节。
- **比计划的 10–12 张少，三道硬门槛**（都不是找不到论文）：① 裕度规则等价于"某列最大值 ≥ 1.44 × 第二大值"，扫过 27 篇后许多表的数值只差 1.1–1.3 倍；② 化合物编号与名字的对应只画在图里（配位笼 18 个异构酮、杯[6]芳烃的轴 3d⁺ 等），按规则不得由图推断；③ log K 与 Tm 这类量用倍数比较没有意义，要先做 B1e。
- **又修两处数值解析错误**（都会静默算错）：`>10^4` 被读成 **10**（差 1000 倍，方酰胺论文表 2 的硫酸根即此写法）；`1.59/0.38`（一格两个数）被读成 1.59。与第一段的"无指数 × 10"一起由两端拒绝并加测试；**已有题目不含这些写法，不受影响**。
- **运行 runs/family-pilot-v42**：生成 336/337（唯一失败仍为 FA-CONF-7063-max_dipole），独立检查 336/336；**v40 的 327 道逐字节不变**（四个运行文件逐条比对）。导出完整重放通过，入库 `--date 2026-10-23`，第 9–10 步全部 14 个脚本通过。

- **v41 作废**：完整测试抓出三处学生包泄漏（写卡用词，不是科学错误）——`rules out` 里的 `rule`、`Rebek's rule`、候选描述里写了 `binding constant`。改措辞后重跑 v42，与 v41 相比只有这 3 道题变化。写卡前必须避开两份词表：引擎的 `is_correct/correct_label/reason/rule/rank`，设计族的 `selectivity/uptake/binding constant/association constant/Ka`（只查候选描述与选项）。
- **入库时发现必须补的一步**：`subdomain_map.py` 与 `export_cards.py` 因新题缺子领域归类而失败（`KeyError: No structure rule for BND024`）；9 道题写入 `templates/subdomain-draft.json` 的 `assignment.instance`（草案升 v0.2.1）后通过。新题入库必须同时写这一步。
- **结果**：active **336**；能力 感知 114 / 推断 144 / 设计 78；**设计题占比 21.1% → 23.2%**；领域 生物 105、化学 92、材料 81、物理 58；新题号 CND020–026、BND024、MND015；**有题的叶子 46 → 48**（新填 C4c 分子笼与自组装、M4c 沸石）；有题的像素仍 44；格式检查仍 21 道低严重度；336 道全部四选一；全部 `pending_human_audit`。
- **已知不均**：9 道题全部落在 0.1–1 nm 档、其中 7 道在化学域（该格原有 50 道，最满）。超分子结合几何本身是亚纳米尺度，占比改善但空白格子不减少。

## B3 第一段：分拣 174 篇强档论文，试写 3 张指针卡（2026-10-23，Claude Code 会话）

- **模型身份**：本会话前半段（B2、B2b、分拣）报告的模型为 claude-opus-5-5，写卡与测试这一段报告为 claude-opus-5；按 AGENTS.md 如实记录，不确定处不臆测。用户 2026-10-23 决定由本会话承担分拣与写指针，不调用外部或付费 API。
- **分拣**（`docs/data/paper-triage.json`，含逐篇理由，注明"未经人工审核，供 L1 核对"）：174 篇强档中**设计可用 33、证据可用 31、待核对 4、不可用 106**。不可用原因：只变条件不变结构 21、决定因素非几何 20、与文献/方法比较表 19、计算值 14、偏离主题 12、其他 11、变体少于 4 共 9。按查询，主客体最高产（23 篇可出设计题）。判断依据只有摘要开头与强档表的表题/表头/行名（`runs/b3-digest-v01`），未读全文，所以"设计可用"只表示值得写卡。
- **三张指针卡**（`docs/assets/families/design/pointers/`，均 CC BY）：CeuE 铁载体连接链长 4/5/6/8 原子（Kd ≤ 15 nM → Fe-5-Lic）；合成凝集素与糖环取代基的平伏/直立取向（Ka ≥ 1 × 10⁴ → 葡萄糖醛酸）；棱柱芳烃自身空腔被烷基链填掉 84–90%（Ka ≥ 1 × 10⁹ → PrS[5]nPr）。三张都通过解析与独立检查，4 个答案位置都能出题且答案唯一。
- **新增解析能力**（出题端与检查器各自实现，6 张旧卡逐字节不变）：两行表头的列路径；行标签在指定列（首列只是编号时）；拒绝两种会被读错的写法——没有指数的 `× 10`、千分位逗号。
- **看真实表格后发现的三件事**：① `design_choice` 只适用于正的成比例量，log K / Tm / ΔG 用"至少差 1.2 倍"无意义，两篇分拣为可用的论文实际要先改族代码（记为 B1e）；② `parse_display` 原会把 `(4.8 ± 0.4) × 10` 读成 4.8，现有题目不受影响，已由两端拒绝，彻底修复记为 B1d；③ 客体身份常只画在图里——棱柱芳烃另一列有 10⁵ 倍的反转可出第二题，但该客体身份只在图中，按规则不用。
- **题库未改动**：没有入库、没有改 manifest、没有新的 family-pilot 运行，active 仍为 327，最新运行仍为 `runs/family-pilot-v40`。三张卡的保留意见逐条写在卡的 `notes` 与 HANDOFF_2026-10-21 第 1 节，待 L1。

## B2b：收紧检索、压低药理噪声（2026-10-23，Claude Code 会话，模型 claude-opus-5-5）

- **查询式 v0.2.0**（`templates/paper-search.json`，改动写在 `changes` 字段）：主客体查询只留超分子主体词（去掉单独的 "receptor(s)"）；多孔与层间距查询补复数和同义词；共用过滤排除标题含抗肿瘤、抗病毒、细胞毒、药理学、in vivo 等词。
- **预筛诊断量** `strong_pharma_like`（只计数，不改分档；不认单独的 "receptor"，以免误伤超分子阴离子受体）。同一批论文上：强档中像药理的 **44 / 187（24%）→ 12 / 129（9%）**；已知好样本 3/3；被去掉的强档中只有 1 篇对口（PMC10445465，XML 已在本地）。
- **检索** `runs/paper-search-v02`：598 篇，比 v01 新增 140 篇；用户 2026-10-23 批准下载，得 139 篇（PMC10098494 服务器持续返回 500）。D 盘候选目录共 769 个 XML、97.3 MB。
- **预筛** `runs/paper-prefilter-v08`（B3 的输入）：266 篇保留，**强档 174（像药理 13，7%）**、仅形状 83、排除 9；强档按查询：主客体 85、多孔分离 42、层间距膜 21、链长 18、环大小 8、二硫键工程 3。v05–v07 为中间版本。
- 强档里仍有少数计算值表，预筛不区分实测与计算，留给 B3。新增测试 1 项（诊断规则）；**题库未改动**，active 仍为 327。

## B2：检索候选论文并用代码预筛表格（2026-10-22，Claude Code 会话，模型 claude-opus-5-5）

- **检索**（只查元数据）：Europe PMC 官方 REST 接口，查询式与过滤条件在 `templates/paper-search.json`（开放获取、CC BY、全文在 Europe PMC、排除综述、2015–2026），工具 `tools/search_papers.py`。6 组查询（主客体、多孔分离、链长、环大小、二硫键工程、层间距膜）共 633 篇，**已用过的 3 篇设计题论文全部找回**（召回检查，见配置 `known_good`）。结果 `runs/paper-search-v01/`。
- **下载**（用户 2026-10-22 批准"全部下载"，并要求放 D 盘）：630 个 JATS XML，共 80.3 MB，来自 Europe PMC `/{PMCID}/fullTextXML`，全部 CC BY。实际存放于 `D:\GeoBench-data\paper-candidates\`，仓库内 `inputs/paper-candidates` 是指向它的目录联接（与 `runs/` 相同做法；不得用 `rm -rf`）。每个文件的来源、大小、SHA-256、日期记在该目录 `SOURCES.json`。首次 5 个网络错误，续传后 630/630。
- **预筛** `tools/prefilter_tables.py`（只解析不执行）：保留"至少 4 行数据、至少 1 列 4 个以上数值，且表头或表题写明单位或测量量"的表，再按关键词分档（表题为精修统计、模拟、对接、药代、配方、文献比较等 → 排除；表题或列名出现结合常数、选择性、吸附量、Tm 等 → 强档；其余 → 仅形状）。结果 `runs/paper-prefilter-v04/`（含 `candidates.md` 可读清单）：
  - 630 篇中 232 篇全文无表格（数据在图或补充材料），86 篇有表但形状不符，**312 篇保留**；其中 **强档 187**、仅形状 100、排除 25。
  - 按查询的强档数：主客体 106、多孔分离 34、链长 22、层间距膜 17、环大小 8、二硫键工程 3。
- **校准时修掉的三处问题**：表题里写单位、列名是化合物名的表（Rando Table 1）原先被漏掉；出版社把上标套两层（`<sup><sup>–3</sup></sup>`）渲染成 `^^-3`，`tools/jats.py` 与 `checkers/paper_sources.py` 同步改为只加一个 `^`（6 张解析卡逐字节不变）；测量量关键词只认单数（"constants" 不命中），新测试抓出后改正。v01–v03 为中间版本，保留不删。
- **已知局限**：强档里约三分之一偏药理（受体结合 Ki、IC50），主要来自主客体查询里过宽的 "receptor"、"cavity"（会匹配 oral cavity）等词；收紧查询记为搁置想法。预筛不判断几何是否决定性质、数值是实测还是计算——那是 B3 与 L1 的事。
- 新增 `tests/test_paper_search.py`（11 项，不联网）；系统页统计已重新导出。**题库未改动**，active 仍为 327。

## B1b：6 道设计题改由解析卡生成，运行 v40（2026-10-21，Claude Code 会话，模型 claude-opus-5-5）

- **做了什么**：`templates/family-manifest.json` 中 CND014–017、MND013–014 的 `asset` 从手抄卡换成 `docs/assets/families/design/resolved/*-ptr.json`（实测值由代码从论文 JATS XML 读出），`source` 写明指针卡与解析卡。题号、实例号、目录号都不变；没有用 admission-map 的 supersede（那是给重做旧题用的）。出题代码与检查器代码均未改。
- **运行 runs/family-pilot-v40**（种子 geobench-family-v1，与 v39 相同）：生成 327/328（唯一失败仍为 FA-CONF-7063-max_dipole），独立检查 327/327。
- **与 v39 逐条比较**：学生包 327/327、数值学生包 186/186、阶段记录 327/327 完全相同；答案键 321 道相同，6 道设计题只在卡片编号、原文位置、资产哈希、来源说明四处不同，正确答案与选项审核不变。
- **导出与入库**：`export_family_workbench.py`（完整重放通过）→ `admit_family_instances.py --date 2026-10-21` → 第 9、10 步全部导出脚本。catalog 中每条记录的运行号与审核日期按惯例刷新为 v40 / 2026-10-21，其余改动只有这 6 道的来源说明；行尾保持 CRLF。
- **结果**：active 仍为 327，能力 114 / 144 / 69，格式检查仍 21 道低严重度，子领域统计不变。
- 旧手抄卡 `docs/assets/families/design/*.json` 保留（v39 及更早的运行要用它们重放）。

## 主线完成：设计卡的实测值改由代码从论文 XML 读取（2026-10-21，Claude Code 会话，模型 claude-opus-5-5）

- **做法**：6 张设计卡各派生一张指针卡（`docs/assets/families/design/pointers/`），每个实测值不再手填，而是指向原文的**表格单元格**（vincent2025、rando2025 氯仿）或**正文短引文**（chetry2026 全部；rando2025 乙腈值来自补充材料 Table S3，指向正文引用它的那句）。`tools/resolve_design_cards.py` 用 `tools/jats.py` 从本地 XML 读出数值，写成普通设计卡（`docs/assets/families/design/resolved/`）；出题端 `paper_design.py` 不改。XML 不入库，所以解析放在出题之前，出题与重放不需要 XML。
- **独立检查** `checkers/paper_sources.py`（minidom，另写一套读法，不导入 `tools/`）：XML 哈希一致；解析后的卡片除数值外与指针卡完全相同；单元格逐字一致；引文在该节恰好出现一次；**引文前最近的候选名必须是该候选**。
- **结果**：3 篇论文的 **40 个实测值与原来手抄的转录逐个一致**；由解析卡生成的 6 道题（CND014–017、MND013–014）在 4 个答案位置上题干、选项、答案、附件都与原卡片生成的相同，独立检查通过；篡改测试（改一个单元格、改正文一个数、把数挂到别的候选、解析后改卡片、XML 哈希不符）全部报错。新增 `tests/test_design_sources.py`；没有 XML 的机器上相关测试跳过并注明原因。
- **完整测试 407 项**：首次运行 406 项通过、1 项失败——`test_system_page` 要求改代码后重新导出系统页统计（测试数 394 → 407、代码行数），按 RUNBOOK 第 10 步运行 `tools/export_system.py` 后该项通过；`docs/data/system.json` 只变了这三个统计数。
- **途中修掉的两处问题**（都在新代码里，不涉及论文）：`5.1 × 10^5` 用浮点算会得到 509999.99999999994，改为 Decimal 取最近浮点；Windows 控制台打印 `×` 出错，改为 UTF-8 输出。
- **保证不了**：所选的列或句子是否真是卡片说的性质与条件（L1）；候选结构描述里的数（如孔径）和 `paper_choice_locator` 仍是手写。
- **题库未改动**，active 仍为 327，最新运行仍为 `runs/family-pilot-v39`；6 道题仍由原卡片生成，是否切换见 HANDOFF_2026-10-21 第 2 节 B1b。下一条线由用户从该节挑选。

## 定下当前唯一主线（2026-10-21，Claude Code 会话，模型 claude-opus-5-5）

- 用户定的工作方式：**一次只做一条线**，其他想法写进交接文件搁置，主线完成前不做。
- 当前主线：论文表格 → 单元格指针卡片（方案 B 第一段），用现有 3 篇设计题论文的 JATS XML，验证由指针卡片重新生成的 6 道设计题与 v39 完全一致。详见 [HANDOFF_2026-10-21.md](HANDOFF_2026-10-21.md) 第 1 节。**第 1 步已完成：3 个 XML 已在本地，校验和一致，无需下载；下一步写 JATS 解析器。**
- 搁置的想法（喂结构扩设计题、SAMPL 路线②、选题规则重写、评测工具链等）、要问导师的两个问题，以及设计族与枚举器的容量分析，见同一文件第 2、3 节。
- **题库未改动**，active 仍为 327，最新运行仍为 `runs/family-pilot-v39`。

## 演示脚本（2026-10-20，Claude Code 会话，模型 claude-opus-5）

- `tools/demo_independent_checker.py`：取一个已入库的题型族实例，先按原样跑一次独立检查器，再分别改答案键、改题干里印出的阈值、改附件里的一个数字、改审核侧资产的哈希，各跑一次；**只有第一行应当 pass**。只读仓库，不写文件。
- 在 `reaction_mechanism_choice`、`reaction_geometry_target`、`design_choice`、`evidence_quantity` 四个族上验证过，`--instance` 可换。给会议现场演示"检查器确实能抓出被动过的题"用。
- **题库未改动**，active 仍为 327，最新运行仍为 `runs/family-pilot-v39`。

## C5a 反应路径与过渡态填上——Landscape17 偶氮苯，11 道新题（2026-10-19，Claude Code 会话，模型 claude-opus-5）

- **先找论文，没找到；改用数据集。** 约 25 组检索后没有一篇催化论文能同时满足设计题路线① 的四个条件，系统性原因与逐篇排除记录见 [DESIGN_CANDIDATES.md](DESIGN_CANDIDATES.md) 第八节。顺手查清了子领域草案里标着"许可待查"的两个数据集：**Landscape17 为 CC BY 4.0、53 MB**，RGD1-CNHO 为 CC BY 4.0、1.4 GB（未下）。
- **用户 2026-10-19 确认"只下 D1"**：Landscape17（Figshare doi:10.6084/m9.figshare.29949230，md5 与 Figshare 记录一致），放 `inputs/landscape17/`（不入库），来源与校验和见该目录 `SOURCES.md`。
- **只有偶氮苯是真反应**。下载后逐个核对坐标：偶氮苯的顺反异构是真的，**连接顺式与反式的过渡态走"反转"而非"旋转"**——C–N=N–C 二面角仍为 180.000°，但其中一个 C–N=N 角张开到 179.228°，N=N 从 1.2447 缩到 1.2190 Å，张开一侧的 C–N 从 1.4275 缩到 1.3364 Å。其余五个分子（乙醇、丙二醛、对乙酰氨基酚、水杨酸、阿司匹林）的驻点是构象型的，属 C2b 不属 C5a。**丙二醛在 rMD17/Landscape17 里是酮式**（两个 C=O 均 1.205 Å，无 O–H，最近 O···H 为 2.0 Å），不是分子内质子转移——提下载清单时的预期有误，核对后更正。
- **发现并避开一处陷阱**：C–N=N–C 二面角在某个 C–N=N 角接近 180° 时**病态**（定义其中一个平面的三原子趋于共线，二面角在 0° 与 180° 之间跳变，幅度远超已发表坐标精度）。因此分类规则**先看角、再看二面角**，有角张开时直接把二面角判为未定义。若让答案取决于那个二面角，题就不成立。
- **新题型族两个**（`task_families/reaction_path.py`、独立检查器 `checkers/reaction_path.py`、`tests/test_reaction_path.py` 20 项）：
  - `reaction_mechanism_choice`（推断）：给过渡态与两个极小点，按题干印出的分类约定从几何判定运动类型（反转 / 旋转 / 协同反转 / 不改变构型）。
  - `reaction_geometry_target`（设计）：给几何目标窗口与四个构型，选满足全部目标的那一个；附件按种子改名 candidate-1…4 并重新分配内容，必须测量而非认出来。
  - 资产由 `tools/build_reaction_assets.py` 从本地副本转出（只去掉力列，坐标逐位照抄；力与能量不随资产发布，留在 `docs/assets/families/reaction/sources.json` 供审核侧），源文件与资产双哈希入库。
  - 独立检查器用**余弦定理算角、轴向正交框算二面角、Decimal 运算**，出题端用点积与平面法向量、浮点；阈值一律从**题干文本**重新解析，题卡只提供比较方向。
- **新题 11 道**（CNP041–046、CNI035–037、CND018–019）：感知 6（复用 `named_bond_angle`/`named_bond_distance`，不写新代码）+ 推断 3 + 设计 2。
- **修掉一处泄漏**：题干原写 "Classification rule"，而 `rule` 是答案键字段名，引擎的学生包分离测试按子串扫描直接报警。改为 "Classification convention" 并复扫 13 个泄漏词，全部干净；题面改了所以重跑 v39（v38 作废）。
- **运行 runs/family-pilot-v39**：生成 327/328（唯一失败仍为 FA-CONF-7063-max_dipole），独立检查 327/327；v37 的 316 道逐字节不变。
- **结果**：
  - active 327；能力 114 / 144 / 69（感知 / 推断 / 设计）；设计题占比 **21.1%**；
  - 领域分布 量子 58、化学 85、材料 80、生物 104；
  - **空白第一层子领域 4 → 3**（只剩 P7 软物质、C6 高分子化学、M7 表面与界面）；C5a 得 11 道（感知 6 / 推断 3 / 设计 2），C5b 均相催化与 C5c 表面催化仍为 0；
  - 有题的叶子 45 → 46，有题的像素 43 → 44；
  - 格式检查仍 21 道低严重度，新题未新增问题；
  - 完整测试 394 项通过。
- **没做**：`templates/structures.json` 的 `molecules` 列表没动——那是枚举器的输入，加进去会静默改变枚举容量。偶氮苯以后要做枚举题可单独加。
- **待人工审定**：① Landscape17 不给机理名称，"反转/旋转/协同反转"是偶氮苯文献的习惯叫法，答案完全由题干的分类约定作用于已发表坐标得出，但名称用得是否恰当、四个候选是否该是这四个，须 L1；② 本数据集偶氮苯的四个过渡态全是平面结构，**没有旋转过渡态**，所以"旋转"与"协同反转"始终是干扰项，三道题里"反转"一次、"不改变构型"两次，内容分布不均，须 L4；③ 设计题是"按几何目标选构型"，不是改变结构的分子设计（与 `scattering_q_design`、`opal_design` 同一保留意见）。

## 设计题路线① 落地——新题型族 design_choice，6 道新题（2026-10-19，Claude Code 会话，模型 claude-opus-5）

- **做的是导师说的设计题路线①**：从记录在案的人工优化论文构题。用户的理解“论文中对某材料结构性质的描述摘出来做题干，那个结构就是答案”成立，落地时补了三条约束：方向必须是逆的（给目标性质问哪个结构达到）、四个候选必须都是论文做过并测过的结构、决定因素必须是几何。实测值只留审核侧，不给考生，否则是查表不是设计。详见 [DESIGN_CANDIDATES.md](DESIGN_CANDIDATES.md)。
- **用户 2026-10-19 确认下载“全部”三篇**（均 CC BY，存 `inputs/papers/`，不入库；校验和与许可见 `inputs/papers/SHA256SUMS.txt`、`SOURCES.md`）：
  - Vincent et al., *Chem. Eur. J.* 2025（PMC12415320）：分子夹芳香墙 萘 H1 → 蒽 H2，每面 π 表面积 +46.5 Å²，对 14 种染料逐一测 Ka；
  - Rando et al., *Chem. Sci.* 2025（PMC11639902）：竹环脲门户取代基苄基 → (S)-1-苯乙基，并比较两种位置排布的非对映异构体 BU1/BU2，对 10 种阴离子逐一测；
  - Chetry et al., *ACS Appl. Mater. Interfaces* 2026（PMC13022808）：MOF 孔口、开放金属位与骨架柔性对 D₂/H₂ 分离的影响。
- **新题型族 `design_choice`**（登记表由 `planned` 转 `pilot`）：`task_families/paper_design.py`、独立检查器 `checkers/paper_design.py`、`tests/test_paper_design.py`（17 项）。设计卡在 `docs/assets/families/design/`（6 张卡 + `sources.json`，随仓库提交）。
  - 程序保证：四个候选对每条受约束的性质都有实测值且带原文位置（缺一个即拒绝出题，所以“未测过”不会被当成“不行”）；每个候选与每个阈值至少差 1.2 倍；恰好一个候选满足全部约束且必须是原文选定者；**检查器从题干文本重新解析每个阈值**（卡片只提供比较方向）；卡片存的数值必须与论文印出的写法一致（`(1.07 ± 0.10) × 10^7`、`> 16`、`2.7 mmol g^-1` 均可解析回核）；单侧界只许判定它能判定的一侧（原文只给 “> 16” 时可断定满足“≥ 12”，但永远不能用它断定不满足某个下界约束，否则直接报错）。
  - 程序不保证：结构描述是否足以推出答案而非靠认出著名材料（卡片用 `naive_cue` 记下天真启发式会选哪个，供 L1/L4 判断），以及转录是否忠于原文（L1 逐项对照原文位置）。
- **新题 6 道，每篇论文两道，同一张实测表、同样四个候选，只换目标**（CND014–017、MND013–014）：
  - 分子夹：Ka ≥ 5 × 10⁶ 选 H2+NMeAc（主客体都延长一环）；Ka ≥ 5 × 10⁴ 选 **H1+MV** —— 延长墙反而把 Ka 压到 0.23 倍，是原文 14 种染料中唯一的反例。
  - 竹环脲：要“偏好 NO₃⁻ 而非 Br⁻”选柔性门户的 BnBU（绝对结合最强的 BU2 方向反了）；要“Br⁻ 的 Ka ≥ 1 × 10⁹”选 BU2（取代基与 BU1 完全相同，仅位置互换，空腔不扭曲，高 891 倍）。
  - MOF：选择性档（S ≥ 12 且吸附量 ≥ 2）选 UTSA-16(Co)（3.4–4.4 Å）；通量档（吸附量 ≥ 5 且 S ≥ 2）选 Cu-4Py-Me（5.5 Å）—— 同一张表，目标一换答案从最窄孔反转到最宽孔。
- **读论文发现 7 处原文内部不一致**，全部记在卡片 `notes` 与 `sources.json`，并在 DESIGN_CANDIDATES.md 第五节列表：Vincent 把 Whitesides 的表面积系数写成 cal mol⁻¹ K⁻¹（应为 cal mol⁻¹ Å⁻²）；Rando 表 2 的 ΔG_b 与表 1 的表观 Ka 不自洽（Br⁻ 最甚）、正文 NO₃⁻ 选择性 5822 与表 1 算得的 5882 差约 1%；Chetry 的 Cu-4Py-Me 吸附量正文 9.7 / 结论 10.9、Ag-Bpz 的开放金属位与孔径各有两种说法、柔性 MOF 的 77 K 选择性三处不同。受影响的数据一律不用，或两种说法都写进候选描述交给考生。
- **运行 runs/family-pilot-v37**：生成 316/317（唯一失败仍为 FA-CONF-7063-max_dipole），独立检查 316/316；v36 的 310 道逐字节不变。
- **结果**：
  - active 316；能力 108 / 141 / 67（感知 / 推断 / 设计）；
  - **设计题占比 19.7% → 21.2%**（距导师要求的约 1/3 仍有差距）；
  - **论文题占比 26.5% → 27.8%**（证据题 27 + 论文参数模型题 55 + 设计题 6 = 88 / 316，仍低于约 30%）；
  - 领域分布 量子 58、化学 74、材料 80、生物 104；
  - 子领域：有题的叶子仍 45，**有题的像素 42 → 43**（新填 M4 多孔与框架材料 × 0.1–1 nm）；**空白第一层仍是 4 个**（P7、C5、C6、M7）——三篇都落在已有题的叶子（C4a、C4b、M4a），本轮目标是占比不是补空白格；
  - 格式检查仍 21 道低严重度（17 道两个二选一拼成四选一、4 道选项正负成对），新题不新增问题；
  - 完整测试 374 项通过。
- **没做到的**：C5 反应与催化仍空白——搜过配体锥角、咬合角、口袋体积等方向，开放获取的论文要么没有表格（数据在图或补充材料里），要么只量化了几何参数而没有对应的实测性能表，需单独再找。生物与量子方向的路线① 尚未检索。
- **待导师审定**：Chetry 2026 严格说是“在已有材料中筛选”而不是“为目标改造一个结构”，离“人做的优化”稍远；仍采用是因为四个候选都有实测值、决定量是孔口几何，且材料领域缺这类设计题。

## 补空白子领域——15 个新结构、43 道新题（2026-10-19，Claude Code 会话，模型 claude-opus-5）

- **用户 2026-10-18 确认下载全部 15 个结构**（12 个 COD 晶体 CIF + 3 个 PDB 蛋白），都放在 `docs/assets/`（随仓库提交）。
- **不写新代码**：现有题型族即可覆盖。晶体用配位壳层（感知）+ 首个衍射峰（推断）；蛋白用主链二面角（感知）、二级结构与 FRET 效率（推断）、二硫键设计与 FRET 标记设计（设计）。
- **核对时换掉 3 个条目**（原选的无法使用）：
  - Fe 1100108 → **9000657**（原条目 CIF 缺对称操作；新条目 a = 2.866 Å）；
  - 二茂铁 2101932 → **Mn₂(CO)₁₀ 2103865**（同样缺对称操作；新条目有金属–金属键，正合草案 C3c "金属簇与有机金属"）；
  - 羟基磷灰石 9002213 → **1011242**（原条目 OH 柱部分占位，解析器按规则拒绝；新条目全占位）。
- **发现并修复一处静默错误**（`task_families/cell.py`）：CIF 若把元素写成全大写（如 "FE"），原正则 `[A-Z][a-z]?` 只取首字母，**铁会被当成氟**，后续原子序数、半径、答案全错。
  - 已查：此前登记的 17 个晶体都没有这种写法，**现有题目不受影响**。
  - 改法：先规范大小写，再对照已知元素表校验；无法识别的符号直接报错，不再猜测。
  - 验证：本次运行中 v35 的 267 道逐字节不变。
- **新题 43 道**：
  - 晶体 24 道（MNP031–039、MNI039–047、CNP038–040、CNI032–034）：Cu/Fe/Mg（M1a）、AlNi（M1b）、B₅H₉（C3a）、K₂CuF₄（C3b）、Mn₂(CO)₁₀（C3c）、对乙酰氨基酚 I/II 型（M5a，同化合物不同堆积）、并五苯（M5b）、羟基磷灰石与文石（M8a）。
  - 蛋白 19 道（BNP043–046、BNI049–056、BND016–023）：肌红蛋白 1A6M（B3a，**结构本就在仓库里，只是一直没出题**）、铁蛋白 1FHA（B3b）、抗体 Fab 12E8（B9a）、MHC I 类 1HHK（B9b）。
  - 原计划 44 道，1FHA 的二级结构题在前 6 个候选里都因残基窗口不完整被拒，按规则不强凑，去掉该题。
- **逐实例归类**：44 个新实例全部写入 `assignment.instance`（新结构不在既有归类规则里）。
- **运行 runs/family-pilot-v36**：生成 310/311（唯一失败仍为 FA-CONF-7063-max_dipole），独立检查 310/310；v35 的 267 道逐字节不变。
- **结果**：
  - active 310；能力 108 / 141 / 61（感知 / 推断 / 设计）；
  - **空白第一层子领域 10 → 4**（只剩 P7 软物质、C5 反应与催化、C6 高分子化学、M7 表面与界面）；
  - 有题的叶子 33 → 45，有题的像素 32 → 42；
  - 设计题占比 19.7%（新增 8 道设计题，但总量增长更快，占比基本持平）；
  - 论文题占比 26.5%（分母变大，低于导师要求的约 30%，批量规则重写时需要回补）；
  - 格式检查 21 道低严重度（新增 2 道选项正负成对，来自新的衍射题）；
  - 完整测试 357 项通过。

## 证据题第三批 8 道，补上 5 个空白子领域（2026-10-18，Claude Code 会话，模型 claude-opus-5）

- **新论文 5 篇**（2026-10-16 用户确认下载 A、B 两组，存 `inputs/papers/`，不入库）：
  Mühlbauer 2009（MnSi 斯格明子，arXiv）、Filip 2014（钙钛矿带隙，Nat. Commun.）、
  Cuello 2017（KcsA 门控周期，eLife，CC BY）、Rasmussen 2011（β₂ 受体–Gs）、Jiang 2015（炭疽毒素孔道）。
  后三篇中 Filip、Rasmussen、Jiang 不是 CC 许可，只用事实与数值，不转载文字或图。
- **用户决定**：11 个候选中做 8 道，第 8 道按推荐选 JI2（排除题）而不是 MU2（一步除法，难度过低）。
- **新题**（沿用两个证据族，未新增题型族）：
  - QNI038（Mühlbauer）：六重衍射图样始终垂直于磁场且与晶轴无关 → 斯格明子晶格，与原子晶格解耦；
  - MNI037（Filip，计算）：吸收边 720 → 690 nm，带隙增大 0.075 eV → 小阳离子加大八面体倾转；
  - MNI038（Filip）：带隙由最大的 Pb–I–Pb 键角控制，不是阳离子轨道、键长或八面体畸变；
  - BNI044（Jiang）：Φ-夹只有 6 Å → 底物必须完全解折叠，过夹后可在 12–18 Å 的管中形成 α 螺旋；
  - BNI045（Jiang）：有孔态但缺 β 桶的颗粒 → β 桶是结构域会聚的结果；pH 感受器是不含组氨酸的环；
  - BNI046（Jiang，计算）：前孔中 7 个 Phe427 按正七边形求外接圆半径 16.13 Å（直径约 32 Å，与 30 Å 孔一致）→ 6 Å 的夹子必须靠结构域整体内移形成；
  - BNI047（Cuello）：两种突变体同样开门 22 Å，只有失活者在 Gly77 处由 8 Å 缩到 6 Å → 深度 C 型失活就是过滤器塌缩；
  - BNI048（Rasmussen）：纳米抗体既不接触也不与螺旋结构域重叠，电镜与 DEER 亦见运动 → 结构域位移是无核苷酸状态的真实松脱。
- **新增两个计算种类**（生成端与检查端各自独立实现）：`photon_energy_shift`（E = hc/λ）、`regular_polygon_radius`（正 n 边形外接圆半径）。
- **子领域**：`assignment.instance` 为这 8 道逐题指定叶子（新论文不在既有归类规则里）。
  空白的第一层由 13 个减到 **10 个**：P2 磁性、B4 膜蛋白、B5 毒素现在都有题。
  有题的叶子 28 → 33，有题的像素 28 → 32。
- **不做的 3 个候选**，原因记在 `docs/assets/families/evidence/sources.json` 的 `not_used`：
  MU2（一步除法，难度过低）、KC2（几何性弱，且“失活水是结晶假象”这一干扰项原文未明确排除）、RA2（亲和力倍数换算，与几何无关）。
  Wrapp 2020（新冠刺突蛋白）接口取不到全文，需用户用浏览器下载。
- **运行 runs/family-pilot-v35**：
  - 生成 267/268（唯一失败仍为 FA-CONF-7063-max_dipole），独立检查 267/267；
  - v34 的 259 道逐字节不变。
- **结果**：active 267，其中证据题 27 道；能力 92 / 122 / 53；题型族 / 检查器仍为 49 / 49；
  格式检查 19 道低严重度（证据计算族 12 道按设计记入）；完整测试 357 项全部通过。

## 证据题第二批 6 道；7 个候选因原文或范围问题不出（2026-10-16，Claude Code 会话，模型 claude-opus-5-5）

- **新题**（沿用 `evidence_quantity` / `evidence_elimination` 两族，未新增题型族）：
  - QNI034（Cao：半填充处额外朗道扇 → 小费米口袋）；
  - QNI035、QNI036（Kerelsky：关联态出现在 1.1° 的原因、7.5 meV 能隙的性质）；
  - QNI037（Cottet：MgB₂ 是常规 II 型超导体）；
  - CNI031（Altun：分子整体稳定性不能只由局部氢键解释，数据为论文表 1，取自本地 XML）；
  - MNI036（Fookes：提拉速度 → 颗粒层数比 5.93 → 反射峰变高变窄；计算题，新增计算种类 `layer_ratio`）。
- **核对原文后不出的候选**，原因写入 `docs/assets/families/evidence/sources.json` 的 `not_used` 与 `EVIDENCE_CANDIDATES.md`：
  - G1（Gazmeh）：原文称 SDS 越多 DLS 与 FESEM 差距越大，但表 1、表 2 不支持：差距最大在 S5（81 nm），S7、S8 约 30 nm。
  - G2（Gazmeh）：按原文参数复算的 Bragg 峰位比原文表 2 系统性高约 1.2%，无法复现。
  - S2（Schäfermeier，YBCO）：推理尺度为涡旋间距约 1.4 μm，超出题库 0.1–1000 nm；第一次运行（runs/family-pilot-v33）入库后 16 格统计因无法归格而报错，已撤回入库产物，去掉此题后重跑。
  - 另外 C5（Tc/TF 约定不唯一）、F1（定量对不上）、C6 与 Co3（与现有族重复）、Sh3 与 D2（过于简单）。
- **运行 runs/family-pilot-v34**：
  - 生成 259/260（唯一失败仍为 FA-CONF-7063-max_dipole），独立检查 259/259；
  - v32 的 253 道逐字节不变。
  - v33 保留在本地（运行只追加），未入库。
- **结果**：
  - active 259，其中论文“证据 → 结论”19 道；题型族 / 检查器仍为 49 / 49；
  - 能力 92 / 114 / 53（感知 / 推断 / 设计）；
  - 格式检查 17 道低严重度（证据计算族 10 道按设计记入）；
  - 子领域按叶子归类的换领域题数变为 34（材料 → 物理 11）。
  - 完整测试 357 项全部通过。

## 论文“证据 → 结论”第一批 13 道（2026-10-16，Claude Code 会话，模型 claude-opus-5-5）

- **用户决定**（2026-10-16）：
  - 同意 `EVIDENCE_CANDIDATES.md` 的出题形式：四选一结论；证据卡复述事实、不给原文段落；干扰项优先用原文排除的解释。
  - 先做 13 道 ★ 题。
- **新题型族**（均为推断，`task_families/evidence.py`，独立检查器 `checkers/evidence.py`）：
  - `evidence_quantity`（9 道）：先由证据算一个几何量，再判断结论。四个选项 = 数值（正确 / 登记的错误做法）× 结论（原文 / 原文排除的解释），恰好一个都对。数值由代码计算，检查器用 Decimal 和不同公式路线复算。这是“两个二元判断的组合”，格式检查按设计记为低严重度。
  - `evidence_elimination`（4 道）：四个候选解释各写明对观测的预期，代码逐条比对，恰好一个解释存活且为原文结论，其余每个至少与一条给学生的事实矛盾。
  - 证据卡：`docs/assets/families/evidence/*.json`，每条事实、结论、被排除的解释都有原文位置。`sources.json` 记录全文链接、本地文件哈希与许可。
  - **程序不能保证卡片忠于原文**：这一点由 L1 人工逐条对照原文位置核对。
- **新题**：
  - QNI027–031 计算题：魔角石墨烯的载流子间距、环路面积、平行场轨道极限，三个莫尔波长的等面积转角，BSCCO 涡旋数；
  - QNI032–033 排除题：C3 破缺来源、MgB₂ 图中暗带；
  - CNI025–028 计算题：胆甾带宽、对映体 HTP 比值、两组氢键距离；
  - CNI029–030 排除题：额外离子来源、THREE 的 O···O 接触。
  - **HBI001 → CNI027、HBI002 → CNI028**：正式取代（supersede），原退役记录改为取代。
- **核对中发现的原文问题**（已写进证据卡 notes）：
  - Altun 2021：正文 FIVE 的 O···N 为 2.631 Å，但 SI 坐标与 SI 图注为 2.735 Å；ELEVEN 正文与图注为 2.617 Å，SI 坐标算得 2.664 Å。题目以坐标为准，结论不变。
  - Schäfermeier：“4 µm²”实为 4 µm × 4 µm。
  - Dinc：HTP 绝对值与所给浓度差约 11%，题目只用比值。
- **新资产**：Altun SI 中 ONE、ELEVEN 两个构象 `tools/build_evidence_assets.py`（坐标原样）。
- **子领域**：`templates/subdomain-draft.json` 增加按实例归类 `assignment.instance`，环路面积题（FA-EVQ-CAO-SQUID，约 0.3 μm）归 P1a；其余按论文归类。13 道全部落在有意义像素。
- **运行 runs/family-pilot-v32**：
  - 生成 253/254（唯一失败为已知的 FA-CONF-7063-max_dipole），独立检查 253/253；
  - v31 的 240 道逐字节不变。
- **结果**：
  - active 253，题型族 / 检查器 49 / 49；
  - 格式检查 16 道低严重度：9 道为证据计算族的 2×2 设计，其余为原有的组合与正负成对；
  - 新增 `tests/test_evidence.py`（12 项）。

## 子领域旭日图上线网站；论文全文第 1 步下载（2026-10-16，Claude Code 会话，模型 claude-opus-5-5）

- **导师对子领域草案的回复**（2026-10-15 微信，用户转述截图）：“挺好的，可以按照 link 里面的图整理一下”。链接是 Observable 的 d3 可缩放旭日图（zoomable sunburst）。导师对卡片页的回复是两个赞。
  - 这不等于确认了草案的每个细节，HANDOFF 第 6 节的待决项仍然保留。
- **草案页**（https://claude.ai/artifact/2MWJ3SJXfx4hxQS6LUeDCe ，第 4 版，经用户同意更新到原链接）：加了可缩放旭日图。
  - 四环：领域 → 第一层 → 叶子 → 题目。
  - 原来的逐行学科树改为“表格视图”保留。
- **网站新页面 `docs/subdomains.html`**（导航“子领域”，在“题目卡片”和“分类与方法”之间）：内容同上，加两种扇区大小，表格视图可点编号在图中定位。
  - 数据：`tools/subdomain_map.py` 的输出 `docs/data/subdomain-map.json` 新增 `tree`（整棵树与定义）和 `titles`（active 题标题与能力），页面只读这一个文件。
  - 页面不依赖外部图表库，旭日图用原生 SVG 实现。
  - 首页、卡片页、出题系统页的导航都加了链接；“分类与方法”的学科一节加了入口。
  - `styles.css`：导航链接不再在字中间折行，窄屏下导航换行左对齐。
- **测试**：`test_subdomains` 加 2 项（地图带树与全部标题；页面已链接且读取地图），重新导出出题系统页；完整测试 345 项全部通过。
- **论文全文第 1 步**（用户 2026-10-16 确认）：8 个文件下载到 `inputs/papers/`，只在本地，不入库。
  - 内容：arXiv 4 篇（Cao、Kerelsky、Cottet、Schaefermeier），Gazmeh Sci. Rep. PDF，Europe PMC 全文 XML 3 篇（Shaban、Fookes、Dinc）。
  - 来源、许可、校验和见 `inputs/papers/SOURCES.md` 与 `SHA256SUMS.txt`。
  - 未下载：Hill 2008、Yu 2003（需用户用浏览器或学校账号），Gazmeh 的 XML（可选），两份补充材料（Dinc 的 PDF、Fookes 的 zip，下载前另行确认）。

## 18 道旧题改由四选一版本正式取代（2026-10-14，Claude Code 会话，模型 claude-opus-5-5）

- **用户决定**：原先以“附属版本”（reformat）挂在旧题下的 18 个四选一版本，改为正式取代（supersede）。
  - 旧题归档并写明原因；新编号：CNP031–037、QNI024–026、QNP023–027、MNP028–030。
  - 编号字母按题型族能力定：QNP001 的四选一版本是推断题，所以新编号为 QNI024。
  - 领域、尺度、来源、考点等字段沿用旧记录。
- **先修了一个会退步的问题**：12 道整体尺寸题（FC-*）的四选一版本题干只写“所给有限点集”，而旧题干写明了对象（如 OE62 分子 MAJHUB、ZIF-8 的 Zn 亚晶格、万古霉素 1AA5 链 A）。
  - 直接取代会丢掉化学实体信息，所以先给这 12 条规格补上 `context`，内容按旧题干的描述写。
- **运行 runs/family-pilot-v31**：
  - 生成 240/241（已知失败同前），独立检查 240/240。
  - 与 v30 相比只有这 12 道的题干变化，选项和答案逐一相同。
- **结果**：
  - active 仍为 240，全部为题型族实例，题库中不再有旧模板题。
  - 格式检查只剩 7 道低严重度：两个二选一拼成的四选一 5 道、选项正负成对 2 道。
- **测试**：`test_admission` 改为期望 0 条附属版本；“附属版本必须指向有效旧题”的保护改用构造的条目测试。
  - 格式检查测试里引用的 QNP001 改为其继任 QNI024；第一次完整测试因此报错 1 项，修正后重跑。
  - 重跑后完整测试 343 项全部通过。
- **给导师的草案页面**：按用户要求删去“请教授确认的问题”与起草说明，并用最新数据重新生成（同一链接）。
  - 草案页的生成脚本放在会话草稿区（曾被清空一次，已按本会话记录重建）。数据与归类逻辑在仓库。

## 格式修正第二批——氢键题型族、QNI003 受力数据、其余旧题归档（2026-10-13，Claude Code 会话，模型 claude-opus-5-5）

- **新题型族“氢键几何”**（`task_families/hbond.py`，检查器 `checkers/hbonds.py`），数据为 Altun, Bleda & Trindle (2021) SI 的 4 个构象（仓库内已有）：
  - `hbond_geometry`（感知）：给体–受体距离、H···A 距离或 D–H···A 角。干扰项来自常见混淆：D···A 与 H···A 互换、折线长度、直线假设、角度顶点放错等。
  - `hbond_criteria`（推断）：按题设判据（H···A ≤ 2.2 Å、D–H···A ≥ 130°）在四个候选接触中识别氢键。三个干扰项都是“给体与受体很近、但氢不指向受体”。离阈值太近（< 0.10 Å / 5°）的候选会被拒绝，例如 FOUR 构象 128.6° 的接触。
  - 5 道新题（CNP028–030、CNI023–024），取代 HBP001、HBP002。数值与旧题一致：O6···O14 2.538 Å、H···N 1.926 Å、N–H···O 128.6°。
- **QNI003**：从本地 QM7-X 原始文件构建分子 7040 的两个受力资产（c1-d1、c1-d2）。`tools/build_family_assets.py` 的 `--force` 支持 `MOL:dN`；坐标与 QNI003 已发布附件逐位一致，原有资产未改动。
  - 用受力路径族出两道：QNI022 取代 QNI003，QNI023 新增。数值与旧题一致：11.8341 eV、−5.0423 eV。
- **命名补充**：`chem_names` 增加酰胺氮规则（此前被叫成“连在 sp² 碳上的 NH₂ 氮”）；已有题目不受影响。
- **归档 7 道**（原因写入目录）：
  - HBI001、HBI002：依赖论文的频率趋势和力常数，待按“证据 → 结论”重做；
  - BNP003、BNP011、MNP003、CNP010、MNI003：现有题型族无法改写，所在子领域已有同类题。
- **说明一处失言**：上一轮我说“氢键题型族 4 道都用得上”，实际只覆盖 2 道几何题；另 2 道依赖论文结论，改为归档待重做。
- **运行 runs/family-pilot-v30**：
  - 尝试 241，通过 240（已知失败同前）；独立检查 240/240；v29 旧实例逐字不变，新增 7 道。
  - active 243 → 240。
  - 格式检查高严重度 10 → **0**，剩 24 道低严重度。
  - 160 道挑选审核单元 47（全部为题型族）。
- **测试**：新增 `tests/test_hbond.py`（7 项）。一项篡改测试起初设计不当：只放宽角度阈值，结果本来就不变，已改为同时放宽两项阈值。完整测试 343 项全部通过。
- **提醒**：全库答案位置 A 52 / B 71 / C 68 / D 49，偏差在增大；正式选题时要按位置平衡。

## 格式修正第一批——旧题改由题型族出四选一（2026-10-13，Claude Code 会话，模型 claude-opus-5-5）

- **做法**：按格式检查清单的建议，用现有题型族给旧题重出四选一，以新编号取代旧题；旧题归档并写明原因，不逐题手改。
- **被取代的 11 道旧题**（新编号）：
  - 二硫键 BNP008 → BNP038、BNP010 → BNP039；
  - 羧酸根 CNP003 → CNP027；
  - 硅配位 MNP001 → MNP025；NaCl 配位 MNP002 → MNP026，另新增 Na–Na 壳层 MNP027；
  - 2θ MNI001 → MNI033（硅），另新增金刚石 MNI034；硅消光 MNI002 → MNI035；
  - Guinier BNI001 → BNI041（1UBQ），另新增 1CRN BNI042；FRET BNI002 → BNI043（1BNA 链两端 C1′）；
  - 回转半径 BNP002 → BNP040（1UBQ），另新增 1CRN BNP041；crambin 最大间距 BNP001 → BNP042。
- **数值与旧题一致**：二硫键、羧酸根、硅 / NaCl 壳层、2θ、消光、回转半径、最大间距都与旧题答案相同。
  - Guinier 与 FRET 两题略有不同：新题用全部重原子或单个 C1′ 原子作探针，旧题用 Cα 或碱基对中点。取代原因中写明“原题不是四选一”。
- **归档 3 道**：CNP005（与 CNP001 重复）、MNP008 / MNP009（题干给出公式与参数，不需要几何）。原因写入目录。
- **代码改动**：
  - `task_families/extent_choice.py` v0.3.1：可选 `context` 命名对象（新题写明“泛素 / crambin 的 Cα 点”）；不写时题干逐字不变。
  - `tools/admit_family_instances.py`：允许以写明原因的方式取代当前有效的旧题；新增 `retire` 列表直接归档（`templates/admission-map.json`）。
- **运行 runs/family-pilot-v28 → v29**：
  - 尝试 234，通过 233（已知失败同前）；独立检查 233/233。
  - v27 的旧实例逐字不变，新增正好 15 道。v29 只是给 3 道整体尺寸新题补上旧值参考后重跑，与 v28 逐题一致；以 v29 发布。
  - active 242 → 243。
- **影响**：
  - 格式检查高严重度 24 → 10 道。
  - 160 道挑选中旧模板题 1 → 0 道，审核单元 46 → 45；生物 1–10 格感知题 1 → 3 道。
- **未处理的 10 道**：氢键 4 道（需新族或改为论文证据题）、QNI003（需构建 7040 的受力资产）、BNP003、BNP011、MNP003、CNP010、MNI003（需新族或归档）。
- **测试**：第一次完整测试有 3 项失败，均为新规则下需要更新的测试，未提交前已处理：
  - 入库测试假定 42 道旧题永远有效，改为按“被取代或归档的旧题必须已归档且写明原因”计算。
  - 整体尺寸族“总选最小值”的上限按题数的 1/4 计算（原写死 3，对应 12 道）。
  - 新的整体尺寸题补上旧值参考（与旧答案一致）。
  - 重跑后 336 项全部通过。

## 逐题格式检查清单（2026-10-13，Claude Code 会话，模型 claude-opus-5-5）

- **起因**：第六次会议要求“把所有问题列成清单，再逐条检查”，例如是否还有没改成四选一的旧题。
- **工具**：`tools/format_check.py` → `docs/data/format-check.json`，只读，不改题目。自动规则检查全部 242 道，另加人工核对的发现（REVIEWED，写明依据）。
- **结果**：48 道有问题，按最严重的一项计：高 24 道、低 24 道。
  - 高严重度 24 道全是**没有四选一版本的旧题**，其中多数还同时是：
    - 一题多问：16 道；
    - 要求文字解释：12 道；
    - 内含二选一（如“哪一个更大”“反对还是增强”）：7 道。
  - **CNP005 与 CNP001 重复**：DM-β-CD 附件与 β-CD 附件有 133 个原子坐标逐位相同，两题的 C–O–C 键角都是 116.0251189°。最初怀疑答案抄错，按附件重算后确认两题都对，只是重复。
  - **MNP008、MNP009 题干直接给出 a 与 d = a/√(h²+k²+l²)**，只需代入，不需要附件几何。
  - 低严重度：
    - 18 道旧题已有经检查的四选一版本，但主记录仍是旧题干；
    - 5 道选项是两个二选一的组合（CNI007–010、CNP025）；
    - 2 道选项中正负成对（QNP001、BNP014）；
    - CNP006 的两个键长在两位小数下相同。
  - 全库四选一答案位置：A 46 / B 61 / C 64 / D 47。
- **建议处理**：每道高严重度题都写了建议。多数可用现有题型族（命名键长、配位壳层、首个衍射峰、消光、FRET、Guinier、整体尺寸、受力路径）重出四选一后 supersede；氢键题需新族或改为论文证据题；少数建议归档。
- **卡片页**：可筛“只看有格式问题的 / 只看高严重度”，每张卡显示问题与建议。
- **一处工具失误**：脚本里正则的 `` 曾被写成不可见的退格字符，导致“一题多问”漏判；已修正，测试检查文件中没有控制字符。
- **测试**：新增 `tests/test_format_check.py`（4 项），完整测试 336 项全部通过。

## 子领域细分草案改为两层学科树 v0.2（2026-10-13，Claude Code 会话，模型 claude-opus-5-5）

- **原因**：用户看了一层的 v0.1（24 个子领域）后认为导师想要更细的划分。对照会议转写，v0.1 有三处不符：
  - 切分依据混了“我们能出的题”，而导师说的是按学科门类分。
  - 只有一层，而导师说“有机和无机还能再往下分”。
  - 一个原格子只分成 2–5 份，而导师说“一个格子可能细分成 10 个”。
- **v0.2**（`templates/subdomain-draft.json`，status = draft；v0.1 在 Git 历史）：
  - 结构：领域 → 第一层 → 叶子；4 个领域（“量子”改称“物理”）、32 个第一层、89 个叶子。
  - 切分依据：物理参照 arXiv cond-mat / physics 子类；化学按学科分支；材料按材料类别；生物按蛋白与核酸的功能和类别（酶、小型与调控蛋白、转运与储存、膜蛋白、毒素、病毒、核酸、大分子机器、免疫与识别）。
  - 每个第一层写明有意义的尺度、数据来源、结构选取准则；每个叶子给出例子。
- **像素图**（`tools/subdomain_map.py` 改写）：
  - 按题目对象把每道题归到叶子；同时按“第一层 × 尺度”（74 个有意义像素，27 个有题）和叶子（89 个，28 个有题）两种粒度统计。
  - 13 个第一层完全没有题，包括毒素、膜蛋白、金属、有机材料、配位化学。
  - 按叶子归类会使 32 道题换领域：原量子分子题 18 道 → 化学，光子晶体 10 道 → 物理，客体转动光谱 4 道 → 物理。需导师确认。
  - 两道多晶体衍射设计题（MND007、MND008）暂归 M3a。
- **卡片页**：子领域筛选改为可选第一层或叶子（`tools/export_cards.py`、`docs/cards.js`）。
- **给导师的页面**：同一链接已更新为 v0.2（用户已设为“任何有链接的人”可看）。
- **测试**：`tests/test_subdomains.py` 按两层树重写，完整测试 332 项全部通过。

## Quizlet 式题目卡片页（2026-10-13，Claude Code 会话，模型 claude-opus-5-5）

- **起因**：第六次会议要求网站加一个卡片式页面，现有页面不改。用途是让人直观看到题目，也方便逐题核查。
- **页面**：`docs/cards.html` + `docs/cards.js`；首页与出题系统页导航加了“题目卡片”入口，其余页面未改。
  - 每张卡一道题：题干、附件（可预览前 80 行、可下载）、ABCD 选项。
  - 作答后用颜色标出对错，并逐项显示“为什么对 / 为什么错”（即每个干扰项登记的错误机制），以及考点、尺度、来源和到完整详情、题型工作台的链接。
  - 左侧可勾选能力、学科、推理尺度、作答形式，可按子领域（草案）和编号 / 标题筛选。
  - 箭头或键盘切换；可选“答完自动下一张”（2.5 秒）；可打乱顺序；统计已答与答对数。
  - 键盘：← → 切换，1–4 或 A–D 作答，空格显示答案，F 标记。
  - “标记有问题”加说明，只存在本机浏览器，可导出 JSON，用于逐题核查。
- **数据**：`tools/export_cards.py` → `docs/data/cards.json`（242 张，约 550 KB），只复制网站已公开的目录与题型工作台数据。
  - 218 张四选一：题型族实例，以及 18 道旧题的四选一版本。
  - **24 张是还没有四选一版本的旧题**，标为“非四选一”，可单独筛出。这正是会上要求逐题检查的格式问题清单。
- **核对**：本地预览中测试了作答与理由显示、附件预览、真实按键、各项筛选、标记与取消、手机宽度（无横向滚动），控制台无报错。
- **流程**：RUNBOOK 第 10 步加入 `python tools/export_cards.py`。
- **测试**：新增 `tests/test_cards.py`（5 项），完整测试 332 项全部通过。

## 子领域细分草案（2026-10-13，Claude Code 会话，模型 claude-opus-5-5）

- **起因**：第六次会议要求把 16 格按学科子领域细分，并给结构选取定准则。
- **草案**（待导师确认，status = draft）：`templates/subdomain-draft.json`。
  - 每个领域 6 个子领域，共 24 个。每个子领域写明范围、有意义的尺度、已有与可补的题型、数据来源、结构选取准则。
  - 归类规则：按题目问的对象，而不是测量技术。
- **像素图**：`tools/subdomain_map.py` → `docs/data/subdomain-map.json`，只读，不改题目和批量规则。
  - 24 × 4 = 96 个名义像素，其中 52 个有意义。
  - 现有 242 道全部落在有意义的像素里，占 25 个；27 个仍空；只有 19 个像素有枚举器。
  - 完全空白的子领域：Q6 原子团簇、C4 反应与过渡态、C5 配位与金属有机、M3 有机与高分子材料、M4 缺陷与表面、B6 膜蛋白与孔道毒素。
  - 枚举容量集中在 B1 蛋白质 1–10 nm（约 1.75 万道）。
- **给导师的页面**：私有 Artifact，由用户分享；链接见 HANDOFF 第 3 节。页面末尾列 8 个请导师确认的问题。
- **流程**：RUNBOOK 第 10 步加入 `python tools/subdomain_map.py`，入库后需重跑。
- **测试**：新增 `tests/test_subdomains.py`（5 项），完整测试 327 项全部通过。

## 网站三处页面修正；第六次会议结论入档（2026-10-13，Claude Code 会话，模型 claude-opus-5-5）

- **第六次会议**：结论与新指导写入 [HANDOFF_2026-10-06.md](HANDOFF_2026-10-06.md) 第 10 节，第 0、2、3、6、9 节同步更新。要点：
  - 总量 2,000–3,000 道；论文题约 30%；三类能力平衡；测评关闭检索。
  - 格子按学科子领域细分；结构选取要有准则。
  - 论文题改做“证据 → 关键结论”。
  - 网站加 Quizlet 式卡片页；作者本人读代码。
- **页面修正**（为给新教授介绍项目时浏览网站发现）：
  - 出题系统页枚举器探针一节原写“27 个已提交的结构”，只数了 PDB 与 COD。`tools/enumerate_instances.py` 的汇总改为按类别记录全部结构（PDB 10、COD 17、小分子 36、大组装体 12，共 75），由 runs/enum-v34 用 `--summarize` 重建汇总，不重新生成；`docs/data/enumeration-capacity.json` 只有 `structures` 字段变化。页面按类别显示（system.js，版本号 v=20261013）。
  - 审核队列页“还缺初筛候选”原显示 −82（候选 242 已超过目标 160）。`tools/export_admission_audit.py` 把缺口截到 0，新增 `screened_over_target`；页面超出时显示“初筛候选超出目标（多出的作备用）”。
  - 题型页“答案设计”表的“本轮题型”一列停留在早期几个族，改为按当前 45 个族举例，并链接到出题系统页目录。
  - 本地预览核对三处渲染正确，控制台无报错。
- **测试**：完整测试 322 项全部通过（交接文件与本节是测试后写的文档改动）。

## 小分子题的化学命名（导师要求）与单氘代设计题候选说明（2026-10-06，Claude Code 会话，模型 claude-opus-5-5）

- **起因**：HANDOFF_2026-10-06 第 0.2 节列出导师要求“化学题要命名化学实体，不是任意原子对”。2026-10-04 加的小分子键长 / 键角枚举器只写连接关系（如“C2–N3 共价键”），不满足这条。上一节的单氘代设计题也只写行号。
- **命名模块** `task_families/chem_names.py`（只用连接关系与登记的总电荷，不新下载）：
  - 键级：枚举所有满足价态（C 4；N 3 或 N⁺ 4；O 2 或 O⁻ 1；S 2/4/6 等）与总电荷的单 / 双 / 三键分配，按不饱和子图分块回溯求解；同电荷下只保留形式电荷最少的结构。不同分配间变化的键在六元环内记为“芳香”，否则记为“离域”（如羧酸根、磺酸根）。
  - 原子角色：由键级、邻接与氢数给出，如 thiourea carbon (C=S)、sulfonyl oxygen (S=O)、sulfonamide nitrogen (NH2)、ammonium nitrogen (NH3+)、pyridinium nitrogen (N+)、carboxylate carbon (COO⁻)，环内原子注明环大小。认不出的原子不出题。36 个分子的全部重原子都能命名。
  - 总电荷登记在 `templates/structures.json`（新增 `charge` 字段），依据来源给出的化学名：QM7-X 全部为 0；SAMPL9 铵类客体 +1，双铵 / 双吡啶鎓 +2，G8 两性离子 0，WP6 主体 −12（12 个羧基无 H），β-CD 与 DM-β-CD 为 0。
  - **一开始出过错**：初版不考虑电荷，把 G13（1,1′-二甲基-4,4′-联吡啶鎓）解成中性醌式，把磺酰胺的 S=O 当成 S–O⁻ 两性离子共振式。加入电荷约束与“形式电荷最少”后修正；两种情况都写进了测试。
- **题干变化**：
  - 键长示例：“the double C=S bond between C5, the thiourea carbon (C=S), and S6, the thiocarbonyl sulfur (C=S)”。
  - 键角示例：“the angle at C2, the alkene carbon (C=C), between its single C–C bond to C1, the methyl carbon (CH3), and its double C=C bond to C3, …”。
  - 单氘代设计题（rotational v0.2.0）：题干写明“H10 is bonded to C1, the methyl carbon (CH3); …”。检查器用自己的共价半径规则逐条核对这些连接说法。
- **运行 runs/family-pilot-v27**：
  - 尝试 219，通过 218（已知失败同前）；独立检查 218/218。
  - 与 v26 相比只有 3 道单氘代设计题的题干变化，选项和答案不变；其余逐字不变。
  - 键长 / 键角的手写实例（FA-DIST-*、FA-ANG-*）不受影响。
- **全量探针 runs/enum-v34**：数字与 v33 相同（候选 28,464，接受 3,052，独立检查 3,052/3,052）；键长候选 586、键角 835，无一因命名被丢弃。批量差距不变（640 / 636 / 2 格）。
- **测试**：新增 `tests/test_chem_names.py`（7 项）。内容：全部原子可命名；硫脲、砜 / 磺酰胺 / 磺酸 / 磺酸根；联吡啶鎓必须靠登记的电荷；环、铵、硅基、羧酸根；枚举题干使用命名；设计题连接说法被篡改时检查器拒绝。完整测试 322 项全部通过。前两次运行各有 1 项失败：一是旧测试 test_enumeration 固定了旧措辞“is bonded to”（这次有意替换，已改为检查新命名）；二是改测试后没重跑 tools/export_system.py，展示页数据与仓库不一致。
- **待人工审核**：命名规则（L1）；命名后的键长 / 键角枚举实例仍需 L1/L2 通过才进入正式题库。

## 转动光谱推断族与单氘代设计族（2026-10-06，Claude Code 会话，模型 claude-opus-5-5）

- **目的**：交接“下一步”第 1 项，给量子 / 化学 0.1–1 补推断、设计类题型族。用仓库内已有的 33 个分子（20 个 QM7-X、13 个 SAMPL9 客体），不新下载。
- **新族**（`task_families/rotational.py`，检查器 `checkers/rotational.py`）：
  - `rotational_line`（推断）：由几何预测转动跃迁 1_01 / 1_11 / 1_10 ← 0_00 的频率（MHz）。计算链为质心 → 惯量张量 → 主转动惯量 → A ≥ B ≥ C → J = 1 能级。题干写明同位素质量、h、u 与刚性转子模型，不给能级公式。
    - 干扰项（真实错误）：其他 J = 1 能级、线型分子 2B、未对角化的张量对角元、对坐标原点而非质心、只计重原子、h/(4π²I)、极惯量 Σmr² 当 I 等。
  - `isotopologue_design`（设计，推断的逆问题）：四个候选 H 中选一个换成 D，使指定谱线位移最大（为替代法结构测定选单氘代位点）。正确项须领先第二名 ≥ 15% 且 ≥ 0.5 MHz。
  - 检查器用 Decimal 累加惯量张量，用三次特征方程的闭式解求主惯量（出题端用 Jacobi 旋转），并核对附件的原子数与原子行与源文件逐字一致。
  - 大于 60 个原子的主体分子（β-CD、WP6、DM-β-CD）不出题，超出常见转动光谱范围。
- **捷径问题与处理**：设计题“选离质心最远的 H”在 1_01 线上几乎总能答对。
  - 枚举器优先提出“更远的 H 是干扰项”的集合，并按约 1:3 加入捷径能答对的集合。
  - 第一版（runs/enum-v32）捷径命中 52/524，成了反向线索；改进后为 90/610（约 15%，低于随机）。
  - 族里记录捷径诊断；测试要求命中率 ≤ 25% 且 > 0。
- **推断题的位置特性**：1_10 线答案几乎不在 A，1_01 线几乎不在 D（其余 J = 1 能级在物理上位于一侧）。枚举实例用 strict_rank；三条线合起来位置均衡。
- **运行 runs/family-pilot-v26**（v25 之后的修正版）：
  - 尝试 219，通过 218。唯一失败 FA-CONF-7063-max_dipole 与 v24 相同。
  - 独立检查 218/218；212 道旧题的学生包与答案与 v24 逐字一致。
  - 新增 6 道入库：QNI021、CNI021、CNI022（推断）；QND013、CND012、CND013（设计）。active 236 → 242。
  - 一开始失败过一次：v25 入库后完整测试有 1 项失败（test_admission）。原因是新题附件直接用了分子 XYZ，注释行带 QM7-X 构象编号（Geom-…），模型可据此查到数据集。
  - 修正：附件的原子数与原子行保持原样，只去掉注释行中的编号（rotational v0.1.1）；检查器改为逐行核对原子行，并拒绝含编号的注释。
  - 重跑为 v26，与 v25 相比只有两道 QM7-X 新题的附件注释行变化，题干、选项、答案不变。
- **全量探针 runs/enum-v33**（19 个族，用 v0.1.0 代码；v0.1.1 只改附件注释行，不影响接受与答案）：
  - 候选 28,464，抽样 3,505，接受 3,052，独立检查 3,052/3,052，各族答案位置都在容差内。
  - 原 17 个族与 v31 相同。新族：推断 96 个候选接受 66（其余因 strict_rank 拒绝），设计 607 个候选抽样 527 全部接受。
- **批量差距分析**（`docs/data/batch-plan.json`）：
  - 最多可选 582 → **640** / 1,230；满足能力比例 517 → **636**。
  - 满足规则的格子 0 → **2**（量子 0.1–1、化学 0.1–1）。
  - 化学 1–10 由 23 → 46（大客体 G2、G8、G10、G13 在 1–10 nm 格）。
- **160 道挑选**：量子 0.1–1 为感知 4 / 推断 3 / 设计 3。审核单元 45 → 46（45 族 + 1 个旧模板单元）。
- **测试**：新增 `tests/test_rotational.py`（10 项）。内容：h/8π² 常数、平面分子 I_c = I_a + I_b、旋转平移不变、两种对角化在每个分子上一致、检查器篡改检测、设计题领先幅度、主体分子不出题、枚举器捷径比例。完整测试 315 项：v25 入库后首次运行 1 项失败（见上），修正后重跑全部通过。
- **待办**：两个新族需 L1/L2 人工审核后才能批量生产。新族的样例题待审核，不计入正式题库。

## 批量选题暂定规则与差距分析（2026-10-06，Claude Code 会话，模型 claude-opus-5-5）

- **规则**：`templates/batch-selection-rule.json`，用户同意暂用，待导师确认。改规则只改这个文件。
  - 按数据来源分三档：A 档（实测结构充足，8 格）每格 100 道；B 档（结构有限：量子 1–10、化学 10–100、生物 100–1000）每格 60 道；C 档（依赖论文参数，5 格）每格 50 道。合计 1,230 道。
  - 每格的多样性下限（A / B / C）：
    - 题型族：≥ 6 / ≥ 4 / ≥ 6，三类能力各 ≥ 2 / 1 / 2；C 档另需 ≥ 2 个论文参数体系。
    - 来源：≥ 15 / 8 / 5。
    - 一个题型族最多 25 / 20 / 15 道。
    - 一个来源最多 8 / 8 / 10 道。
    - 同一来源 × 同一族最多 4 道。
    - 三类能力各约 1/3（±10%）。
  - 全库：论文参数题 ≤ 25%，实验证据题 ≤ 5%，一个来源 ≤ 15 道，一个族 ≤ 60 道，答案位置等量。
  - 三层上限同时生效、最后相加，不是相乘。
- **差距分析**：`tools/batch_plan.py` → `docs/data/batch-plan.json`。
  - 合并两部分：已入库的题型族题，以及枚举器的估计容量（`tools/enumerate_instances.py` 新增按格分布与 `--summarize`，由 runs/enum-v31 重新汇总，未重跑）。
  - 按题型族与来源配对，在全部上限下用最大流算出每格最多能选多少，再列出缺口。
  - 测试发现一个错误并已修正：每族、每来源的容量边曾按配对次数重复累加，使上限被高估（初算 722，改正后 582）。
- **结果（现有数据）**：
  - 在上限下最多能选 **582 / 1,230** 道；同时满足能力比例时 **517 道**。
  - 没有一个格子完全满足规则。论文参数题占可选题的 9.5%，在上限内。
  - 主要缺口：
    - A 档普遍缺推断或设计类题型族（量子、化学 0.1–1 各只有 1 个推断族、1 个设计族，能力平衡后只能选 50 道），生物 0.1–1、1–10、10–100 的结构来源也不足 15 个。
    - B 档化学 10–100 只有 1 个来源，生物 100–1000 只有 2 个。
    - C 档 5 格都只有 1–2 篇论文、1 个体系、3 个题型族。
- **测试**：新增 `tests/test_batch_plan.py`（规则自洽、最大流满足全部上限、发布结果与当前数据一致）。

## 枚举器扩到 17 个族；又修了 5 个答案位置或一致性问题（2026-10-04，Claude Code 会话，模型 claude-opus-5-5）

- **新增枚举器**：
  - 化学键长、键角：20 个 QM7-X 分子 + 16 个 SAMPL9 分子。`tools/build_molecule_assets.py` 把仓库内已有的 QM7-X JSON 导出成 XYZ，不新下载。
  - 整体尺寸（最大间距 / 回转半径）。
  - 衍射设计（选谱线、定波长、选晶体）；两个已有的大晶胞 MOF 也加入晶体列表，可用于材料 1–10 格。
  - 大组装体系列：尺寸、回转半径、Guinier、测 q 设计、衣壳结构。衣壳只用主外壳蛋白；PBCV-1 只问 T；SV40 不出衣壳题。
  - 粒子说明直接取自已有的手写规格，登记在 `templates/structures.json` 的 molecules / assemblies。
- **探针发现并修正的问题**：
  - **检查器缺元素**：SAMPL9 客体 G4 含 Si，出题端有 Si 的共价半径，三个检查器没有。已补 Si、Br、I（Cordero 2008）。
  - **散射 q 精度不一致**（潜在漏洞）：题干把 q 印成 2 位（Guinier）或 3 位（Debye）小数，规格里更精细的 q 也会被接受，导致题干与答案按不同的 q 计算。现在族会拒绝这种规格，枚举器按显示精度取 q。
  - **MOF 配位壳层**：立方路径的检查器用题干中 4 位小数的中心坐标，在 26 Å 晶胞中误差约 1e-3 Å。改为使用表中对应的原子。
  - **答案位置偏差 5 处**（`kit.require_rank` 统一处理“目标位置不可达就拒绝”，用于枚举规格）：
    - 键长：新增“多数了一根键”，并设 strict_rank。
    - 整体尺寸：`extent_choice` v0.3.0，三个常见混淆调为迷惑程度 2。
    - 组装体尺寸：`assembly` v0.3.0，新增两个方向的实心球换算；回转半径设 strict_rank。
    - Debye、测 q 设计：新增 Guinier 漏 1/3、Dmax/2 当 Rg、强度又平方一次。
    - Guinier：设 strict_rank。
  - **Debye 枚举器暂不启用**：空心外壳上较小值的错误很少同时有三个，接受的答案仍集中在 A/B（runs/enum-v29、v30）。族本身已改进，现有题因此得益。
- **全量探针 runs/enum-v31**：17 个族，候选 27,761，抽样 2,882，题型接受 2,459，独立检查 2,459/2,459，各族答案位置都在容差内。按接受率估计约 27,000 道可出（不含 Debye）。
- **运行 runs/family-pilot-v24**：生成 212/213，独立检查 212/212。34 道旧题选项变化，来自上述被修订的族（整体尺寸、键长、组装体、Debye、测 q）。题干与答案不变。
- **已知限制**：
  - 键长、Guinier、组装体回转半径中有些位置很少可达（如组装体回转半径的答案几乎不会在 D）。批量生产时的正式选题要按位置等量选取，已写入 RUNBOOK。
  - 化学键的说明是自动生成的连接关系（如“C–N 共价键，C2 连 3 个原子”），比手写的化学描述简单，但准确、可核对。
- **测试**：`tests/test_enumeration.py` 新增 5 项，共 299 项全部通过。

## 数据扩充（COD、PDB、大组装体）与二面角选项排序（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- **下载（经用户同意，公开数据）**：
  - COD：9 个，其中 6 个通过检查（刚玉、方解石、萤石、SrTiO3、闪锌矿、方钠石），记在 `docs/assets/materials/sources-cod-2026-10-03.json`。尖晶石、HKUST-1、UiO-66 因部分占位被读取器拒收，已删除。
  - PDB 小分子 6 个（1A6M、5PTI、1PGA、2LZM、7RSA、355D），记在 `docs/assets/bio/sources-2026-10-03.json`。
  - 大组装体 6 个（1RYP、1STM、2BUK、1CWP、1SVA、2FT1）：原始文件只在本地 `inputs/pdb/`，清单与哈希见 `templates/raw-inputs-2026-10-03.json`。
- **大组装体资产**：`tools/build_assembly_assets.py` 新增 `extra_assets`，按各文件自己的生物组装体定义（`_pdbx_struct_assembly_gen`）展开；1STM 是 12 个操作作用于 5 条链，不是 1–60。
  - 蛋白酶体：每残基一点。SPMV、STNV：衣壳 Cα + 亚基质心。CCMV、SV40、HK97：每链质心。
  - 原有资产逐字节不变。
  - 尺寸：19、17、19、24、43、60 nm，都在生物 10–100 格。
  - 新增 30 道（外形、回转半径、Guinier、Debye、测 q 设计、衣壳结构）。衣壳答案与已知结构一致：SPMV、STNV 的 T = 1；CCMV 的 T = 3，32 个壳粒，20 个六邻体；HK97 的 T = 7，60 个六邻体。SV40 全是五聚体，不出六邻体题。
- **第三个答案位置问题（主链二面角）**：
  - 问题：runs/enum-v12–v14 中答案集中在 A/B。原因是多数主链二面角为负，而错误机制大多给出更大的值。调整迷惑程度解决不了。
  - 修正：`local_geometry.py` v0.2.0。角度是周期量，选项按圆周递增排列，起点由批次目标位置决定，题干写明这一点（`kit.label_circular`）。“法向量夹角丢失符号”的迷惑程度调为 2。引擎改为记录各族实际的选项排序方式。
  - 修正后（runs/enum-v15）答案位置为 A70 / B75 / C72 / D75。
- **全量探针 runs/enum-v16**：10 个生物分子与 15 个晶体，候选 25,966，抽样 1,618，题型接受 1,429，独立检查 1,429/1,429，各族答案位置均在容差内；按接受率估计约 25,000 道可出。
- **运行 runs/family-pilot-v23**：尝试 213、通过 212，独立检查 212/212。旧题中只有 3 道二面角题的题干或选项变化。新增 30 道入库（BNP026–037、BNI027–037、BND012–016）。active 206 → 236。
- **160 道挑选**：生物 10–100 换入 6 道新颗粒题，仍为 4/3/3；备用 76 道。
- **测试**：新增 `tests/test_new_data.py`。内容：来源哈希与文件一致；被拒文件不存在；组装体资产与 sources 一致；已知 T 数；新颗粒都在 10–100 nm 格。

## 晶体族枚举器；首峰族答案位置修正（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- **枚举器扩到 8 个族**：
  - 新增配位壳层（每对元素）、首个衍射峰（Cu/Mo/Co/Cr 四条谱线，数值与 diffraction_design 已用的一致）、消光，覆盖 `templates/structures.json` 中的 9 个 COD 晶体。
  - 原子序数作为题设散射权重。
  - 抽样按 PDB 或 COD 编号分组（`enumerators.structure_of`）。
- **探针发现第二个答案位置问题（首峰族）**：
  - 问题：runs/enum-v06 中 32 道有 30 道答案为 C。原因是登记的错误机制几乎都给出更小的角。
  - 修正：`crystal.py` v0.3.0。新增三种给出更大角的错误：布拉格公式漏 2（`bragg_missing_factor_two`）、把最强反射当作第一个峰（`strongest_not_first`）、立方公式把根号写成指数和（`index_sum_for_root`）。`d = a` 的迷惑程度调为 2。
  - 另外，立方 CIF 经通用读取器读入后改走立方路径，保留中心化规则这类错误机制；之前 NaCl 的“最低指数 (1 0 0)”与“d = a”数值重合，无法同时作选项。
  - 修正后（runs/enum-v10、v11）各族答案位置均在容差内；8 道已有首峰题为 A2/B2/C2/D2。
- **全量探针 runs/enum-v11**：候选 7273，抽样 650，题型接受 583，独立检查 583/583。
- **重跑 runs/family-pilot-v22**：生成 182/183，独立检查 182/182。与 v21 比较：4 道首峰题（CsCl、MgO、金红石、ZnO）选项改变，其余只是版本号或未选候选清单变化。注册表同步更新。
- **下一步需要用户同意的数据下载清单**：见本次会话回复（COD 晶体与 PDB 结构，均为公开数据）。

## 注册表占位字段补全；晶体题型族支持任意晶系（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- **注册表补全**：`templates/registry.json` 中 31 处占位或过短的字段（“旧验证。”“同上。”“理想晶格。”等）按实际代码重写。
  - 写明每个检查器实际怎么复算，例如 FRET 从题干读 R0、Guinier 用成对距离恒等式、二硫键题核对 SSBOND。
  - 写明具体局限（缺陷、粒径分布、弛豫、钉扎、缺陷线等）。
  - 不在 160 道中的 6 个旧/规划行，明确写“旧专用脚本复算，未接入独立检查器”。
  - 现在没有剩余的“同上”或“旧验证”。只改说明，不影响任何题目。
- **新数据（经用户同意下载，COD，各数 KB）**：金红石 9004141（四方）、板钛矿 9004137（正交）、ZnO 2300112（六方，常压数据块 zno0）、α-石英 5000035（三方）。来源、哈希与原始文献记在 `docs/assets/materials/sources-noncubic.json`。
- **代码**：
  - 新增 `task_families/cell.py`（出题侧）：按 CIF 全部对称操作展开，不用 eval；晶格矩阵与倒格矢；0.3333 这类截断的特殊位置取精确分数。
  - `crystal.py` v0.2.0、`extinction.py` v0.2.0 增加 `cif_general` 路径；立方路径的算术与文字保持不变。
  - 新增 `checkers/cells.py`（检查侧，独立实现）：度规张量求距离与 d 间距，另写一个 CIF 展开器，核对学生表格与源文件逐个原子一致。
- **试跑中发现并修正的问题**：
  - 低对称晶体把配位多面体拆成几种距离（石英 Si–O 为 2 + 2），“最近壳层”的问法会误导。非立方改问“最短距离及该距离上的原子数”，并把“整个配位多面体”登记为错误机制。
  - ZnO 的 (1 0 0) 与 (0 1 0) 对称等价，同时做选项会让考生一次排除两项。非立方已排除彼此等价的干扰项。
  - CIF 把 1/3 写成 0.3333，使 ZnO 等价反射强度相差约 0.1%，已取精确分数。
  - 检查器原先用题干中 4 位小数的中心坐标，导致 ZnO 壳层分裂；改为使用表中对应的原子。
  - 第一次 v20 中 NaCl 首峰题的审核说明文字被我改动，已恢复，以保证立方题逐字节不变。
- **运行 runs/family-pilot-v21**：尝试 183、通过 182（7063 同前），独立检查 182/182。与 v19 比较：旧题只有晶体族版本号变化，新增 9 道。
  - 已知衍射线核对：ZnO (100) 31.77°、金红石 (110) 27.44°（Cu Kα），与标准粉末图一致。
- **入库（暂计）9 道**：MNP022–024（最短 M–O 距离：金红石、ZnO、石英）、MNI027–029（首峰：金红石、ZnO、石英）、MNI030–032（消光：金红石、板钛矿、ZnO），都在材料 0.1–1 格。active 197 → 206。
- **160 道挑选随之变化**：材料 0.1–1 换入 MNP022、MNP024，换出 MNI011、MNI017。该格从感知 2 / 推断 5 / 设计 3 变为 4 / 3 / 3。备用 46 道，审核单元仍为 45。
- **测试**：新增 `tests/test_noncubic.py`。内容：两套 CIF 展开对全部 9 个 CIF 的晶胞参数与原子组成一致（逐原子位置由检查器在每道题上核对）；已知组成；精确分数取整；度规与晶格矢量一致；已知衍射线；非立方实例通过；无对称等价干扰项；删原子、改 c、改 γ 都会被发现。

## 实例枚举器、FRET 族修正、出题系统展示页（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- **实例枚举器**：`enumerators.py`（放在 task_families/ 外，只写规格，不改变出题代码哈希）+ `tools/enumerate_instances.py` + `templates/structures.json`（4 个已提交结构：1UBQ、1CRN、6LYZ、1EHZ）。
  - 第一批覆盖 5 个族：主链二面角、二级结构、FRET 效率、二硫键设计、FRET 标记设计。
  - 流程：列出全部候选 → 剔除与现有规格重复的 → 按固定种子每结构抽样 → `family_engine.run` 生成（题型族自己拒绝不合格的）→ `verify_all` 独立复核 → 写容量报告（`docs/data/enumeration-capacity.json`，不含答案）。同时按族检查答案位置是否在 max(4, 15%) 容差内。
  - 结果（runs/enum-v05）：候选 7208 个，抽样 585 个，题型接受 520 个，独立检查 520/520 通过，各族答案位置均在容差内；按接受率估计，仅这 4 个结构就可出约 7000 道。二硫键设计只有 25 个候选，是真实的数据限制。
  - **只是容量探针，不入库**：按 RUNBOOK，批量生产要等题型通过 L1/L2。
- **探针发现的问题并已修正（FRET 效率族）**：
  - 问题：runs/enum-v01、v02 中正确项在 136 道里有 100 道是最大值（“选最大”可得 74%）。原因是 E > 0.5 时登记的错误机制全部给出更小的值。原来只有 3 道题，看不出来。
  - 修正：`task_families/scattering.py` v0.2.0。新增错误机制 `closest_atom_pair`（用两残基最近重原子对代替标记原子，得到更大的 E）；`r_equals_R0_default` 的迷惑程度由 1 调为 2；规格可给出题设 R0 列表（`R0_choices`），族按种子顺序选取使目标秩可达的值。注册表同步更新。
  - 修正后（runs/enum-v04-fret、v05）答案位置 A40/B33/C56/D31，在容差内。
- **全量重跑 runs/family-pilot-v19**：尝试 174、通过 173（7063 同前），独立检查 173/173。与 v18 相比只有预期变化：3 道 FRET 题（BNI009–011）选项改变，现在都达到目标位置（v18 中两道未达到）；Guinier 实例只是版本号变化。已重新导出工作台、入库、挑选、审核队列与审核表。
- **出题系统展示页** `docs/system.html`（数据由 `tools/export_system.py` 从仓库生成到 `docs/data/system.json`，测试保证不漂移）：
  - 内容：八条质量原则；五阶段十二步，每步写明输入输出、保证、局限、命令、相关代码（可展开源代码与哈希）；43 个题型族目录（可按能力、数据路线、是否有枚举器筛选，点开看考点、条件、错误机制、局限、代码链接）；独立性与可复现的六项机制；枚举器容量表；给审稿人的复现命令。
  - 首页与各页导航加入“出题系统”；旧 Builder 页标为归档。
- **测试**：新增 `tests/test_enumeration.py`、`tests/test_system_page.py`。
- **发现的遗留**：注册表有 31 处很短或占位的字段（如“旧验证。”“同上。”），会出现在 L1 卡片和展示页上，L1 之前应补全。

## 出题流程文档统一（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- RUNBOOK.md 改为标准执行规程。内容包括：质量原则（答案只由代码算出、独立检查器、先审代码再扩量、整族重生成、来源可核对、运行只追加、如实记录）；12 步标准流程及命令，并与 M0–M6 对照；审核 L0–L4；计划中的效率改进（标明未实现）；无法写成代码的题须先征得用户同意。
- 旧的逐题 AI 流程 Builder v0.3（pipeline.py、builder_modules/、prompts/、template_engine.py、choice_engine.py）归档，原文保留在 RUNBOOK 末尾，只用于追溯旧运行；代码未改动。
- AGENTS.md 的“沿用 M0–M6”一节改为“出题流程”，旧的会议与适配器说明移入“历史说明（归档）”。CLAUDE.md、README、QUICKSTART、DATAFLOW、PROTOTYPE、HANDOFF 加了指向 RUNBOOK 的说明。
- 只改文档，没有重跑实验。

## 160 道挑选、旧题处理、Excel 审核表（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- **160 道挑选（提议规则，待教授确认）**：`templates/prototype-selection-rule.json` + `tools/select_prototype.py` → `docs/data/prototype-selection.json`；审核页新增“160 道原型挑选”一节。
  - 规则：只选通过 L0 的题；先用经独立检查的题，不足 10 道才用旧模板题；同层内逐题选当前最少的能力（趋近 3/3/3）；同能力内优先不属于待教授决定的类别、审核单元和来源已选次数少；最后按 SHA-256(seed|id)，结果可复现。
  - 结果：选中 160、备用 37（不删除、不改状态）。感知 56、推断 59、设计 45。
  - 待教授决定类别全部在选中题里（各格没有替代题）：测量条件设计 12 道、证据型题 8 道。若教授不认，化学 10–100、生物 10–100 与 100–1000 的设计题需另补。
  - 设计题偏少的格：化学 1–10、量子 1–10、生物 100–1000 各 2 道；材料 0.1–1 感知只有 2 道（经独立检查的题恰好 10 道，旧感知题留作备用）。
- **旧题处理**：
  - 新增 `review_system.review_form`：挂有独立检查通过的四选一版本（familyVersions）的旧题，按该版本和所属题型族审核，不再单列旧模板单元。
  - 160 道里有 16 道属这种情况，真正的旧模板题只剩 2 道（CNP010 化学 1–10、BNP002 生物 1–10，两格经独立检查的题都只有 9 道）。
  - 审核单元：160 道需要 **45** 个（43 题型族 + 2 旧模板）。全部 active 需要 64 个（此前为 70）。
- **审核队列**：`tools/review.py queue` 默认只针对 160 道（`--all` 为全部 active）。L3 首批 160 道、71 层；`l3-prompts` 同样默认 160 道，旧题用其四选一版本出提示词。
- **Excel 审核表**：`tools/review_sheet.py export` → `docs/data/review-sheet.xlsx`（审核页可下载）。
  - 内容：说明页；L1、L2 各 45 行，每行含题型卡片、两个样例、链接、决定下拉、审核人、日期、意见和绑定哈希；另有“160 道挑选”页。
  - `import --file x.xlsx [--dry-run]` 先逐行检查（决定、具名审核人、日期、单元、绑定哈希与当前代码一致），任一行不合格整份不写；已导入的行跳过；写入走 `tools/review.py record`（追加）。
  - 审核页支持 `review.html?unit=<单元>` 直达。
- **测试**：`tests/test_review.py` 新增挑选与审核表测试（选中/备用覆盖全部 active、经独立检查优先、能力均衡、待决类别靠后、导入整份校验、绑定改动拒收、重复导入跳过）。
- **未做**：L3 模型调用（需用户选模型并提供密钥）；实际审核尚未开始，正式计入 0。

## 补齐量子、化学 100–1000 nm 两格，原型达到 160/160（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- **量子 100–1000（超导涡旋晶格，论文参数模型，10 道）**：
  - 参数来源：Cottet et al., arXiv:1401.4062（MgB2 低温洛伦兹透射电镜，5 K，实测磁场 50.8 / 56.1 / 117.3 / 188.7 G；论文用三角晶格 r = 1.075(Φ0/B)^1/2 对比实测间距）；Schaefermeier et al., arXiv:2602.13060（BSCCO-2212，NV 扫描磁强计，实测晶格常数约 0.855 μm、有效场约 3.26 mT；CC BY-NC-ND 4.0，只用数值）。
  - 资产：`tools/build_vortex_assets.py` → `docs/assets/families/vortex/`，理想三角涡旋晶格，每张图约 97 个涡旋，间距 356–855 nm。
  - 题型族（`task_families/vortex.py`）：`vortex_geometry`（间距、面密度）、`vortex_inference`（由晶格反推磁场；每个涡旋携带的磁通，答案为 h/2e = 2.068×10⁻¹⁵ Wb；中子散射首峰 4π/(√3a)）、`vortex_design`（在论文四个实测磁场中选间距、散射峰或密度达标者）。
- **化学 100–1000（胆甾相液晶螺距，论文参数模型，10 道）**：
  - 参数来源：Shaban et al., Materials 17, 5080 (2024)（E44 + R5011/S5011，HTP 107.5 μm⁻¹，螺距 0.355/0.362 μm，实测反射 585/593 nm、带宽 85.6 nm，ne/no 给定；CC BY 4.0）；Dinc et al., Org. Chem. Front. (2024)（LRCD/RRCD 涂层反射 670/603 nm，n = 1.6；CC BY 3.0）。均在内置浏览器中逐项核对。
    - Dinc 文中由 HTP 与浓度算出的螺距（338 nm）与其给出的 377 nm 不一致，推测浓度口径不同，因此只使用它的“反射波长 ↔ 螺距”关系与手性。
  - 资产：`tools/build_cholesteric_assets.py` → `docs/assets/families/cholesteric/`，理想均匀扭曲的指向矢场，每 5 nm 一点，长 1.5 μm，轴向任意。
  - 题型族（`task_families/cholesteric.py`）：`cholesteric_geometry`（螺距、手性加螺距；手性按题干给出的右手定则）、`cholesteric_optics`（反射中心波长，模型 592.7 nm 对实测 585 nm；带宽，模型 85.9 nm 对实测 85.6 nm；由螺距与浓度反推 HTP）、`cholesteric_design`（选掺杂浓度使反射接近目标、选左手且接近目标的膜、在反射上限内掺杂最少）。
- **题干规范**：全部题目都写有 “Model conditions”（出处、唯一实测输入、逐条理想化、与论文分析一致），检查器强制要求。
- **独立检查器**（`checkers/mesoscale.py`）：
  - 涡旋：由初基晶胞面积计算密度、磁场、磁通与 Bragg 峰。
  - 液晶：把指向矢投影到垂直于螺旋轴的平面，解卷绕后线性拟合，斜率给螺距，斜率符号给手性。
  - 首次自检有 3 处不一致，均已修正：两处是检查器问题（numpy 浮点转 Decimal；HTP 判断措辞与条件句冲突）。另一处是 LRCD 螺距 418.75 nm 恰在一位小数的舍入分界上，把螺距题改为两位小数。
- **运行**：`runs/family-pilot-v18`：尝试 174、通过 173（7063 同前），独立检查 173/173；v17 的全部旧实例逐字节不变。位置 A32/B53/C50/D38（偏差 21，在容差 25 内；A 偏少，后续可补偏大方向的错误机制）。
- **入库**（暂计）20 道：QNP020–022、QNI017–020、QND010–012、CNP024–026、CNI017–020、CND009–011；新增资源卡 4 张。active 177 → **197**；按每格 10 道封顶的有效覆盖 140 → **160 / 160**，16 格全部满格。

## 最新：教授认可论文参数模型题，题干补充“Model conditions”（2026-10-03，Claude Code 会话，模型 claude-opus-5-5）

- **教授回复**（用户转述）：论文参数模型题“看起来可以，题目中限定条件清晰就好，比如说明论文中的理想条件”。此前用户已向教授说明：参数来自论文实测，坐标按理想几何生成，这是我们为让模型从坐标识别结构而加的一步，理想化与论文分析数据时用的模型一致。
- **落实**：四类论文参数模型题（超晶格 10 道、胶体晶体 10 道、转角石墨烯 10 道、CdSe 量子点 5 道）的题干统一加一句 “Model conditions”，写明：
  - 唯一的实测输入及其出处（例：Hill et al. 2008 表 1 的 SAXS 晶胞边长；Gazmeh 2025 / Fookes 2023 的电镜球径；Cao 2018 / Kerelsky 2019 的转角；Yu 2003 的经验曲线以 TEM 粒径标定）；
  - 逐条列出理想化：完美有序、无空位、无堆垛缺陷、无热无序、粒径单分散；刚性转角，无弛豫、无异质应变；球形、无配体、无表面弛豫；
  - 这是论文分析数据时用的同一理想化：超晶格用完美 FCC 标定 SAXS 峰，胶体晶体用 Bragg 定律估算反射峰，转角石墨烯用刚性转角的莫尔公式。
  - 感知题不写晶格类型，避免泄露答案。
- **检查器同步要求**：独立检查器要求题干必须含这句条件说明，缺失即判失败；新增删去条件句后必须失败的测试。
- **运行**：`runs/family-pilot-v17`（本地）。与 v16 相比只有这 35 道题的题干文字变化，答案与选项不变；其余实例逐字节不变。已重新发布并入库。

## 最新：首页改版（2026-09-30）

- 首页导航新增“题型”（templates.html：覆盖总表、规划格、题型工作台）与“审核”（review.html）入口；顶部提示改为指向题型工作台与审核体系。
- 覆盖图改为紧凑的 4×4 格：每格只显示“题数 / 10”、状态（已满 / 超额 / 缺几道 / 尚无题目）与感知 / 推断 / 设计分布；点击格子跳到问题池并按该领域与推理尺度筛选（问题池新增“推理尺度”筛选）。旧版每格列出全部题目的长表格已移除。
- 首页缺口摘要改为显示“每格按 10 道封顶的有效覆盖 140 / 160（2 格空缺）”，不再出现负数缺口。

## 最新：补设计题——5 个缺设计题的格各补 3 道（2026-09-30，Claude Code 会话，模型 claude-opus-5-5）

- **新题型族**（独立检查器 `checkers/design_extra.py`）：
  - `diffraction_design`（材料 0.1–1、1–10，`task_families/diffraction_design.py`）：first_diffraction_peak 的逆问题。
    - 在四种 COD 晶体中选首个非零反射最接近目标 2θ 者（材料选择）。
    - 为一种晶体在四条 X 射线谱线（波长写在题干）中选最接近目标角者。
    - 求使首峰落在目标角的波长（数值题）。
    - 干扰项来自“忽略消光取最低指数反射”“θ 当 2θ”“a 当 d”等。
  - `disulfide_design`（生物 0.1–1，`task_families/protein_design.py`）：蛋白工程。
    - 在真实蛋白的四个残基对中，选唯一满足题给 Cα–Cα 4.4–6.8 Å、Cβ–Cβ 3.45–4.50 Å 的一对；其余至少偏离一个窗口 0.2 Å。
    - 干扰项为“只看 Cα”“只看 Cβ”，或两项都不满足。
  - `fret_design`（生物 1–10）：在 tRNA、泛素、溶菌酶的四个标记对中，选点偶极 FRET 效率（R0 为题设参数）最接近目标者；干扰项来自“1 − E”“r² 代替 r⁶”。
  - 生物 10–100 复用 `scattering_q_design`（1AON、1KX5、1A34）。
- **运行**：
  - `runs/family-pilot-v15`：尝试 154、通过 153，独立检查首次有 2 题不一致；原因是检查器解析多晶体权重时名称带前导空格，属检查器缺陷，修正后 153/153。
  - q 设计的求根改为 0.1/Rg 粗步长夹定区间后二分 60 次，运行时间从 8.3 分钟降到 4.8 分钟。
  - `runs/family-pilot-v16` 与 v15 逐字节相同，旧实例均不变，位置 A31/B48/C40/D34。
- **入库**（暂计）15 道：MND007–012、BND003–011。active 162 → **177**；有效覆盖仍为 **140/160**（这些格原已满格）。现在 14 个非空格都有设计题，这 5 格各 3 道。
- **超额**：材料 0.1–1（16）、材料 1–10（14）、生物 0.1–1（13）、生物 1–10（14）、生物 10–100（13）超过每格 10 道。定稿 160 题时需按能力均衡挑选或保留为备用。
- **需审定**：选谱线、定波长、选 q 都属于测量条件设计；选晶体、二硫键位点、FRET 标记位点属于对象或位点选择。二者是否都计为设计题，由 L1 审定。
- 审核队列已重建：64 个审核单元（37 个题型族 + 27 个旧模板），177 个实例停在 L0。

## 最新：A6——审核体系 L1–L3 工具（只建不运行）（2026-09-30，Claude Code 会话，模型 claude-opus-5-5）

- **组成**：
  - `review_system/`（纯函数）：审核单元、哈希绑定、记录校验、实例状态、分层抽样、校准抽样、固定四问提示词。
  - `templates/review-l3-questions.json`（固定四问及输出格式，文件哈希绑定）。
  - `tools/review.py`（命令行）：`queue` 一键生成待审清单；`record-l1` / `record-l2` 写审核记录；`l3-prompts` 生成抽查提示词（写到本地 runs/，不入库）；`record-l3` 录入模型结果与人工结论。
  - 网页 `docs/review.html`（从审核队列页链接）。
- **规则落实**：
  - L1/L2 记录必须有具名人工审核者，并绑定当前哈希：L1 绑定生成代码与注册表行，L2 绑定检查器与 checkers/common.py。任一改变，记录即“已失效”，需重审。
  - 记录只追加、不覆盖。L2 可附一次模型代码审阅（保存模型名与输出哈希）。
  - L3 按“单元 | 来源 | 尺度格”分层：新单元或新来源首批全检，稳定后每层 max(2, 10%)，按种子哈希确定性抽取。
  - L3 模型必须回答固定四问（能否仅凭题干和附件作答、科学意义、来源对应、结论是否过度）。任一项被标记即转人工；另从模型判“通过”的题中抽 max(3, 10%) 给人工校准。
  - 实例状态：L0 → L1+L2 → 正式。L3 未通过时停在 L1+L2。
- **当前清单**（`docs/data/review-queue.json`）：
  - 61 个审核单元：34 个题型族，外加 27 个旧模板族（旧模板的 L2 审阅其计算代码）。L1/L2 全部待审。
  - 162 个实例全部停在 L0。下一批 L3（l3-batch-001）为 79 层、162 道，因为全部是新单元、新来源，按规则全检。
  - 原型阶段多数层只有 1–3 道，稳定后同规模抽样仍有 127 道；批量生产后比例才会明显下降。**分层粒度是否合适需与教授讨论。**
- **未运行**：没有写任何审核记录（仓库中没有 reviews/ 目录），没有调用模型（model_calls = 0）。l3-prompts 与 record-l3 只在临时目录做过一次代码路径试跑，使用明确标注的合成夹具，未入库。
- **测试**：新增 `tests/test_review.py` 12 项，覆盖记录格式、哈希失效、只追加、抽样规则与确定性、分诊、状态流转、清单覆盖与不代批准；全部 252 项通过。
- **下一步（需要用户）**：
  1. 用户或教授按 review.html 的题型卡片做 L1/L2，用 `tools/review.py record-l1/record-l2` 记录；
  2. 选定 L3 抽查模型后，运行 `l3-prompts`，把提示词交给模型，再用 `record-l3` 录入；
  3. 按人工结论处理，不合格题型整族重生成。

## 最新：A2/A3——补齐四个短缺格的 16 个空位（2026-09-30，Claude Code 会话，模型 claude-opus-5-5）

- **下载**（用户批准）：6NCL.cif.gz（files.rcsb.org，7.3 MB，SHA-256 记录在 sources.json）；SAMPL9 仓库（MIT）的实测结合表 experimental_measurements.csv、README 与 18 个客体 PDB。原始文件在本地 `inputs/`（不入库）。
- **生物 100–1000（+3）**：PBCV-1 衣壳 6NCL，每链质心 × 60，共 6900 点，其中 Vp54 5040 个。
  - `assembly_extent`：Vp54 外壳 172.6 nm。
  - `capsid_architecture` 新增三聚体壳粒分支：N = 30(T−1)，T = 169；干扰项 84、85、168 各对应一种计算错误。`ALLOWED_T` 扩展到 h, k ≤ 15。
  - `scattering_q_design`：使强度首次降到 0.5 的测量 q。
- **生物 0.1–1（+3，A2 证据型推断）**：新题型 `secondary_structure`。
  - 由三残基片段的 φ/ψ 按题给四个参考构象取最近者；条目自身的 HELIX/SHEET 记录作证据，不一致即不出题。
  - 实例：1UBQ Glu43（β）、6LYZ Ile90（α）、1CRN Ile34（β）。
  - 独立检查器另从源文件读取 HELIX/SHEET 记录核对。
- **化学 1–10（+5，A2/A3 实测证据）**：SAMPL9 WP6，ITC，1× PBS，pH 7.40，298.15 K。
  - `binding_evidence_choice`（3 题）：四个客体中实测结合最强者，领先 ≥ 0.8 kcal/mol。
  - `binding_design_choice`（2 题）：从参考客体出发，唯一一个改善 ≥ 阈值的替换，所有候选离阈值 ≥ 0.3 kcal/mol。
  - 实测表逐项转录为 `docs/assets/families/hostguest/WP6-binding.json`，记录原表哈希。答案来自实验而非计算，这是有实验证据的设计题。
- **量子 1–10（+5，论文参数模型）**：Yu et al., Chem. Mater. 15, 2854 (2003)。
  - PDF 的字体编码打乱了数字，按一致的替换表解码后，与开放来源引用的系数一致：D(λ) 四次多项式，以及 ε = 5857·D^2.65。
  - 纳米晶为本项目构建的闪锌矿球形模型（晶格常数 6.08 Å 为模型假设，D 2.8–5.0 nm）。
  - `qdot_optics`：第一激子峰、消光系数、由吸光度求浓度。
  - `qdot_design`：吸收峰最接近 590 nm；吸收峰 ≥ 565 nm 的最小粒子。
  - 独立检查器从题干读系数，用四次方程求根（出题端用二分）。
- **运行**：`runs/family-pilot-v13` → v14（为主客体设计题补第三种错误机制“双阳离子但未达标”后重跑）：尝试 139、通过 138（7063 同前），独立检查 138/138，旧实例不变，位置 A28/B43/C36/D31。测试 240 项通过。
- **入库**（暂计）16 道：BNP025、BNI023–026、BND002、CNI014–016、CND007–008、QNI014–016、QND008–009；新增资源卡 `paper-yu-cdse-2003`，更新 `pdb-bio-nm`、`sampl9` 说明。active 146 → **162**；有效覆盖 124 → **140/160**。
- **现状**：16 格中 14 格满格；只剩化学 100–1000、量子 100–1000（共 20 个空位），需与教授商定。设计题仍缺：材料 0.1–1 / 1–10、生物 0.1–1 / 1–10 / 10–100。
- **需人工审定的新做法**：证据型题（主客体、二级结构）的答案来自实验或作者指认；测量条件设计（选 q）是否算设计题。

## 最新：A4 第六步——量子 10–100 nm（转角双层石墨烯莫尔超晶格，论文参数模型）（2026-09-30，Claude Code 会话，模型 claude-opus-5-5）

- **参数来源**（arXiv 公开全文，用 pypdf 提取文字逐项核对；只用数值，未转载文字或图）：
  - Cao et al., arXiv:1803.02342（Nature 556, 43 (2018)）：器件 M1 1.16°、M2 1.05°、D1 1.08°；定义 n_s = 4/A，A ≈ √3a²/(2θ²)，a = 0.246 nm；文中半满密度 n_s/2 ≈ 1.2–1.6×10¹² cm⁻²（本模型 M2 为 1.282，一致）。
  - Kerelsky et al., arXiv:1812.08776（Nature 572, 95 (2019)）：STM 区域 1.10°、0.79°（另有 2.02°，周期约 7 nm，属 1–10 格，未用）；无应变 λ = a/(2 sin(θ/2))，并指出实际样品有异质应变。
  - 两个 PDF 由 WebFetch 自动缓存在本会话的 tool-results 目录（不在项目内、未入库）。
- **模型**：`tools/build_moire_assets.py` 生成刚性转角模型（无弛豫、无应变），`docs/assets/families/moire/sources.json` 记录出处；题干写明是模型。
  - AA 堆垛区中心图：45 nm 内的 AA 位点，相当于 STM 亮点，nm，确定性旋转。
  - 1.10° 的两层原子块：AA 位点 2 nm 内全部碳原子，共 962 个，层间距 3.35 Å。
- **新题型族**（`task_families/moire.py`；独立检查器 `checkers/moire.py`）：
  - `moire_geometry`（感知）：莫尔周期、莫尔晶胞面积。
  - `moire_inference`（推断）：由两层原子求转角再求莫尔周期；完全填满（n_s）与半满载流子密度；由莫尔图反推转角。
  - `moire_design`（设计选择）：在论文实际样品中选一个，使半满密度最接近 1.3×10¹²、n_s 最接近 2.8×10¹² cm⁻²，或莫尔周期最接近 13.5 nm。
  - 独立检查器：AA 图用初基矢量叉积求面积（不用 √3/2 公式），并验证所有位点在同一格子上；原子块用每层晶格矢量的六重相位平均求取向（出题端用键角平均）。
- **运行**：`runs/family-pilot-v11`（本地，记录）独立检查 121/122，唯一不一致为检查器缺陷（设计题措辞“complete filling”未识别），已修正；同时补充偏大方向的错误机制：次近邻 AA 距离、层间距当晶格常数、AA–AB 距离当周期，并把 2λ 的可信度调为中。重跑 `runs/family-pilot-v12`：尝试 123、通过 122（7063 同前），独立检查 122/122，v10 的全部旧实例不变，位置 A25/B37/C32/D28。
- **入库**（暂计）10 道：QNP017–019、QNI010–013、QND005–007；新增资源卡 `paper-cao-magic-angle`、`paper-kerelsky-tbg-stm`。active 136 → **146**；有效覆盖 114 → **124/160**；量子 10–100 满 10（3/4/3）。
- **剩余空位 36 个**：量子 1–10（5）、化学 1–10（5）、生物 0.1–1（3）、生物 100–1000（3）、化学 100–1000（10）、量子 100–1000（10）。后两格需与教授商定。

## 最新：A4 第五步——材料 100–1000 nm（胶体光子晶体，论文参数模型）（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- **参数来源**（均在内置浏览器中逐项核对 PMC 公开全文；只用数值，未转载文字或图，未下载文件）：
  - Gazmeh et al., *Sci. Rep.* 15, 38349 (2025)（PMC12583473，CC BY-NC-ND 4.0）表 3：聚苯乙烯样品 S1–S8 的 FESEM 球径（208.85–547.21 nm）与正入射实测反射峰（492–872.5 nm）；模拟表中 PS 折射率 1.59。
  - Fookes, Polo Parada, Fidalgo, *Sensors* 23, 1433 (2023)（PMC9920682，CC BY 4.0）参数表：球径 266 nm、SiO2 1.46、n_eff 1.35、入射 30°；预期带隙约 547 nm，实测 528–538 nm。
  - 另查过 PMC7932782（SiO2/PEGDA 反蛋白石），其颜色与波长对应在文中前后不一致，未采用。
- **模型**：`tools/build_opal_assets.py` 生成接触球理想 FCC 晶粒（177 个球心，nm，确定性旋转），`docs/assets/families/opals/sources.json` 记录参数、出处与实测峰。
  - 论文的有效折射率公式是图片，无法核对其约定，因此题干明确给出模型：接触球、n_eff² = Σ f_i n_i²、Bragg–Snell。
  - 模型值与实测峰相差约 1%（S3：815.0 对 805；S7：535.9 对 532；SiO2 30°：544.7 对预期约 547）。
- **新题型族**（`task_families/photonic.py`；独立检查器在 `checkers/superlattice.py`，复用初基基矢/倒格子分析，并由初基胞体积求球体积分数）：
  - `opal_geometry`（感知）：球径、密排面间距、常规晶胞边长。
  - `opal_bragg`（推断）：正入射反射（空气；空隙充水为模型假设）、30° 斜入射（论文 n_eff）、反射落在 500 nm 所需的入射角。
  - `opal_design`（设计选择）：在论文实际合成的四个样品中选一个，使反射最接近 540 nm 或 820 nm，或在低于 700 nm 的前提下球径最大；每个错误选项注明在哪种错误下会被选中。
- **运行**：
  - `runs/family-pilot-v09`（本地，记录）：答案位置偏差 17，超过容差 16；原因是部分实例缺少偏大方向的可信错误机制。
  - 补充机制后重跑 `runs/family-pilot-v10`（未放宽容差），补充的机制为：晶胞边长当面间距、最近邻当晶胞边长、第三近邻当晶胞边长，并把“报告晶胞边长”的可信度调为中。
  - v10 结果：尝试 113、通过 112（7063 同前），独立检查 112/112，位置 A23/B33/C30/D26。
  - 这一调整使上一轮刚入库的 3 道超晶格题换了一个干扰项（MNP016、MNP018、MNI022，编号不变，已重新入库），其余旧实例不变。
- **入库**（暂计）10 道：MNP019–021、MNI023–026、MND004–006；新增资源卡 `paper-ps-opal-rulers`、`paper-silica-opal`。active 126 → **136**；有效覆盖 104 → **114/160**；材料 100–1000 满 10（3/4/3）。
- **顺带修正**：入库记录的答案与评分说明中数值单位统一显示为 °、Å 等（原为 degree、angstrom 字样），涉及 15 条记录的文字，数值不变。
- **下一步**：量子 10–100（转角双层石墨烯 moiré）；化学、量子 100–1000 仍待与教授商定。

## 最新：A4 第四步——材料 10–100 nm（DNA 连接金纳米粒子超晶格，论文参数模型）（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- **参数来源**：Hill, Macfarlane, Senesi, Lee, Park, Mirkin, *Nano Lett.* 8, 2341 (2008)，表 1（NIH 作者稿 PMC8191496，在内置浏览器中逐字核对）：五种 DNA 连接子的 FCC 超晶格 SAXS 晶胞边长 39.8 / 45.9 / 57.0 / 67.5 / 76.6 nm。只用这些数字，不转载论文文字或图。未下载任何文件。
- **模型**：`tools/build_superlattice_assets.py` 生成理想 FCC 晶粒（晶格点在 2.2a 球内，177 个粒子中心，nm，6 位小数），按文件名 SHA-256 做确定性随机旋转，使晶格必须从坐标中识别；`docs/assets/families/superlattices/sources.json` 记录参数与构建方式。题干和范围都写明“按论文参数构建的模型，不是实测粒子坐标”。
- **新题型族**（`task_families/superlattice.py`；独立检查器 `checkers/superlattice.py`）：
  - `superlattice_shell`、`superlattice_metric`（感知）：最近邻壳层“N at D nm”、常规晶胞边长、最密排面间距。
  - `superlattice_saxs`（推断）：首个与第二个非零 Bragg 反射的 q（FCC 中 (100) 消光）、给定 10.3 nm 金核时的金体积百分数。
  - `superlattice_design`（设计选择）：在论文实际做出的四种连接子中选一种，达到目标 q*、目标间距，或在“金含量 ≥ 1%”约束下间距最大；每个错误选项注明在哪种错误下会被选中。论文本身即以间距–连接子长度关系设计连接子。
  - 独立检查器不用 d 间距公式：在最近邻矢量中选体积最小的初基基矢，验证全部粒子落在整数格点上，再由倒格子枚举 |G|；常规边长 = (4V)^(1/3)。
- **运行**：`runs/family-pilot-v08`（本地）：尝试 103、通过 102（7063 同前）；v07 的全部旧实例逐字节不变。首次独立检查发现 5 题不一致，**均为检查器缺陷**（近共面三元组被当作基矢；等价倒格矢按 9 位小数去重不稳），修正后 102/102；`runs/family-pilot-v08-independent-check.json` 保留了首次失败记录。位置 A18/B32/C29/D23（在 15% 容差内）。
- **入库**（暂计）10 道：MNP015–018、MNI020–022、MND001–003；新增资源卡 `paper-dna-au-superlattice`。active 116 → **126**；有效覆盖 94 → **104/160**；材料 10–100 满 10（4/3/3），也是材料领域第一批设计题。
- **尚缺**：本格 10 题来自同一篇论文的 5 个晶格。下一步：材料 100–1000（蛋白石光子晶体）、量子 10–100（转角双层石墨烯）。

## 最新：A4 第三步——化学 10–100 nm（7ARQ DNA 折纸）（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- **数据**：7ARQ（DNA 折纸 16 螺旋束，冷冻电镜 10 Å 赝原子模型，已获批下载）约简为每核苷酸一个 C1′ 点（2689 点，脚手架 1317 / 订书钉 1372），资产 `docs/assets/families/assemblies/7ARQ-nucleotide-points.txt`。螺旋束长约 34 nm、Rg 9.4 nm。10 Å 分辨率下螺旋截面排布不够清晰，因此不出螺旋计数或螺旋间距题（后者约 2.5 nm，也属 1–10 格），只用整束的量。
- **新题型族**（`task_families/assembly.py` v0.2.0；独立检查器在 `checkers/migrated.py`）：
  - `debye_intensity`（推断）：q·Rg > 1.3 时的取向平均散射强度，必须用全部点对的 Debye 求和；干扰项为超范围 Guinier、等 Rg 均匀球、R = Rg 的球、单一方向（无取向平均）、单轴离散度、振幅、q 约定错误。
  - `scattering_q_design`（设计，推断的逆问题）：选择测量 q，使强度首次降到目标值。**这是测量条件设计而非结构修改设计，是否计为设计题需教授在 L1 审定。**
  - 独立检查器不用 Debye 公式：对方向做 Gauss–Legendre × 均匀 φ 求积，直接平均 |Σ exp(iq·r)|²（阶数 > q·直径 + 30）；求根用自己的步长与 Illinois 试位法。两点手算例精确到 1e-12。
  - `guinier_intensity` 支持带标签的点表输入。
- **规划器**：注册表可写 `excluded_cells`（题型存在但该格暂无数据源），规划器不据此给路线；化学 100–1000、化学 1–10（散射）已标注。
- **运行**：`runs/family-pilot-v06`（本地，记录）；为让新题型能达到各个目标秩，补充偏大/偏小的错误机制后重跑 `runs/family-pilot-v07`：尝试 93、通过 92（7063 同前），独立检查 92/92；位置 A18/B29/C26/D19（未再放宽容差）。v05 的 80 个旧实例逐字节不变（仅 assembly 族版本号变为 0.2.0）。
- **入库**（暂计）12 道：
  - 化学 10–100：CNP020–023（整束/脚手架的最大尺寸与 Rg）、CNI011–013（Guinier、两个 Debye）、CND004–006（三个测量 q 设计）。
  - 生物 100–1000：BNI022（6CGR VP5 外壳 Debye）、BND001（6CGR 测量 q 设计）。
  - 新增资源卡 `pdb-dna-origami`；更新 `pdb-bio-nm` 说明。
  - active 104 → **116**；有效覆盖 82 → **94/160**。化学 10–100 满 10（4/3/3）；生物 100–1000 为 7/10。
- **顺带修正**：入库题的完整输入 input.txt 中 nm 单位选项原先漏写单位（BNP017–024 已重写）；nm⁻¹ 在页面与答案中正常显示。
- **尚缺**：化学 10–100 全部来自同一结构；生物 100–1000 仍只有 6CGR。下一步：材料 10–100 / 100–1000、量子 10–100（按论文参数构建的模型）。

## 最新：A4 第二步——生物 10–100 与 100–1000 nm（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- **下载**（用户批准，均来自 files.rcsb.org，wwPDB CC0）：1AON、1KX5、1A34、7ARQ、6CGR。原始文件在本地 `inputs/pdb/`（不入库）；仓库只提交约简资产 `docs/assets/families/assemblies/`（共约 556 KB），`sources.json` 记录原始文件 SHA-256 与约简方法。生成脚本 `tools/build_assembly_assets.py`（带引号的 mmCIF 字段用正则分词；按沉积的 60 个二十面体操作展开）。
  - 1AON GroEL–GroES：每残基一点，8015 点；1KX5 核小体：1266 点；1A34 STMV 衣壳：Cα 8820 点，另有 60 个亚基质心；6CGR HSV-1 衣壳：链 Cα 质心 × 60 操作，3060 行（VP5 960、VP26 900、VP23 600、VP19C 300 等）。
- **新题型族**（`task_families/assembly.py`，独立检查器在 `checkers/migrated.py`）：
  - `assembly_extent`、`assembly_rg`（感知）：整个颗粒（或指定组分外壳）的最大点对间距与等权回转半径。最大间距用 numpy 分块穷举，再用 Decimal 复核最优点对；干扰项为包围盒对角线、2×最大中心距、单轴跨度、平均/最大半径、球体换算、单轴均方根、选错组分等。
  - `capsid_architecture`（推断）：由外壳蛋白拷贝数 N 按 Caspar–Klug 关系推断 T = N/60、壳粒数 10T+2、六邻体数 10(T−1)。
  - `guinier_intensity` 增加 XYZ 资产输入，以及“单轴离散度当作 Rg”这一偏大的错误机制。
- **推理尺度如实处理**：放弃了相邻亚基间距（约 5 nm，属于 1–10 nm 格）这类题，只用整颗粒量。
- **大输入按引用发布**：超过 4 万字符且与已提交资产逐字节相同的输入，在工作台 JSON 中只存 `{url, sha256, chars}`；`verify_all.rehydrate()` 复原并核对哈希，网页展开时再加载，入库记录直接链接共享资产。
- **运行**：`runs/family-pilot-v04`（本地，保留作记录）；加入新错误机制后重跑 `runs/family-pilot-v05`：尝试 81、通过 80（7063 同前），独立检查 80/80。答案位置 A15/B26/C22/D17；测试的位置偏差容差放宽为批量的 15%。与 v03 相比，旧实例只有 FA-GUIN-6LYZ/1EHZ/1BNA 三题的选项因新机制改变，已重新入库（BNI012–014 的 input.txt 随之更新）。
- **入库**：新增 15 道（暂计）：
  - 生物 10–100：BNP017–022（1AON/1KX5/1A34 的最大尺寸与 Rg）、BNI015–018（三个 Guinier 题与 STMV 壳粒数）。
  - 生物 100–1000：BNP023–024（HSV-1 VP5 外壳最大尺寸 113.7 nm、Rg）、BNI019–021（T=16、壳粒 162、六邻体 150）。
  - active 89 → **104**；按目标封顶的**有效覆盖 67 → 82/160**。生物 10–100 满 10 格；生物 100–1000 为 5/10。
- **尚缺**：这两格没有设计题（目前无有证据的设计路线）；生物 100–1000 的题全部来自同一颗粒 6CGR，需要第二个颗粒（例如其他大型衣壳）增加多样性。
- 下一步（A4 其余格）：化学 10–100（7ARQ DNA 折纸，已下载）；材料 10–100 / 100–1000 与量子 10–100（按论文参数构建的模型，用户已认可）；化学、量子 100–1000 仍需与教授商定。

## 最新：A4 第一步——大尺度可行性调研（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- 新增 `templates/scale-feasibility.json`，记录 8 个大尺度格和 3 个小尺度缺口的候选数据源、证据路线（实测结构 / 实测结构的公开约简 / 按论文参数构建的模型 / 暂无）、URL、许可、下载需求与风险。覆盖规划器与网页格子详情会显示这些内容。仅做了调研，**尚未下载任何文件**。
- 结论：
  - 可行性高：生物 10–100（1AON、1KX5、1A34）、化学 1–10（SAMPL9 实测结合自由能，可出有实验证据的设计题）、生物 0.1–1（φ/ψ 与 HELIX/SHEET 记录）。
  - 可行性中：生物 100–1000（6CGR HSV-1 衣壳，约 125 nm，用链质心约简）、化学 10–100（7ARQ DNA 折纸 16 螺旋束）、材料 10–100（纳米颗粒超晶格参数）、材料 100–1000（蛋白石光子晶体）、量子 10–100（魔角转角双层石墨烯 moiré）、量子 1–10（CdSe 量子点尺寸–带隙曲线）。
  - 可行性低，需与教授商定：化学 100–1000、量子 100–1000。
- 待用户批准的下载（均来自 files.rcsb.org，wwPDB CC0）：1AON.pdb（约 5 MB）、1KX5.pdb（约 1.5 MB）、1A34.cif（<1 MB）、7ARQ.cif.gz（压缩后约 1.5 MB）、6CGR.cif.gz（压缩后约 6 MB）。原始文件拟放在本地 inputs/（不入库），仓库只提交约简后的资产，并记录来源哈希。

## 最新：A5 完成——旧计算器迁入题型族接口（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- **五个迁移题型**（均有独立检查器，位于 `checkers/migrated.py`，不导入出题代码）：
  - `named_bond_distance`（local_geometry.py）：按化学含义命名的键长——磺酰 S=O、芳环 C–Cl、末端 N–N、C–NH2、6LYZ 二硫键 SG–SG（附 SSBOND 记录）。
  - `coordination_shell`（crystal.py）：无限周期晶体最近壳层，选项形如“N at D Å”；包括 MgO、CsCl，以及 SALEM-2 的 Zn–Zn 四连接、MOF-5 Zn4O 节点的六连接。
  - `first_diffraction_peak`（crystal.py）：由全部原子坐标跳过消光反射，求首个非零反射的 2θ（Cu Kα），取代只代入给定 d 的公式题。
  - `fret_efficiency` 与 `guinier_intensity`（scattering.py）：题干给模型参数（R0、q、散射体假设），不给公式。
- 另用已有 `named_bond_angle` 题型重做 QNP005（磺酰 O=S=O 键角）。
- **干扰项修正**：Guinier 原有错误机制全部使强度变小，导致正确答案总是最大值；补充“振幅代替强度”“q 换算多除以 10”两种偏大的错误后，秩平衡恢复。
- **运行**：`runs/family-pilot-v03`（本地）尝试 66、通过 65（7063 同前）；旧 44 例与 v02 逐字节一致；独立检查 65/65。已重新发布工作台。
- **入库**（共 21 道）：
  - 取代 12 道旧待修题：QNP002–006、BNP007、MNP004/005、MNI004/006/007、BNI004。
    - MNI006/007 的新版同时更正了来源（MOF-5 为 COD 1516287；SALEM-2 名称准确）。
  - 新增 9 道。
  - active 68 → **89**；rework 45 → 33；archived 20。
  - 按目标封顶的**有效覆盖 67/160**（此前 54）。
- **现状**：0.1–1 nm 与 1–10 nm 两档中，未满格的只剩量子 1–10（5）、化学 1–10（5）、生物 0.1–1（7）；10–100 与 100–1000 nm 共 8 格全空。设计题只有量子、化学 0.1–1 两格。
- admission-map 支持按实例覆盖领域等元数据（例：6LYZ 二硫键归生物）。测试 217 项通过。
- 下一步：A2 论文证据型推断，以及 A4 大尺度调研（这是剩余空位的主要来源）。

## 最新：A1 完成——立体化学三级题（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- **做法**：本机无 RDKit，因此不给 R/S、E/Z 命名（这需要 CIP 优先级）。所有判定只依赖几何与键连：
  - 共价半径成键图，加图不变量判断键连；
  - 立体中心：四配位、锥形 S/P、氮杂环丙烷 N（该类 N 翻转慢，构型稳定），以手性符号为描述符；
  - C=C / C=N 双键：顺反描述符。
  每个判定都与 QM7-X 自带的立体异构体标签交叉核对，不一致即拒绝（例：7165 是真对映体，但数据集只有两个不同环褶构象，按能量检查保守拒绝）。
- **三个题型族**（`task_families/stereo.py`，独立检查器 `checkers/stereo.py`，不导入出题代码）：
  - 感知 `stereo_relationship`：判断 X 相对 S0 是同一化合物、对映体、非对映体还是构造异构体；四个固定类别，每类 2 例。
  - 推断 `stereo_property_inference`：两非对映体的能量高低 × 偶极大小四种组合，差值须 ≥1 kcal/mol 且 ≥0.10 e·Å；共 4 例。
  - 设计 `stereo_design_selection`：只允许改变构型，要求能量降低 ≥1 kcal/mol；陷阱为镜像（按反演对称能量不变）、只改构象（更低但不允许）、构造异构体；共 3 例。
  - 所有结构都经刚性旋转平移（内部几何不变），学生包不含数据集编号。
- **数据**：`tools/build_family_assets.py --stereo` 从本地 8000.hdf5 导出 15 个分子的全部立体异构体构象，存于 `docs/assets/families/stereo/`（104 KB，CC BY 4.0）。
- **运行**：`runs/family-pilot-v02`（本地）尝试 45、通过 44（7063 失败同前）；旧 29 例与 v01 逐字节一致；独立检查 44/44 通过。已重新发布工作台。
- **入库**：15 道新增，暂计为 CNP012–019、CNI007–010、CND001–003。active 53 → **68**（暂计 26）。
  - 注意：它们全部落在化学 0.1–1 nm 格（QM7-X 最多 7 个重原子）。该格现有 24 道，超出目标 10 道；每格按目标封顶的**有效覆盖为 54/160**（此前 53）。覆盖规划器与网页现在同时显示原始计数、封顶有效覆盖和超额格。超额题有效，可在选定 160 原型时作为储备。
- 测试 211 项通过（新增立体题 5 项、检查器篡改 3 项；入库测试改为由映射推导期望值）。
- 下一步 A5：迁移旧计算器（局部距离、配位壳层、FRET/Guinier、布拉格）。这些题分布在多个领域和尺度，能提高封顶后的有效覆盖。

## 最新：A0 完成——新题入库与覆盖规划器（2026-09-29，Claude Code 会话，模型 claude-opus-5-5）

- **入库（暂计）**：`templates/admission-map.json` 明文记录去重规则，由 `tools/admit_family_instances.py` 执行，只接受独立检查通过的实例，重复运行结果相同。
  - 新增 9 道：BNP013–015（主链二面角）、MNI011–012（NaCl/金刚石消光）、QND001–004（构象设计）。
  - 替换 2 道：MNI013/MNI014 替换 MNI008/MNI009；旧记录转历史归档，并加 supersededBy 指向新版。
  - 另 18 道只是在旧 active 题下挂 familyVersions 链接，不重复计数。
  - 新记录标记 admission=provisional_auto_verified，附件写在 docs/assets/families/instances/。
  - **active 42 → 53（暂计 11）**；lifecycle：active 53 / rework 45 / backlog 18 / archived 8。
- **覆盖规划器**：`builder_modules/m0_scope/coverage.py` 增加暂计计数；新增 `tools/plan_coverage.py` → `docs/data/coverage-plan.json`，对 16 格 × 3 能力列出现有数、软目标缺口和可用路线（有代码可直接出题 / 需迁移 / 待实现 / 无路线）。
  - 当前 38 个能力缺口、108 个空位；按最佳路线：可直接出题 3、需迁移 4、待实现 3、无路线 28。无路线的全部集中在 10–100 和 100–1000 nm 两个尺度，以及材料的设计题。
- 注册表新增两行规划（stereo_property_inference、stereo_design_selection，对应 A1），共 21 行。
- 网站：
  - templates.html 新增“160 道原型：缺口与出题路线”格子图，点格子可看细节；工作台支持 `?instance=` 直达；
  - 题库详情页中，新题链接到工作台，旧题显示四选一版本链接；
  - 已检查桌面与 375px 手机宽度、无控制台错误。
- 已重新导出 prototype-progress、admission-audit、builder-modules、task-coverage。测试 203 项通过（新增 tests/test_admission.py 5 项）。
- 下一步：A1 立体化学三级题。

## 用户决定（2026-09-29）

- 第一步仍是完善“自动高质量出题系统”；先做 160 道全类型覆盖的原型，之后再批量生产。
- 投稿目标 ICML/KDD；模型测评暂不做。
- 偏纯计算题（如最大间距、回转半径）经轻量化验证后可以保留在正式题库。
- 采纳改进点：补大尺度、补论文题比例、做立体化学梯子、设计题逐步走向“推断的逆问题”。
- 后续计划见交接文件第 6 节（阶段 A 完善系统：A0–A7；阶段 B 填满 160 道；阶段 C 统一审核）。

## 用户决定（2026-09-28）

- 以计算性质为证据的构象设计选择算设计题（conformer_target_selection 在注册表中已注明）。
- 题型族实例可计入 160 配额。计入时去重：9 个全新 + 2 个替换旧 rework 题（MNI008/009）；另有 18 个是旧 active 题的新格式，不重复计数。去重后 active 可为 53。**尚未写入 catalog，待用户确认去重规则。**
- 暂不做具体抽查审核，等整体审核系统（L0–L4，设计见交接文件 7b 节）建成后统一测试。抽查比例与模型随系统确定。

## 最新：题型级独立检查器（2026-09-24，Claude Code 会话，模型 claude-opus-5-5）

按第五次会议“每种题型写确定性代码检查 input→output、模型只抽查”的要求实现：
- 新增 `checkers/`（common.py、families.py，覆盖全部 6 个族引擎、7 个运行中题型）与 `verify_all.py`。检查器不导入任何出题代码（测试强制），只读学生包与答案键；参数从题干读出，换公式重算，核验四个选项、答案键、学生包泄漏与来源 SHA-256。细节见 METHODOLOGY.md 末节。
- `runs/family-pilot-v01`：29/29 通过（报告 `runs/family-pilot-v01-independent-check.json`，本地）。`tools/export_family_workbench.py` 现在先跑独立检查，任一失败即拒绝发布，并写出 `docs/data/independent-check.json`（含检查器代码）。已发布的 family-workbench.json 重新导出后内容不变。
- 注册表新增 `independent_checker` 字段；覆盖总表与 templates.html 工作台显示每例独立检查状态、重算记录与检查器代码。
- 测试 198 项通过（新增 tests/test_checkers.py 14 项：独立性、手算例、篡改例）。
- 仍待办：分层抽样的语义审查（模型/人工）尚未实施，比例未定；检查器本身待人工代码审阅。旧 v0.1 数值/选项运行未纳入 verify_all（其答案由 test_template_engine / test_choice_engine 覆盖）。

## 最新：题型覆盖扩展（2026-09-24，Claude Code 会话，模型 claude-opus-5-5）

按 CLAUDE_HANDOFF.md 执行 A–D。基线 27a3463。已参考五次会议记录（用户提供的 docx，本地阅读，未入库）。

**已完成**
- A 盘点：`templates/registry.json` 升为 v0.2 覆盖总表（19 行，唯一定义来源），字段含考点、能力、领域、输入/推理尺度及限制、物理条件、输出、来源、答案方法、≥3 类干扰机制、四选一校验、代码/测试路径、M0–M6 对应、状态、缺口、优先级。旧 80 道候选与 50 个筛查族全部映射（测试强制）。导出 `docs/data/task-coverage.json`（`tools/export_coverage.py`）。状态：已接通 2、新族试跑 5、旧题待迁移 7、已规划 3、需重建 1、暂不开放 1。
- B 接口与真实试跑：`task_families/`（kit + 5 个新族 + extent v0.2）与 `family_engine.py`；输入全部来自 docs/assets（新增 `docs/assets/families/` 的 QM7-X 受力与构象 JSON，由 `tools/build_family_assets.py` 从本地 8000.hdf5 提取，并与已发布 QNP001/QNI001/QNI002 坐标、受力逐项一致；QM7-X 为 CC BY 4.0）。运行 `runs/family-pilot-v01`（本地，未入库；种子 geobench-family-v1）：尝试 30、程序核验通过 29、失败 1（FA-CONF-7063-max_dipole：无唯一最优四元组，按规则记录，不强凑）。模型调用 0。
  - 感知：named_bond_angle（FA-ANG-BCD/WP6/DMBCD，对应 CNP001/002/006，答案与旧题一致）；backbone_torsion（FA-TOR-1CRN-G20 φ=+106.3°、1UBQ-V26 ψ、6LYZ-T43 φ，新题型）。
  - 推断：force_path_derivative（FA-FP-QM7X-7001/7002/7035，7002 为 B→A 方向，数值与 QNP001 等一致）；kinematic_extinction（NaCl、金刚石、SALEM-2、MOF-5）。
  - 设计选择：conformer_target_selection（FA-CONF-7050 最大偶极、7206/7095 最低能量、7032 最大偶极）。四候选均检查原子、键连图、立体中心、与 S0 不同、偶极一致，去除同一/镜像构象，唯一最优领先 ≥ 阈值；学生包不含数据集编号和性质。旧 M3 对 design 的拒绝未改动。
- C 捷径：`extent_choice_v2` 在同 12 份输入上重建选项（新增重原子、包围盒对角线、两最大中心距之和、含范德华半径、质量加权、N−1 等机制）；数值选项升序、正确秩按批次轮换。v0.1 中最大间距“总选最大”5/9、回转半径“总选最小”2/3，合计 7/12；v0.2 同 12 题“总选最大”1/12、“总选最小”3/12、第二/第三各 4/12。v0.1 运行与页面记录保留。各族捷径统计见运行报告；**程序通过 ≠ 难度合格**。
- D 网站：templates.html 顶部新增覆盖总表（能力/状态筛选、逐行展开）与题型工作台（族→实例→学生输入、A–D 作答、学生包下载、审核侧答案/机制/排除项/检查/阶段记录/代码/批次报告）；v0.1 两段历史试跑保留在页面下部。本地 HTTP 检查：19 行、6 个族、选项评分、学生包无答案泄漏、375px 无横向溢出、无控制台错误。
- 测试 184 项通过（新增 tests/test_task_families.py 22 项）。答案位置 A6/B10/C7/D6。

**待人工审核**：29 个开发实例全部 pending，新增题库 0，42 active 不变。重点：（1）DMBCD 键角仍含一个易排除项（36.14°）；（2）二面角 3/3 含 ± 配对线索，受力路径 1/3；（3）NaCl、SALEM-2、MOF-5 的消光正确项仅凭中心化规则即可答对（已在 rule_shortcuts 披露），只有金刚石需要滑移消光；（4）构象设计的性质为 QM7-X 计算值，未独立重算，7206/7095/7032 领先幅度见审核包；（5）extent v0.2 中 CNP009 两最大中心距之和与正确值仅差 0.086 Å。

**阻塞与发现**
- 论文优化案例式 design_choice：本轮未取得四个候选均有测量值且可公开的案例，未虚构，保持 planned。
- 旧目录来源错误（未修改旧记录）：MOF-5 相关旧题（MNP007、MNP010、MNI007、MNI009 及 pilot-manifest 的 TP-MNP007/010）来源写为 COD 4118891，实际 MOF-5 为 COD 1516287；COD 4118891 是未取代咪唑的 ZIF-8 拓扑结构（SALEM-2，Karagiaridi 2012），旧题称“ZIF-8”不准确。新族已用正确名称与来源；旧目录需单独修订（改动会影响已发布 pilot 的复现比对，需同时更新导出校验）。
- 立体构型（R/S、顺反）题型仍为 planned；局部距离、配位壳层、FRET/Guinier 等旧计算器尚未迁入族接口。

**复现**：`python family_engine.py --manifest templates/family-manifest.json --out runs/family-new --seed geobench-family-v1`，再 `python tools/export_family_workbench.py --run runs/family-new --public-development-examples` 与 `python tools/export_coverage.py`。发布前的完整重放会与已发布记录逐项比较。

**下一步建议**：人工抽查 5 个新族的模板语义与干扰机制；把局部距离/配位壳层迁入 kit；立体构型族；修正旧 MOF-5/SALEM-2 来源；寻找带完整候选测量值的优化论文以实现 design_choice。

**发布**：实现提交 b8e96df 已推送 origin/main（普通推送）。GitHub Pages 已单独核查：templates.html、families.js、data/task-coverage.json、data/family-workbench.json 均返回 200；线上页面加载 19 行总表、6 个族，线上 family-workbench.json 的 family_engine.py 哈希与本地一致。本条状态更新另以后续提交推送。

## 下一阶段交接（2026-09-24）

用户指出两个计算模板仅覆盖感知的一小部分，要求交接Claude Code推进更广题型。下一阶段顺序改为：盘点有依据的题型覆盖→复用既有代码建立可扩展接口→推进不同能力的代表模板与少量真实试跑→网站展示；已有选项捷径同时处理，但不再把整轮工作限制于两个计算器。任务书见 [CLAUDE_HANDOFF.md](CLAUDE_HANDOFF.md)，入口CLAUDE.md已链接。此轮仅补交接文档，未新增题、未改变准入或审核状态，未实施上述下一阶段任务。实现基线d726700；下方2026-09-23的“下一步”已由本条更新。

## 最新：两类数值题四选一试跑（2026-09-23）

- 新增 choice_engine.py，独立于原数值计算器。按实际结构生成正确答案及错误机制干扰项，排除显示重复/容差重叠，确定性打乱并保存映射；不凑任意错误数。评分只接受单字母（忽略大小写与首尾空白）。
- runs/choice-pilot-v02 从原 runs/template-pilot-v01 的12份输入生成，12/12程序检查通过。v01保留为开发记录，v02新增难度诊断；旧数值运行未改。学生包与审核包分离，源记录/代码/材料哈希可追溯。
- 新增 tools/export_choice_workbench.py，仅允许既有公开pilot，核对快照并复算选项。公开 docs/data/choice-workbench.json、templates.html#choice-lab；12实例切换，48个选项评分及手机布局已检查。原数值复算区仍可用。
- 162项程序测试通过（新增6项），后续补充大小排名诊断仅需复跑选项相关测试。答案位置 A3/B5/C3/D1。注意：最大间距9题中5题正确值最大，回转半径3题中2题最小；两种简单规则合计7/12，尚未验证难度，不应直接入正式测试集。
- 全部 pending 人工审核；新增题库计数0，当前42 active不变。推断/设计选择未实现，旧通用M4路径未自动接入本适配器。
- 下一步：先抽查两类干扰项的合理性并降低大小排序捷径，再迁移其他计算题；设计题仍需四结构与性质证据。发布状态按最终提交/Pages核查。

以下为历史记录：

## 最新补充：四选一答案规范
用户明确选择题为四项唯一正确，设计题可从四个结构选一个。规则写入 ANSWER_FORMATS.md、templates/answer-policy.json 及 M3/M4/M5 提示词，并在 templates.html 展示。当前仅规则已定义；没有生成四选一题，没有更改12个数值试跑或题库计数。


## 第五次会议实施：题型级批量试跑（2026-09-22）

- 方法展示改为定义→构造→验证；M0–M6 保留作为底层实现，旧快照不改。
- 新增 METHODOLOGY.md、templates/registry.json、template_engine.py；最大间距、等权回转半径两个可复用模板在12份既有公开 XYZ 上实际运行，12/12数值核验通过。0次模型调用指批量构造计算阶段，不指整个项目成本。
- 本地 runs/template-pilot-v01：manifest、学生包、私有答案、验证报告、代码及注册表快照。公开演示页 templates.html 可查看输入输出并在浏览器复算。代码和输入哈希保存。
- 本轮不是新增12道正式候选，未完整重跑旧题M0–M6，题库仍42 active/38待修，全部保留原审核状态。
- 六类题型目录中：2已实现本轮接口，1类局部距离/角度已有旧实现待迁移，推断选择与设计选择待建立实证模板，开放结构生成缺评价器。当前M3设计门槛没有假装解除。
- 下一步按题型处理32道小修，迁移局部计算器，并建立首个论文支持的设计选择模板。本轮156项程序测试通过；网页已检查12次浏览器复算、正确/错误答案评分、学生包分离、Builder入口及手机布局。部署状态以最终提交为准。

---


## 最新接手复查：2026-09-22（以下原会话记录作为历史保留）

- 基线 ae7314c；完成 80 道题干、输入说明、答案、评分、尺度的专项审读，非全文重新查证、数值全量重算或专家审核。
- 结果：42 保留待人工审核、32 小修后复查、6 重构（QNI004–009）。80 道和冻结运行均保留；38 道移到 rework，当前计入配额 42/160，缺 118。原始审核状态不变，不擅自批准。
- 小修是工作量建议，不代表已修改完成。优先处理比值方向、尺度、评分边界和缺失参考输入；需要补证据的仍须返回 M1/M2。
- 公开结果 docs/screening.html，逐题 JSON/Markdown 为 docs/data/focused-screening.*；catalog.focusedScreening 为本次处置说明，原 snapshot 未改。
- Builder M3/M5 0.4.1：强制真实运行 geometry_audit；必填几何输入、移除后的剩余作答、依赖评分、尺度、结论边界、任务族，拒绝矛盾通过。程序不自动验证语义。
- 原来源分布 76 数据/4 论文，原能力 44 感知/36 推断/0 设计。批量扩展仍需改善分布，不能靠改变标签填配额。
- 本轮 149 项程序测试通过；网页本地检查覆盖 80 条清单、42/32/6 筛选、42 待审及 71 历史记录；最终发布以 Git 提交和 Pages 状态为准。后续修改题目应新建 run，不回填原运行。

---


更新：2026-09-22，执行助手 Claude Sonnet 5（Claude Code 会话，claude-sonnet-5）。本文件是这次会话八轮工作的**合并总结**（此前分批提交逐步更新，现整合为一份连贯记录，方便下一位助手/智能体接手）。

**用户指示**：读取 CLAUDE.md/PROJECT_STATUS.md 核对状态后，按现有 Builder 继续生成候选题；数量不设 6 道上限，由助手自行判断规模；用户随后六次说"继续"/"再做一批吧，这次多做点，不用在意运行时间"/"继续做下一批,量子1-10nm"/"继续下一批,材料1-10nm"/"继续下一批,化学1-10nm"。

**本次会话总产出**：新增 **61 道**候选题（19→80，占目标 160 的比例从 12% 提升到 50%），补满 **8 个尺度格**（材料×0.1–1nm、化学×0.1–1nm、生物×0.1–1nm、生物×1–10nm、量子×0.1–1nm、量子×1–10nm、材料×1–10nm、化学×1–10nm），全部走完整 M0–M6、双方法独立复核、pending_human_audit。**四个领域的两个"起步"尺度格（0.1–1nm 与 1–10nm）现已全部补满**。前 7 批已推送到 origin/main；第 8 批（chem-nm，化学 1–10nm）为本次更新新增，见下方提交表最后一行：

| 提交 | 内容 | 新增题数 |
|---|---|---:|
| `8f9d138` | materials-cell-v04-002（MgO/CsCl 新 COD 结构） | 4 |
| `7a5f96a` | bio-nm-v04-002（6LYZ/1EHZ 新 PDB 结构，本项目首个 RNA） | 5 |
| `8ded5f0` | chem-local-v04-003（SAMPL9 H26DM-B-CD 新结构）+ 修复测试可移植性 bug | 3 |
| `2e35100` | bio-nm-v04-003/004/005（复用已验证结构，挖掘亚纳米局部几何，零新检索） | 10 |
| `58b54cd`→`5514a49` | q02-force-v04-002（QM7-X 新增 5 分子，量子×0.1–1nm 补满） | 9 |
| `387915b`→`44a01e5` | quantum-nm-v04-001/002（OE62 数据集新引入，量子×1–10nm 补满） | 10 |
| `f309aab`→`5ca3114` | materials-nm-v04-001（COD 大晶胞 MOF 新引入，材料×1–10nm 补满） | 10 |
| `538e775` | chem-nm-v04-001（PDB 万古霉素二聚体新引入，化学×1–10nm 补满） | 10 |

## 当前基线

- HEAD：`538e775`（chem-nm-v04-001，已推送），父提交 `5ca3114`。
- 构题标准：PROTOTYPE.md 和 builder_modules/m0_scope/prototype-policy.json 的 v0.4，本会话未变更任何 Builder 代码逻辑（仅新增复算/发布脚本，属于既定模式的延伸）。全部题目走 evidence_review（全局尺度扫描、最近接触、回转半径均非 xyz_distance/xyz_angle 注册验证器类型）。
- 目标 160，完整初筛候选 **80**，缺 80（恰好过半）；正式可用计数仍为 0（无专家审核）。80 条均 pending_human_audit。
- 31 个旧规划方向及 33 条历史记录不计入当前候选；本会话未触碰这些历史记录。

## 16 格覆盖现状（docs/audit.html 实时数据，docs/data/prototype-progress.json 来源）

| 领域 | 0.1–1 nm | 1–10 nm | 10–100 nm | 100–1000 nm |
|---|---:|---:|---:|---:|
| 量子/电子结构 | **10/10** ✅ | **10/10** ✅ | 0/10 | 0/10 |
| 化学 | **10/10** ✅ | **10/10** ✅ | 0/10 | 0/10 |
| 材料 | **10/10** ✅ | **10/10** ✅ | 0/10 | 0/10 |
| 生物 | **10/10** ✅ | **10/10** ✅ | 0/10 | 0/10 |

本会话前状态：材料 6/10、化学 7/10、生物 0.1–1nm 0/10、生物 1–10nm 5/10、量子 0.1–1nm 1/10、量子 1–10nm 0/10、材料 1–10nm 0/10、化学 1–10nm 0/10。八格全部由本会话补满。**四个领域 × 两个起步尺度格（0.1–1nm、1–10nm）共 8 格全部见底**，剩余 80 个缺口全部集中在 10–100nm 与 100–1000nm 这两个更大的尺度格（每领域各 2 格，共 8 格）。量子/材料/化学三次突破 1nm 起步格都遵循同一模式："引入专门覆盖更大尺度的新数据源"+"用全局尺度/晶胞级/整分子级方法代替局部键角方法"，三次成功验证了这条路径的可靠性；生物域 1–10nm 格本会话开始时已有 5/10（蛋白质/DNA 结构，此前批次留下），本会话 bio-nm-v04-002 用同一批已用 PDB 结构补满剩余 5 道，未额外引入新数据源。

## 已完成的当前题库（完整清单）

| 批次/本地 run | QA | 数量 |
|---|---|---:|
| prototype-v04-bcd-001 | CNP001 | 1 |
| chem-local-v04-002-r1 | CNP002、CNP003 | 2 |
| **chem-local-v04-003**（本会话） | CNP005、CNP006、CNI001 | 3 |
| q02-force-v04-001 | QNP001 | 1 |
| **q02-force-v04-002**（本会话） | QNP002–006、QNI001–004 | 9 |
| **quantum-nm-v04-001**（本会话） | QNP007–011、QNI005–008 | 9 |
| **quantum-nm-v04-002**（本会话） | QNI009 | 1 |
| **materials-nm-v04-001**（本会话） | MNP006–010、MNI006–010 | 10 |
| **chem-nm-v04-001**（本会话） | CNP007–011、CNI002–006 | 10 |
| paper-hbond-v04-001-r1 | HBP001、HBP002、HBI001、HBI002 | 4 |
| bio-nm-v04-001 | BNP001–003、BNI001–002 | 5 |
| **bio-nm-v04-002**（本会话） | BNP004–006、BNI003–004 | 5 |
| **bio-nm-v04-003**（本会话） | BNP007–009、BNI005–006 | 5 |
| **bio-nm-v04-004**（本会话） | BNP010–011、BNI007–008 | 4 |
| **bio-nm-v04-005**（本会话） | BNP012 | 1 |
| materials-cell-v04-001 | MNP001–003、MNI001–003 | 6 |
| **materials-cell-v04-002**（本会话） | MNP004、MNP005、MNI004、MNI005 | 4 |

运行目录均在本仓库本地 runs/ 下且被 Git 忽略（新机器不存在，属预期）。题号归属和当前处置以 docs/data/catalog.json 为准；缺口查 docs/data/prototype-progress.json；审核入口 docs/audit.html；处置记录 docs/data/qa-disposition.md。

## 四个子批次详情

### 1. materials-cell-v04-002 — 材料 × 0.1–1 nm（6/10 → 10/10）

- **来源**：COD 官方结构 1000053（MgO periclase，Sasaki/Fujino/Takeuchi 1979）、9008789（CsCl，Wyckoff 1963，与项目已用卤化钠同源卷）。真实新检索（curl 直连 crystallography.net）。
- **内容**：MgO 岩盐型近邻壳层（MNP004）、CsCl 原生纯净立方 8 配位新几何类型（MNP005）、MgO 晶面间距/Bragg 角（MNI004）、CsCl 结构因子化学对比/体心立方消光定则（MNI005，区分"晶格禁戒"vs"化学对比禁戒"）。
- **复核**：Decimal 闭式距离、余弦定理反算夹角、Bragg 反代恢复波长、闭式结构因子公式，四道全部通过。
- **产物**：runs/materials-cell-v04-002/、docs/materials-batch.html 新区块、docs/data/materials-batch-v2-*.json、docs/assets/materials/{1000053,9008789}.cif、tests/test_materials_batch2.py。
- **已知缺口**：曾尝试找 GaAs 闪锌矿、单质铜补充覆盖，会话内未定位到干净可用的 COD 记录，如实记录在 sources.json，留给后续。

### 2. bio-nm-v04-002 — 生物 × 1–10 nm（5/10 → 10/10）

- **来源**：RCSB PDB 6LYZ（鸡蛋清溶菌酶，Diamond 1974 经典结构）、1EHZ（酵母苯丙氨酸 tRNA，Shi & Moore 2000，**本项目首个 RNA 结构**）。真实新检索。
- **内容**：溶菌酶端距/最大尺寸/催化裂隙 Glu35–Asp52（身份由条目自带 HELIX 与立体化学记录独立确认，BNP004）；tRNA 骨架路径长度是端到端直线距离的约 24 倍，L 形折叠直接证据（BNP005）；反密码子三联体局部构象 134.53°，非完全共线，身份核对 SEQRES 为 OMG-A-A（BNP006）；溶菌酶与已通过 1UBQ/1CRN 三者回转半径比较，复用旧数值未重算（BNI003）；tRNA 虚拟 FRET 探针量程不匹配推断，r≈7.23nm 远超 R0=3.5nm，效率降到约 0.0127（BNI004）。
- **复核**：全扫描交叉验证、pairwise-distance 恒等式复核 Rg、atan2 交叉验证夹角、Decimal 精度复核 FRET，五道全部通过。
- **产物**：runs/bio-nm-v04-002/、docs/bio-batch.html 第二批区块、docs/data/bio-batch-v2-*.json、docs/assets/bio/{6LYZ,1EHZ}.pdb、tools/recompute_bio_batch2.py、tests/test_bio_geometry2.py。

### 3. chem-local-v04-003 — 化学 × 0.1–1 nm（7/10 → 10/10）

- **来源**：SAMPL9 官方仓库 host_guest/bCD/host_files/H26DM-B-CD.pdb（甲基化环糊精），与 CNP001（B-CD）同目录同生成方式。此前只被归档题 CNM003/CNM004 用过，未进入任何当前候选；本批不复用其旧内容，重新走完整 M0–M6。
- **内容**：桥连糖苷氧 C4-O3-C37 键角（CNP005，116.0251189°，与 CNP001 未甲基化数值差异仅约 4×10⁻⁸ 度）；甲基醚局部键角+两个键长，未甲基化结构中不存在的新局部基元（CNP006）；推断远端 2,6-位甲基化是否扰动糖苷环连接几何——直接引用 CNP001 数值比较，不重算（CNI001）。
- **复核**：acos 与 atan2 公式独立复核角度，Decimal 精度复核差值，三道全部通过。
- **重要修复**：发现 tests/test_materials_batch2.py 此前误从本地 runs/materials-cell-v04-002/ 读取材料和脚本（Git 忽略目录，新机器不存在，会导致该测试在新 clone 上必然失败）。已修复：计算脚本正式发布为 **tools/recompute_materials_batch2.py**（之前是本轮次批次遗漏，只存在于本地 run 未提交），测试改为从已提交的 docs/assets/materials/ 读取。
- **产物**：runs/chem-local-v04-003/、docs/chem-local-batch.html 新区块、docs/assets/qa/{CNP005,CNP006,CNI001}-input.txt、复用既有 docs/assets/qa/DMBCD.xyz（与归档题字节级一致）、tests/test_chem_geometry3.py。

### 4. bio-nm-v04-003/004/005 — 生物 × 0.1–1 nm（0/10 → 10/10）

**关键差异**：这三个子批次**没有做任何新的网络检索**，而是复用本会话/前几轮已验证并已提交到 Git 的三份真实结构（6LYZ.pdb、1CRN.pdb、1BNA.pdb，均逐字节 diff 核对一致），转而测量这些结构里此前从未被问过的**亚纳米局部特征**：

- **bio-nm-v04-003**（6LYZ）：两个真实二硫键 SG-SG 键长（Cys6-Cys127、Cys30-Cys115，与条目自带 SSBOND 记录独立核对，BNP007/BNP008）；α螺旋（HELIX 记录，残基25-35）相邻/隔四残基 Cα 间距（BNP009）；另两个二硫键（Cys64-Cys80 vs Cys76-Cys94）化学一致性比较，4 原子组合刚好卡在 1nm 边界内（BNI005）；螺旋内两组隔四残基间距规律性推断（BNI006）。
- **bio-nm-v04-004**（1CRN，crambin）：第三个二硫键 Cys16-Cys26（BNP010）；另两个二硫键 Cys3-Cys40 vs Cys4-Cys32 比较（BNI007）；螺旋隔四残基间距，刻意选残基 9-13 避开条目自带记录标注为畸变的 17/19 区域（BNP011）；**跨蛋白质推断**——直接引用 bio-nm-v04-003 已通过的 BNP009 数值（6LYZ，6.248 Å），与 crambin 新测值（6.065 Å）比较，两个互不相关蛋白质螺旋间距相差不到 3%，不重算 BNP009（BNI008）。
- **bio-nm-v04-005**（1BNA）：真实 Watson-Crick G(链A第2位)-C(链B第23位) 碱基对三条氢键供体-受体距离（N1-N3、N2-O2、O6-N4，均落在经典 2.7–2.9 Å 范围），身份核对条目自带 SEQRES 记录，推理 G-C（3 氢键）比 A-T（2 氢键）更耐热（BNP012）。恰好补满该格最后 1 个名额。
- **方法论要点**：凡是把多个局部特征合并会让推理范围超过该格 [0.1,1) nm 上限的组合（例如同一蛋白质全部二硫键一起问），题目都明确拆开或换用跨度更小的原子子集，并在 evidence/tasks 记录里写清原因（不是随意省略，是算过 span 超界才排除）。
- **复核**：每个子运行都有独立的 `independent_checks.py`（Decimal 精度重算，交叉核对条目自带 SSBOND/SEQRES 记录），10 道全部通过。
- **产物**：runs/bio-nm-v04-{003,004,005}/、docs/bio-batch.html 第三批区块（合并展示三个子运行）、docs/assets/qa/ 下 10 组附件、tests/test_bio_geometry{3,4,5}.py（共 14 项新测试）。未新增 docs/assets/bio/ 文件（完全复用已有的）。

### 5. q02-force-v04-002 — 量子 × 0.1–1 nm（1/10 → 10/10）

- **来源**：QM7-X 官方 Zenodo 记录 4288677 的同一分片 **8000.xz**（md5 `c893ae88b8f5c32541c3f024fc1daa45`，与 QNP001 使用的文件逐字节一致；本会话本地未发现缓存，重新下载并核对校验值一致），另取 5 个与 QNP001（分子7001）不同的分子：7002、7035、7040、7070、7122（用标准共价半径距离启发式扫描确认各分子含硫/氯/氮等不同官能团类别，作为选取依据，不写入题干）。
- **内容**（5 感知 + 4 推断，设计=0）：QNP004（7002，N-N 间距 1.1872 Å）、QNP002（7035，S-O 间距 1.4616 Å）、QNP005（7040，O-S-O 夹角 121.96°）、QNP003（7070，C-Cl 间距 1.7372 Å）、QNP006（7122，C-N 间距 1.4013 Å）；QNI001/QNI002（7002/7035，复用 QNP001 的 force_projection.py 方法，S 分别为 -0.4353 eV / -5.5319 eV，均反对形变）、QNI003（7040，新设计：比较同一分子两个独立位移 d1 与 d2 的力投影，S_d1=-11.8341 eV 与 S_d2=-5.0423 eV，|S_d1|>|S_d2|，不对物理可能性下结论）、QNI004（7070，新设计：由官方 vDIP 三分量计算偶极矩大小并比较 opt→d1 的带符号变化，-0.1049 e·Å，减小；用官方标量 DIP 场做内部一致性核查）。
- **方法升级**：5 道感知题首次改用 schema 已注册的**通用 xyz_distance/xyz_angle 数值验证器**（construction 阶段 answer_text=null，由可信 Python 代码从坐标直接计算参考答案），比 QNP001 用的 evidence_review 路由更严格；4 道推断题仍走 evidence_review + 补充计算器。M4 提示词明确禁止"仅凭原子间距推断成键/官能团"，因此所有感知题题干只描述"测得距离最短的某元素原子"，不使用"键""磺酰""磺酰胺"等化学命名（这些描述只留在内部 evidence 记录，作为选取原子对/三元组的依据说明）。
- **复核**：`runs/q02-force-v04-002/independent_checks.py` 重新用 h5py 直接解析 8000.hdf5（不导入本批主计算脚本），角度改用 atan2 公式（构造阶段用 acos），力投影和偶极矢量幅值全部改用 Decimal 精度；9/9 通过，且与通用验证器的自动计算结果逐位一致。
- **产物**：runs/q02-force-v04-002/（含 build_bundle.py/author_*.py/independent_checks.py/publish_assets_and_catalog.py 五个作者脚本）、新页面 docs/quantum-batch.html、docs/assets/qa/ 下 9 道题共 14 个 xyz 附件 + 9 个 input.txt、docs/data/traces/{QNP002,QNP003,QNP004,QNP005,QNP006,QNI001,QNI002,QNI003,QNI004}.json、tests/test_quantum_geometry.py（10 项新测试，全部从已提交的 docs/assets/qa/ 读取，不依赖 runs/）。

### 6. quantum-nm-v04-001/002 — 量子 × 1–10 nm（0/10 → 10/10）

- **背景**：这是本会话唯一需要**引入全新数据源**才能填补的尺度格。量子域此前只用过 QM7-X（单分子天然落在 0.1–1nm），无法直接扩展到 1–10nm。研究后选定 **OE62** 数据集（Stuke, Kunkel, Golze, Todorović, Margraf, Reuter, Rinke and Oberhofer, *Scientific Data* 7, 58 (2020), DOI 10.1038/s41597-020-0385-y）：从剑桥结构数据库（CSD）真实晶体中抽取的 61,489 个大分子，PBE+vdW 几何弛豫，PBE/PBE0/G0W0@PBE0 三级电子结构理论轨道能级，TUM mediaTUM DOI 10.14459/2019mp1507656 发布，CC BY-SA 4.0 许可。这套数据集论文摘要明确说明其设计目的就是**超出 QM9/QM7-X 的小分子尺度**。
- **取得方式**：mediaTUM 网页本身访问受限（"Access Denied"），改用其官方 FTP 端点（`ftp://m1507656:m1507656@dataserv.ub.tum.de:21/`）下载 df_62k.json（387MB）与 df_5k.json（GW5000 子集，51MB），两份文件的 SHA512 均与数据集自带的 SHA512sums 逐字节核对一致。从全部 62k 分子中按自身最大原子间距筛出 27,572 个落在 [1,10) nm 的分子，选取 10 个（跨度约 1.00–1.65 nm，元素含 Cl/Si/F/S/P，3 个另有 GW5000 数据）。
- **内容**（5 感知 + 5 推断，设计=0）：**全局尺度**族 QNP007/008/009（MAJHUB/JIMHOC/KEGPOC，穷举扫描全分子所有原子对找最大间距及取得该间距的两行，复用生物域 BNP001 已验证的方法族，要求真正搜索而非读出预给定原子对）；**回转半径**族 QNP010/011（KEWGID/PEKZAG，复用生物域 BNP002 完全相同的 Rg 公式）；**能隙**族 QNI005（GALPAL，单一 PBE 层级 HOMO/LUMO 读出）、QNI006/QNI009（MEHLOA/JIMHOC，同分子 PBE vs PBE0 两级比较）、QNI007（MAJHUB，同分子 PBE0 vs GW 两级比较）、QNI008（EZUTAU vs ZOGVEW 跨分子比较——原子数更多、尺度更大的 ZOGVEW 能隙反而更小，是一个具体可核查的反例，用于说明两点比较不能确立尺寸-能隙因果关系，不是套话式免责声明）。QNI009 是第二次续跑（quantum-nm-v04-002），复用 QNP008 已验证的 JIMHOC 几何补满第 10 个名额。
- **方法说明**：全部 10 道走 evidence_review（全局尺度扫描、回转半径、能隙提取/比较均非 schema 已注册的 xyz_distance/xyz_angle 验证器类型，与上一批部分题目可用通用验证器不同）。HOMO=占据列表升序最后一个值、LUMO=非占据列表升序第一个值，这一约定逐字引自 OE62 论文 Table 2 官方字段说明，不是本项目自行假设。回转半径任务的推理尺度用分子自身 Dmax（全部原子参与），不用更小的 Rg 数值本身，与上一批 QNI004 偶极矩任务的尺度约定一致。
- **复核**：`runs/quantum-nm-v04-001/independent_checks.py` 与 `runs/quantum-nm-v04-002/independent_checks.py` 用 pandas 独立重新读取原始 df_62k.json/df_5k.json（不导入本批主计算脚本 compute_oe62_batch.py），全局尺度/回转半径改用 Decimal 精度的穷举扫描独立实现，能隙改用独立的列表索引重新提取；10/10 全部通过。
- **产物**：runs/quantum-nm-v04-001/、runs/quantum-nm-v04-002/（各含 build_bundle.py/author_*.py/independent_checks.py/publish_assets_and_catalog.py 系列作者脚本）、新页面 docs/quantum-nm-batch.html、docs/assets/qa/ 下 10 道题共 12 个 xyz 附件 + 10 个 input.txt、docs/data/traces/{QNP007,QNP008,QNP009,QNP010,QNP011,QNI005,QNI006,QNI007,QNI008,QNI009}.json、tests/test_quantum_nm_geometry.py（12 项新测试，全部从已提交的 docs/assets/qa/ 读取，不依赖 runs/）。
- **未提交内容**：df_62k.json（387MB）与 df_5k.json（51MB）留在本机 runs/quantum-nm-v04-001/materials/，gitignored，不随 Git 同步；异机接手需按 sources.json 记录的 FTP 端点重新下载并核对 SHA512。

### 7. materials-nm-v04-001 — 材料 × 1–10 nm（0/10 → 10/10）

- **背景**：已用 COD 结构（Si、金刚石、NaCl、MgO、CsCl）晶胞全部远小于 1nm，无法直接扩展。研究后选定两个真实金属有机框架（MOF）晶体，其自身常规立方晶胞就落在 1–10nm：**ZIF-8**（COD 4118891，a=1.68303 nm，体心立方 I-43m，48 个对称操作；Karagiaridi et al., *J. Am. Chem. Soc.* 134, 18790 (2012)）与 **MOF-5**（COD 1516287，a=2.58247 nm，面心立方 Fm-3m，192 个对称操作，无无序；Lock et al., *J. Phys. Chem. C* 114, 16181 (2010)）。两条目均由 COD 贡献者置于公有领域，直接 curl 下载。
- **对称展开方法复用**：直接 import 已审核通过的 `tools/recompute_materials_batch2.py` 的 `read_cubic_cif`（用于 materials-cell-v04-002 的 MgO/CsCl），未修改该文件；展开后晶胞组成（ZIF-8: Zn12 C72 H72 N48；MOF-5: Zn32 O104 C192 H96）与 COD 官方 API 自带 cellformula 字段完全一致，独立确认展开正确。ZIF-8 的 CIF 用两列 `_space_group_symop_id`+`_space_group_symop_operation_xyz` 格式（该函数原本只认单列格式），因此写了一层预处理归一化，不改动共享工具本身。
- **无序处理**：ZIF-8 原始 CIF 记录一对连接体碳/氢（C2A/H2A）为 37% 占位的次要位点，本批工作坐标只用 63% 占位的主要位点（C2/H2）或完全有序原子（Zn1/N1/C1/H1），已在 bundle 证据中明确披露，不是隐藏处理。MOF-5 无任何无序。
- **内容**（5 感知 + 5 推断，设计=0）：**全局尺度**族 MNP006/007（ZIF-8/MOF-5 Zn 亚晶格穷举扫描）、MNP010（MOF-5 全部原子穷举扫描，与 MNP007 对照），复用生物/量子域已验证的全局尺度方法族，首次推广到周期性材料对象；**晶面间距**族 MNP008/009（ZIF-8 d(110)、MOF-5 d(111)），复用材料×0.1–1nm 已验证的立方晶面公式（MNP003），因晶胞大一个数量级使低阶反射间距本身落入 1–10nm；**布拉格角**族 MNI006/007，复用 MNI001/MNI004 方法族；**结构因子消光**族 MNI008（ZIF-8 体心 h+k+l=even 定则）/MNI009（MOF-5 面心全同奇偶定则），复用 MNI002/MNI005 方法族，在真实大晶胞骨架上验证；**比较**题 MNI010，引用 MNI008/MNI009 已算出的结果（不重算），推理出决定选择定则的是晶格中心化类型而非晶胞尺寸，并明确两个实例的结论边界（不是套话式免责声明——两个结构确实呈现出不同定则，用真实计算结果驱动论证）。
- **复核**：`runs/materials-nm-v04-001/independent_checks.py` 从零重写 CIF 对称展开（不导入 tools/recompute_materials_batch2.py，用 Decimal 精度 + 不同的字典去重算法），独立重新解析两份原始 CIF；10/10 全部通过。过程中发现并修复一处 Decimal 陷阱：`Decimal('-0.25') % 1` 不像 float/int 那样自动包裹到 [0,1)（返回 -0.25 而非 0.75），已显式补加包裹逻辑。
- **产物**：runs/materials-nm-v04-001/（含 build_bundle.py/compute_materials_nm.py/author_*.py/independent_checks.py/publish_assets_and_catalog.py 系列作者脚本）、新页面 docs/materials-nm-batch.html、docs/assets/qa/ 下 10 道题共 11 个 xyz 附件 + 10 个 input.txt、docs/data/traces/{MNP006,MNP007,MNP008,MNP009,MNP010,MNI006,MNI007,MNI008,MNI009,MNI010}.json、tests/test_materials_nm_geometry.py（12 项新测试，全部从已提交的 docs/assets/qa/ 读取，不依赖 runs/）。
- **未提交内容**：原始 CIF 文件（4118891.cif、1516287.cif，各约 11KB，公有领域）留在本机 runs/materials-nm-v04-001/materials/，gitignored；异机接手可直接从 crystallography.net 按 COD ID 重新下载，无需任何特殊权限。

### 8. chem-nm-v04-001 — 化学 × 1–10 nm（0/10 → 10/10，四领域最后一个起步格）

- **背景**：已用 SAMPL9 host/guest 结构（B-CD、WP6、H26DM-B-CD）均在 0.1–1.7nm 量级，其局部特征挖掘方法已在化学×0.1–1nm 格用尽。研究后选定 **PDB 1AA5**（万古霉素不对称二聚体，0.89 Å 超高分辨率；Loll, Bevivino, Korty and Axelsen, *J. Am. Chem. Soc.* 119, 1516 (1997)）：单个万古霉素分子已达 ~1.96nm，二聚体 ~2.87nm，天然落在 1–10nm，且是真实、临床相关（治疗革兰氏阳性菌感染）、立体化学丰富（7 个非标准氨基酸残基 + 糖基化修饰）的抗生素超分子体系，其二聚化正是抗菌机制的关键环节。RCSB PDB 公开数据，取得方式与本会话生物域已用 PDB 结构一致。
- **候选筛选过程**：最初考虑间苯二酚杯芳烃六聚体胶囊（COD 7230210，Atwood/MacGillivray 家族的经典超分子胶囊），但其 CIF 高达 566KB、755 个不对称单元原子位点、化学式含非整数（H59.33、O12.67，表明连续/平均化的溶剂-客体无序），判断在本批范围内难以可靠清理，改选无序更简单（标准两构象 altLoc 对，非连续平均）的 1AA5。这一权衡过程记录在 sources.json 中，不是事后合理化。
- **无序处理**：1AA5 是 0.89Å 超高分辨率结构，部分侧链/糖环原子有标准的双构象无序（altLoc A/B，占位互补如 0.74/0.26），本批只取主占位分量，已在证据记录中明确披露；结晶水、氯离子、乙酸等非万古霉素原子已排除。
- **内容**（5 感知 + 5 推断，设计=0）：**全局尺度**族 CNP007/008/009（单体A/单体B/完整二聚体穷举扫描），复用生物/量子/材料域已验证的全局尺度方法族，首次应用于真实复杂小分子抗生素；**最近接触**族 CNP010（新设计但简单：两链间穷举扫描找最近原子对，恰好是 O···H 短接触，与氢键相符），与"全局最大间距"互补；**回转半径**族 CNP011（复用 BNP002/QNP010/QNP011 公式）。推断题：**末端 vs 全局尺度**族 CNI002/003（复用 BNP001 方法族，序列首尾 CA-CA 距离 vs Dmax）；**链间 Rg 比较**族 CNI004（新设计：直接联系原始论文标题"不对称二聚体"表述，检验单一标量比较的证据强度边界，结果显示两链 Rg 极接近——弱证据，不足以单独证实或证伪"不对称"表述）；**尺度算术推理**族 CNI005（新设计：引用已算出的三个 Dmax 值，推理二聚体是并排/背靠背而非首尾伸展缔合）；**证据边界**族 CNI006（新设计：区分"观测到的几何事实"（短 O···H 距离）与其常被用来支持的更强化学论断（氢键、文献记载的二聚界面），明确后者各自还需要的额外证据——延续本会话 QNI008/MNI010 已建立的认识论纪律）。
- **复核**：`runs/chem-nm-v04-001/independent_checks.py` 从零重写 PDB 解析器（不导入 compute_chem_nm.py），用 Decimal 精度独立重新读取原始 1AA5.pdb；10/10 全部通过。
- **产物**：runs/chem-nm-v04-001/（含 build_bundle.py/compute_chem_nm.py/author_*.py/independent_checks.py/publish_assets_and_catalog.py 系列作者脚本）、新页面 docs/chem-nm-batch.html、docs/assets/qa/ 下 10 道题共约 15 个 xyz 附件 + 10 个 input.txt、docs/data/traces/{CNP007,CNP008,CNP009,CNP010,CNP011,CNI002,CNI003,CNI004,CNI005,CNI006}.json、tests/test_chem_nm_geometry.py（11 项新测试，全部从已提交的 docs/assets/qa/ 读取，不依赖 runs/）。
- **未提交内容**：原始 PDB 文件（1AA5.pdb，约 98KB，RCSB 公开数据）留在本机 runs/chem-nm-v04-001/materials/，gitignored；异机接手可直接从 files.rcsb.org 按 PDB ID 重新下载。

## 实际执行的检查（全会话）

- `python -m unittest discover -s tests -v`：**141 项全部通过**（初始 63 → +6 材料 +8 生物(v2) +5 化学 +14 生物(v3/4/5) +10 量子(0.1-1nm) +12 量子(1-10nm) +12 材料(1-10nm) +11 化学(1-10nm) = 141）。
- `tools/export_prototype.py` / `export_admission_audit.py` / `export_modules.py`：每个子批次后都重跑成功，最终状态见上方覆盖表。
- 本地起 HTTP 服务器（Python `http.server`）+ 浏览器实测：index.html 候选列表（80 道全部可见）、audit.html 16 格覆盖表（四领域 0.1–1nm 与 1–10nm 共 8 行均显示 10/10）、trace.html 对新题的 M0–M6 生成记录、八个批次报告页（materials-batch.html / bio-batch.html / chem-local-batch.html / quantum-batch.html / quantum-nm-batch.html / materials-nm-batch.html / chem-nm-batch.html）新区块渲染、全部新增静态资源（.xyz/输入文本/JSON）返回 200。
- 本会话额外验证了 GitHub Pages 线上部署（见量子1-10nm批次记录）：用户报告网站上看不到新内容，排查后确认是 CDN 边缘缓存传播延迟（部署记录显示 push 后约 1-2 分钟已触发新部署，只是首次抓取命中了未刷新的缓存节点），几分钟后重新抓取已显示最新数据；此后每批仍只做本地服务器验证，未逐批重复线上验证。
- 过程中发现并修复三处小问题：① audit.html 里因遗漏 `</p><p>` 换行导致两个入口链接粘连；② test_materials_batch2.py 依赖被 Git 忽略目录的可移植性 bug；③ construction 阶段 evidence_review 路由要求 `units` 字段必须为空字符串、evidence 阶段 `asset_ids` 必须只含 xyz 类型来源（量子1-10nm批次）；④ `Decimal.__mod__` 不自动包裹负值到 [0,1)（材料1-10nm批次独立复核脚本中发现并修复）。
- **未做**：专家审核、模型难度试测。所有新题 status 均为 pending_human_audit，未擅自改动任何题目的人工审核状态。

## 下一项工作（给下一位接手者）

**八格已满，四领域的两个起步尺度格（0.1–1nm、1–10nm）全部见底**：材料×0.1–1nm、材料×1–10nm、化学×0.1–1nm、化学×1–10nm、生物×0.1–1nm、生物×1–10nm、量子×0.1–1nm、量子×1–10nm。剩余 80 个缺口全部集中在 10–100nm 与 100–1000nm 两个更大尺度格（每领域各 2 格，共 8 格）。量子/材料/化学三次突破 1nm 起步格都遵循同一模式："引入专门覆盖更大尺度的新数据源" + "用全局尺度/晶胞级/整分子级方法代替局部键角方法"，三次成功验证了这条路径的可靠性；生物域 1–10nm 格本会话开始时已有 5/10，本会话用已有 PDB 结构补满剩余 5 道，未额外引入新数据源。

**建议优先级**（按可行性从高到低）：

1. **10–100nm 尺度格是下一个真正的挑战**：三次 1nm+ 突破用的数据源（OE62 最大分子约 174 原子/~2-3nm；MOF 晶胞展开约 200-400 原子/~3-4nm；万古霉素二聚体 264 原子/~2.9nm）全部止步在个位数 nm，没有一个天然接近 10nm，更不用说 10-100nm。这不是简单地"再找一个稍大的分子"就能解决，需要从根本上换一类对象：
   - **材料域**：真实纳米颗粒模型（金纳米团簇如 Au144(SR)60、量子点核壳结构）、多晶胞超胞、更大孔径的 MOF/沸石。
   - **量子域**：聚合物链段（真实、非理想化的均聚物/共聚物晶体或分子动力学快照）、更大的超分子组装体电子结构数据集。
   - **化学域**：树状大分子（dendrimer）晶体结构、更大的自组装胶囊/笼状结构（本次因无序过重而放弃的间苯二酚杯芳烃六聚体胶囊，若愿意投入更多时间清理 disorder，仍是一个真实候选）。
   - **生物域**：病毒衣壳、核糖体、更大的多亚基复合物（真实结构数据可能来自冷冻电镜 PDB/EMDB 条目，坐标量级可能达到数千到数万原子，需评估可行的题目设计与计算规模）。
2. **100–1000nm 格更进一步**：单个分子/复合物结构数据在这个尺度基本不存在（超出常规晶体学/冷冻电镜的常见报道范围），可能需要考虑纳米颗粒集合体、脂质体、病毒颗粒整体等更接近"颗粒/组装体尺寸"而非"单一原子分辨率结构"的对象，这类数据往往不含原子级坐标，题目设计思路可能需要根本性调整（例如从原子坐标几何转向粒径分布、散射长度等间接几何量），值得在开始前与用户讨论方向。
3. **"复用已验证结构挖掘局部特征"与"全局尺度/整对象方法"这两条思路都已在 1nm 以内格与 1-10nm 格用尽**：不要在 10nm+ 格重复同样的方法论，需要真正更大尺度的真实材料。

**执行规范**（继续遵循 AGENTS.md/CLAUDE.md）：先确认来源、材料和验证器，再跑新批次；允许不足，不为凑齐设计题降低验证标准；每批完成后更新本文件、跑测试、跑三个 export 脚本、本地起服务器核实渲染、提交前 `git fetch` 确认无分叉。用户已明确批次数量不设固定上限，由助手依材料可得性和验证质量自行判断规模。鉴于 10nm+ 格的难度显著提升，下一位接手者可能需要先与用户讨论可行的数据源方向，而不是直接假设现有方法论可以平移。

## 提交/远端同步/Pages 状态

- 每次提交前均 `git fetch` 确认与 origin/main 一致（全程无分叉）。
- 全部提交均已推送：`8f9d138` → `7a5f96a` → `8ded5f0` → `2e35100` → `58b54cd` → `5514a49` → `387915b` → `44a01e5` → `f309aab` → `5ca3114` → `538e775`（当前 HEAD）。
- **Pages 部署已在本会话验证**（量子1-10nm批次）：确认 GitHub Pages 从 main 分支 /docs 目录自动部署，push 后约 1-2 分钟触发新部署；线上 `https://k0ng1212.github.io/geometry-qa-builder/` 内容与本地仓库一致，只是偶尔有几分钟的 CDN 边缘缓存传播延迟，不是配置问题。

## 接手时哪些东西可获得

| 位置 | 用途与限制 |
|---|---|
| GitHub 仓库 | 代码、规则、公开题目、附件和公开 trace；可在新机器使用 |
| 本地 runs/<run-id>/ | 冻结 pipeline、packet、context、全部阶段结果、报告；只有这份才可恢复原运行（本会话 13 个新 run 均在本机 runs/ 下：materials-cell-v04-002、bio-nm-v04-002/003/004/005、chem-local-v04-003、q02-force-v04-002、quantum-nm-v04-001/002、materials-nm-v04-001、chem-nm-v04-001） |
| 本地 inputs/ 及仓库外工作目录 | 部分原始下载和辅助脚本；不随 Git 同步 |
| docs/data/traces/<QA-ID>.json | 脱敏公开摘录，不能当成完整恢复包 |

同机接手可直接用 runs/ 下的 13 个新 run（本会话在同一台电脑完成）。异机接手：本会话新增的题目材料来源都是公开的（COD/RCSB PDB/SAMPL9 GitHub/Zenodo QM7-X/TUM mediaTUM OE62/crystallography.net MOF CIF），可重新检索获取，不依赖任何私有材料；但 runs/ 下的完整冻结记录不会同步（包括量子×0.1–1nm 批次本地缓存的 8000.hdf5 826MB、量子×1–10nm 批次本地缓存的 df_62k.json 387MB + df_5k.json 51MB，均未提交），只能参考已发布的 docs/ 内容新建 run。OE62 的 mediaTUM 网页本身访问受限，需改用其官方 FTP 端点（sources.json 中记录了完整地址和 SHA512 校验值）；materials-nm-v04-001 的两份 CIF 与 chem-nm-v04-001 的 PDB 文件体积都很小（各约 11-98KB），异机接手直接从 crystallography.net（COD ID 4118891、1516287）或 files.rcsb.org（PDB ID 1AA5）重新下载即可，没有 OE62 那样的访问限制。

## 每次交接更新模板

- 日期、执行助手、任务和所基于的提交：
- 本次新增/修改的题号与 run ID：
- 当前阶段及已保存输入输出位置：
- 来源、计算/评分方法及限制：
- 实际执行的检查与结果（未执行也说明）：
- 初筛数、人工待审数、已明确人工确认的题号：
- 未完成事项、原因、下一步：
- 提交/远端同步/Pages 状态（分别说明；可记录上一批提交或用 Git HEAD，避免自引用哈希）：
