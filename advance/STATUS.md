# 直径 60 mm 蛇形臂选向试验

## 2026-12-27 01:04 UTC　新任务开始

- 已复核旧版 `STATUS.md`、`protocol.md`、运动学、原主动观测评分和 P3 参考分级实现。旧版为直径 36 mm 的空腔探索，不能直接回答本轮前进方向的有效性。
- 用户新约束优先，长度不超过 500 mm，直径 60 mm，万向节合偏折不超过 25°。仿真验证选向的合理性，不研究仿真到实机迁移。旧试验与本轮所有批次单独保存。
- 先检索有蛇形臂证据的算法，再做运动学、绳程、深度与接触自检。冻结方向任务、分层和对照后进行开发、验证和逐项迭代。锁定后再做留出检验、复算、三维回放和论文说明。
- 旧版日志、决策与完整清单保存在 `history`，原算法头文件以字节相同的副本在 `baseline` 使用。终端时间按 UTC，入口为本目录。


## 2026-12-27 01:17 UTC　几何和驱动单元

- `config/arm.json`、`src/model.hpp`、`src/world.hpp`、`src/shape.hpp` 已落盘。`make check` 通过核心的 14 项断言，见 `logs/core.txt`。已验终点合规而中间接触的反例，初版对临界区只给出了未获安全证书，现保留最早未认证参数并向右寻找确切相交，两个版本日志都保留。此时尚未比较策略。
- 初查已有方法。Sensors 23(8) 3840 提供适用于绳驱超冗余臂的势场功优化公式，DOI 10.1109/TMECH.2026.3736798 提供连续体跟随运动的深度轮廓选向摘要。将区分论文方法、受限于资料的适配及本研究改进。


## 2026-12-27 01:29 UTC　闭环自检和先导批次

- `./paper.sh verify` 在上一级运行成功，原始工作见 `logs/previous-check.log`。新研究的空间索引、光轴深度、无回波、势场符号检查见 `logs/cloud.txt`。遮挡干预、正负对照和 32 个逐场景复核见 `logs/sanity.txt`。初版自测错误地否定开阔腔可获得满覆盖，已更正范围断言并加入逐次新增和核对，原日志保留。
- 快照 S00 校验号 `34ce201e3eacfbc3ddbe929250b066554e317c7d8eeae9c67c7e8c981bc9c4b1`。`pilot` 已 704/704，四个独立隔板母场景，每个 16 个嵌套变体。只用于诊断和计时。`analysis/pilot.txt` 中的 H0 直线胶囊裕度法 63/64，轮廓适配 49/64，原法直接加送进 1/64。58 次原法接触里 51 次为侧壁，7 次为隔板。由此补充归一化速度的同构型跟随对照。
- 第二类连续弯管已完成单独的生成自检，20 组均通过全部 16 个组合的轨迹认证，最难组合中最小采样间隙低至 1.4641 mm。未据弯管策略成绩调参。下一步锁定比较标准、分区和开发流程。


## 2026-12-27 01:44 UTC　版本和分区

- `docs/预注册方案.md` 及构造程序已先锁定。S01 为首轮 7×8 调参及原始迁移对照版本。`tune` 为 21504 次闭环，`originals` 计划 7680 次。S02 增加连续势场规划，`lp_tune` 为 9216 次，`logs/lp-check.txt` 记录 512 个独立 SciPy 比较、10000 个绳程导数比较。批跑均从各自 `archive/<版本>` 的可执行文件和配置读取。`data/<批次>/events.jsonl` 记录实际进度，`parts` 每个压缩文件及对应 `.ok` 为恢复断点。
- `scripts/foreign_plan.py` 在独立调试号上对 4 类外推生成器做无策略构造自检，结果在 `logs/ood-check.txt`。未使用预留的任何测试结果。`analysis/search_queries.tsv` 记录 47 个检索式，`docs/蛇形臂文献核查与对照边界.md` 提供证据与对照的具体范围。测试集不会参与任何评分、超参数、选版或外推设计。


## 2026-12-27 02:04 UTC　对照、反例和两轮等价优化

- 已完成并从压缩原始记录重计 `tune` 21504、`originals` 7680、`devbase` 6912、`lp_tune` 9216、`lpdev` 3840 次。主开发集调优 H0 762/768，真实接触 3；轮廓适配 694/768，接触 18；P3F 396/768，接触 41。数值只用于开发。`analysis/*/choices.csv` 与 `analysis/*/overall.csv` 给出所有设置及独立调参结果。
- `pilot_switch` 使用 C01 快照逐个干预原失败例的 10 个时间步共 793 个候选。`analysis/pilot_switch/by_step.csv` 列出每个决策状态的可恢复性。`analysis/*/impact*.csv` 由独立的 `bin/impact` 复原接触点、每幅相机的可见性、实际点云压缩误差。原版移植 743 次接触中 742 次在全部历史视场之外。紧孔通行法 8 次接触有几何视线，却均在像素采样之间。
- S03 的 `r1dev` 和 S03T 的 `tightdev` 验证排序后检查的等价性。S04 的 `r2dev` 和 `r2tight` 验证测量限制点上界。768 个常规和 288 个更窄回合的动作、轨迹、增量完全一致。常规单决策均值，R1 对 H0 为 1.243 对 6.131 ms，R2 对 R1 为 0.501 对 1.253 ms。每一对分别在同一版本同一批次计时。R2 是当前开发起点。
- 补充的 `TBS` 为已有三维移动机器人触须采样思路适配，快照 S04B。主比较族不变。正在做第三轮原始回波余量复评。未查看任何 val / test / 外推的策略运行成绩。恢复时先查 `data/<批次>/events.jsonl` 末行与 `logs`，再以相应 `config/<批次>.json` 续跑。


## 2026-12-27 02:17 UTC　四轮开发结束

- S05 / S05B 的 R3 及 TBS 加速复核完成。S06 的 `r4tune`、`r4dev`、`r4tight` 已落盘，分别为 3072、2304、864 次。`analysis/r4dev/rim_probe.csv` 与 `analysis/r4tight/rim_probe.csv` 区分真实新观测与侧移的姿态作用。开发集 414 次侧移共覆盖 5 012 个待补看体素，直接推进覆盖 301 个。侧移组 409 次抵达；执行相同侧移动作后屏蔽该帧为 324 次，直接进给为 410 次。这组数据不支持为常规通行无条件增加观测动作。
- `manifests/validation-plan.lock` 在验证集生成前写入。正式验证仅一次，命令 `/usr/bin/python3 scripts/batch.py config/val.json -j 7`，进度 `logs/val.log`。完成后 `scripts/metrics.py val`，`scripts/validation.py choose`。确认与外推集尚未运行。

## 2026-12-27 02:27 UTC　独立评估准备

- `docs/非筛选通道补充方案.md`、`docs/独立检验与补充消融计划.md` 保存补充因素、未筛选直通道封堵证明、测量与计算预算规则。`manifests/plain.lock`、`manifests/inference-plan.lock` 已固定。对照开发版 S06 的 1000 个动作逐字段核对通过，见 `logs/paired-build.txt`。
- `logs/formal-*.txt` 是正式构建、物理、单步干预、消融、LP、独立构造和等价性测试。`logs/prefix-check.txt` 记录计算预算重建。`logs/infer-selfcheck.txt` 记录统计程序的已知数值、配对键与零风险校验。15 项评分或采样诊断外增加十轴最小范数控制消融，共 16 法。没有按这些消融改进 R1–R4。
- 验证选完后先锁 F01，再生成并复核所有独立几何，`scripts/seal.py` 要求在任何确认结果出现之前完成锁定。`scripts/locked_runs.sh` 以原始批次名执行确认与补充批次，不覆盖已提交的压缩分片。

## 2026-12-27 02:30 UTC　独立试验已封存输入并开跑

- 版本 `archive/F01/code.lock`，哈希 `43e9aa87405643d4955ce975f9537d434c00187e8828ec0c0b8422cec9f67919`。输入总清单 `manifests/final-inputs.lock` 于 02:29:31 UTC 形成，先于独立结果。验证、开发、调参及各独立集已按种子和几何逐一查重。`analysis/protocol` 记录所有场景、批次数和逐例证书。压缩后重新读取并核验 6400+1200+300+2048 条见证路线。未筛可行性的两组没有强加见证。
- 第一批 `limiting` 已完成 561 次。主检验 `confirm` 从 02:29:54 UTC 运行。八批计划总数 519409，含同几何多方法重复，绝非独立样本量。查看 `logs/locked-runs.log`、`logs/批次名.log` 与 `data/批次名/events.jsonl` 的末条，批跑脚本按锁定清单校验后从断点继续。审计单步方法的程序另放 `snapshot`，不得修改 F01。

## 2026-12-27 02:56 UTC　断点记录、连续弧与回放

- 02:54:42 UTC 后主批执行进程收到 SIGTERM，退出码 143，仿真和 Python 日志没有异常栈。先查 `logs/confirm-resume.txt` 与 `data/confirm/events.jsonl`，输入校验通过。02:55:41 UTC 从 39792/102400 恢复。重启时所有已提交分片通过版本键和 SHA 核验，第一条新进度 39808。未改方法与预算，最终对每例以唯一键计数。
- `snapshot/inputs.lock` 锁定 512 个状态、18 法、等尝试数和等时间两组。`snapshot/driver.py batch 2` 写入 `data/pose_frames`，独立日志 `logs/poses-frames.log`。`archive/ARC01` 和 `manifests/continuum.lock` 已锁定连续弧复核，见 `docs/连续体复核方案.md`。为限制并发，待单步评估完成释放执行核，再执行 `continuum/plan.py run 2`。
- `viewer` 已用开发与对照数据通过首轮 23 个回放的原始子集核对和 541 个独立正运动学检查。Firefox 的首次截图结束进程曾超时，改用仅管理自己新建配置目录和进程的浏览器调用后，已实测桌面、窄屏、接触终帧、原始视点和隐藏图层。`audit/guard.cpp` 为不包含任何原仿真头文件的独立轨迹判定器。几何正负对照和开发样本核对通过。


## 2026-12-27 03:13 UTC　单步补充完成、独立复算

- `snapshot/driver.py batch 2` 于 03:04:28 完成 1024 分片。`snapshot/analyse.py` 核查 9216 个等次数状态方法组、27648 个定时决策和 471440 个通过端点且去重后的候选，其中还含局部路径或实体执行失败。`analysis/pose_frames` 按槽位、预算、方法列出全部零值。单步检验以 128 个母场景为分母，每组含 4 个状态。`scripts/pose_pairs.py` 为进一步的配对、参考池误差和实际选择核查，不改变原始记录。
- `audit/depth.py` 独立重构了 125 帧计 384000 条射线，误差与地图差异见 `analysis/independent_depth`。`audit/rebuild.sh` 从 F01 源码重建。sim 的二进制有编译器局部符号后缀差异，去符号后两程序 SHA256 均一致，见 `logs/rebuild-source.txt`。03:06:22 完成 `audit/reproduce.py small -j 1` 的 160 次新仿真，全部非计时字段与验证原始记录一致。
- `audit/jacobian.cpp` 于 03:08 复核 10020 列相机雅可比，`logs/jacobian.txt`。`audit/redundancy.cpp` 构造相机同位姿的镜像构型，`analysis/mechanisms/same_pose.json`。详见 [数学推导](docs/从主动观测到前进方向的推导.md)。
- 连续弧批次 03:05:42 起跑。03:10:54 后进程收到 SIGTERM，退出码 143，无异常栈。`logs/arc-resume.txt` 记录最后提交项，`manifests/continuum.lock` 验证通过。03:11:13 从 1904/40960 续跑，第一条新进度 1920。未修改程序、输入和预算。主试验进度另在 `logs/confirm.log`。



## 2026-12-27 03:33 UTC　补充工作的断点

- `scripts/pose_pairs.py` 已核对全部单步候选及相机前八参考。P0 与 noFK 的 34995 个端点、事后路径与增量逐项一致，选择改变 410/512 次。`audit/zero.py` 对 972 个已到达而无新增的选择作分解，包括未见任何 ROI 的逐射线复核。`audit/pose_replay.py fk_gain` 与 `fk_loss` 均通过源几何、已测前缀和全部候选复算。`viewer/choices.html` 可以离线检查全部主单步状态及 471440 个候选。首张浏览器实测图为 `figures/choices-test.png`。
- `manifests/inverse.lock` 于 03:19:51 锁定加强逆解与支座平移对照，`logs/strong-smoke.txt` 是调试和已有对照一致性检查。03:28:54–55 UTC 两个补充进程收到 SIGTERM，退出 143。分别提交 8384 个连续弧回合、322 个逆解分片。未发现程序异常，`logs/arc-resume.txt`、`logs/strong-resume.txt` 有记录。检查两份清单后，03:29:22 分别重启原命令。第一条新连续弧进度为 8400，逆解重读已有分片后计数超过 322。主确认独立运行，未在这两次同时终止。
- 固定核心计时补充已通过 22 次逐项复算并锁定 96 个独立场景和方法顺序。`manifests/timing.lock` 与 `docs/计时复核方案.md`。计划在大批运行结束后执行 `audit/timing.py run` 和 `stats`。`scripts/diagnostics.py limiting` 已核对动作等价、补看、首个新增、按时限前缀和接触点。主批完成后用相同入口继续。等时间的全部有效候选恢复器见 `docs/有效观测效率复核.md`。


## 2026-12-27 03:42 UTC　主确认原始数据与第一次统计

- `data/confirm/index.json` 的 102400 个回合 03:39:07 齐备，03:40:36 首次统计完成。每方法含 400 个独立母场景的 6400 个变体。R2 6357 成功，13 接触，14 无合规端点，14 到帧上限，2 路径预算耗尽。R4 6371 成功、4 接触，TBSc 6344 成功、18 接触。分层配对结果在 `analysis/results/confirm`，补充核对 `logs/confirm-extra.txt`。03:40:36 启动同场景补充对照 `comparison`。
- 03:36:51 后连续弧作业第三次终止，退出 143。11216/40960 已提交，`manifests/continuum.lock` 验证通过，03:39:00 从该处重启并提交新的第 11232 回合。`logs/arc-resume.txt` 留最后提交项。03:39:09 另启相同时限候选复核 `logs/efficiency-batch.txt`。
- `chamber/test` 与两次 12 条轨迹的预检通过。补充输出只读孔后计数器，读数与独立的完整逐帧测线重构一致。`manifests/chamber.lock` 的 SHA-256 为 `04599831c8f46bac49d02e720b0cdf19cd8086eab7da5aa9be6d891d67b2aa72`。待运行 567 个条件及其复算。


## 2026-12-27 03:51 UTC　加强逆解与反例诊断

- `scripts/diagnostics.py confirm` 已核对 H0、R1 与 R2 在 103344 个决策上的选中评分、命令、状态、轨迹、观测与结果。R2 的 13951440 个库槽位中，13783941 未展开、167499 展开。绝不能将未展开的槽位算作拒绝。补看组 3337 回合，未补看 3063 回合逐项相同。日志 `logs/confirm-extra.txt`。
- 单次干预程序初检误将 H0 和 R2 的计算工作量也要求相同，实际臂形和轨迹一致。修正检查为 R2 展开和生成不多于 H0，其余非计时字段仍核对。`logs/intervene-smoke.txt` 和 `logs/intervene-smoke2.txt` 保留先后两次日志。只涉及新增诊断器，不影响任何正式仿真。`manifests/redirect.lock` 已锁定。
- 03:49:30 `./research.sh test`、`./research.sh demo -j 1 --out review/demo` 通过。160 个验证回合全部非时钟字段重算等同。主表复算尚待 comparison 批次完成。
- 03:50 逆解增强试验 1024 分片全部落盘，`analysis/inverse` 包含 22528 条预算结果、160 条配对效应。`logs/pose-replay-strong.txt` 复现 fk_gain 的六个策略和全部 512 个合规候选。正在扩充单步互动页面并按顺序运行圆孔解析实验。


## 2026-12-27 03:58 UTC　观察机制和显示器

- 03:55:15 完成 `scripts/snapshot_view.py --inverse`。512 个冻结状态含原 471440 和复核 123112 个通过初筛的候选，两批共享方法保留同名重测记录。按前八参考与正解候选查看，日志 `logs/pose-web-full.txt`。
- 03:55:39 全部 102400 条前缀及终态代价核对一致，`analysis/confirm/frames.csv`、`first_summary.csv` 和 `failure_modes.csv` 已生成。时间前缀和接触点仍在重建。
- `audit/scan.py smoke` 独立核对了 1833 个 H0 端点，`manifests/grid.lock` 已定。`matched/run.py smoke` 在 4 个已有几何、11 个条件上核对相同历史、一次性干预、屏蔽位置和隐藏物不变性。计数器见 `logs/matched-reads.txt`。03:55:45 先封存 ASK01 和 `manifests/peek-settings.lock`，03:56:16 合成 4096 个新变体，与既有 16561 个唯一几何指纹的交集为空。`manifests/matched.lock` 已固定，尚待批跑。`logs/grid-results.txt` 之后同一命令会继续 `audit/intervene.py run` 并保存断点。
- 离线回放新增解析圆孔和单次动作替换入口。`scripts/special_replays.py front` 核对扩大入口的圆孔工况 26 帧、51 个状态。前一版记录编码器与输入清单未动。


## 2026-12-27 04:09 UTC　反事实、孔口和首批接触复核

- `audit/scan.py` 展开 18 个状态、每状态三个送进切面，41×41 细格合计 90774 个动作，另将 11×11、21×21 子集逐级比较，结果在 `analysis/dense`。04:00:34 后转单次选向干预，断点 `data/redirect`。
- `logs/chamber-replay.txt` 确认圆孔 567 条执行和复算的非计时结果一致。`logs/reach-results.txt` 涵盖 3 个场景、7 个轴向参考和 4 种方法。`analysis/mechanisms/overreach.csv` 保留 84 条，含原始摘要。原始 P0 候选的二次分解用 `scripts/frozen_scores.py` 核对 512 个候选池、69120 项提议及 4096 个复排结果，`analysis/fixed_pool` 保存观察与计算。
- 04:05:51 核对主确认各档实测时间预算和全部终态。04:08:32 核对 2854 条真实接触的发生位置和成像机会，R2 的 13 条中有 3 条在此前视场外，10 条在可见射线间，1 条发生于非末节。`audit/check_guard.py confirm` 已开始独立复算。
- 04:08:33 开始 `scripts/casebook.py initial`，包含全部 43 条主确认 R2 失败，随后自动执行 ASK01，日志 `logs/case-initial.txt`、`logs/matched-runs.txt`。


## 2026-12-27 04:20 UTC　路径与绳长的专项证明

- 04:14:09 后，回放导出进程退出 143，已保留 130 个记录文件。核对 `manifests/{matched,final-inputs}.lock` 后 04:14:52 重启，仅重算缓存缺失部分。04:16:38 观测到连续弧与等时限审计进程退出 143，末次日志分别为 23600/40960 与 157/512。04:16:51 核对 `manifests/{continuum,efficiency}.lock` 后重启，分别已超过 24208 和 162。尾部提交项保存在 `logs/{case,arc,efficiency}-resume.txt`。
- `audit/edge_probe.cpp` 以 F01 公共规划器检验已知历史和仅当前帧下同一薄板的插值。三档分辨率均完成，`audit/edge_table.py` 独立求取 1001 个插值点间距和首触根，最大误差约 7.11×10⁻¹⁵ mm。直接进给历史合法，改为末节转向时，端点间隙 0.9364 mm，中点 −0.7000 mm。详见 `logs/edge-probe.txt`。
- `audit/cable_hessian.cpp` 的浮点外包和 `audit/proof.py` 的定点整数区间通过 20 根导绳的全角域检验，后者从向量导数出发，采用整数端点、有理圆周率界、泰勒余项和整数平方根。日志 `logs/proof.txt`。不改变 F01 任何分支。
- 统计图已开始生成。首版等时限图的图例在导出区域外，已修复。密集扫描表格的路径标志为字符串 True 而非数字，第一版绘图断言拦截后修复。只影响渲染，不修改任何结果。


## 2026-12-27 04:44 UTC　独立复核与入口可辨性

- 04:21:00 回放首批缓存 65 个案例、260 条唯一记录、4252 帧、8397 个状态，`figures/viewer.png` 通过 Firefox 文件打开自检。04:21:03 ASK01 在 4096 个未参与调参的几何上开始运行 45056 回合。
- 04:25:23 连续弧及单次干预进程被终止，退出码 143，最后分别提交至 26160 / 40960 和 matrix_510006_08 第 2 步。核验清单后 04:25:38 续跑，分别超过 31792 和 7420。连续弧、等时限复核、单次干预和 ASK01 均有摘要检查，未修改数据分母。
- `audit/entry.py confirm` 在 04:27:35 完成。主试验中 2805 个隔板与 3010 个弯管变体无法仅凭直臂轴向送进抵达指定深度。`analysis/entry/confirm/axis.csv` 逐个记录轴向间隙。`pairs.csv.gz` 核对 19200 对嵌套变体，有两对在改变横管数后首图相同，保持相同初决策。
- 镜像入口两个世界的 90 条轨迹、补充的 12 条四步侧移见证均已被独立认证。`manifests/twins.lock` 和 `manifests/twin-follow.lock` 分开存档。原见证的连续两步侧移失败，改为四步后正反探视均成功。四步见证编译第一次被终止，未写入数据，04:32:30 重启，`logs/twin-follow.txt` 保留全部试验结果。
- 04:43 前完成 `audit/check_guard.py confirm`。独立核对 102400 条策略轨迹和 6400 条见证，共 1833721 段，全方法未证数为零。R2 实际最大合偏折 24.99870°、行程峰值 14.80137 mm、103926 条边、598 次含中点。`logs/confirm-guard.txt` 含逐策略结果。深度与体素的独立抽检继续运行。
- 增补的入孔可辨性和主动补看试验不改 F01。04:42 `logs/entrance-smoke.txt` 通过原控制器一致性、封闭区域和不可见物干预。04:43:37 LIP01 固定为 `dc09e6c7a284b84e1bbd899691d32f77aa6625eb5d5cd2cef22fcbc533bb182d`，随后生成 `lip` 组。复算入口为 `entrance/run.py`。


## 2026-12-27 04:54 UTC　射线与资源复核

- `audit/depth.py` 在 R2 的 64 个主场景轨迹上抽检 320 帧，Contour 24 个主场景轨迹抽检 120 帧。共 1351680 量程，独立射线求交最大差 5.961×10⁻¹¹ mm，命中与自由集逐帧对称差均为空。见 `logs/confirm-depth.txt`。`publication/rigfig.py` 的镜像入口和三腔圆孔诊断图已经核对。
- 04:49:47 发现等时限与入口试验进程退出 143，04:49:51 从已校验断点重新启动。04:52:35 单步干预进程同样退出 143，最后一项为 matrix_510036_12 第 1 步，复查后继续运行。04:53:36 主批 102912/108800、弧形 35088/40960、ASK01 4704/45056 和等时限 306/512 四个进程退出 143。04:54:04 至 04:54:06 通过各自锁校验后重启。连续弧的请求从 2 路降到 1 路，主批保持 7 路。均按提交摘要去重。末次分片与时间保存在 `logs/*-resume.txt`，重启不覆盖先前计时。
- `audit/mobility.py` 对 512 个已完成记录的 131 个窗口通过终态一致性自检。等运动预算是辅助诊断，`manifests/mobility.lock` 封存脚本与定义。`data/entrance` 和 `data/matched` 均正在积累新记录。


## 2026-12-27 05:06 UTC　主批汇总与新增独立协议

- 04:58:23 `comparison` 108800 个回合完成。单批汇总通过后，04:59:45 的锁定入口退出 1，原因是单独的 comparison 组没有 R2，记录在 `logs/comparison-stats.txt`。用原脚本 `scripts/inference.py main` 联合配对，05:00:21 得到 33 法×6400 个变体。主比较中 16 个共同标签在 all、group、effects、by_family、margins、cells 各表中共 861 行，原字段与联合表逐项全同。04:59:51 已单独启动后续批次，从 `stress` 继续。`comparison` 的全前缀、接触分类、独立约束及深度复核自 05:00:36 开始。
- `analysis/verification` 给出 7 个比较的独立整数组计数，日志 `logs/stats-audit.txt`。05:01:18 等时限审计中断，最后 334/512，核对清单后 05:01:36 继续，已到 353。前述 `logs/*-resume.txt` 持续累积。
- 新的平面连续弧反例见 `analysis/mechanisms/curvature_propagation.csv`。初步自检将直杆的横向映射条件数按绝对杆向计算，而圆弧按相对角计算，不可直接比较。05:04:56 已改为两侧均按相对角，并增加线性回代断言。首轮条件数只存 `logs/curve-conditioning-precheck.txt`，不用于研究。560 条非线性反解记录未受影响。`manifests/curve-plan.lock` 封存新协议，尚未查看或选用 ARC01 结果。


## 2026-12-27 05:19 UTC　异构环境及连续体独立几何

- 05:08:46 `audit/mobility.py confirm` 核过 102400×131 个预算前缀及在线耗时抽核 480 处。05:09:36 连续体几何自检 96 个变体全部有见证且直线受阻。05:10:51 `stress`、05:15:38 `foreign` 连同汇总结束，转入 `barrier`。05:12:20 主回放 `scripts/casebook.py main` 覆盖 69 例、355 份轨迹、5248 帧、10348 个状态和 264266 次候选尝试。附加回放待各批次完成后整合。
- 05:10:14 `comparison` 的 108800 条轨迹前缀验证结束。等时表计算阶段进程两次退出 143。05:13:59、05:19:12 核验输入与前一断点后重启。没有替换原始试验。05:15:18 的拟合器检查通过，独立求解 1610 次，末端横向最大残差 7.05×10⁻¹¹ mm，前四段最大角差 1.07×10⁻¹⁴ rad。完整与惰性选向一致 126 次。05:15:29 封存 CUR01，`archive/CUR01/code.lock` 摘要为 `fb0c1029c2aded20c09f7fa5321b730872f0513173cd7f20fbd3b668f5255f78`。05:15:52 训练与开发 144、288 个变体全重生成通过，开发组 1 个直线未受阻，照常保留。`curve_fits` 运行 66 项后退出 143，05:19:07 续跑。`logs/curve-*.txt` 与 `data/curve_*/events.jsonl` 可查。


## 2026-12-27 05:32 UTC　未知域下的通行证明与行进环带

- 05:27:32 `comparison` 等时前缀最终完成，继续处理历史命中点对真实碰撞位置的遮挡。05:29:44 `barrier` 15 法×1280 个变体完成，05:30:01 汇总完成，`removal` 启动。05:31:09 此批最后存入 1232/108800 后进程退出 143，05:31:50 核验同一输入、断点与原程序，降低该批及随后 `variation` 并发至 4，减少并行计时干扰。原始分片计时未替换，比较另做独占核心重测。同期 `audit/mobility.py comparison` 开始。
- 05:29:30 增加了无条件直管及格栅的辅助证明，自检在 59 mm 与 61 mm 缝隙分出堵塞和正证书，另用真正倾斜平板交叉复算。`manifests/space.lock` 冻结。05:30:15 `foreign`、05:31:29 `barrier` 的 1380 个场景证明结束，`analysis/space/*/scenes.csv`、`summary.csv`、`data/space/*/*.json.gz` 分开列出闭环、离线见证、堵塞和未判定场景。
- 05:30:44 `sight/check.py` 行进时环带检查通过。32 组旧策略轨迹全等，零权 126 个决策全等，全量排序与惰性求值在 252 个决策全等，后者省去 32960 个槽的求值，封闭与隐藏物干预均通过。05:30:51 `archive/CUR02` 摘要 `40e6a8c693b52c878dc3d9174b9e2a7498dd3ec5f5f310ffcefec9949be1a617`，待 CUR01 结束后按方案运行。`logs/sight-test.txt` 与 `logs/space-control.txt` 含初次自检错误及修正。主项目仍为 F01。


## 2026-12-27 05:50 UTC　独立审计与停止试验

- `flex_arc` 的 40960 个回合于 05:32:41 执行结束，05:34:30 完成汇总并进入同场景直杆复核。05:33:05 的 `curve_fits` 1152 组参数试验选择 F_01，即 λ=6、μ=25，144 例中 140 抵达和 1 接触，转入各视觉法的单独等额搜索。05:46:18 后 `curve_methods` 在 1596/5760 中断，05:46:38 校验后继续。另一个 `comparison` 组的约束复核同次退出 143，已验证主要统计、接触 32901 项、1056 个格间比较和 990 个因素差，05:46:39 复用这些结果并继续独立路径复核。汇总日志 `logs/{comparison-extra,comparison-guard}.txt`。
- `audit/follow.sh` 已完成 `stress foreign barrier`，直管批次的接触分类于 05:43:44 完成。05:46:15 直管附加验证结束。`audit/depth.py flex_arc,R2_avg,12` 新增 120 帧，368640 像素，体素对称差为零。05:42:19 `comparison` 的 108800 个前缀组 ×131 预算栏完成，05:43:05 的 5895 项成组复核见 `analysis/mobility/effects.csv`。05:48:28 等时离线候选消融覆盖 36864 项决策、2287810 个预算内记录，重复时限计入不同记录。实际 80 ms 复核 1816370 个端点。新逆解池的同样复核在进行。
- 05:39:55 `stop/tests.py` 通过，独立初试中 25 个原程序回合和 100 个可能提前停止的回合，32 个触发，68 个完全相同，共有 1383 个帧前缀。05:40:08 STOP01 固定 `02f762b842c167b79fad386ca59b9bd418c5c7842b324897b8b28d9cc5bd9b43`，05:40:10 开始 384 个新直管变体的两规则等额选择。`logs/stop-runs.txt` 持续记录。新增 12 个公开技术资料查询见 `analysis/extension_queries.tsv`。
- 05:49:46 `audit/arc_guard.cpp` 独立支撑平面法通过 12 条连续弯曲见证和 48 个成功或失败样本。05:50:29 开始 `flex_arc` 全量复核，`logs/arc-check.txt` 先记有 ARC01 运算自检，新记录含时间。`manifests/arc-guard.lock` 封存独立复核程序。新增图 `active_global`、`barrier_status`、`barrier_grid`、`turn_required`、`motion_budget`、`contact_sources`、`closed_loop`、`tight_cells`、`transfer_families`，原图与 SVG 对应。


## 2026-12-27 06:11 UTC　可编辑结果与已公开选向流程

- 05:51–05:52 后台程序部分退出 143。05:54:59 校验并从已有结果继续 `curve_methods`、`flex_rigid`、`redirect`、`matched` 与 `audit/prove_arcs.py flex_arc`。前者中 F_01 与拟合程序未改变。`comparison` 独立轨迹复查已运行结束，`P0` 原始图像对照 79 帧 242688 个像素，最大深度差约 $2.17\times10^{-11}$ mm，命中分类、自由及占据体素无差异。记录见 `logs/comparison-{extra,guard,depth}.txt` 和 `docs/独立连续弧复核.md`。
- 06:03 工作簿试导出 `review/workbook/draft.xlsx` 通过所有列值复读及 LibreOffice Calc 检验，22 张工作表、270788 个单元格、222 个公式与 9 个图表。待后续成组推断完成后再从原始汇总导出正式版。06:10:32 `scripts/grouped_comparisons.py` 对既有七项主检验重算，符号检验与 Holm 逐项一致。`logs/{book-test,paired-groups}.txt`。
- 新的 18 条检索式见 `analysis/centering_queries.tsv`。06:06:32 前固定 `manifests/nav-plan.lock`。NAV01 四种相机居中适配只验证公开引导机制，控制版本待自检后封存。`centering` 两种底层模型于 06:07:34 启动串行编译。05:55 后主机可见负载升高，未更改任何系统设置。保留原始计时和中断，低优先级程序耗时只描述当时并发条件。主要决策成本另有交错计时方案。


06:11:26 `audit/prove_arcs.py flex_arc` 全量通过，40960 条轨迹、750500 个运动边、7535788 次时间探测，6072 个带中继的动作，未获复核证书的成功轨迹为 0。原程序 473 次接触均有接触证据，另有 9 次未认证均仍作风险。最大弯曲 24.999925°，最大绳程 15.999879 mm，跨实现最大球心差 $1.76\times10^{-13}$ mm。详见 `analysis/arc_guard/flex_arc/totals.csv`。


## 2026-12-27 06:28 UTC　相机居中对照封存与单步结果整理

- 06:18:38、06:23:20 附近 `matched`、`entrance` 退出后续跑，分别从 14688、14976 和 19222、19712 继续。核对以 `logs/*-resume.txt` 和分批事件为准。调参集 STOP01 在 06:12:54 完成，正在执行独立验证。刚体主消融、方向干预、弧模型、入口、等补看帧与单步效率等仍在运行。
- 06:20 合成空帧检查暴露 Python 核对程序对整型向量做原地除法的错误。显式构造浮点数后重跑，保留前后证据 `logs/nav-{check,controls}.txt`。60 条原策略轨迹保持不变，275 帧共 22976 个打分差不超过 $3.56\times10^{-15}$，另查 8 组隐藏物体干预及 30 组合成输入。06:22:23 固定 NAV01（`manifests/nav.lock`），此后才开始两个模型的对照参数搜索。章节试排已完成方法及设计前 17 页，确认图表编号、公式和物理分页。尚非正式章稿。


## 2026-12-27 06:42 UTC　扰动逐项核对与等时间逆解

- 06:30:35 至 06:30:47，五条任务因 143 退出。按已写分片 `removal` 35024、`matched` 15504、`stop_val` 1680、`curve_nav_tune` 372、`efficiency/strong` 418 核验并于 06:31:06 至 06:31:08 续跑。06:35 同样从 36640、15808 恢复 `removal` 和 `matched`。原数据均保留。
- 06:38:41 `audit/disturb.py` 校验全部 512 个状态，每状态 135 项提案与 1 个首选，三个去除或替换引导的对照共 208896 对。详见 `analysis/disturb` 和 `docs/扰动与关节运动分解.md`。P0 对 noNoise 首选 113 次挽救、35 次反向、双方直达 312 对中 68 对增加关节运动且任务收益不增加。
- 06:41:34 加强逆解离线计数结束，重建 512 状态的 419724 个非重复调用中的候选记录，按时限前缀展开 22528 个决策、609384 个候选计数（含时限重用）。等次 P0 较 Bound80 少 19.30 个不同有效视点，80 ms 多 43.56 个，首选平均多 43.83 格且区间跨零。复核见 `logs/efficiency-batch.txt` 和 `analysis/efficiency/strong_*.csv`。
- 06:35 追加开题参数与插桩核对，保持 P0、F01、原始时限数据和选版全部冻结。初次生成时子目录尚未建立，未编译，创建 `probe/` 后 06:38:04 启动编译。章节逐页排版阶段，不作为正式证据版本。


## 2026-12-27 06:58 UTC　连续弧开发与补充验证

- 06:42:55 `matched` 从 16688 续跑。06:51:02 按各批已核验分片 `curve_nav_tune` 1686、`stop_val` 4240、`removal` 45888、`matched` 17488 恢复。06:58:13 对 06:56:06 意外中断的 `stop_test` 复核选择锁后从 1360 恢复。均为退出码 143。
- 06:43:28 冻结 `manifests/probe.lock`。插桩程序通过 8 例 × 38 种设置冒烟测试，逐例核验原版对照后才计入。
- 06:44:11 曲率反馈模型的 5760 次方法参数试验结束。06:52 完成补看调参 1152 次。首次保留的 R2 指向规则配合局部拟合，调参组 144 次中成功 140 次、风险 1 次，R4 补看最佳设置成功 141 次、风险 0 次。正在做独立开发集比较。
- 06:52:40 完成停止规则验证组 4608 次，06:53:13 锁定 `manifests/stop-selection.lock`，06:53:22 完成平面不可通过证明的有限采样核对。06:53:46 启动 STOP01 独立试验。原始命令、时间与分片见 `logs/stop-*.txt`、`data/stop_*/events.jsonl`。


## 2026-12-27 07:10 UTC　评分、关节量与闭环代价

- 07:01:05 新增插桩 19456 次全部通过，十项未变对照逐例吻合。米制等价复算的 512 个端点、选中项和结局完全相同。后两页在 `publication/manuscript/05z_probe.md`。
- 07:02 至 07:06 为跟进单步的 EndF 现象，另锁定 `manifests/goal-plan.lock`。07:04:47 在编译结束前发出自检，因未找到执行文件退出，见 `logs/goal-test-premature.txt`。构建成功后重启自检，07:06:14 完成 19 项隐藏物干预、80 项冻结对照和 7582 项配对得分。07:06:27 冻结 ROI01 哈希 88387436d828eff9c1c97ba1acf63ab15f5116755a996cada8b113d74ad4432a，07:06:41 全新 2048 个几何与已注册 30529 个几何无交。先排队等待已运行的任务释放核。
- 07:05:55 入口试验因 143 退出，从 `entrance` 29064/37632 通过摘要校验的分片恢复。另已复核 `logs/print-08c.txt` 主确认效果、风险界、运动与预算部分的 15 页。图表全由实际数据导入，正式文档待后续章节合并。


## 2026-12-27 07:18 UTC　开发轨迹复核与独立资源工况

- 07:10:31 `economy/components.py` 通过 4608 条 F01 开发轨迹的分解核验，与日志关节量和绳程相符。07:11–07:12 新增 2 rad 工况，限一轮五法各八档，不改变 F01。
- 07:12:24–27 从 `entrance` 31402、`curve_nav_tune` 4362、`stop_test` 10160、`matched` 22272、`removal` 63296 重启。07:14:33 连续弧的相机居中 4608 次调参结束，07:14:48 已锁定 `manifests/nav-pcc.lock`，07:14:50 切换至万向节。07:16:21 再从 `matched` 23008、`nav_tune` 224 恢复。以上中断均为退出码 143。
- 07:16 关节费用自检也因 143 退出，完整重跑通过。07:18:14 预算检查 96 对，含 22 次主动限制、56 个旧程序比对、1235 项代价核验及 5 个遮挡干预，见 `logs/eco-test.txt`。07:18:20 封存 ECO01，07:18:25 低优先级启动 `eco_tune`。若中断依次执行 `economy/plan.py tune 1`、`val 1`、`test 1` 和 `stats`，每次检查已完片。
- 07:17 完成 4.9 前五页含全部 R2 接触坐标的复核。核对两批主试验 3114336 条执行边和 35755 次接触，与 6400 条生成见证分列。详 `analysis/guard`、`analysis/independent_depth` 与 `logs/print-fault-a.txt`。


## 2026-12-27 07:30 UTC　连续曲率开发与复现

- 07:20:37–38 载入 `entrance` 33824、`matched` 23808、`nav_tune` 864 的有效任务，07:22:06 从 `eco_tune` 448、07:26:57 从 `stop_test` 18496 恢复。五处均在退出码 143 后复核既存分片。`logs/print-ext-b.txt` 已核对 4.10 跨分布、未筛选和三腔组共 13 页。
- 07:24:28 `curve_dev` 的 18 项×288 次完成。07:24:43 正式开发复评全部通过，H0 与 R2 的 4627 次决策逐项一致，均时从 12.547 降至 3.379 ms。既定 CUR02 在 07:24:44 开始行进环带试验，07:30:20 已完成 1152 次配置试验，通过选择表见 `analysis/curve_sight_tune`。
- 07:27:16 `audit/horizon.py` 对 10 条 R2 失败轨迹做离线诊断，第一次运行试图把详细日志与精简日志的状态对象逐字段等同，因详细版有附加量退出。改为同等精简级别对比，同时保留详细回放的子集断言。在 233 项比较里，已测点重建的 80 mm 余量与原算法最大差 8.25×10⁻¹³ mm 以内。完整的 7 个反向选择例均见 `analysis/mechanisms/horizon/opposite.csv`。用于标注反向的真实孔心不会提供给算法。


## 2026-12-27 07:37 UTC　入口与连续体分项试验

- 07:31:09 入口 LIP01 全 37632 条完毕，07:35:08 完成独立的已执行边检查和 6 项配对。次秒按队列启动 `goal`。128 个母场景、1024 个双侧近缝中 E6 抵达 990，E8 抵达 1024，屏蔽帧的 E6M 为零；远移组 E8 0/256，E8R 253/256。`analysis/entrance/strata.csv` 与 `comparisons.csv` 包含远移、单板、开、闭的分别结果。
- 07:31:54 CUR02 的 288 条开发记录已全，07:31:59 完成前缀复核和回滚。07:32:08 锁定 `manifests/look-plan.lock`，07:35 首次双尺度自检因测试脚本缺少显式 numpy 引入退出，详 `logs/look-test-import.txt`。补回后于 07:36:28 全部重跑通过，40 条旧方法复核、128 次零权、250 次穷举一致、494 项独立深度重算以及遮挡干预。07:36:38 锁定 CUR03，07:36:39 启动 `curve_look_tune`。按 `look/series.py` 的 dev、val、prepare、test、transfer 执行，任一中断从对应阶段续跑。执行结果见 `logs/look-runs.txt` 与 `logs/look-diagnose.txt`。
- 07:34:04 `flex_rigid` 20480 次完成，07:34:53 自动转入 `plain_arc` 15360 次。弯曲传递与离散杆比较待配对计算，不在此时选择策略。


## 2026-12-27 07:45 UTC　等帧条件与写作

- 07:38:00 锁定 `manifests/handoff-plan.lock`。原 E8 的 1792 个动作序列有 31 种，最常见的一种占 671 次。为了排除探视次数和角度相位的混淆，追加同样 6 帧和 8 帧探视对照与转交条件。首次执行时已见点判断所用薄层范围不变。
- 07:42:14 `handoff/plan.py check` 原程序输出一致 24 条，全部 10 组首决定与隐藏物干预通过。07:42:23 封存 LIP02，07:43:12 通过 5600 个新几何不相交核验，5200 条构造路径均获证。详 `logs/handoff-freeze.txt`。待工作线程释放后执行 `handoff/plan.py run 1` 和 `stats 1`。工作清单与检验已在 `manifests/handoff.lock` 和 `manifests/handoff-inputs.lock` 冻结。
- 已生成 `publication/manuscript/11_active.md`、`11c_mirror.md` 与两张新诊断图，尚待补齐 ASK01、LIP02 并检查版面。`curve_look_tune`、`goal`、`plain_arc` 等在跑，既有确认数据独立复算仍待算力空出。


## 2026-12-27 08:02 UTC　连续体第二轮与验证

- 弯曲传递中 `flex` 的全组配对已能汇总，另一分区 `plain_arc` 尚在执行。`logs/pcc-analysis.txt` 为中间复算。07:49:45 第二轮调参均选了首项。双尺度为 128 mm、0.5，单尺度为 80 mm。
- 07:54:26 至 30 复核中断并接续。已确认 `goal` 2528、`matched` 30768、`nav_tune` 6592、`eco_tune` 5472、`stop_test` 34080、`removal` 97536、`curve_look_dev` 750 个回合。`removal` 改用 3 线程。说明与指纹见 `logs/*resume*` 和每组 `events.jsonl`。
- 07:55:34 三个连续体程序重新编译、剥离后与锁定二进制逐字节相同，07:57:16 `./research.sh curve-demo -j 1 --out review/demo` 复核 48 例通过，见 `logs/rebuild-curve.txt` 和 `logs/recheck-curve-demo.txt`。07:57:34 用 `./research.sh trace curve_look_dev curve_dev port_932004 0 Dual` 调入三维回放，见 `figures/dual-dev.png`。
- 07:56:28 开发结束，07:56:31 封存 `manifests/look-validation.lock`。07:56:55 核对验证的 576 例与其余 38561 个几何不交，07:56:56 验证开始。07:58:05 追加并封存开发发现的障碍量效应检验，07:58:52 在开发上核对通过，见 `manifests/interaction{,-plan}.lock`。
- `logs/print-vision1.txt` 及 `logs/print-arc1.txt` 记录第 4.11、4.12 节已完成部分的 Word 和 PDF 校样。下一步在 `nav_tune` 结束后追加 LIP02，待 `removal` 结束启动附加核验。连续弧选择前不读验证结局。


## 2026-12-27 08:14 UTC　斜孔分组复核和消融汇总

- `docs/双尺度开发分层勘误.md` 修正分层文字。08:09:17 `audit/bendaway.py dev` 按场景原件交叉复核 12 档计数。288 条中 177 条有执行分歧。所有 16 条抵达相异例都重放首分歧，最大余量及代价残差小于 1.07e−14。8 条损失的 R2 弯曲轨迹均绕过 128 mm 直线预测障碍。`logs/interaction-iterator.txt` 是汇总时重复使用一次性迭代器的失败，改用列表后全量复核见 `logs/interaction-audit.txt`。封存于 `manifests/bendaway.lock`。
- 08:11:39 `manifests/shift-plan.lock` 存下同一路径内变口径的单独检验，现有验证和确认均不作改动。`logs/shift-build-path.txt` 为首次构建缺 F01 头文件，已改引用历史只读归档。生成器和分支实现放在 `shift`。
- 08:12:58 `removal` 108800 次齐全，开始汇总。08:13:32 前后停止规则与关节预算进程被终止，确认两组锁释放并于 08:13:49 重新启动。进度分别为 44992、8512 个已提交回合。`logs/print-arc3.txt` 连续弧已写部分 19 页 PDF 校对通过，保留 4.12.10 位置待整组配对。


## 2026-12-27 08:27 UTC　消融等价、变口径与可视化

- 08:14:40 `removal` 汇总完成，三线程主队列转 `variation` 共 155648。08:17:34 全组 6400 对核对完毕，103344 次决策中所有 Diag 和 Ray50 均与 R2 一致。108800 条原始回合和 544 个逐格配对结果见 `analysis/removal` 以及 `analysis/results/removal`。`logs/print-fail2.txt` 共十页校样。
- 08:15:14 自检 64 个变口径几何精确复现。08:19:59 新规则与原 48 条记录、257 次固定分支决策、768 次穷举、126 次独立投影及不可见物干预核对通过。08:20:13 冻结 `SHF01`，08:21:48 的 2560 个几何与 39137 个既有几何互斥，08:22:15 全部通过同见证和直臂遮挡检查。准备在先行任务收尾后执行 `shift/plan.py run 1`、`stats`、`shift/verify.py shift`。未读连续弧验证结果。
- 08:23:16 发现关节预算、停止规则和消融附加统计进程中断，核对锁释放、提交摘要，恢复至 9744 和 49696。本轮消融剖面从头算，因子和等价项目校验通过并跳过。日志 `logs/eco-resume.txt`、`stop-resume.txt`、`follow-resume.txt`。消融仿真已经完成，中断仅影响附加统计。
- 新增 `viewer/pair.html`，读取两侧同场景日志，回放同一帧预算，按实际指令和屏蔽标志定位第一次分歧。`figures/pair-test.png` 记录 08:27 的六层孔板测试。`scripts/casebook.py gallery` 正在加入连续弯曲反例和近端工况。默认不显隐藏障碍。回放槽号从 0 开始，界面帧号从 1 开始，网址 tick 从 0 开始。


- 08:28:54 扩展回放中断，缓存可续。08:29 后增加 `./research.sh progress --open --hash` 核对在跑的标准队列。新增 9 组中文检索与 [核查](docs/中文选向与跟随补查.md)，区分已有末端视觉导航、给定位置递推跟随与自主产生下一个目标。
- 08:31:10 `nav_tune` 12288 回合完成，08:31:50 `nav-rigid.lock` 选择冻结并验证摘要。08:31:21 `handoff` 56000 回合开始。08:34:18–19 `variation`、`goal`、`matched` 中断，核对状态和锁后 08:34:42 从 12048、7920、38400 续跑，见同名或 `locked-resume.txt`、`*-runs.txt` 与 `events.jsonl`。
- 08:35:11 消融剖面 108800 条核对通过，`shift` 开始。08:35:16 `plain_arc` 15360 完成，配对柔性组 2048 × 30 再核对。08:36:14 开始 `continuum/plan.py plain`、`audit/prove_arcs.py plain_arc`、`audit/check_guard.py flex_rigid`。日志 `pcc-plain.txt`、`arc-post.txt`、`rigid-post.txt`。


- 08:36 `analysis/results/pcc_plain` 已输出。1280 个通道上 R2 按杆、弧、平分别抵达 777、568、652，TBSc 分别为 739、618、663。`logs/arc-eq.txt` 确认两种弧段的 H0 与 R2 在 41196 和 39084 次决策中得分及执行等价。08:37 `logs/print-arc4.txt` 的连续体试印稿 21 页。08:39:36 `logs/arc-post.txt` 独立复核 15360 回合、246345 条边，未复核疑点 0。
- 08:40:49 登记 [连续体总功复核](docs/连续体点云总功与停止规则联合复核.md)。08:40:56 仅更正“工作空间”误写为“本体沿脊柱总长”，旧文另存 `workarc/preplan-v0.md`，`manifests/workarc-v0.lock` 保存其原路径摘要，当前锁为 `manifests/workarc-plan.lock`。未读取验证、未生成新测试几何。08:41:56 起编译。`workarc/plan.py` 和 `check.py` 已写明数学检查、独立场景、选择与分析。补充 [导数推导](docs/连续弧末端雅可比与点云功.md)。自检和正式运行待编译。


- 08:47:56 `workarc/check.py` 通过关键点微分 18480 项，位移误差最大 8.93e−9，光心 9.56e−9，转动 2.98e−11，绳程 1.70e−10 以内。180 个 LP 最优值相对误差最大 5.61e−14，功误差 1.78e−6 以内。112 条先导记录、56 条跨程序保留动作和 17 次遮挡后改动通过。08:48:10 WAC01 冻结，08:48:19 启动 `workarc/plan.py tune 1`，5760 回合。待 `curve-final` 及 `workarc-tuned` 锁齐执行 `prepare`、`test` 及 `plain`。
- 08:47 末 `flex_rigid` 审核完结，`analysis/guard/flex_rigid` 含见证。08:51 复核 13 条核心材料的题录，`docs/文献查验索引.md`、`analysis/bibliography.tsv`，`logs/print-refs1.txt`。09:00:43 首页 `index.html` 的两次浏览器测试见 `figures/home-pcc.png`，已修正运动插值 20 分度导致的起始帧错误。`dashboard/build.py` 对 6 组比较逐格检查抵达与风险总数及配对胜负，共 453200 个回合条目（包括重复对照）。目前为中间版，论文、完整回放、其他批次完结后刷新。仿真任务及附加统计仍在运行。


- 09:01:50 为安排重算使用 `audit/runtime_sample.py`。只用验证已揭晓的万向节 `val` 与连续弧 `curve_dev`、`curve_tune` 等，打印过程 CPU 时间和墙钟，不出性能排名。`logs/runtime-sample.txt`。主机负载升高。09:03 末 `curve_val` 与 `shift` 进程退出 143。09:04:08 `progress --open --hash` 核对末片正确，09:04:22 从 8106 与 1704 续跑，均单工。连续弧本次运行阶段为 `val prepare`，待 `curve-final`、`curve-held` 封存后执行 `test transfer`。未读取验证结果。
- `publication/manuscript/08_main.md` 4.8.6 增加六片 70 mm 格的 TBSc 对照。原格点区间跨零，额外核对全体格点的成组差异只作事后研究。


- 09:05:39 所有 2048 格结局和 384 因素对比重算通过，属事后复核，详见 `analysis/grid_audit`。09:07:29 完成调度成本抽测，记录 `logs/runtime-sample.txt`，09:07 重新校样 4.8 节 16 页。09:07:48 启动 `./research.sh replicate-all --out review/replay -j 3`，目标 211200 逐回合复查。准备先重编、重建种子与场景，然后重放，断点 `review/replay`，日志 `logs/replay-all.txt`。这是复算，不计为独立样本。


- 09:10:46 前后再次出现 143，留存 `logs/{look,shift,work,stop,eco,handoff,intervene,follow}-resume.txt`。09:12:34 `review/build/sim` 去符号比对通过。09:12:46–49 校验对应封存记录后续跑，随后核对末片。分卷文件在恢复时全部重读其提交标识及摘要，完整文件不重跑。负载变化较大，调度优先级仅作用于已锁定的非固定时间回合。连续弧的独立测试场景仍未生成。
- 09:15:29 后首次汇总核验 `scripts/release_check.py`。25 个程序档案，85 份预先保存的清单（1143 条记录），26 个标准几何分区，3597 个不同母场景种子、41601 个实际几何，无跨分区种子或几何摘要重复。43 个已完成的标准闭环批次共 612337 次运行，含调参及重复对照，7 套表中 256 条配对统计核对通过。`manifests/workarc-v0.lock` 指向的初版正文用保留的 `workarc/preplan-v0.md` 核对，其他文件按清单原位。09:17 启动逐条比对 `scripts/release_check.py audit`，日志 `logs/release-audit.txt`，已核的批次记在 `review/integrity`。

- 09:20:56 完成 4.13、4.14 前五页推导和方法说明试排，检查 `logs/print-new_adapt2.txt`。新增 `publication/adaptfig.py` 的单点功算例，阐明将末段平移雅可比从刚体错用到恒曲率时排序会改变。
- 09:23:05 前后，连续弧验证、前后收缩、总功调参、F01 独立重放的会话退出 143。核对 `progress --open --hash`，09:23:30 分别从 9858、3384、3282 条恢复；独立重放从 `review/replay` 接续，不改重编的可执行文件。09:23:33 `audit/follow.sh removal` 完成。17 法共 108800 回合、1786439 条边中 958 次接触另核无悬案，6400 个见证 109744 条边全部通过。
- 09:24:38 开始自定义试跑命令的实测。新分区 `review/lab` 仅演示，使用归档程序且单列原始、全量、回放和结局，不增加独立试验样本。

- 09:25–09:29 UTC，自定义命令、单次替换复算和切换到查看末端视图的回放测试分别见 `logs/lab0.txt`、`logs/lab-tests.txt`、`logs/redirect-cli.txt` 和 `figures/lab-pair.png`。ECO01 调参 15360 回合结束，09:26:50 封 `manifests/eco-tune.lock`，09:27:01 开始验证。
- 09:28:02 前后多会话 143 后续算，独立重放与全批次逐条核对在 09:28:33 分别从 `review/replay`、`review/integrity` 的已校验条目重启。09:29:44 所有 43 个 R2 失败回合的单步替换计算结束，09:32:04 完成分拍汇总，见 `analysis/redirect`，共 735 个决策帧，42384 个候选含 719 个原动作。09:31:05 变参数下独立刚体复核程序的默认档 512 项交叉检查一致，见 `logs/sweep-test.txt`。
- 09:33:22 冻结仅在首帧互换头两名连接次序的方案 `manifests/opening-plan.lock`。09:36:01 WAC01 五组共 5760 次调参完成，选中 VisualWork_06。09:37 前后 143，09:37:13 CUR 验证与收缩次序分别从 11664、5160 回合恢复。09:38:02 STOP01 首个测试批次结束，连续弧继续。
- 09:38:24 封存再会试验规则，09:38:53 共筛得 149 组再会，来自 37 个原回合。09:38 峰值选参敏感性方案封存，09:42:45 `audit/peak.py freeze` 封存四个额外对照，不参与主检验。09:40:59 ASK01 的 45056 次仿真完成，后续复核共同前缀。09:43:08 首帧换序自检通过两种臂形 44 个首拍排序以及对照重放。初次自检误将含缆绳信息的详细状态与简表要求全字段相同，已改为比较共有字段并留存原日志。09:43:23 冻结 FST01 并启动万向节 6400 次。全部时间均为 UTC。


- 09:46:08 `rejoin/run.py smoke` 两组 64 个后缀、四个真实后缀一致，09:46:39 `manifests/rejoin.lock`。09:50:30 左右会话中断 143，09:50:44 从 33 组已提交的 `.ok` 校验后接续，`logs/rejoin-resume.txt`。
- 09:47:52 CUR03 唯一验证批次 23 × 576 完成。09:48:29 `manifests/curve-final.lock` 固定选择 R2，SHA256 为 `2a40f8b444208be8eda0545bd22fbe06d95ba5755e062abbd7b456af71db9219`。09:48:33 验证诊断已完成，随后生成两套互不相交的留出几何。09:50:06 CUR03 主组 2400 条见证通过独立生成复核，09:50:17 封存 `curve-held.lock`，摘要 `374cc5211de120a35ecacd9342c9a8de437f697e82fce0a75c01b8223c5bd818`。主组 55200 次、迁移 47104 次。
- 09:50:23 WAC01 主组 2400 条见证复核通过，09:50:35 `workarc-held.lock` 连同未筛直管 5120 变体一起封存，摘要 `f0b4c1175ef089290f2dbdc20c6775865323f48b28391f40bc313f30c2f89a4a`。09:50:37 两个主组分别用 3、2 个进程启动。`logs/{look,workarc}-runs.txt`。已将 `scripts/release_check.py` 的完整校验断点和发布前抽检分开，只有整套原始文件和整套发布清单逐个核验通过的新深检能续用相同版本的深检断点。单例临时指针 `viewer/adhoc.js` 由用户指定的回放更新，不列入正式交付哈希。正式目录及条目本身有校验。


## 2026-12-27 10:16 UTC　单次转向与历史记忆

- 09:51:06 完成当时已发布 45 批 627697 个标准回合的逐条核对，见 `logs/release-audit.txt`。09:51:27 ASK01 共同前缀和配对统计完成，4096 场 R4 和 Align 各抵达 4064 次，各有 3 次是相对方未达的。R4 对蒙蔽组的优势不能归因于优先看向信息缺口。`logs/matched-guard.txt` 已复查全部 45056 回合与 4096 条见证。
- 09:53、09:54、10:07 UTC 左右的部分运行出现 143。WAC01、CUR03、ASK01 复核与 SEC01、SHF01、首拍换序、再会分别按 `logs/*-resume.txt` 的已提交摘要续算。09:59:48 冻结 `manifests/plane-plan.lock`，10:04:39 截面点力公式和配对自检通过，10:04:57 冻结 `manifests/plane.lock` 并开始两类截面导航选参，10:08:18 从 234 项接续。文献补记见 `analysis/plane_urls.tsv` 和 `analysis/bibliography.tsv`。
- 10:06:28 修正临时回放工具查找断点扩展名的错误。已核对 `./research.sh branch duct_520071_12 10 111`，只涉及展示工具。正在生成 192 组配对三维回放。`recovery.html` 的 43 回合、735 帧、42384 个动作逐行核对预览通过，`figures/recovery-weak.png` 包括末帧无备选的场景。
- 10:14:33 再会状态 149 组 × 2 个物理状态 × 16 种记忆全部复算，298 条原记录的决策后缀核对通过，`analysis/rejoin/{pairs.csv,cross.csv.gz,totals.csv,cells.csv}`。共 34 组替换成功。其中 20 组固定替换轨迹，单独还原旧送进轨迹记忆就会失败。物理状态微差对 2384 组固定记忆的下一命令与最终结局类别未造成变化。
- 10:15:56 `./research.sh progress --open --hash` 十个在算分区的末片校验全部通过。F01 从源码独立重算已过 27952 次。主结果以完成校验的分区为准。


## 2026-12-27 10:41 UTC　首步换序、孔板作用分解与停止

- 10:17、10:20、10:26、10:39 前后有部分会话返回 143。已重新读取末次提交与对应清单，分组续算。10:39:35 六个待恢复批次的末片正确，10:39:42 前后接续 variation 69136、goal 16512、workarc_test 12828、shift 12472、curve_plane 246 及 curve_test 16836。F01 独立重算从每片校验继续。计数以 `./research.sh progress --review --hash` 为准，原 `events.jsonl` 在恢复时会重写读过的片的事件。其他摘要见 `logs/*-resume.txt`。
- 10:24 补核同心管平面自动转向的气管模型研究。文献第 15 项及检索式见 `docs/文献查验索引.md`、`analysis/section_followup.tsv`。第 14 项仍为论文中截面点力的公式来源，未改变已锁实现。
- 10:27:19 失败分支的 192 对回放、235 份不同轨迹、4671 帧完成。10:27:25 `dashboard/recovery.py` 核对通过，10:28 用本机浏览器核对 `recovery.html` 和 V、T 交叉组合。`./research.sh branch --gallery` 可重建三维目录。10:28:52 新增独立重算计数，核对当时的 32960 个 confirm 重放和已有小样本。
- 10:27:46 FST01 万向节首拍换序 6400 个完成，10:29:13 核对全部 43 个失败上的指定槽，10:31 左右另核 104094 条执行边及 6400 条见证。原排序与换序的单方成功数为 32 与 23，原序减换序 +0.141 个百分点，95% 区间跨零。`analysis/opening` 和 `analysis/results/opening`。
- 10:31:46 锁定 `manifests/partition-plan.lock`。10:35:36 PAR01 80 次开发自检，40 次与原程序重演对照，40 对同渲染前缀核对。日志中的 matched archives 指调用冻结版本的对应程序复算。10:35:48 冻结 `manifests/partition.lock`，哈希 `b68e3d7368ea7372c59d4cbf56849e4ba5c7a5130e50aa99f3d5f8c28940f546`。10:36:04 交叉条件实例完成，10:38:20 `partition/pair.py` 复核 160 帧深度及 16 项交叉评分。`analysis/partition/diagnosis`、`figures/flip_gate.svg`。全量 200 母场景 × 四宽度 × 五法 × 四格在算，`data/partition/parts` 每个母场景一片。
- 10:32:08 STOP01 的未筛选直管连续弧对照完成，10:37:33 与 10:38:57 分别通过 51200 和 12800 对停止前缀核对，10:39:32 15 组各 6400 回合成组推断完成，`analysis/results/stop_test`。10:39:40 `stop_free` 几何去重及闭环启动，10:39:53 NAV01 同库起跑，10:40:22 `audit/check_extra.py stop_test` 与弧复核依次启动。
- 10:34:39 SEC01 共 2304 次选参完成，10:34:48 固定 Plane_07、Flow_04，10:35:49 独立 2400 个变体去重，10:36:48 见证复核、`manifests/plane-held.lock` 封存，10:36:50 起算 28800 次。`logs/plane-runs.txt`。


## 2026-12-27 11:03 UTC　停止机制与凸入口试验的范围

- 10:45:53 用 `audit/stop_example.py` 重建验证首个截面，15360 个深度返回，46 个证成的覆盖叶。图 `figures/covering.svg` 与 `figures/stop_choices.svg` 配套。10:53 试排连续弧开发、验证和停止等章节 32 页通过。10:50:40 试验回放目录 78 例、446 份轨迹。10:55:46 浏览器检查 `viewer/pair.html?scene=certificate&left=Cover&right=MaxRay&tick=4&view=tip`，对比圆盘覆盖和全部 53 个名义方向。改善方法名称在浏览器中的显示。
- 10:46、10:50、10:55 前后部分会话结束 143，读取各自事件、摘要与分片后续算。10:55:30 启动完成批次的逐例核对，`logs/release-audit.txt`。10:57 前后 33 个几何分区已登记 5469 个母场景、59553 个条件，无跨分区重复，完成批次清单 51 项。尚未揭示的新结果不作提前选择。
- 10:55:13 左右 STOP01 万向节 12 法的事后全边复核完成，10:58:58 三组弧形控制的 19200 条轨迹共 271774 条执行边完成，独立复核没有遗留未决边，原程序风险标签不变。详见 `logs/stop-guard.txt`。
- 11:02:13 为满足连续体主动选向的可验证性，增加带凸自由截面假设的入口任务，`manifests/hull-plan.lock`。这是连续弧的条件试验。旧入口专用执行策略依赖刚性首杆，不能直接外推到本体为连续弧的情形。已确认的其他方案不参与此选择。


## 2026-12-27 11:11 UTC　试算和断点

- 11:06:11 建场勘误后 72 个试算条件与已登记几何无交集，48 个凸孔与 8 个开放例的独立移轴见证通过。11:07:48 对 141 种偏移半径核算包络和最大插入状态，终端纵深最小 310.1002 mm。结果见 `analysis/hull_profile/enclosure.csv`。
- 11:07:08 `scripts/release_check.py audit` 逐例重建新增 168768 条、核验已检查 627697 条，共 796465 条。HG00 不在其中。11:08 和 11:09 前后出现退出码 143，应用层重跑各批次，已保存的 STOP01 未筛选直管汇总无需重做，11:08:53 从 `stop_free` 的 7536 条接续。11:09:41 前后重启的主要批次分别从 82064（variation）、26058（curve_test）、20646（workarc_test）接续。
- 11:10:11 冻结 HG00 小试，`archive/HG00/code.lock`。隐藏物替换自检在 Rim 读不到第一条执行指令时中止。11:10:39 从动作淘汰计数及源码重现，11:10:52 新副本加回评分前清零，原版及原始结果保留。整个 `curve_hull_pilot` 批次不参与任何推断。`docs/凸入口试算勘误.md`、`logs/hull-initialize.diff`、`hull/redo.py`。开发以后的分区尚未生成。


## 2026-12-27 11:29 UTC　连续弧入口试算替换及开发

- 11:13:49 新副本 HG01 复算 45 条控制、12 次隐藏几何替换和 12 次探视屏蔽。`manifests/hull-core.lock` 和 `logs/hull-redo.txt`。11:18:13 共 8 个独立试算母场景、9 个变体、6 种方法共 432 回合。48 个凸孔变体中，Hull 有证抵达 31 个、Even 43、Rim 42，HullTry 与 EvenTry 各抵达 48 个。非凸小柱反例中 Hull 的 8 个正证都违反圆盘包含条件，有 2 次触碰。试算只作诊断。
- 11:20:25 从帧和像素取回 41472 个有来源的截面支持值，最大复算差 $5.69\times10^{-14}$ mm 以内。首两母场景共 54 条，不代表所有最终记录。11:20:35 登记 `manifests/hull-dev-plan.lock`，开始 4 类各 8 种参数、24 个母场景及 9 变体共 6912 次开发。正文与统计将不计 HG00 失效批次。11:23:27 交互回放含 81 个案例和 6931 帧，入口案例 `hull_miss` 在顶端视角逐帧核对。
- 核验过工作簿预览的 39 个表及 648 条公式，正式出版时还需补入未结束的批次。11:15、11:24 及 11:28 前后有退出码 143，按片校验续跑。11:27:26 前后恢复 curve_test 30462、workarc_test 23964、variation 87552、shift 16808、goal 21472、nav 4064、curve_plane 3960。11:28:53 恢复 curve_hull_dev 1053。独立重放 confirm 已复算逾 5.4 万条。


## 2026-12-27 11:40 UTC　小柱失效机制与假设自检

- 11:29:09 复绘 360 个扫描回合及 3240 幅深度。Hull 与 Even 的平均实际减少为 3337.8 和 3337.4 扇区求和毫米，方向空档 89.1° 和 45°。单查圆盘内部回波只能发现 7 个误证，遗漏了一个实际触碰例。11:30:46 追加 `manifests/hull-veto-plan.lock`，在第一步送进前用薄层内全体真实首交点反查凸性。对原策略独立检验的门槛和控制不变。
- 11:33:29 以圆弧最近投影和直段最近点解析复核两种触碰。回放保留的是末个安全位置。母场景 982042 的左端为 333.254158 mm，真正首次接触送进量为 333.471881 mm，臂头纵深 302.635454 mm，由第 2 段触碰。982047 送进 41.643625 mm 即由第 5 段先触碰。两根均在独立记录的检测区间内。`logs/hull-pin.txt`、`analysis/hull_profile/first_contact.csv`。
- 11:36:10 `logs/hull-veto.txt` 完成 72 次试算加检，8 次插入前停止包括 2 次原接触，其他 64 条动作及结局不变，全部停止前缀一致。冻结 `manifests/hull-veto-trial.lock`，等待独立检验。11:38–11:39 入口理论与反例已排 7 页，表和原生 Word 公式、PDF 已核对。11:39:30 `./research.sh scan` 核对 120 个输入及过程清单、30 版归档、36 组标准几何、5509 个互异母种子、59913 个互异几何、53 个已完批次含 797329 次运行及 11 张结果表的 283 项比较。包括保留的 HG00 和重复控制，不作检验样本数。
- 11:36:28 和 11:38:59 两组退出码 143 后逐片续算。HG01 从 1800 接续，变参、功与目标插入部分分别从 90976、26130、22496 附近接续。完整复算按同一清单重新核读已有片，日志中的回到 16 条指重新核读的进度，不是清空已计算部分。


## 2026-12-27 11:56 UTC　剩余帧约束、补查与盲区搜索

- 11:41:15 登记 `manifests/hull-cycle-plan.lock`，未查看开发结果。仅在规定触发条件成立时允许替换候选。11:42:06 后小型整周穷举和 24 方位特例共 426160 个间隔值，通过对 2375101 种补全的检查。11:47:57 编译 `hull/cycle` 及 `hull/filtered`，11:49:56 通过外部轨迹 45、可见性替换 12、屏蔽 12、原入口 54、新版开关 9 及不可见替换 21 项，自检见 `logs/hull-{spacing,cycle-control}.txt`。开发汇总后再判断是否满足订立的诊断和验证替换条件。
- 11:49–11:50 补查观测先行、扫掠体、带动力的水下蛇形机器人、风险相关观测和安全体积导航。`analysis/aperture_queries.tsv` 19 个检索式，238 个可解析候选链接，hgd 查询返回连接错误，另查改写式。新增 5 个核对条目，限于边界讨论，不使用论文中异协议的分数。`docs/先观测与局部包络.md`、`analysis/bibliography.tsv`。
- 11:52:20 在已使用的开放试算几何上登记专门反例搜索，`manifests/hull-blind-plan.lock`。11:53:18 首次枚举分别对 4 种视点及其交集找到目标，共 4 个不同小柱。首轮产生 NumPy invalid value 警告，完整保留 `logs/hidden-construct.txt`。11:55:15 不用矩阵库，按候选逐个直接计算的 C++ long double 版本共做 2808000 项，核对原来提前截断的 1789200 项对应 81 行计数及全部 5 个首项，完全一致。`logs/hidden-grid.txt`。4 个新几何与原几何均有独立插入见证。65 次交叉闭环执行与图像复核分别落盘。
- 原始记录审计因加入 HG00 排除说明而重算核对标记，`logs/release-audit.txt`。不复写任何轨迹。所有标准批次数、已锁定分片与独立重放可分别查看 `./research.sh progress --open --hash` 和 `./research.sh progress --review --hash`。


## 2026-12-27 12:05 UTC　反例复核及运动上限验证

- 11:57:12 `data/hidden_rod` 完成 5 个几何与 13 个控制器的交叉闭环。独立核验程序原先只识别 `pin` 标签，撞击查询对 `hidden` 返回无限大，断言中止。保留初稿 `review/hidden_checker_v0`。仅在复核副本内映射标签，另加球头距离的解析核验。12:00:46 所有 65 条、628 条边、657 幅深度、2018304 个量程通过，独立重算最大误差 1.26×10⁻¹² mm 以下。共 16 对预定探视反例的十帧前缀一致。共同反例的直径为 1.5 mm，位于所有目标视锥以外。13 种方法在开放几何均成功，加这一根小柱均接触。有通过见证。详见 `analysis/hidden_rod` 和 `manifests/hull-blind-runtime.lock`。
- 12:04:29 `viewer/pair.html` 已增加 5 个几何的配对回放、原始深度及指令前缀核查和入口截面。录入后 85 个主题、579 条展示项，含共用记录。12:05 在本地 Firefox 复查 `figures/blind-pair.png`。12:01:36 部分会话 143，12:05:08 从最新可验证分片接续。
- 12:01:50 ECO01 验证运行 18432/18432，12:03:19 零代价方法的 3072 对全程一致，验证结果锁定 `manifests/eco-chosen.lock`。五类分别选择 R2_07、TBSc_06、Q8_00、Contour_06、Deep_00。12:03:51 才生成 400 个测试母场景，6400 个几何已消重。带上限和无限制条件成对运行。


## 2026-12-27 12:17 UTC　完整复演与连续体视野试验

- 12:07–12:13:55 运行 `./research.sh blind`。在 `review/blind.s119e3ej` 全新目录重算 long double 网格、5 个可通行见证、全部 65 次仿真、逐像素及轨迹独立核对、72 次反查试算。除计时外完整记录一致，结果表与统计摘要逐字节相同。见 `logs/blind-replay.txt`。双窗真值开启后的检查见 `figures/blind-uncovered.png`，报告加入同观测反例、解析证明、分面图和剩余帧推导，见 `logs/print-hg5.txt`。
- 12:10 至 12:12 两组终端退出码 143。核对后从 `stop_free` 24400、`eco_test` 2736、`workarc_test` 33384、`curve_hull_dev` 4995 等处续跑。12:11:41 `stop_free` 完成 24576/24576，随后进行同几何的 6144 次连续弧复核。12:15:18 `hull/post.py` 的逐动作测试在原试算母场景上核对 117 回合、90 对。日志 `logs/hull-post.txt`。
- 12:15:26 以 `manifests/retreat-plan.lock` 登记 RET01，在视锥遗漏反例基础上提出纯轴向光心后移。使用沿入口后方的四段反对称弯曲，只有第 5 段定方位与倾角。新增 `retreat`，先对既有反例测试几何和臂形。开发、验证、正式分区和五项比较已登记。


## 2026-12-27 12:39 UTC　连续弧的外部对照、回位及独立分区

- 12:21 RET01 的不可见物干预断言覆盖了事后监测。逐字段定位为 `execution` 的采样下界、最小值和查询次数，决策输入、打分、指令及实际完成情况完全相同。初稿和差分保留于 `review/retreat-v0`、`logs/retreat-diff.txt`。修正核对范围后，12:22:49 已复核 80 条、360 个位姿，位姿误差至多 9.60×10⁻¹⁴，另 45 个既有对照、12 个不可见干预和 12 个遮蔽干预通过，12:24:42 核对 40 个开放试算及 40 个遮蔽对照。`logs/retreat-view.txt` 对 64 例既有细柱几何分离视锥、像素、遮挡与首交。12:24:57 锁定 `manifests/retreat.lock`。开始 8800 次开发。旧反例上 Flat 与 Lift 均可成功，不能因 Lift 通过就归功于缩短投影。
- 12:24:41 WAC01 斜孔与弯管 36000/36000。12:27:05 分组分析与五项比较完成。Active 抵达 2237/2400，五个总功方法中 VisualWork 1725/2400，差 21.33 个百分点，分组区间 [19.42,23.29]。TBSc 2152/2400，净差 85 中 81 来自 68 mm 五板格。12:30 复核 7200 个停止前缀，在 Active 上加 MaxRay 只少 1 次风险却丢失 131 次抵达。继续非条件试验。补核连续体已知表面离线视点规划和镜头居中文献，检索记录 `analysis/retreat_queries.tsv`。12:32:52 登记 `manifests/crossing-plan.lock`，分离候选方向与评分优势，试算先行。
- 12:32:59 HG01 开发 6912/6912。Hull_06 为 126/144，Even_04 为 144/144，触发已登记的 HG02，分别于 12:34:07、12:34:38 锁定 `manifests/hull-dev.lock` 和 `manifests/hull-next.lock`。12:34:43 开始验证。12:36:35 独立分析发现 27 次正证书与回位超限并存，见 `analysis/curve_hull_dev/return_total.csv`。12:37:46 所有已纳入原始记录审计的 797329 条通过。12:31 及 12:35 进程 143 的组已核对并从分片续算。`logs/release-audit.txt` 与各 `*-resume.txt` 可查。


## 2026-12-27 12:52 UTC　同库评分、像素反例及独立回合

- CRX01 用旧试算几何作 144 次闭环，12:41:38 通过 36 个原实现配对、108 个同库对的 162 个同状态决策与 12 次不可见障碍干预。12:41:45 冻结 `manifests/crossing.lock`。12:43:03 生成 2400 个新几何，与 67061 个既有几何查重。12:44:22 复算全部见证，12:44:24 开始正式 28800 次。日志 `logs/crossing-{test,runs}.txt`。
- 12:43 登记光路的诊断 `docs/近场连续视锥与像素环验证.md`。12:46:36 对 144 个方位积分作 5584 个全射线抽查。12:47:55 在开放几何独立重算 128 步，增加 72.774367 mm 总收放符合推导。对仅有的 2 个潜在净损失区间逐级二分，找到 109.85625° 这一例。12:49:16 完成开放、孤立球和接杆各两次仿真。首版结果表 `max_y` 字段误填细分深度，保留于 `logs/pixel-loss.txt`。改成 `end_y` 和 `recursion_depth` 分列，12:50:31 重算六条完整轨迹并逐字段比较，结局、几何与非计时轨迹未变。末端首触进给约 52 mm，开放与孤立球在 Lift 前十二幅均为相同量程且拟执行指令一致，Flat 测得六个点而通过。12:50:40 锁定 `manifests/retreat-optics.lock`。`viewer/pair.html` 增加像素级真值检查。
- 12:48:36 STOP01 的 `stop_free_arc` 6144 次完成。12:51:43 直节同组的 16384 对前缀通过。12:50:10 WAC01 斜孔与弯管独立弧形核查，含见证 38400 条、477302 条边，无未消解差异。12:50:52 CUR03 的 `curve_test` 55200 次落盘，进入指标汇总和预设统计。`logs/guards-work.txt`、`logs/stop-confirm.txt`、`logs/look-runs.txt`。



## 2026-12-27 13:10 UTC　连续弧独立结果、首分歧和新组启动

- 12:52:52 启动 CUR03 独立程序重编译、逐条重跑、深度图和执行复核。12:54 中断的统计 12:55:53 完成，版本未改。R2 抵达 2240/2400，3 接触 1 未证。两遍局部拟合比逐点多 388 次，比三点平均多 325 次。R2 相对 TBSc 得 136 失 57，净差 3.29 个百分点，分组区间 [2.13,4.42]，风险差单侧上限 0.25 个百分点。合并六项抵达与六项风险的保守复核给出风险上界 1.43 个百分点。`analysis/results/curve_test/robust.csv`。12:57 开始独立分布迁移 47104 次。12:56 开始 FST01 弧形首步对调和 NAV01 弧形对照。
- 12:55:43 登记 `manifests/room-plan.lock`。复用已封存的 SHF01 选向器，以另一批全新 2400 变体检验余量切换。12:56:49 冻结代码与方案，13:00:47 全部见证及唯一性检查后生成 `manifests/room-held.lock`，13:00:53 开始 12000 次。12:57:57 为 CUR03 登记交错计时。12:58:33 两个独立预热几何通过。
- 13:01 复算 `analysis/mechanisms/density_test` 的 12 档障碍数量和宽度，1467/2400 行动有分歧。Dual 减 R2 的预定疏密交互 9.00 个百分点 [7.08,11.00]。138 个抵达结局变化逐一复原，残差至多 2.49×10⁻¹⁴。36 个新增失败的原始轨迹全部能避开 128 mm 直线外推遇到的障碍点。13:02 独立光路 120 幅 368640 像素比对，最大距离差 1.64×10⁻¹¹ mm 以内，占用和自由格无差异。13:06:36 STOP01 的 `stop_out` 2400 完成。13:01、13:08 收到进程 143 的任务组已按锁重启。13:07 生成 `figures/arc_bend.svg` 和 `publication/manuscript/12e_confirm.md`，转入分页复核。



## 2026-12-27 13:30 UTC　连续弧冗余分解、入口选择和判停迁移

- 13:10 及 13:11 收到 143 的组已验锁并由分片继续。13:13:32 STOP01 最后一批 600 条完成，13:14:06 两种本体 2000 个格栅判停前缀完成，13:14:17 完成 15 规则外推统计。万向节 200 例 MaxRay 和 R2 均抵达 83 次，风险 3 对 7，末端平均纵深少 25.70 mm，覆盖少 6.65 个百分点。有通路组 2034 对 2038，风险 2 对 2。13:15 原抽查实现通过直管 60 例。
- 13:14:12 前登记 `manifests/null-plan.lock`。13:14:26 HG02 验证 3024 条完成，13:15:18 锁定 Cycle，相对 Hull 在 288 个凸孔中抵达由 251 上升至 281，均零风险。相同半径 Even 285，不能宣称超过均匀扫描。48 个小柱全部误用正判，Cycle 的包络与障碍相交 46 次，风险 9 次。13:15:50 锁定 `manifests/hull-held.lock`，13:15:53 开始 57600 条独立闭环。
- 13:24:57 既有完成批次只读核对通过，149 份锁、43 个分区、74845 个几何、950617 个闭环回合，`logs/release-scan.txt`。13:25:35 开始定位 STOP01 迁移的附加复核为何超过常规耗时。13:27:40 采集调用栈，`stop/spatial.py` 的 `cKDTree(history)` 在首个 CoverContour 例 `matrix_963001` 序号 6 未返回。13:28:06 至 13:28:13 停止原复核和诊断，联动中断的 ECO01、LIP02 已从 25520 和 26446 分片完成的回合继续。13:28:48 改用 `audit/all_points.py` 对原始点分块逐一计算距离，首例仅 3 秒完成，保留原始受阻程序。13:29:57 已覆核两个有见证迁移组共 21 个正证书，逐一核查格栅中。
- NUL01 采用连续弧的多起点投影逆解、光轴容差解和行空间、零空间分解。13:27:45 和 13:28:14 分别完成额外 2 例外部控制器及汇总回读、8 个共同历史和独立 12 次原实现对照，`logs/null-{check,pilot}.txt`。13:28:57 冻结 `manifests/null-method.lock`，13:29:34 生成独立斜孔和弯管各 96 个母场景。13:30:13 按六种变体核对 1152 个连续弧通行见证，封存 `manifests/null-held.lock`，13:30:17 启动 768 个状态、24 个方法、135 提案上限和三档 CPU 预算实验。`./research.sh progress curve_null --hash` 检查独立单步的提交。


## 2026-12-27 13:58 UTC　测点、隔板和恢复动作

- 13:36:39 完成 STOP01 迁移连续弧的独立扫掠重算，6744 条轨迹的 126944 条执行边没有遗留未证边。13:39:17 逐点验证有通路组 21 个、格栅组 287 个截面覆盖证书，另对 60 个直管样本复核旧程序，结果相符。见 `logs/stop-{guard-extra,exhaustive}.txt`，`analysis/stop_transfer_detail`。结论限于给定局部圆盘。
- 13:39、13:42、13:45 发生的进程 143 已逐项核对并恢复。PAR01 于 13:43:24 通过 16016 条轨迹，汇总阶段被中断，13:50:09 再核对已经完成的 201 片，13:56:03 完成 4000 组四条件主比较与 4 组实例的统计，见 `analysis/partition`。固定图像增加实体未见由败转胜。Q8 由 511 降到 61，恢复图像后抵达 686。R2 相应为 793、136、789。13:57 完成 `figures/sense_add.svg`，宽度、列表与两种路径分解已写入实验章节。
- 完整章节与分节页码校验发现原增益公式与结果表标识同名，已在源文件解决。13:44 生成第一份离线检索页，浏览器确认图、表与分层结果，`figures/paper-read.png`。13:50 测试章节 1、2、3、9 页数 30/30，分页调整不影响统计。版式草稿在 `review/print`，随后需全部合版再核。
- 13:45:30 以独立脚本 `audit/rescue_pairs.py` 分析原 43 个失败中的替代项，在同帧、同送进的 239608 个一成一败的备选对中，整臂端点间隙按帧一致率为 62.54%，原评分为 51.18%。只作新机制的线索。13:48:52 锁定 `manifests/area-plan.lock`，在从未用于优化的新几何上检验该量。13:51 首次构建发现源模板字段定位失败，按实际字段修复，13:56 再编译通过。13:53 长缝自检配对了相邻而非相对的板，修正索引并增加长边检查，13:55 横杆方向列表转数组。未修改生成器。13:55:22 在 24 个独立自检母场景上验证 144 个见证和实际开口，140 个直进被挡，保留另 4 个。13:55:26 空与有测点各 1000 例，解析弧距与 4 mm 截断下界最大差 0.018537 mm。13:56 开始 `area/tests.py equivalent`。尚未进行 CLR01 正式评估。


## 2026-12-27 14:19 UTC　独立间隙试验与入口后转向

- 14:04:14 CLR01 自检通过，60 个旧方法结果相同，201 个零权重决定、72 个配对、1210 项决策和 11 对不可见干预通过。14:04:42 代码封存。14:09:54 两个合计 4800 变体的几何见证和无重叠检查通过，`manifests/area-held.lock`。14:09:57 启动斜孔弯管组，14:13 收到 143，14:17:17 经锁验证后从 354 条续跑。
- 14:04:27 偏心入口后转向试验 `manifests/junction-plan.lock`。14:09:00 预检 144 个场景，132 个带有通行见证。14:10:55 对 1024 个约束拟合数值系统复核。14:15:32 228 条闭环运行、60 个旧算法结果、19 对不可见干预和 115 次交还检查通过。14:18:15 JCT01 封存，`manifests/junction.lock`。14:18:46 完成 24 组 288 个开发场景的 264 条见证核查，随后在闭环启动之前场景索引读取抛出 `KeyError: seed`。已知生成脚本将整数放在 id 最后一段，改用该段做跨库种子检查，`junction/dispatch.py` 与 `junction/plan.py` 只相差这一行。保留原代码与异常，见 `logs/junction-runs.txt` 和 `manifests/junction-seeds.lock`。未新增、替换或剔除任何场景。14:19:05 再次核对 288 个几何和其余 80893 个变体，锁定开发集后启动 2880 条。验证选择及测试数据仍未生成。
- 14:09 实验章中期草稿经合版得到 173 页，117 表、53 图、100 个编号公式。`publication/indexer.py` 针对全部 846 条输入链接的检查通过，离线阅读、检索和 CSV 在 `review/print`。未作为最终论文交付。


## 2026-12-27 14:32 UTC　重放、统计复算与反例加密

- 14:20:40 `publication/publish.py` 对中期草稿的页数、图表、原生公式、文件摘要及工作簿的 39 张表和 43 个数据源核对通过。14:21:31 `audit/reproduce.py all` 对万向节模型确认批的 102400 条完整轨迹做了从配置、重编、生成器到统计量的第二次运行，非时间字段逐项相同，`review/replay/confirm/{recomputed_table,recomputed_effects}.csv` 重算抵达、风险、区间、概率和校正与论文主表一致。14:21:32 开始同一任务的 108800 条补充组。
- 14:22:25 `./research.sh scan` 通过 162 份锁、47 个标准分区和 63 个完整批共 953017 条闭环。14:23:10 启动 `audit/rederive.py`，14:24:27 从逐回合表独立重建 5 张表 28 条主比较记录，其中 7 条主批与合并表共用。各组用整数二项式权重重算精确尾部概率，整组平均、自举、风险上界与 Holm 的判定都一致。命令与输出见 `logs/claims.txt`、`review/claims/primary.csv`，后续完成主比较后需统一复算。
- 14:25:04 `manifests/sampling-plan.lock` 固定像素反例在 45 档分辨率的解释性复核。14:25:49 `retreat/pitch.py` 从固定的孤立球、空室和接壁杆开始运行 270 次，14:28:17 已过 64 × 48 原分辨率六份完整轨迹逐字段比较。不能将分辨率数当作独立重复。14:26:24 完成追加四种达标率峰值的总功对照。14:29:03 全部 19 种方法共 2400 个变体完成比对，Work 峰值版多抵达 87、风险多 1，LPax 多抵达 209、风险多 617。VisualWork 仍为同输入总功中抵达最高的一种。
- 14:30:44 再次启动 `scripts/release_check.py audit`。14:31 章节第 14、15 组共 27 页、15 表 7 图 28 式，分页无漂移，检查了缩短、积分和峰值选参的表图。


## 2026-12-27 14:55 UTC　入口后转向的开发结点

- 14:33:38 六组子进程被中断，14:33:45 校验锁并按分片续跑。14:43:45 左右又有 shift、plane、look、navr 所在进程组退出 143，14:48:04 重新核验后续跑。中断前提交的分片散列未变，未完成者不并入结果。14:35:35 峰值总功对照连同见证共 12000 条、142079 边通过独立扫掠检查。
- 14:42:33 完成定向反例 270 次完整重放，共 6646 条运动边，810 幅孤立球测量。64 列的原六次轨迹重现。14:54:03 已锁定 `manifests/sampling-run.lock`，原始数据和三份测线表均有摘要。反例结果进入 4.16.6，确认性比较不计入这些重复几何。
- 14:42:36 完成 JCT01 开发 24 × 12 × 10 条，14:43:22 完成开发统计，`manifests/junction-dev-done.lock`。192 个近远组合，Hand 93 次抵达、60 次证据不足、32 次预算用尽、7 次无端点，UniformHand 抵达 97 次，两者观测风险均为零。已按既有顺序进入验证。14:42:30 精简章第 1 至 7 节已排版检查 21 页。
- 14:52 从 JCT01 的开发组合另建 `transit`，计划对 Hand、UniformHand 首次失去预算可行性的动作做全候选检查，另重投同一批跨层射线。只读 `curve_junction_dev`，不碰既定的验证、检验分支。


## 2026-12-27 15:09 UTC　剩余进给、分层与判据

- 14:57:37 至 15:03:46 `transit/review.py` 复算 384 个 JCT01 开发回合，含 76 次首次不可追回的进给损失。记录在 `analysis/transit_review`。Hand、UniformHand 各有 25、24 次仍有可直连的保预算动作。薄层 1 mm 对 68 mm 门的原圆盘正判为 56/96、92/96。15:02 前一批任务有 4 个进程组再以 143 退出，15:02:34 验证锁和尾片后恢复 area、locked、work、goal、replay、shift、plane、look、navr、hgheld。
- 15:04:21 精简章 4.1 至 4.8.5 共 26 页，11 个表、9 幅图、25 式通过分页核对。15:05:42 新试验 TRN01 `manifests/transit-plan.lock` 封存。15:05:59 完成预检 72 个场景，66 个非封闭几何见证全部通过。15:07:34 开始查新旧对照的非时间字段一致性、同前缀、屏蔽与隐藏门替换。15:09:34 八种分支与整数临界均已核对。
- 15:08:22 `scripts/release_check.py audit` 完成 64 批、962617 闭环。165288 条逐回合重新提取总量，797329 条复用已验证且源分片与汇总未变的断点，见 `logs/release-audit.txt`。之后又增加了批次和分析掩码，交付前统一复查。


## 2026-12-27 15:39 UTC　新试验锁定、试跑和批处理

- 15:12:21 ROI01 38912 例完成，15:16:59 统计完成，15:30:02 全轨迹复核结束。`audit/roi_terms.py`、`audit/roi_start.py` 另核对 4096 对首条指令。章 4.9.20–23 已纳入结果。15:26 文稿导出被 143 中断，移存本次产生的临时锁，复用 DOCX 于 15:32 校验 40 页分册。15:18:47 复跑、连续弧核验和候选交叉试验进程组中断，15:18:54 按输入锁与尾片恢复。
- 15:12:43 TRN01 预检通过 240 条轨迹、84 项原版一致、20 项盲改。15:12:54 `manifests/transit.lock` 封存。15:13:13 开发启动，15:38:00 完成全部 2304 回合，15:38:50 封存。主格 D1 与 D1B 都抵达 165/192，U1 二法 127/192，均无风险。15:39:03 独立验证组 576 个变体与先前登记的 86413 个几何无重合。
- 15:15:59 RET01 开发完毕，15:17:13 五法按预设规则选参，15:17:21 开始独立验证。15:18:44 NAV01 万向节 18432 例全部完成，15:22:42 汇总。独立监测已包含 2048 条通行见证，`analysis/guard/nav__*/summary.csv`。15:30:31 JCT01 验证组 5760 次完成，15:31:59 `manifests/junction-choice.lock` 选定 Hand。15:35:24 封存独立组，15:35:25 开始 72960 次检验。
- 15:31:06 F01 最后一个规定批次 `variation` 全数 155648 完成，15:38:30 完成配对统计。`logs/variation-audit.txt` 开始附加复核。15:31:52 SHF01 33280 例完成，15:37:22 汇总与配对，测点条件检查与独立监测继续。
- `./research.sh lab` 支持自选几何，首次扩展试跑生成网页时发现方法名替换不兼容。保留 `review/lab/extensions-01` 失败现场。修正到通用浏览器代码，15:24 重新以 `extensions-02` 跑通 12 法。15:26 本地软件绘制器编译通过。15:37 一项界面测试误将 TBSc 视为唯一包含该字符串的选项，已改按中文名称查询。15:38:35 `./research.sh studio --offscreen-test` 在无屏幕 Qt 上通过两种本体共六条真实闭环、逐帧、几何保存导入、切换和成对查看入口测试。实际试跑 `review/lab/studio-0f2b27536646eb49`，无一计入正式统计。


## 2026-12-27 16:13 UTC　探视时机、视场和入口复核

- 15:40–15:43 期间部分进程收到 143，按完好原片和锁续跑。SHF01 再计算得到同一主判据，15:49:47 复核 15360 条相关历史、244740 次决策。连续弧开发、验证和主测的独立监测于 15:41 结束，主测含 57600 条记录和 929505 条边。15:42:42 在试验台加载真实接触截停，核对截停不增加一幅深度图，见 `logs/studio-verified.txt`。
- 15:44:02 在 TRN01 开发组拆解提前取得证据和行程不足。15:46:35 锁定 DSP01 问题。15:57:39 预检 180 回合，原版相符 12，盲改 15，包络穷举 18，最差差值为零。15:57:51 `manifests/dispatch.lock` 封存。15:58:27 开始在专用 48 个母场景的 6336 次验证中选定探视退出规则，独立组尚未启用。
- 16:01:24 在已完成的万向节视场敏感性结果基础上封存连续弧裁边方案 `manifests/fov-plan.lock`。16:02:06 原试验的二次统计完成。16:08:35 FOV01 旧几何 160 个预检回合、36 条存档对照、40 次盲改与 4800 个裁切像素通过。16:12:43 `manifests/fov.lock` 封存，16:12:53 进入独立几何检查。
- 16:11:16 RET01 验证 2640 次结束，16:11:42 全部 4224 组扫描的横向坐标、角度一致性通过，选定 Flat。16:12:17 在全新 320 个母场景上完成独立场景锁，16:12:20 开始 42240 次独立评测。`logs/retreat-runs.txt` 与 `data/curve_retreat_test/events.jsonl` 保存进度。


## 2026-12-27 16:38 UTC　入口转弯反例和迁移结果

- FOV01 于 16:14:07 完成 1920 个全新几何的去重，先前登记 91085 个。16:15:25 再生并验证全部 1920 个见证，16:15:32 开始 76800 次独立评估。16:17:56 独立的整数换号与重抽样实现复核当前 6 组 31 行主要比较，包含主表中相同的七项对照。不把重复的主表行当成新的独立检验。16:18:24 SHF01 35840 条记录、577456 条运动边复核完毕，未有未解决边。
- 16:20 左右两个进程被终止，返回 143。按已完成分片继续 NAV01、HG02 和万向节指令改变检查。16:36 再按原锁重启提前退出的 DSP01 验证，已完成 3396 次计入。所有阶段沿用原划分和控制规则。
- 16:23:35 和 16:23:36 `./research.sh repeat` 先重算 JCT01 开发组指定的四条记录，再从相同目录按一线程核对结果。16:25:35 `./research.sh resume limiting` 检查 561 片并跳过。16:26:04 `./research.sh repeat limiting --all --methods R2` 的 17 个极端条件首次重算与正式表相符。见 `logs/repeat-smoke.txt`。`audit/vary_cases.py` 另对已交付原始记录核对单因素命令序列。文献核对增补 ICRA 2026 的 COMPASS 和 SLIM。
- 16:28:20 TRN01 验证 4608 条完成。16:30:27 按规则锁定 D1。16:31:36 新的 3840 个条件与先前 93005 个无重合。16:33:55 除 320 个封闭负例外的 3520 个通行见证已查验。16:33:57 以 `manifests/transit-held.lock` 启动 20 法独立组。
- JCT01 验证组出现保持前两段反而接触入口的反例。新增离线复核最初把局部轴当成列，几何断言制止了错误计算。确认序列化轴按行保存。随后在 Ubuntu 自带 SciPy 1.3.3 上改用旋转作用于单位基。16:32:23 32 次接触全部独立重建，`logs/hold-gap.txt` 保留两次失败和结果。16:34 前后已绘制几何与截停曲线，命令末位姿的几何只用于解释。
- 16:34:09 连续弧外推 `curve_transfer` 47104 条完成，16:37:37 汇总 23 个方法的逐例统计。R2 与 H0 在 32898 次决策一致。逐条运动复核已开始。16:37:15 NAV01 余下的 9600 次连续弧闭环结束。


- 16:39:51 NAV01 统计完成，16:47:42 独立复核导航 9600 条和原对照 2400 条，195143 条边均可判定。16:46:12 完成万向节单因素试验的命令前缀核验，含同法同条件的阴性检查共 194560 对。`analysis/variation/commands_summary.csv` 与 `transitions.csv` 已对照正文。16:45 一组会话中止，16:49 重新按锁与分片恢复。
- 16:50:29 主动观测与后继转向增补独立跨几何检验，`manifests/external-plan.lock`。锁定时 DSP01 仍在验证，不读取待选结果。保持 11 个控制器不变。新的矩形偏心近口、远斜缝或横杆均按同一见证构造。检验的种子与结果不参与选择。


- 16:54:23 外推调试 16 个母场景的 160 个世界全部核实见证与首帧。17:04:33 收到 220 条预试、100 次原程序等价、22 组四种近口盲改及 40 次完整输出核验，17:04:47 三分支与统计预检通过。17:04:49 `manifests/external.lock` 冻结 XFR01，待 DSP01 验证按原规则锁定唯一分支后再运行。
- 16:59:35 余量切换迁移 12000 条仿真完成，17:02:22 汇总，17:04:31 确认 77213 个分支选择及 9600 对前缀。`analysis/results/curve_room`、`analysis/curve_room`。17:01:21 完成连续弧位姿试验 NUL01，共 768 个状态，24 法，891497 个选项，正在统计。17:02:32 万向节 2 rad 约束组运行完 76800 条，17:05:48 继续同几何去除预算的比较组。
- 17:00:15 `audit/layers.py` 重算 5184 个入口支撑条目、9 幅图像和两种层厚下未预选的全部射线下界。首例即 `elbow_1901000` 变体 1。结果存入 `analysis/transit_layers`。17:01:20 前后核验该图的 144 对扇区值。17:03:47 仅移除特定历史对方向评分作用的新机制核验 MRY01 方案锁定，复用 TRN01 独立样本，计为相关消融。转向评分专用点云随原始图像顺序另行融合。首次构建误用继承目标 sim，在编译前检测，改为 retain。
- 17:05:52 连续弧外推 47104 条实际运动的 766180 条边独立复核，未决为零。17:06 前后一组计算进程中断，17:07 恢复并再查弧长轨迹，检查通过。论文排版中已纠正转置公式书写。一版 204 个预排页、205 个物理页，查到 4.16.6 缺少分页，已补上。新增 4.19 选版、4.12.39 与 4.12.40 迁移部分。


## 2026-12-27 17:22 UTC　确认重放与外推锁

- 17:10 连续弧迁移组用独立求交器重算 120 帧，368640 像素最大偏差小于 $1.81\times10^{-11}$ mm，空闲与占据差异均为零。17:10:24 传感器变化组 2627834 条边复判无未决。17:14:50 余量组含见证 14400 条轨迹共 231829 条边复判无未决。17:21:39 连续弧原组 55200 条重放及六项配对推断一致，17:21:53 继续迁移组。
- 17:12:38 换视验证 DSP01 完成，17:14:22 `manifests/dispatch-choice.lock` 锁定 D1。17:14:31 外推对照 XFR01 依同一门槛选定 D1。17:15:09 核准 3200 个新几何，17:16:36 外推开跑。换视独立集另按 `manifests/dispatch-held.lock` 运行，日志 `logs/dispatch-runs.txt` 和 `logs/external-runs.txt`。
- 17:13:43 完成 NUL01 的 18432 组固定尝试数及 55296 组时限首选统计，17:16:09 分层复核通过。逐次投影误差小于 $3.64\times10^{-10}$。正在直接读回每个候选核对正解复评和独立配对推断。17:18:09 MRY01 预试 96 闭环、24 原程序、8 组隐藏互换、32 组穷举得分和 32 组重融点云均通过，17:21:45 `manifests/retain.lock`，17:21:47 锁定同一批见证，开始 30720 条记忆消融。两批完成后执行 `/usr/bin/python3 memstudy/plan.py match` 核对所有保留历史的结果。


## 2026-12-27 17:42 UTC　逐候选光学复核和控制变量试验

- 17:23:40 核完连续弧五种扰动对无扰动的 3840 个配对，`audit/noise_cases.py`。17:37:08 核对 NUL01 全部原始决策、原终评分与参考代评的 47137 个候选及 4 项整数换号，重算分层区间完全相符。共 531 个动作改选，241 增、252 减，另有等增和未选择。`analysis/null_proof`。4.12.41 至 4.12.53 已写入，打印含参考文献的 4.12 共 58 页，预排与 PDF 一致。
- 17:29:56 `scripts/arc_window.py` 准备两种本体共 31 个状态样例。17:31:14 `audit/window_light.js` 用独立光线和目标网格重算其中 19 个历史、271 个不重复终态的量程和新见体素，计数相同。17:30 开始导出 1280 个状态，逐状态摘要和高精度光心保存至 `viewer/poses` 与 `viewer/exposures`，前者按候选查看且隐藏几何默认不加载，后者只在开启光学审核时载入。浏览器图形检查起初出现首屏未绘制，增加首次同步渲染。17:35:52 已用 Firefox 截图 `figures/light-now.png` 检查场景。逐状态分片和复算回执位于 `review/window`、`review/light`。
- 17:36:43 独立核对四对中位数例子的全部 12 幅量程图和新增集。`analysis/null_proof/recast.csv`、`recast.json`、`viewer/optic.js`、`audit/optical_plate.js`。颜色按射线经过的体素赋予，不按真值场景物体类别赋予。15 例全部 24 法的求解器重跑命令为 `./research.sh arc-pose --examples --all --resume`，回执位于 `review/arc-pose`。17:27、17:36、17:38 会话中断，分别检查锁后续跑。
- 17:37:38 交叉试验 CRX01 完成 28800 次，17:40:17 主要统计完成。原法与三库对角组合的逐帧核对进行中。17:41:50 `audit/cross_mix.py` 重算每格与留一格差异。总变差敏感性公式用 40 个独立线性规划算例核准，含病态矩阵告警，最大数值差小于 $1.41\times10^{-10}$。更新文献表第 25 与 26 项，使其与 `publication/manuscript/16_refs.md` 一致。


## 2026-12-27 17:51 UTC　交叉验证与跨批同一性

- 17:44:21 CRX01 对角组合与原法的 7200 对轨迹无分歧。同库方法共 21600 对闭环，29910 对相同状态上的请求及合规序列完全一致。独立复核运动中。正文 4.14.15 至 4.14.21 已写入，含工况权重重排上下界。17:46:17 部分排印 20 页通过。17:45 前后单步回放导出中断，核对摘要后续作。
- 17:46:36 连续弧面积扣分 CLR01 第一批 26400 回合完成，统计通过于 17:49:19，下一步为前缀核对和迁移组。17:48:46 事后跨批复算的书面方案与全部七批配置锁入 `manifests/pool-plan.lock`。17:50:26 `audit/pool_runs.py registry` 核准 2720 个独立母场景共 16320 个变体、34 个相同配置的批次项，共 78720 条记录，保留别名映射。只在正式汇总完成后做各法同一性复判。
- 17:50:45 五批共 24 个方法样例与固定程序的所有非时钟字段一致。17:51:01 `manifests/pool-code.lock` 后启动 `/bin/bash audit/replay_pools.sh 3 curve_test curve_cross workarc_test curve_room curve_area`，`logs/synth-runs.txt`。第二、三组为 `curve_plane`、`curve_fov` 完成后各自按相同命令运行，`review/same_law` 按母场景和方法分别校验断点。
- 单步示例重跑曾两次中断。17:50:49 `./research.sh arc-pose --examples --all --resume` 成功重算 15 个示例，含 360 个决策、22131 个候选，全部非时钟字段相同。`logs/arc-pose-checked.txt`。已查看两个正反光学对照图和三维回放画面，修正了首屏画图时机。


## 2026-12-27 18:05 UTC　同候选检查与工况复算

- 17:53:02 `audit/pool_stats.py selftest` 对 729 种异分布组合通过小样本核对。17:56:26 `curve_test` 的 16800 条同配置控制器轨迹全量复核通过，非时钟字段无差异。17:58:14 完成的单批汇总流程自检在 `review/pool_demo`，仅查程序。跨批汇总尚在运行，`analysis/pool` 是正式输出。
- 17:54:37 `dashboard/weights.py` 对 19 个比较的原始区间与移去一格等 247 种设定逐一计算。17:58:02 `audit/reweight.js` 用导出的二进制重抽矩阵和网页实际程序复核这些区间及 950 个极端权重，最大数值差小于 $3.4\times10^{-16}$。`blend.html`、`dashboard/blend.js` 与 `dashboard/remix.js` 已在本地 Firefox 检查桌面和小屏布局。待跨批七组全部完成后运行 `/usr/bin/python3 dashboard/weights.py --complete` 并再查一次。
- 17:55:16 `curve_slots` 按原计划运行。17:57 复核提交记录后补接入口、光学、退让、关节预算、转交等被打断会话。18:00:18 `audit/prove_arcs.py curve_cross` 汇总 31200 条轨迹，含 2400 条通行见证，485327 条运动边，未决 0。18:04:25 `workarc_plain` 完成 76800 条轨迹并进入统计。
- 18:04:17 `manifests/proximity-plan.lock` 封存端点余量和后继动作分解规则。事后研究，使用 CLR01 同一批次和未经修改的候选程序。`audit/proximity/build.sh` 构建两个单独进程，运动学与动作切换在规划端，隐藏几何只供离线计算。

## 2026-12-27 18:14 UTC　直管与端点距离

- `audit/proximity/check.py` 用独立旋转积分及有界搜索核对胶囊和定向长方体。旧版 SciPy 没有 `as_matrix`，改用对单位基向量逐一旋转。最初的格点括区漏掉第 106 例在第二弧段末端前约 0.00665 段长的最小值。近直臂解析距离 −16.43859934 mm 在区间［−16.43860605，−16.43859933］内。补两个端区间后，18:10:22 全部 256 例通过，最大界宽 0.00009983 mm。原失败和复核在 `logs/proximity-validate.txt` 与 `analysis/proximity/check.csv`。主仿真不使用这个附加搜索。
- 18:10:04 `workarc_plain` 主要配对表就绪，15 法、5120 条件、无确认比较。逐条前缀复核与 `audit/secondary.py workarc_plain` 独立运动复核并行。全部 P0 结束于末段与侧壁接触。18:11:58 启动 `audit/first_wall.py`，将完整指令的端态与报告接触的 `until_t` 插值位形分别复算。最初试读用的是 `safe_t`，该位置在接触以前，不能当作接触位形，已在正式离线核算前换成 `until_t`。轨迹、停止和主结果未改动。
- 18:13:17 首批 24 轨迹、18 个后继干预及复核通过。18:14:03 调试组 24 条完整原法、12 个切换和 12 个盲改通过。18:14:14 `manifests/proximity.lock`。18:14:21 启动 `/usr/bin/python3 audit/proximity/run.py curve_area`。每个母场景落盘一次，`data/proximity/curve_area`。`curve_slots` 需要其原始结果全部完成后以同一流程运行。

## 2026-12-27 18:16 UTC　同名清单归档与恢复

- 18:14:41 两组会话中断。复核后 `curve_slots` 从 2640 条续跑。`workarc_plain` 全部回合已提交，前缀验算从头重查。F01 的 `comparison` 重放恢复时被原校验主动拒绝，原因是我在登记 XFR01 时使用了与 F01 相同的 `manifests/external-plan.lock` 文件名。只影响路径指向的清单文本，两个父清单及所列原始文件均保留。
- 18:16:05 将对应 `archive/XFR01/manifests/external-plan.lock` 的新清单归档后，按原建档的源文件顺序 `sha256sum src/external.hpp src/ood.cpp scripts/foreign_plan.py docs/蛇形臂文献核查与对照边界.md analysis/search_queries.tsv analysis/search_urls.tsv` 恢复旧清单。F01 主清单 `manifests/final-inputs.lock` 所列摘要逐字一致，原文件同样相符。两套计划的副本都在 `history/planfiles`。父清单、算法、分区、评判与数据都没有变动。
- `./research.sh external check` 和 `./research.sh external prepare` 将同一相对文件名仅在 XFR01 中解析到它已封存的二级快照。继续该批用 `./research.sh external run 2`，不使用无版本区分的裸命令。18:16:15 由主锁核准后恢复 F01 重放。18:16:53 前全部 206 个输入清单的 2856 项与 41 个版本核对通过，`logs/external-collision.txt`。
- 18:16:11 1280 个单步状态页面全部导出。`analysis/null_proof/viewer.csv`、`examples.csv`。逐像素复算仍在执行。

## 2026-12-27 18:28 UTC　斜孔与直筒的停止代价

- 18:17:17 已用整臂的端点和执行区间复核未筛选组 35840 条轨迹。P0 的 5115 次首动接触集中在深度视野外的入口，文件 `logs/` 下的壁缘记录和 `publication/manuscript/14_work.md` 中给出可定位实例。18:19:02 三种停止器的 15360 条配对全部通过观测与动作前缀检查。
- WAC01 原批的未筛选空间内，R2 的 3196 次抵达降到 3193 次，469 次风险降到 28 次。441 次避免中 419 次出现在几何已证必堵的变体。另一批有连续弧通过见证的 2400 个变体上，Ray 截去 131 次抵达但仅避免 1 次风险。这一差异触发新的、单独登记的停止研究。既有确认试验的结果与选择保持不变。
- 18:23:06 外推、调度、截面、余量及边复核等进程中断，经清单校验后于 18:27:33 继续。`curve_plane` 从 26052 条、`curve_slots` 从 3834 条、`curve_external` 从 6770 条、`curve_dispatch_test` 从 6144 条恢复。

## 2026-12-27 18:38 UTC　连续方向阻断研究

- 18:29:29 `manifests/corridor-plan.lock` 登记 YLD01，摘要 `cb0cf885ae3b9c846944b62c9acb59ce79b6bf8133619b9fff6de022a7dac2ca`。18:30:29 开始编译。有限加密、直线全集与有界曲率的局部停止条件使用同一基础策略。时间戳和测试信息在 `logs/corridor-*.txt`。
- 18:32:45 `audit/secondary.py workarc_plain` 的 76800 次逐轨迹复核通过，797085 段运动，0 段无法判定。见 `logs/workarc-plain-guard.txt` 和 `logs/wall-ends.txt`。
- 18:33:56 单元测点集与另抽 11712 条直线的复核通过，`analysis/corridor/check_cases.csv`。Dense 仅测试额外的四圈，表中 conditional_stop 是强制进入第二级的返回值，只有 ray_stop 为 1 时才会在程序中实际调用。首次测试发现由三角函数构造的圆周有浮点末位误差，阈值校验保留唯一可精确表示的切点，将其余测试点半径外移 0.0000000001 mm。未改变判据。
- 18:36:54 两域估计器与先前 WAC01 固定比较逐项一致，离散阈值和同分裁决自检通过。自动批次已恢复，监督键为 `./research.sh progress --open --hash`。

## 2026-12-27 18:51 UTC　方法固化和单元反例复核

- 18:38:43 YLD01 的 168 回合控制检查通过，其中 72 项与原版本逐项一致、56 次隐藏障碍不变、108 对前缀中有 25 次主动叫停。18:39:03 快照 54 项，`manifests/corridor.lock` 摘要 `78e5b3753ee136c916cd1d625c6b601ec056e97e1dbbb8b6ba71257f31b2b9cd`。18:40:05 `manifests/corridor-validation.lock` 已封存 576 和 1536 个验证变体，`/usr/bin/python3 -u corridor/launch.py val 2` 后接 `test 2`。先核对前缀、正证书和执行边，再按登记规则只选择一次。
- 18:41:28 `audit/bend_examples.py` 复算 620 个方向和两条解析路径，结果 `analysis/corridor/{exact,angles}.csv`。初次报告程序错把末环的下界也施加在中环，立即分开计算并验证。两环到解析曲线的最短距离分别是 30.020 与 30.104 mm，全部直线的阻挡上界是 28.384 mm。单元测点与闭环分开。
- 18:46:05 `manifests/portholes-plan.lock`。18:47:43 `audit/portholes.py unit` 验证截面相切、重复、共面、边界、绕过杆端和 48 个见证交点，封存 `manifests/portholes.lock`。等待 `curve_slots` 评估后运行 `audit/portholes.py stats` 和两批端点互换。18:46:10 和 18:50:16 批跑组两次恢复，进度分别见子日志，已有切片不覆盖。
- 4.17.1 至 4.17.5、4.25.1 至 4.25.3 经 Word、PDF 输出检查，包括两套几何的定量图 `figures/{slot_sections,clr_scales,missed_rays}.svg`。

## 2026-12-27 19:13 UTC　余量分解与影片

- 18:58:47 完成 `curve_area` 的 1810 条首步和后续换策。19:00:17 新增 30442 段运动独立检查，0 未决，19:03:20 复核首条命令。905 组首次分叉中 896 次增大真实终点净距，成功翻转 15 正、4 负，后者有 3 个同样增大净距。两例首选路径被规划器拒绝，已核实实际执行者。见 `analysis/proximity/curve_area` 和 `logs/proximity-{report,code}.txt`。4.17.6 至 4.17.8 含交叉表、首步图，19:05:39 导出检查通过。
- 19:02:13 固定 13 组并排回放和 443 个真实深度帧。初版空分层在序号选择时报错，改为按非空分层分别取第一条，保留完整分母和零计数组。19:04:33 `manifests/film-input.lock`，`screen/produce.py --release` 按片断点编码。见 `logs/film-encode.txt`。
- 19:05:52 停止试验首批验证 3456 回合完成，正在运行无通道保证的 9216 回合。19:09:44 主入口试验 57600 回合完成，等待汇总与否决试验。


## 2026-12-27 19:26 UTC　凸孔和截面选向

- 19:17:46 完成 `screen/chapter.py` 的 443 次测量、状态和运动前后核对，影片时间轴 4053 帧。初次直接比较时发现全量回放增加圆弧与绳坐标，改为逐字段核对归档的全部状态和指令。`film/index.html` 可按观测跳转、查看原始分片和打开同步三维。完整回放库和影片继续生成。19:23:56 编码及支持量复查进程外部结束后已按已提交片恢复。
- 19:22:28 HG02 独立结果 320 母场景共 57600 次。凸孔分母每法 1920，Cycle 抵达 1896，Even 1904，Rim 1853，R2 1060。预定三项仅对 R2 达门槛。非凸柱中 Cycle 64 次风险。19:22:31 `curve_hull_veto` 运行。19:23:01 首两母场景 72 项独立支持核对通过，55296 个像素见证，最大差 8.53×10⁻¹⁴。`logs/{hgpost,hgguard,hull-next}.txt` 继续核对换视、复位和实际运动。
- 19:20:19 SEC01 完成 28800 次。19:22:46 `manifests/section-grid-plan.lock`，在调参结果基础上登记全档补充，19:23:48 `manifests/section-grid.lock` 的摘要 `b391749c09e937eb739c22dd0baa55cae28baa00c7033684d085ea210ba6091e`，19:24:01 补跑 24000 次，`audit/section_grid.py run 2`。19:25:33 原比较两项通过。R2 与 Plane、Flow 抵达 2254、1561、1377，风险 14、11、21。R2 对 Plane 同时风险界 1.304 个百分点，未达加严界。19:25:44 独立重复核算启动，`logs/synthp-runs.txt`。
- 19:26:14 新增 `manifests/support-add-plan.lock`，分离一板到三板的几何本身和拍摄轨迹效应。已看到的结果仅作提出机制的依据，详见 `docs/增加孔板与截面证据.md`。


## 2026-12-27 19:45 UTC　整臂核对与干预分解

- 19:30:35 完成 HG02 验证 3024 回合 27216 个探视步骤的支持方向重算，19:31:07 完成复位重算。测试继续逐例复核 `logs/hgpost.txt`。19:43:40 完成 57600 条独立测试的整臂复核，共 984984 段，19:45:15 完成验证 63519 段，均无未决。`analysis/arc_guard/curve_hull_test` 和 `curve_hull_val`。否决试验 `curve_hull_veto` 1269/5760，须等闭环全数完毕再核对该批。
- 19:32:26 和 19:33:01 分别通过 `audit/paired_support` 小样检查和十种固定路径的暴力核对。19:33:03 固定 `manifests/support-add.lock`，SHA-256 为 `09f4e42dba6e5990b0926877997777a33cdc65976ee4ae243be3508a93e12016`。19:45:10 已交叉重算 57/320 个母场景。`logs/support-add.txt`。
- 19:31:55 已核对 19200 次截面选向诊断，原始策略、逐场景表和图已入长稿 4.14.15–17、4.15.17–20。精简版已加入同库、截面和连续弧单次选向。精简稿首次整本校验时源文件在构建过程中有文字修订，`logs/print-brief7.txt` 的输入摘要校验检出，按定稿重新导出。
- 完成 FOV01 十法四组的表格接口与光线布置图。`logs/figures-crop2.txt`。`logs/film-encode.txt` 编至 09 片，旧的回放库合并中断已从已验分片续跑，`logs/gallery-pending.txt`。本层 `data` 约 16 GiB，磁盘可用 1.6 TiB。


## 2026-12-27 20:00 UTC　盲口、测点与复核进度

- 19:49:23 和 19:49:39 完成凸孔开发与勘误分区 6912 和 432 回合整臂核对，无未决。顺序脚本尝试核对 `curve_hull_veto` 时发现该批尚未生成 `index.json`，已停止这一项，待闭环全数落盘后单独续接。该批 19:59:43 进度 2088/5760。19:54:49 截面导航 `curve_plane` 28800 条加 2400 条见证检查，共 477264 段，0 未决，最大臂尖偏差 1.99×10⁻¹³ mm。
- 已检查 XFR01 320 母场景 3200 个世界。八个主条件共 2560 个，轴向直进受阻 2465 个。FOV、XFR、MRY 的方法与图表源已加入 4.21–4.23。预排版的数学字形与分段函数已分别改为原生字体和指示函数，`logs/print-crop2.txt`、`logs/print-xfr1.txt`、`logs/print-mem2.txt` 共七页通过。
- 19:51:20 点云代表点交叉分析登记 `manifests/memory-points-plan.lock`，SHA-256 为 `db72d8104459c6b7c0e78f1e29ba8981b4c153bf9acea284b94e47e90250c795`。19:57 构建 `audit/sources/resolve`，初次未通过为 `select.hpp` 指向了一层冗余的归档目录，已按原构建参数依次引用各独立封存目录。`logs/source-compile2.txt` 与 `logs/source-pilot.txt`。试验不接收隐藏的通行轨迹。必须等 `manifests/retain-done.lock` 后再汇总全部分歧。
- 部分会话外部终止，19:47、19:48、19:51 先后按已有摘要续跑回放库和计算，`logs/replay-all.txt` 19:57:16 独立复算比较批 79760/108800。影片 19:58:25 完成片段 11，正在处理 12。工作目录内重算的图表保留原始来源。


## 2026-12-27 20:18 UTC　停止余量、影像及本地回放

- 20:00:17 为 YLD01 第二个验证批 9216 回合的结束时间，20:03:11 已生成两组验证的逐对差异。`data/corridor_checks/curve_direct_val` 独立证据复查在 956 条处暂未新增，正用同一锁定源单独核查下一条。验证汇总锁前不读取新测试结果。
- 20:03:49 测点归属核查程序锁 `manifests/memory-points.lock` 摘要 `8b1d8fede6271e6873a4bcfa00312082c382e66f4b43a0e0098c643a85d2bb97`。试跑 73 段，9 个首次动作分歧，评分复核最大误差 7.11×10⁻¹⁵。等待 MRY01 全量闭环及其核查。
- 20:05:48 登记曲率余量复核。20:12:16 `manifests/slack.lock` 摘要 `f1a6c9ada061bd7f063c364c5be39819453ab98119cb38fe616bb2453af512fb`。20:16:26 和 20:16:47 核查两组验证 473 和 16 个 Line 首停状态。直管加预算只多证 1 个，原始回波复算仍有 289 个不可能用当前界覆盖的见证。孔板套管相应为 0 和 15。`logs/slack-val.txt`。该计算从首停前缀独立重建，不取代上述整批证据核查。
- 20:10:49 导出 `film/蛇形臂主动选向_双方法回放.mp4` 共 4053 帧，SHA-256 为 `567f72b4f3a42118af3c8bbc4eaac765c66318ae62e1343e18c189f9487c6d1e`。20:12:41 完成 13 组观测帧。已更正直接跳到其他片段时短暂显示案例 1 海报的问题。20:16 本机 Firefox 检查第 7、12 组桌面、窄屏展示，`figures/film.png` 和 `figures/film-mobile.png`。逐帧视频校验和配对交互场景仍在执行，回放库中断后按摘要续接。


## 2026-12-27 20:29 UTC　加密方法冻结后检验

- `logs/verifyprofile.txt`、`logs/cert-revisit.txt` 表明上次第 957 份复核耗时异常集中在离线的近邻索引。复核成功，最大测点误差 5.73×10⁻¹⁴ mm。20:22:27 完成未筛选直管 1023 条正证书核查，14426112 个回波。20:24:48 整臂核查完毕，9216 轨迹和 118620 条边，0 未决。保留 Dense，`analysis/corridor/ranking.csv` 对两组提供了固定判定过程。`logs/print-yld1.txt` 检查正文前五页。
- 20:28:15 复算 2400 条见证，20:28:42 核对 6400 个无筛选直管几何，与既有 108397 个几何无重复。20:28:43 锁定 YLD01 独立批 `manifests/corridor-held.lock`，摘要 `be025ec6f314c501131d6a4c045f0bef15534d9bf2d5723fb022330149e1e94d`。20:28:44 开始首批 33600 个回合。`logs/corridor-runs.txt`。
- 20:23:40 `logs/film-decoded.txt` 总片与 15 片段的 4053 帧、章节和时间戳核对通过。20:19:24 `logs/dash-ready.txt` 研究主页阶段版收录 24 个已出表批次。回放库和后续批次暂未完结。
- DPT01 20:21:29 独立预登记。正编译。`logs/duet-stat.txt` 先用已有验证组核对差异方向、20 个证明和分母。首次绘制 `point_slack` 时整字典断言未过。全量重放多出 arc、cable、line 三个状态字段，调整为原有字段全部逐一一致并调用现有 `subset` 比较整条轨迹，计时字段单列。新证明程序在正式启用前采用相同办法。


## 2026-12-27 20:42 UTC　DPT01 冻结，连续弧两张主表重建

- 20:32:21、20:33:46 重接系统终止的计算会话。未改控制器或实验条件。20:32:22 恢复 YLD01 的批跑时调整为 4 个工作进程。各项并发墙钟时间保留，另有专门交错计时。重编 DPT01 校验程序在中断后仅重做不完整目标。`logs/duet-build.txt`、`logs/duet-check.txt`，20:38:08 完成 802 组等深与异深数值比较、19248 条积分生成的曲线、10 个正反例、140 个调试回合、100 对旧程序与 7 项隐藏交换。`logs/duet-flow.txt` 另用已经看过的直管验证几何测试全流程，336 回合、288 个前缀、29 项证明和 4238 条执行边，储存在 `review/duet`，不计入正式样本。
- 20:38:47 DPT01 冻结 `manifests/duet.lock`，摘要 `34ac5af56456f5687205ed1fea7700fd6720e83c7e7a57dc4b701b9ae8f3ecae`。20:40:59 首组 2400 个新几何与 114797 个既有几何不同。等待见证与无筛选直管核查。入口为 `/usr/bin/python3 -u duet/launch.py run 3`，见 `logs/duet-runs.txt`。
- 20:39:19、20:40:28、20:41:00 `logs/replay-curve.txt` 连续弧外推独立复算完成，随后两批各 55200、47104 条重建记录核对成功。增加 `audit/transfer_pairs.py` 复算外推组所有 110 个配对的 46 个字段，20:42:20 `logs/transfer-pairs.txt` 通过。首轮脚本只对外推汇总表、主比较表和每条轨迹核对，此次补齐外推描述性差异，原重放记录和选版未改。现已接入 `./research.sh curve-tables` 及 `curve-reproduce`。
- 三维回放更正非行程类停止说明。增加平均斜率盘、点击方向格查看实测点与上界。20:40:00 `tests/slope_view.py` 读 336 调试回合中的一例，Firefox 影像临时保存在 `figures/slope-{test,dense}.png`。论文 4.24 前三页和 4.25 前七页已核排。点图 `figures/point_slack.png` 以 `plain_2320000` 的变体 8 对应 3072 条首帧测线。


## 2026-12-27 20:56 UTC　加板交叉实算与开发反例核对

- 20:43:04 完成增加两块孔板的 4 800 对事后交叉重算。`analysis/support_add` 保留 9 600 条探视序列、两套几何共 19 200 组判据和逐测线核对。全部 265 420 800 对像素均有效。路径固定时两种计算都没有一例因加板从无证变为有证。68 mm 下 Hull 的轨迹项为 +145.5 次，环境项为 −15.5 次，实际抵达 143→268。`figures/support_swap.png` 和正文 4.15.22–23 已核排。
- 20:52:15 在 DPT01 调试记录里核实唯一两点联合证明。`plain_2320044` 的变体 4，第 10 个零基决策，34 叶格中 4 格需要共同弯曲约束。`scripts/duet_example.py` 关联实际分片、权重、深度、方格和上界。`analysis/duet/example.csv`、`figures/two_supports.svg`，正文 4.26.1–5 已核排。测试分区正在运行。
- 20:53:27 跨批独立复算完成 `curve_plane` 的 9 600 个公共方法回合，元数据无差异。`./research.sh audit` 首轮核过 229 份输入锁和 42 个归档、62 份场景集、11 441 个母场景、114 701 个互异几何条件及 1 278 项配对，正在继续逐回合校验。后续结果齐全后再总核。

## 2026-12-27 21:21 UTC　回位、近端分辨率和不预告入口的研究

- 21:01:19 以 `manifests/relay-plan.lock` 冻结 RLY01 混合任务假设和分区，摘要 `b2c01e4d9debf4090d5ad8af2de14a33171f335e0267b736c74dded4df23f2d4`。`relay` 仅用五个类别共 15 母的调试组。21:06:14 完成 120 例见证复核，21:07:55 完成八探视点的全部 256 个子集。21:13:54 完成 310 次试算和 476 160 个像素的交叉检查。检查器最初误读保存的扁平向量，修复后重跑，日志保留。正在用每族首母演练完整统计与分片恢复。
- 21:06:28 完成 HG02 反查回波的 2 880 对。`logs/hgguard.txt` 独立复核 122 594 条边。21:07:44 完成 43 200 次判决、365 760 次观察与 28 800 对配对分析。21:15:26 完成同组回位重算。先前成表时发现正判数减回位损失不足以解释 Hull，已从原始指令确认另有一例在送进 24 mm 后未通过已测点间隙检查。已在正文 4.15.21 分列。原始算法和汇总不变。
- 21:07:03 完成 RET01 独立测试 42 240 回合，21:11:41 验证全部 28 160 对动作横向位置与朝向匹配，21:12:27 完成 5 项主要比较，`logs/retreat-runs.txt`。正在逐杆分解遮挡、测线和视场，独立复核运动路径。
- 首轮未完备交付预检在 21:13:18 通过 `curve_room` 后被外部中断。留存 `logs/release-now.txt`。待批次表完整后再总审。探视试跑的中断采用原参数与分片续接。


## 2026-12-27 21:27 UTC　RLY01 冻结与两个启动修复

- 21:23:25 完成长缝外推组 `curve_slots` 全 26 400 回合，21:26:11 配对推断完成。21:25:22 完成 `curve_fov` 全 76 800 回合，待后处理。RET01 正文至 4.16.9 已核排。
- 21:25:07 混合条件五母全部 640 调试回合、320 对前缀、40 次中心移交、172 800 次支持值、11 743 条运动边自检通过。21:25:21 冻结 RLY01，程序归档摘要 `b2f0c458b0d36f7f75e4a50dd62018fa52f160898869fe2cae19da7a6df26465`，输入锁 `bca8539cf05aa8fed3a51244de2de6d9c8c1375b1744648589213a005c661617`。
- 原启动文件导入统计模块后，`collect` 指向分片统计函数。首次执行在读入验证字符串时中止，验证几何目录尚未建立。用 `relay/start.py` 指定几何函数、测试统计模块仍指原统计函数，原归档不变。21:26:34 增补 `manifests/relay-start.lock`，21:26:56 生成 960 个验证条件并核对无重合。唯一恢复入口为 `./research.sh relay all 4`。
- `audit/portholes.py` 汇总函数内的 `family` 被后面的循环变量遮蔽。首个母场景尚未载入即退出。21:27 增补 `manifests/portholes-results.lock`，`audit/portholes_results.py` 只把读取函数显式取别名，并在运行前用源代码字符串相等断言及原数值测试核对。两次初始报错均保存在 `history/*-binding.txt`。



## 2026-12-27 21:45 UTC　连续弧外推、裁切与逐帧复核

- 21:30:13 完成 RET01 测试 42 240 条轨迹共 577 044 条边的逐弧复核，21:34:03 完成入口圆杆逐帧可见性复核。详见 `logs/ret-guard.txt` 与 `logs/ret-views.txt`，正文至 4.16.11。
- 21:31:15 完成 FOV01 的预定效应分析。21:42:36 对 1 920 组初始视图的 2 304 000 个中央射线逐条核对相等。`history/fov-actions.txt` 保存第一次无触发对照的计数断言失败，修订核对程序见 `manifests/fov-prefix.lock`。正在重算全部前缀并检查动作。
- 21:38:57 完成 CLR01 外推终态过缝的曲线交点及孔内位置检查，81 936 个平面交点，未决为零。21:39:13 完成所有 1 929 次风险停止的 7 214 幅图像、22 161 408 次有效回波重演。独立点弧距离、全点云及末次测量结果与事件见 `analysis/throat` 和 `data/throat`。日志 `logs/throat-unit.txt`、`logs/throat.txt`，清单 `manifests/throat.lock`。再以记录的相机外参复算两时刻的视场。
- `curve_slots` 的交叉干预在系统中断后由 `audit/proximity/run.py curve_slots` 续跑，已完成的样本按摘要跳过。其他大批继续写入断点。


## 2026-12-27 21:59 UTC　双视点积分与交接验证

- 21:47:16 `audit/throat/refine.py` 对 1929 个风险事件的两个时刻分别复算，共 3858 个投影，前后视场内外分类零变化。停止位置 1929 个下界均为正，检测处有 1871 个上界为负，23 个区间含零，35 个原未认证下界为正。`analysis/throat/projection-summary.csv` 及 `manifests/throat-refine.lock`。
- 21:47:23 全部 FOV01 轨迹匹配复查通过，1948 个不触发条件运动与结果相同，333 个额外构造候选，累计多 10 290 次尝试。由于原统计 `next_same` 的公共参照为 R4，另做 `audit/fov_next.py` 解析屏蔽帧之后 R2 对 Drop、R4 对 Masked 的下一条指令。主检验和分母均不变。
- 21:48:09 冻结 `docs/入口短程扫掠的双视点覆盖.md`，`manifests/sil-plan.lock` 的 SHA-256 为 `d85280309ab1cbd71910cba03eb6679b7cc38c39e023d66547fdcebbb1b9d062`。研究编号 SIL01，算法和新封边几何在 `sil`。编译时局部结构名与基线 Twist 重名，编译前缀日志保留，改为 SilFrame。21:52:29 共 144 个调试几何，通过双重轨迹见证复核。16 个镜头位置、240 有序切换的机械检查和 64 个方向共 8704 项积分回归通过，见 `logs/sil-grid.txt`。21:55:52 通过 26 项精确符号概率及判据边界自检。
- 21:56:08 `curve_relay_val` 完成 5760 回合，按顺序交接的 Serial 819/960、Relay 827/960，两者风险均为零。对比 D1 655、Dual 779，后者风险 160。原始记录匹配及轨迹复核后按登记规则选择。
- 21:59:15 SIL01 已逐一核对六个原有对照的 48 个整回合、98 304 条射线和 22 项隐变量干预，仍在检验全套 528 个调试回合。尚未运行 SIL01 开发、验证或留出。

- 22:20 UTC　F01 全轨迹复算完成，比较批 108800 回合、确认批 102400 回合全部一致。22:12:59 完成 NUL01 与 RIG01 全光线重投影，859619 个不同候选零偏差。FOV01 的 76800 个闭环及原指令对齐完成。复核在 `port_2100142` 检出两处不一致，详见决策日志，现用修订的独立几何工具复核 78720 条轨迹。
- 22:20 UTC　RLY01 验证选择 Serial，819/960 抵达，无风险停止。Relay 多抵达 8 次，未达替换门槛。已锁定测试、直道及孤立柱组。CLR01 26400 个回合已对 400441 段复核。额外进行净距复算、在加密世界重放原路径和噪声流对齐。SIL01 已通过调试、存档，开发结束，正在按预定规则验证。SWP01 于 22:15 UTC 完成事前登记，`manifests/swing-plan.lock` 摘要为 29f84759c3d4fd64332c18cf67d124c2b5d77ecc8229d8a5124b234ab3890caf，开始实现。


## 2026-12-28　UTC

- 00:19 前，LIP02 的 56000 回合、JCT01 测试 72960 回合、ECO01 无运动限额 76800 回合、SEC01 附加网格 24000 回合、MRY01 的 30720 回合已完成。柱缝外推原首帧余量的 2548 个替换回合全部复核，5 个首选无法对齐均有沿途已测点拒绝记录。同种子重放 2822 次，809 条轨迹与原密集场景不同。
- 01:18:37 YLD01 留出与直管复核完成。01:53:12 SIL01 三组独立试验与弧复核完成，`manifests/sil-complete.lock` 为 1e7c685dffd65275b0012c31de9be7659b66b01322e058313b339c0ef69d7e6f。选定 Vertical，长缝与杆对 2309/2400 抵达，风险 13。Dual 为 2139 和 183，R4 为 2178 和 2。命令外壳结束异常见决策日志，02:09:33 单独复查全部阶段锁通过。
- 02:09:34 SWP01 冻结版本 870680b61c9965b5dc48b1fab3e1e3143f3e9cd86d8d3919f920ee9abca35c5e。先经 184 个调试世界、65536 次误差界抽查、1007136 次截面抽查、1012 个闭环、256 个旧版回放、182 对不可见干预。已启动 `./research.sh swing all 6`，从开发阶段开始。此前仅依据 RLY01 验证和 SIL01 开发结果制定规则，SIL01 入选方法从选择锁读取，测试结果不参与选版。
- 02:09:51 从已验证的分片续算被中止的 DPT01、XFR01、DSP01、FOV01 复核和同库池重放。并行追加 SIL01 补障碍干预、YLD01 支撑核对和 MRY01 原始点复查。02:10:04 JCT01 的 62 项保位接触或停止完成匹配复核。
- 02:11 TRN01 测试共 76800 回合已跑完。附加的时间余量核对误读了在第一段中止的中点过渡，正通过原版全候选重放取回目标端点。原数据与原检查保留。


## 2026-12-28　阶段检查，UTC 04:52 起

- 当前入口为 [阶段结论](stage/阶段结论.md)、[一页摘要](stage/主动选向阶段结果.pdf) 和 [断点及下一步](stage/续研清单.md)。本次以仿真中的初步有效性为主。旧版 36 mm 研究保持归档。
- 02:12:23 已获得 RLY01 全部阶段收据。02:13:01 前重验 SIL01 和 RLY01 到正常退出，见 `logs/completed-entry.txt`。两组各自的独立结果只适用于指定场景分布。SIL01 的 2400 个条件中，Vertical 抵达 2309 次、风险 13 次，Dual 为 2139、183。RLY01 的 4800 个条件中，Serial 抵达 4032 次、风险 3 次，Dual 为 3809、878。旋转套管单独计数为 427 对 955，需优先解决。
- 04:53:03 重新检查中断时三个未完批次。6502 个分片共 70406 个回合的配置、世界和摘要一致。04:55:23 从原始轨迹核回 71616 个关键回合的终止状态并对照主表，通过。见 `logs/check-stage-open.txt`、`logs/check-stage.txt`。核验期间未修改原始回合。
- 04:57:03 SWP01 开发批在 2432/4480 处恢复，补跑 2048 回合。十法每法 448 条件和另外 128 条见证轨迹完成弧复核，100323 段均无未决项。`manifests/swing-dev-done.lock` 摘要 34a592bc8181bc4aafe962a62be9fcd1876b1c9fbcb8d5e08e57604c8d8d98ba。Fan 425/448，Serial 356/448，Bend 425/448，均未见风险停止。这里只能描述开发表现。
- 04:57:27 阶段核查 `./stage/recover.sh check` 通过。DSP01 测试 35964/57600，XFR01 32010/35200，两批仍暂停。SWP01 尚未启动验证或独立测试。追加复核与论文整合详见续研清单，不将未验证结果记为完成。

- 04:59:38 TRN01 已完成 76800 回合的复表和配对推断，`manifests/transit-test-done.lock` 摘要 23968cbfb792d2ed398a617bead1e99c9c359689945d3409181fea9f61c5bd07。12700 条有预算保护并发出转向命令的记录核对通过。`logs/transit-final.txt` 包含中途终止后从缓存恢复的记录。追加连续弧独立检查、MRY01 重合记录比对另列为待完成。
