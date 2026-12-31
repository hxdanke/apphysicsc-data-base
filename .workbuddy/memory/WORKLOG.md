# 工作日志（完整合并版）

> 本文件合并了本项目的全部工作记录，按时间顺序排列：
> 第一部分为 git 历史总览（2026-10-08 ~ 2026-12-24，含全部 63 个提交，标注本会话/AI 所作），
> 第二部分为本会话详细工作日志（2026-12-10），第三部分为 2026-12-25 的 PDF 图表居中修复与记录合并说明。
> 当前 AP1 题库共 **1266 题**：`Topic Questions` 360（40 节 × 9）、`Practice Questions` 906；按题型 mcq 1116 / frq 150。

## 第一部分：git 历史总览（按时间顺序，2026-10-08 ~ 2026-12-24）

> 补录日期：2026-12-25。通过 `git log` 逐条核对 63 个提交。
> 归属判定：本会话（AI）所做的提交为 `01a32b5`、`61794eb`、`6f8f428`（均 2026-12-10，详见第二部分）；
> 以下 **60 个**提交作者为 `hxdanke`（另有 1 个 `WorkBuddy`），均为「不是由我进行」的更新。
> 时间顺序为提交时间升序（最早 → 最近）。当前 AP1 题库共 **1266 题**：`Topic Questions` 360（40 节 × 9）、
> `Practice Questions` 906；按题型 mcq 1116 / frq 150；按单元 U1 81 / U2 343 / U3 192 / U4 183 / U5 112 / U6 90 / U7 99 / U8 166。

### 2026-10-08 — 项目初始化
- `1bfdfb5` (16:28) **v0.1: AP Physics C Mechanics LaTeX question bank**（290 files, 66855 insertions）
  建立整个项目骨架：FastAPI 后端（`server/`：bank/extract/ingest/latex/main/ai）、原生 ES module SPA（`web/`，本地 vendor KaTeX 无构建步骤）、
  离线 PDF 抽取与 seed（`scripts/seed_from_pdf.py`）、JSON 题库 + SQLite 应用状态。初始 `data/bank.json` 369 题（apc-mech，U1–U7 全 mcq）。

### 2026-10-09 — 排版与推送
- `95d5c6d` (10:43) 修 LaTeX graphics path、合并相邻行内数学、跳过空白图（`server/extract.py`、`latex.py`、`web/js/render.js`）
- `5a9ac3b` (11:19) 为代理网络增加 REST fallback pusher（`scripts/push_to_github_api.py`）
- `9ac547b` (16:24) 浏览器端渲染公式、对齐印刷版式（`scripts/normalize_bank.py`、`texfix.py`、`server/extract.py`、`latex.py`、`render.js`；1923 insertions）

### 2026-10-10 — 公式排版、编辑器、全库图形/表格重建
- `5c2d148` (08:42) 公式改用 Times New Roman、把卷面剥离回纯题目（`seed_from_pdf.py`、`texfix.py`、`latex.py`、`app.css`、`compose.js`）
- `d141a4a` (12:36) 页面错标上标时正确折叠脚本与正文（新增 6 个审计脚本 + `extract.py`）
- `43f3dde` (13:29) 新增 LaTeX 编辑器：整题弹窗 + 点击公式编辑浮层（`server/latex.py`、`main.py`、`web/js/edit.js` 等；732 insertions）
- `6f02fb9` (13:54) **[WorkBuddy]** 修 LaTeX 编辑器可见性与校验缺口（`server/main.py`、`web/js/edit.js`）
- `33fd9af` (15:29) 全库图形摆放修复 + 重建表格式选项（477 files, 8618 insertions；`apply_tables.py`、`detect_tables.py`、`plan_figures.py`、`rebuild_figures.py`、`verify_fullbank.py`、`latex.py`）
- `3c07e5a` (15:49) 修题目预览与隐式乘法间距（`fix_unit_spaces.py`、`extract.py`、`browse.js`）

### 2026-10-12 — 选项表格样式
- `6514ea4` (08:48) 标点不落行首、匹配原书表格风格（`check_tables.py`、`latex.py`）
- `dc92adf` (12:06) 选项表头横线延伸到标签列（`check_tables.py`、`latex.py`）

### 2026-10-14 — 账号与试卷
- `83eec56` (15:44) 新增账号、保存试卷、试卷共享（21 files, 4319 insertions；`server/appapi.py`、`appdb.py`、`auth.py`、`papers.py`、`main.py`、`web/js/papers.js`、`session.js`、`users.js`）

### 2026-10-15 — 多课程、回收站、手写题
- `26c4027` (08:39) 新增三门课程（apc-em / ap1 / ap2）、回收站（30 天惰性过期）、手写题块（30 files, 3737 insertions；`init_courses.py`、`server/courses.py`、`blocks.py`、`recycle.py`、`ingest.py`；前端 `author.js`、`courses.js`、`recycle.js`）
- `b9bce3e` (09:20) 修课程切换菜单不关闭（`web/js/courses.js`）
- `44ea46e` (09:48) 整题 LaTeX 编辑器实时预览（`server/main.py`、`web/js/edit.js`）
- `647a2e7` (09:51) 修题库 UI 的两处题目编辑

### 2026-10-16 — 标签系统
- `d7b72a8` (15:41) 为每道题加入标签能力（`scripts/tag_all.py`、`server/bank.py`、`main.py`、`web/js/tags.js`）
- `07f1164` (15:41) 给所有 AP Physics C: Mechanics 题目打上 "Topic Questions" 标签（`data/bank.json`）

### 2026-10-20 — 对照原 PDF 修复
- `f90e227` (13:36) 对照源 PDF 核对并修复题库（`scripts/assign_topics.py`；998 insertions）

### 2026-10-21 — 审核标记与题干表
- `4933066` (08:30) 移除 source-file 标签、批量标记待审核（13 files；`drop_source_and_flag.py`、`server/bank.py`、`ingest.py`、`main.py`；即 `needs_review` 大量置位的来源）
- `a149211` (09:27) 把题干数据表按表格打印（`server/latex.py`；248 insertions）

### 2026-10-22 — 预览、文本/数学归一、顶栏
- `af28fd9` (18:43) 预览中显示题干表、图片居中（`server/latex.py`、`web/css/app.css`、`browse.js`、`edit.js`、`render.js`）
- `1427709` (19:57) 把正文标点移出数学模式（`scripts/fix_math_punctuation.py`）
- `5e490f8` (20:17) 把题号标签移出数学模式（`scripts/fix_item_labels.py`）
- `fb25e32` (20:42) 清除顶栏两个徽章（`app.css`、`index.html`、`app.js`）
- `aa2c792` (21:02) 纯数量排正文而非数学模式（`scripts/fix_plain_quantities.py`；450 insertions；项目有测试强制此规则）

### 2026-10-23
- `dd879cb` (08:16) 独立单位也排正文（`scripts/fix_plain_quantities.py`）

### 2026-11-06 — 物理量斜体与快照归档
- `38eaca8` (15:46) 把被排正体的物理量改为斜体（`scripts/fix_roman_variables.py`）
- `89ec2bb` (16:47) 归档 data/ 快照并恢复缺失模块 `server/fractions.py`（563 files, 114371 insertions）

### 2026-12-09 — 班级服务、分享权限、入库入口收紧
- `770a7dd` (10:09) 把题库服务从 localhost 扩展到班级可访问（6 files, 528 insertions）
- `abba75b` (10:11) 按可导入能力而非名字选择解释器（`serve.py` 等 2 files）
- `efd0036` (11:18) 通过输入用户名共享试卷、关闭员工目录（`server/appapi.py`、`appdb.py`、`papers.py`、`web/js/papers.js`）
- `3b5283d` (11:21) 禁止教师把小组变成广播（`server/appapi.py`、`papers.py`、`web/js/papers.js`）
- `473dad2` (11:27) 启动时自动打开页面而非打印地址
- `4abd7ae` (11:29) "change" — 23 个一次性抽取/图形重建诊断脚本（1607 insertions）
- `53c60a9` (15:24) 关闭绕过鉴权的第二条入库入口（`scripts/texfix.py`、`server/ai.py`、`extract.py`、`ingest.py`、`main.py`、`web/js/import.js`）

### 2026-12-10 — 账号归属与交接（本会话另有 3 个提交见第二部分）
- `def0610` (10:04) 为安装建立 owner、归档与交接方式（21 files, 2504 insertions；`server/accounts.py`、`auth.py`、`appdb.py`、`web/js/session.js`、`users.js`）
- `01a32b5` (13:36) **【本会话/AI】** Track the TeX engine, and stop calling a missing tool a LaTeX error（3 files；装回 tectonic.exe、`tools/README.md`、`.gitignore`；`compile_pdf` 增加 `reason`）
- `61794eb` (20:03) **【本会话/AI】** question bank update（453 files, 16771 insertions；1.1–3.5 TQ 导入、目录树校正、图片查看器、fit_figures、import_topic_questions 等）
- `6f8f428` (21:10) **【本会话/AI】** Import AP Physics 1 unit 4 and unit 5 topic questions（176 files, 5037 insertions；TQ 4.1–4.4、5.1–5.3）

### 2026-12-11 — AP1 Topic Questions 补齐 + MCQ Practice 开始
- `d38a13f` (08:24) 导入 AP1 TQ 5.4–5.6（含图；79 files, 2117 insertions）
- `c277198` (10:14) 导入 AP1 TQ 6.1–6.3（含图；76 files, 2169 insertions）
- `aedf88b` (11:34) 导入 AP1 TQ 7.1–7.4（含图；44 files, 2564 insertions）
- `12fffa9` (12:24) 导入 AP1 TQ 8.1–8.4（含图；92 files, 2768 insertions）——至此 Topic Questions 达 360 题（40 节 × 9）
- `53acf6d` (13:12) 导入 AP1 Practice Questions 1.1–1.5（97 files, 2327 insertions；`scripts/import_topic_questions.py`；引入 `Practice Questions` 标签）
- `2a64ff3` (14:32) 导入 AP1 Unit 2 MCQ Practice 2.1–2.4（353 files, 5634 insertions）
- `2db0266` (15:22) 导入 AP1 Unit 2 MCQ Practice 2.5–2.9（477 files, 12430 insertions）
- `0ac8d0d` (16:07) 导入 AP1 Unit 3 MCQ Practice 3.1–3.5（119 题；402 files, 9634 insertions）

### 2026-12-14 — AP1 Unit 4–8 MCQ Practice
- `3b03c4f` (08:54) 导入 AP1 Unit 4 MCQ Practice 4.1–4.4（118 题；311 files, 9624 insertions）
- `6160936` (09:29) 导入 AP1 Unit 5 MCQ Practice 5.1–5.6（52 题；241 files, 4312 insertions）
- `a182ecf` (12:49) 导入 AP1 Unit 6 MCQ Practice 6.1–6.4、6.6（55 题）；修纯数量中间点（`scripts/fix_plain_quantities.py`；184 files, 4508 insertions）
- `a50b92a` (13:20) 导入 AP1 Unit 7 MCQ Practice 7.1–7.4（47 题）；让数学字体提供可缩放括号（`server/latex.py`；147 files, 3796 insertions）
- `98cdc27` (14:13) 导入 AP1 Unit 8 MCQ Practice 8.1–8.4（111 题）；拆过长的压强解答（306 files, 8728 insertions）

### 2026-12-16 — 绑定题组与 FRQ 分段渲染、审核修复
- `be9f683` (15:41) 渲染绑定题组（共享题干）与 FRQ 各小问；修 Unit 5–6 审核问题（15 files, 671 insertions；`scripts/fit_figures.py`、`import_topic_questions.py`、`server/latex.py`、`web/js/browse.js`、`compose.js`、`render.js`）
- `600de06` (16:02) 修 Unit 7–8 审核问题：缺失数据/选项表、共享图、绑定对 8.4 PQ36–37（4 files, 77 insertions）

### 2026-12-17 — 单元级 practice topic 与 FRQ Practice 全量导入、重排版
- `cfc01f2` (08:22) 给 AP1 目录树加单元级 practice topic `x.0`（1 file, 32 insertions）
- `b5df1aa` (08:37) 导入 AP1 Unit 1 FRQ Practice（7 道 FRQ）；把每个 FRQ 小问设为独立段落（54 files, 905 insertions；`server/latex.py`）
- `e4aa62f` (09:10) 导入 AP1 Unit 2–4 FRQ Practice（91 题；610 files, 12586 insertions）
- `2cc04ef` (12:38) 导入 AP1 Unit 5–8 FRQ Practice（51 题；410 files, 7382 insertions）
- `f9c5422` (12:47) 恢复 U2 Q19b 与 U4 Q20 的纯矢量图（6 files）
- `f6f68cf` (14:29) 重排所有 FRQ Practice 单元：印刷顺序、原书标签样式、LaTeX 表格（36 files, 3062 insertions / 1300 deletions；`scripts/import_topic_questions.py`、`server/latex.py`、`web/js/render.js`）

### 2026-12-24 — FRQ PDF 编号列对齐
- `33a5d03` (13:41) 对齐 FRQ PDF 编号列与续行文本（3 files, 105 insertions；`server/latex.py`、`data/imports/ap1-u3p-3.0.json`）

---

### 阶段脉络（便于检索）
1. **2026-10-08 ~ 10-23**：从零搭建到排版定型 — 引擎/抽取/LaTeX 导出、浏览器 KaTeX、LaTeX 编辑器、账号与试卷共享、四课程隔离与回收站、标签体系、纯量/标点/斜体的文本-数学归一、全库图形与表格重建。
2. **2026-11-06**：物理量斜体、data/ 快照归档、恢复 `fractions.py`。
3. **2026-12-09 ~ 12-10**：班级服务与分享权限收紧、按能力选解释器、归属与交接机制。
4. **2026-12-11 ~ 12-17**：AP1 题库大扩充 — 先补齐 Topic Questions 至 360 题，再导入 MCQ Practice（906 题中大部分）与 FRQ Practice（150 题），并新增 `x.0` 单元级 practice topic、绑定题组与 FRQ 分段渲染、FRQ 排版重做。
5. **2026-12-24**：FRQ PDF 编号列与续行对齐微调。

## 第二部分：本会话详细工作日志（2026-12-10，AI 所作）

### 接手项目：通读 AP Physics 题库（apphysicsc-data-base）

- 任务性质：只做理解，不改代码。用户要求先摸清“之前做了什么 + 程序完整工作原理”。
- 结论要点（供后续开发参考）：
  - 技术栈：FastAPI 单体（server/）+ 原生 ES module SPA（web/，KaTeX 本地 vendor，无构建步骤）+ JSON 题库 + SQLite 应用状态。
  - 双轨数据：内容在 `data/bank.json`（apc-mech）与 `data/banks/<course>/bank.json`（apc-em / ap1 / ap2）；状态在 `data/app.sqlite`（账号、草稿、发布、通知、活动日志、生成文件归属）。题库写入用 JSON + 原子 replace，进程内 `threading.Lock`，因此必须单 worker。
  - 课程隔离：所有接口带 `course` 参数，`server/courses.py` 是唯一课程注册表；默认 apc-mech 沿用旧路径。
  - 鉴权：`server/auth.py` + `server/appdb.py`，pbkdf2_sha256、会话 token 存 SHA-256 摘要、角色 owner/admin/teacher，API 由 `main.py` 的中间件统一拦截（PUBLIC_API_PATHS 除外）。
  - 导出：`server/latex.py` 生成 standalone .tex，`tex_safe` 修抽取伪影；A4 + Times New Roman 11pt + 无页眉页脚无编号标题；`compile_pdf` 依次探测 tectonic/xelatex/lualatex/pdflatex。
  - 题目编辑：stem 用 blocks（text/image）作为源，`server/blocks.py` 派生 LaTeX；图片上传按内容 hash 命名并加课程前缀，存 `data/media/`。
  - 回收站：`server/recycle.py`，每课程 recycled.json，30 天惰性过期。
  - 离线抽取：`server/extract.py`（PyMuPDF）+ `server/fractions.py`（几何重建分式/根式）+ `scripts/texfix.py` + `scripts/seed_from_pdf.py`；另有 ~48 个一次性审计/修复脚本在 scripts/ 下。
- 现有数据实况：`data/bank.json` 369 题（U1–U7，全 mcq），全部带 "Topic Questions" 标签，answer/solution 全空，difficulty 全空，229 题带图，173 题有 additional_topics，3 个 stem_table、21 个 choice_layout=table；needs_review 标记 318 题（远多于 README 所说“少数”，疑似某次审计脚本批量置位）；media 285 个文件。
- 环境状态：仓库是干净 clone（git 干净、无 .venv、无 data/app.sqlite、无 .env）；默认 Python 未安装 fastapi/uvicorn/pymupdf，需先 `pip install -r requirements.txt` 才能 `python serve.py`。
- 其他课程目前只有 1 道样例题（`scripts/init_courses.py` 生成）。

### 导入 AP Physics 1 Unit 1 Topic 1.1（SG_TQ1.1 评分指南）

- 来源 PDF：`D:/OneDrive/WHBC/AP/APP1/Exercises/Topic Questions\SG_TQ1.1-...pdf`（8 页，9 道 MCQ，含答案与解释，3 张插图）。
- 产出：
  - `data/banks/ap1/bank.json` 新增 9 题，id `AP1-U1-1.1-Q1..Q9`，unit 1 / topic 1.1，全部 tag `Topic Questions`，answer+solution 齐全。
  - `data/media/ap1_u1_11_q2.png|q8.png|q9.png`：用 300 DPI 页面渲染 + 结构 JSON 的矢量框裁出（Q2 双时刻滑块、Q8 Figure A/B 速度矢量、Q9 三辆小车 x 轴）。
  - `scripts/import_topic_questions.py`：通用导入器，payload = course/topic/tag + questions[]，id 自动派生，dry-run 默认，`--apply` 写入，`--prune` 清理同 topic 多余题；导入时自动跑 `fix_plain_quantities`（项目有测试强制「纯数量必须排正文」）。
  - `data/imports/ap1-u1-1.1.json`：已复核的题目源数据（后续改错别字改这里再 `--apply`）。
- 修复继承代码 bug：`server/latex.py: demote_extra_scripts` 把「同一公式里第二个带下标的量」误判为重复下标，丢掉 `_`，`v_{0}` 输出成 `v{0}`（打印为 v0）。修复方式：遇到新的 base（字母/数字/左括号）重置 seen_sup/seen_sub。回归验证：EB3 369 题导出中 79 题内容变化，全部是补回 `_`/`^`，无一处丢失；双下标/双上标计数前后均为 0。
- 环境：新建 `.venv`（Python 3.13），PyPI 直连超时 → 用阿里云镜像；pymupdf 装不上（SIGTERM），改用内置 `workbuddy-pdf` CLI 做文本/页面/结构抽取 + Pillow 裁图。
- 测试：`python -m pytest` → 279 passed, 1 failed（`test_a_buildable_question_passes`，因本机无 TeX 引擎，属环境缺失）。
- 待办/注意：Q5 原文 “A student claims that is possible that a < b” 保留原样（原文疑似漏 it）；如需更正在 payload 改后重导。

### 图片查看器（缩放 + 裁切边界）与 Q9 裁切修正

- Q9 底边多切进了下方题干（底边残留一行字的上缘）→ 重新从 300DPI 页面按内容 bbox + 24px pad 重切；Q2/Q8 一并统一留白。
- 新功能：`.qfig` 点击 → 全屏查看器（`web/js/imageview.js`，样式在 `app.css` 末尾 `.iv-*`）。
  - 缩放：滚轮（`zoomAt` 以指针为锚点，指数步进）、触屏双指捏合（Pointer Events + `touch-action:none`）、+/−/Fit、双击 Fit。
  - 平移：空白处拖动；裁切框：拖 8 个把手改边、拖框内整体移动；`Esc` 关闭。
  - Apply 写盘、Whole picture 还原；成功后刷新页面中同路径 `<img>`（`?v=` 去缓存）并派发 `bank:changed`。
- 非破坏式裁切：原图存 `data/media/_source/<name>.png`，状态存同名 `.png.json` 的 `crop`，**每次裁切都相对原图**，所以边界可以往外扩、也可一键还原。**侧车命名必须是 `<文件名含扩展名>.json`**（曾用 `<stem>.json` 导致状态读不到、裁切被重置成全图）。
- 服务端：`server/imaging.py`（Pillow，缺 Pillow 返回 501 不崩）；接口 `GET /api/images/meta`、`GET /api/images/source`、`POST /api/images/crop`、`POST /api/images/crop/reset`；写活动日志。`pillow>=10.0` 已加入 requirements。
- 测试：`tests/test_images_api.py`（10 项）；`tests/conftest.py` 的 `SERVER_MODULES` 必须加 `server.imaging`（模块在导入时缓存 DATA_DIR）。
- 浏览器实测：无头 Edge + CDP（Node 内置 WebSocket）驱动，验证点图打开、滚轮 77%→144%、Fit、拖 s 把手 972→881、Apply 落盘、重开保持、Reset 回全图、双指 69%→151%、Esc 关闭。脚本在 `.workbuddy/tmp/drive.mjs`（临时）。
- pytest：289 passed / 1 failed（仍是缺 TeX 引擎那条）。

### 导入 AP Physics 1 Unit 1 Topic 1.2（SG_TQ1.2）

- 来源：`SG_TQ1.2-...pdf`（7 页，9 题 MCQ，全带答案与解释）。
- 产出：`data/banks/ap1/bank.json` 新增 `AP1-U1-1.2-Q1..Q9`，tag `Topic Questions`，答案/解释齐全；AP1 现共 18 题。
- 插图 2 张（都是页面局部，非独立图片对象）：`ap1_u1_12_q3.png`（加速度-时间图像）、`ap1_u1_12_q6.png`（两车相向示意图）。用结构 JSON 的 image/vector_group bbox 定位 → 300DPI 裁 generous 窗口存 `_source` → 按内容 bbox+24px 收紧，侧车 `<name>.png.json` 记 crop。
- 表格式题干 2 题：Q5（Interval name / Average Speed / Final Position，5 行）、Q7（首列空表头 / Initial Velocity / Final Velocity，3 行），都用 `stem_table` position=before。
- 校验：KaTeX 18 题 123 公式 0 错；生成 .tex 检查表格与 \frac、\vec、\left| 均正常；pytest 289 passed（仍只差 TeX 引擎那条）；无头 Edge 截图确认 Q3/Q5/Q6/Q7 渲染正确。
- 原文瑕疵（保留原样）：Q9 解释 "The displacement in Case is a nonzero value"（漏 "1"）。

### 「LaTeX 编译器莫名其妙报错」排查与修复

- 根因：**TeX 引擎丢了**，不是 LaTeX 语法问题。`.gitignore` 里写着 `tools/`，所以引擎从未进版本库；工作区从 git 重新拷贝后 `tools/` 为空。证据：临时目录 `%TEMP%/qbank-*` 有 368 个（224 个含成功编出的 PDF，时间 09:51–10:03），但 `find_engine()` 现在返回 None。没有引擎时 `compile_pdf` 返回 ok=False + "No TeX engine found"，编辑器把它当"不通过编译"，清空预览并红字报错；单公式弹窗更糟——会把编辑**回退**掉。
- 修复：
  1. 装回引擎：conda-forge 的 tectonic 缺 DLL（0xC0000135），改用官方静态版 `tectonic-0.17.0-x86_64-pc-windows-msvc.zip`（经 ghfast.top 镜像，21MB/25s），放 `tools/tectonic.exe`（51.5MB）。bundle 缓存在 `%LOCALAPPDATA%\TectonicProject`，首次编译会补下载宏包（45s），之后 3.4s。
  2. 版本管理：`.gitignore` 去掉 `tools/`（只 ignore `tools/*.zip|conda|tar.gz`），新增 `tools/README.md`（版本/来源/sha256/更新方式），已 commit `01a32b5`（含 51.5MB 二进制）。
  3. `compile_pdf` 增加 `reason`：no-engine / missing-binary / timeout / compile / ok；`main.engine_unchecked()` 据此把"没跑过"和"跑了但失败"分开。preview/validate 在没引擎时返回 `{ok:true, unavailable:true}`（预览保留、编辑不驳回），export 返回 501 + `unavailable:true` 和明确文案。
  4. `_log_has_errors` 去掉"全日志子串匹配"——TeX 的 Overfull 警告会**回显正文**，会把警告里引用的文字误判成错误（测试复现）。现在只认 `error:` 行和以 `!` 开头的错误行；真正失败由 `ok=False` 兜底。
  5. 前端 edit.js 处理 `unavailable`：整题预览保留并显示中性提示，单公式弹窗不再回退编辑。
- 顺带修正 Q5 的公式：`\left|\Delta\vec{v}_{BC}\right| = ...`（原来漏了左侧绝对值）。已重导 payload 并 `--apply`。
- 验证：pytest **300 passed / 0 failed**（原来因缺引擎失败的那条也过了）；真实编译 1.2 全 9 题为 PDF 并逐页看过；无头 Edge 打开 Q5 的 Edit LaTeX，状态栏空、预览正常、公式带绝对值符号。
- 注意：如果部署到 Linux/无 Windows 的环境，`tools/tectonic.exe` 用不上，需要装对应平台的 tectonic 或 xelatex；此时界面会明确显示"未检查"而不是报错。

### AP Physics 1 目录树按 2024 CED 校正

- 依据：`C:/Users/hxue7/Desktop/ap physics 1 course at a glance.pdf`（College Board 2024, V.1）。
- 结果：8 个单元不变，43 个小节，但分布改为 5/9/5/4/6/6/4/4（原 3/10/5/4/6/5/5/5）。
  - Unit1 补 1.4 Reference Frames、1.5 Vectors and Motion in Two Dimensions；1.1→Scalars and Vectors in One Dimension，1.2→Displacement, Velocity, and Acceleration，1.3→Representing Motion
  - Unit2 删 Resistive Forces，Circular Motion 由 2.10 改为 2.9，2.7→Kinetic and Static Friction
  - Unit5 5.5 全名；Unit6 补 6.6 Motion of Orbiting Satellites，6.3→Angular Momentum and Angular Impulse
  - Unit7 删 Pendulums；Unit8 删 Fluid Dynamics，8.1/8.3/8.4 改名
- 关键约束：**题目一个没动**。1.1 的 9 题、1.2 的 9 题仍在原 id 下，只刷新了题目里缓存的 unit_title/topic_title（18 条）。
- 新增工具 `scripts/apply_taxonomy.py`（默认 dry-run）：比对后把差异分成 added/renamed/**renumbered**/removed；`renumbered` 是这次的关键——按标题识别"换了编号的同一主题"，避免把 2.9 旧主题（Resistive Forces）误报成"改名为 Circular Motion"。有题目挂在被删或被顶替的编号上时拒绝执行（--force 可越过）。
- 新数据 `data/imports/ap1-taxonomy-2024.json` 作为事实来源；`scripts/init_courses.py` 里 AP1 的内置目录也同步更新（否则 --force 会把旧树写回去），样例题改为 1.5 抛体。
- 测试：新增 `tests/test_taxonomy_sync.py`（4 项，锁 classify 语义）；全量 pytest 304 passed。
- 界面核对：无头 Edge 打开侧栏，Unit1 展开为 5 个小节（9/9/0/0/0），Unit6 展开 6.1–6.6，Unit7 为 4 个小节。
- 另外把 `data/*.bak`、`data/banks/*/*.bak` 加进 .gitignore（apply_taxonomy 会在旁边留 .bak）。

### 导入 AP Physics 1 1.3 / 1.4 / 1.5（各 9 题，共 27 题）

- 来源：`SG_TQ1.3`（8 页）、`SG_TQ1.4`（8 页）、`SG_TQ1.5`（11 页），全带答案与解释。
- 结果：AP1 现 45 题，Unit 1 五个小节各 9 题（1.1–1.5）。
- 插图 21 张：1.3 六张（双车对照、p-t 图、双行星 s-t 图、x-t² 图、x-t 曲线、v-t 分段）；1.4 四张（车厢内学生、双试验发射车、卡车与鸭、飞机排气）；1.5 十一张（河流渡船、抛体 p-t 图、四个选项图 A–D、双试验小球、桌面平抛、悬崖、弹珠发射、双轨迹）。
- 裁图经验（这次踩了很多坑）：先用「题干首行」作下边界锚点（在 x 58–90pt 处找第一行墨迹，跳过页眉 y<72），但**页眉 "TQ x.x" 也在该 x 区间**，必须从 y>72 开始扫；图形内部有竖直虚线时内容会一直延伸到题干上方 2pt，不能再按"留白 8pt"切。选项面板（1.5 页 4）先**去绿底再按空白行分段**，阈值要用 <200（浅绿填充在 245 阈值下会被当墨迹，导致找不到间隔）；面板图必须**去掉 "(A)" 字母**，否则与 LaTeX enumerate 的编号重复出现两次。
- 表格型选项：1.4 Q8 用 `choice_layout: table` + `table_headers ["Relative to Vehicle A","Relative to Vehicle C"]`。
- 图片型选项：1.5 Q3 四个选项各是一张图，choice.text 直接写 `\includegraphics[width=0.40\linewidth]{...}`，走 `_choices_latex` 的 has_img 分支（字母在上、图在下），宽度 0.40 刚好四张不溢出。
- 校验：KaTeX 45 题 348 公式 0 错；真编译 1.3–1.5 共 27 题为 14 页 PDF 并逐页看过；pytest 304 passed；无头 Edge 截图确认 1.5 Q3 五个图（题干+4 选项）正常、1.3 Q1 双图正常、1.4 Q8 表格正常。

### 导入 AP Physics 1 2.1 / 2.2 / 2.3 / 2.4（各 9 题，共 36 题）

- 来源：`SG_TQ2.1`（10 页）、`2.2`（10 页）、`2.3`（10 页）、`2.4`（9 页），全带答案与解释。
- 结果：AP1 现 81 题，Unit 1 五节 + Unit 2 四节，各 9 题；全部 tag `Topic Questions`。
- 插图 30 张：2.1 八张（木板+滑块、环与板、两枚钉子、保龄球瓶四虚线、两球相向、两球 2.0m、xy 三物体、轨道两滑块）+ 4 张选项图；2.2 八张（桶/箱、斜面+受力图、斜面小车+受力图、绳挂球、冰球四力、网格受力图、平台+学生受力图、网格三力）+ 8 张选项图；2.3 七张（扶梯、双箱双绳、两滑块+图、链环、箱四力、锤钉、两箱 A/B 点）；2.4 七张（宇航员、提箱人、两力箱、角 θ 箱、纸飞机、秤上箱、三力网格）。
- 表格式题干：2.4 Q5（Horizontal/Vertical + A–D 四行），选项即 A/B/C/D。
- 侧车 `<name>.png.json` 与 `_source/` 原图照旧；选项面板裁切时用「空白行中点」作边界，保证每张图四边都留白，并把绿色高亮（含边框）整片抹白。
- 校验：KaTeX 81 题 454 公式 0 错；真编译 Unit 2 全 36 题为 19 页 PDF 逐页看过；pytest 304 passed。

### 图片尺寸统一规则（用户新要求，适用所有课程与以后导入）

- 规则：**有文字的图**——图内文字字号要与正文（11pt）看起来相当，据此按比例缩放；**无文字的图**——按主要线条粗细，标准 0.75pt，差别不大就不动，明显不是才缩放。
- 新工具 `scripts/fit_figures.py`（默认 dry-run，`--apply` 写入）：
  - 基准 = 原书尺寸：`width = px / 300 / 6.83in`（300dpi 栅格 + A4 减去 0.72in 边距的文字宽度）。
  - 字高测量：连通域（按行 run + 并查集，纯 Python）里筛「小、直立、不填满外框」的团块，取**众数高度**与**p90 高度**；只有 p90 > 众数×1.25 才认为混排了大写/上伸部，否则用众数（避免把坐标轴箭头当字）。团块 < 3 个视为无文字。
  - 判定：文字在 8.5–15.5pt 视为「已合适」不动；否则按 11/size 缩放（限幅 0.6–1.8）。无文字图按 stroke 判定，0.50–1.40pt 不动，否则 0.75/stroke（限幅 0.7–1.6）。
  - **决定只依赖图片本身与基准，不依赖当前宽度**，所以重复运行幂等（已验证第二次 0 变化）。
- 结果：AP1 72 处引用中改 24 处；APC Mechanics 283 处中改 237 处——机械学题库被抽取器写成 `w/612*1.05`，实际比原书小约 16%，这次统一放大到原尺寸。
- 导入脚本已接线：`import_topic_questions.build_entry` 末尾调用 `fit_figures.fit_entry`，新导入的题直接按此规则定宽。

### 顺手修的渲染缺陷

- `_choices_latex` 图片选项的标签与图之间原来只有 `\par\vspace{2pt}`，TeX 会在此分页，出现「(D) 在上页页脚、图在下页页首」。改为 `\par\nobreak\vspace{2pt}`。
- 试过 `\nopagebreak[4]` 与 `\filbreak` 把题干图与题目绑在同页，前者无效、后者把 19 页撑到 22 页，均已撤回；题干图仍可能单独留在页脚（既有行为，未改）。

### 导入 AP Physics 1 2.5 / 2.6 / 2.7 / 2.8 / 2.9（各 9 题，共 45 题）

- 来源：`SG_TQ2.5`（8 页）到 `SG_TQ2.9`（9 页），全带答案与解释；Unit 2 自此 2.1–2.9 九节各 9 题。
- 结果：AP1 题库共 **126 题**（Unit 1 五节 + Unit 2 九节，每节 9 题），全部 `Topic Questions` tag。
- 插图 35 张（2.5 十一、2.6 两、2.7 四、2.8 九、2.9 九），均按 300DPI 裁切 + `_source` 原图 + `<name>.png.json` 侧车；宽度由 `fit_figures` 统一规则定。
- 关键修复：builder 里 2.9 Q1 引用了不存在的 `ap1_u2_29_q1.png`（只有 `q1a-d` 四个选项图）。按结构 JSON 的 image block（214.5,105.75,219×122.25pt）从 300DPI 页面重裁了题干雪橇弧形轨道图，补上 source/侧车/成品；重跑 builder 后五个 payload 各 9 题、图片引用零缺失。
- 校验：5 payload 388 个公式 KaTeX 0 错；导入后全库 126 题 842 公式 0 错；真编译 45 题成 21 页 PDF、逐页联系表看过（公式为渲染后排版、图片齐全、2.9 Q1 雪橇图 + 四个 F_N-v_b 图完整）；pytest **304 passed**；无头浏览器打开 2.5 Q1 / 2.8 Q8 / 2.9 Q1 / 2.9 Q6，图片 4/1/5/1 张全部加载、无 broken、无 katex-error，2.9 Q1 截图确认 126 题、Unit 2 显示 81。
- 环境提醒：`serve.py` 的端口环境变量是 `PORT`，不是 `QB_PORT`（用错会落到默认 8765）。旧的 8799 服务是早前用 `.workbuddy/tmp/testdata` 数据目录起的验证实例，读的是旧快照（81 题），不代表真实题库；真实数据在 `data/banks/ap1/bank.json`。
- 验证用临时会话已删除；新起的 8765 服务与调试浏览器已关闭。

### 导入 AP Physics 1 3.1 / 3.2 / 3.3 / 3.4 / 3.5（各 9 题，共 45 题）

- 来源：`SG_TQ3.1`（8 页）到 `SG_TQ3.5`（8 页），全带答案与解释；Unit 3 现 3.1–3.5 各 9 题。AP1 题库共 **171 题**（Unit1 45 + Unit2 81 + Unit3 45），19 个小节各 9 题，全部 `Topic Questions` tag。
- 插图 30 张：3.1 四张（v-t 图、位置-时间图、三小车、抛球）；3.2 十一张（摆锤、风扇斜面、力-位置图、30°/60° 推箱、四个 F-d 选项图、Box X/Y 力图、滑板、双球杆）；3.3 五张（双球、弹簧块、卫星小行星、彩蛋弹簧、弹簧压缩）；3.4 六张（弹簧轨道、雪橇上坡、小行星行星、弹簧块、岩石斜面、竖直弹簧块）；3.5 三张（传送带、三斜坡马达、两个功率图）。
- 表格题 5 道：3.1 Q9（Time/Velocity 题干表）、3.3 Q3（Scenario 1/2）、3.3 Q6（ΔUg/ΔUs）、3.4 Q8（两种系统的能量）、3.5 Q7（划船数据表）。注意 **3.3 Q3/Q6、3.4 Q8 的表格在题干之后**，用 `stem_table.position="after"`；3.1 Q9、3.5 Q7 的表格在题干之前用 "before"（与 2.4 Q5 一致）。全用 `table_choices()`（A/B/C/D 文本即标签）。
- 裁图踩坑：3.2 Q4 的 30°/60° 推箱图下边界 y=295pt 会带入正文，收到 258pt；顶部 F 箭头需 y0=82pt 才完整。3.2 Q5 选项 A 是答案带绿色高亮，裁切时 degreen 抹白。3.1 Q3 的 v-t 图顶部 `v (m/s)` 标签被切，重裁 y0=70pt。
- 校验：5 payload 362 公式 KaTeX 0 错；入库后全库 171 题 1187 公式 0 错；真编译 45 题为 19 页 PDF、逐页联系表看过（含全部图表，零编译错误）；pytest **304 passed**；浏览器抽查 3.1 Q3、3.2 Q5、3.3 Q3、3.5 Q7，图片 1/4/0/0 全加载、无 broken、无 KaTeX 错误，界面显示 171 题、Unit 3 为 45。
- 验证用临时会话、服务、浏览器均已清理；改动仍未提交。

### 修复 2.5 起插图裁切不完整问题

- 用户反馈部分题目的图裁切不完整。检查范围：2.5-2.9（36 张）+ 3.1-3.5（29 张），共 65 张入库图。
- 方法：
  1. 边缘触边检测（最外 4px 墨迹像素数）扫描全部 65 张。
  2. 对 3.x 每张图生成「最终裁图 vs 原页面宽松重裁」并排对比，肉眼找出被切内容。
  3. 对 2.x 用 `_source` 宽条带与成品并排对比。
- 结论：2.x 全部完整（先前多次人工核验起作用）。3.x 因初版用了过紧的 box + 自动 trim（阈值200），共 **16 张**存在裁切问题：
  - **3.2 Q5 四个选项图**：缺纵轴 F、横轴 d 标签；q5a 还有绿色高亮边框残留和 (A) 混入。重裁时 x0=100（避开选项字母）、y0 调高以含 F、x1 加宽含 d；q5a 用 `g>r+8 and g>b+8` 去全部绿（含深绿边框）。
  - **坐标/示意图标签被切**：31_q5 (Position m 标签)、32_q1 (左侧虚线)、32_q2 (1m 括号)、32_q3 (顶部虚线)、32_q6 (Force N 标签)、32_q8 (7.0 kg)、33_q4 (m/2)、34_q3 (左悬崖)、34_q5 (边界收紧)。
  - **图注被切/混入正文**：34_q4 (Figure 1/2 + 底部正文)、35_q6 (P1/P2 + 顶部残留)、35_q5 (Figure 1/2/3 + 左侧斜坡 + 底部正文)。
- 重裁统一做法：从原 300DPI 页面用宽松 box 裁 → 阈值200 找墨迹 bbox → 四边留 14-16px margin 再裁；同步更新 `_source` 与侧车 `[0,0,w,h]`。
- 最终校验：65 张图边缘触边数 **0**；16 张修复图总览确认全部标签/箭头/图注完整、无绿底、无正文混入；9 道题因图宽变化被 `--apply` 更新入库。KaTeX 1187 公式 0 错；pytest **304 passed**；45 题真编译 19 页 PDF 零错误、逐页联系表看过（F/d、P1/P2、Figure 1/2/3 全部渲染完整）；浏览器抽查 3.2Q5（4图）、3.5Q6、3.4Q4、3.1Q5 全加载无破损。
- 验证用会话/服务/浏览器已清理。改动仍未提交。

### 导入 AP Physics 1 4.1 / 4.2 / 4.3 / 4.4（各 9 题，共 36 题）

- 来源：`SG_TQ4.1`（8 页）、`4.2`（8 页）、`4.3`（8 页）、`4.4`（9 页），全带答案与解释。AP1 题库共 **207 题**（23 个小节各 9 题：Unit1 45 + Unit2 81 + Unit3 45 + Unit4 36），全部 `Topic Questions` tag。
- 插图 24 张：4.1 四张（三滑块、小车与滑块、质量/位置双图、小球）；4.2 八张（滑块与粗糙面、砖块 Case A/B、力-时间图、四个 Force-Time 选项图、两车力-时间图）；4.3 十张（两滑块、两车与木块、玩具俯视图 Figure 1/2、弹簧发射车、飞船、4.3Q9 两小车、四个 vf-m2 选项图）；4.4 三张（两小车 Before Collision、速度-时间图、两冰球）。
- 表格题 5 道：4.1 Q3/Q8（Magnitude/Direction，均在题干后 → `position="after"`）、4.4 Q5（Speed of Coin 1 / Kinetic Energy，题干后）、4.4 Q6（Puck 冲击/反弹速度表，题干前 → `"before"`）。
- 4.4 Q9 四个选项是方程组，用 `$\begin{cases}...\end{cases}$`（两行，`\\` 分隔），KaTeX 与 LaTeX 均正常渲染。
- **裁切流程改进（吸取 3.x 教训）**：新脚本 `.workbuddy/tmp/crop4.py` 统一为「宽松 box → 阈值200 找墨迹 bbox → 四边留 16px margin」，裁完立即报四边触边像素数（T/B/L/R）。首轮 24 张里有 13 张触边，逐张对照原页面探针图调整后**全部 0 触边**；选项图 q7a/q9a 是答案带绿色高亮，用 `g>r+8 and g>b+8` 去绿（含深绿边框）；避开选项字母 (A)-(D) 用 x0≥95/100；图注（Figure 1/2/3、Case A/B、Before Collision）一并保留但不能带入题干正文。
- 校验：4 payload 287 公式 KaTeX 0 错；入库后全库 207 题 1467 公式 0 错；真编译 36 题为 16 页 PDF、零错误，逐页联系表看过（四个 Force-Time 选项图轴标签齐全、cases 方程组渲染正常）；pytest **304 passed**；浏览器抽查 4.2Q7（5 图）、4.3Q5（1 图）、4.3Q9（5 图）、4.4Q5（表格 0 图）全加载、无 broken、无 KaTeX 错误。
- 验证用会话/服务/浏览器已清理；改动仍未提交。

### 新建项目级 skill：`ap-scoring-guide-import`

- 位置：`.workbuddy/skills/ap-scoring-guide-import/`（项目级，因为强依赖本仓库的 `scripts/import_topic_questions.py`、`data/imports/`、`data/media/` 约定）。
- `SKILL.md`（892 词）：frontmatter 含 `agent_created: true`；五步工作流（提取 → 转写 → 裁图 → 构建校验 → 应用验证）+ 护栏（必须先 dry-run、裁图必须看联系表、图注保留正文剔除、答案绿底要抹、纯量不进数学模式、未提交要说明）。
- `references/` 三份：`payload-schema.md`（导入 JSON 字段/图片三件套/stem_table 前后位置/导入器自动做的事）、`latex-conventions.md`（提取文本的断行规律与还原对照表、单位写法、纯量规则、choices JSON 双反斜杠）、`figure-cropping.md`（pt→px 换算、找图区域、裁切五步、四条规则、五类踩坑、三级核验）。
- `scripts/` 七个（均已实测）：`extract_pdf.py`（txt/structure/双 DPI 页面）、`crop_figure.py`（宽松 box + 墨迹 trim + 16px 边距 + 去绿 + 四边触边报告，支持 `--spec` 批量与 `--wide` 复核裁图）、`check_payload.py`（缺图/触边/未闭合数学/未知字段/缺答案解释）、`check_katex.mjs`（payload 或整库）、`contact_sheet.py`（带边界框的联系表）、`compile_preview.py`（真编译 + 渲染 + 联系表）、`_common.py`（仓库定位、PDF CLI、墨迹与边缘测量）。
- 实测结果：crop_figure 对 4.1Q1 / 4.2Q7a / 4.3Q9a 重裁得到的尺寸与此前手工结果完全一致（1311×291 / 1036×606 / 564×427），题库 dry-run 显示 0 变更；check_payload 四份 payload 全 ok；check_katex payload 146 公式、整库 1467 公式均 0 错；compile_preview 4.1 编译 0 错误并出图。`quick_validate.py` 通过。
- 踩坑：Pillow 保存要求扩展名，`media_paths()` 现在自动补 `.png`。

### 导入 AP Physics 1 5.1 / 5.2 / 5.3（各 9 题，共 27 题）

- 来源：`SG_TQ5.1`（7 页）、`5.2`（9 页）、`5.3`（12 页），全带答案与解释。AP1 题库 207 → **234 题**（26 个小节各 9 题），新题全部 `Topic Questions` tag。
- 插图 31 张：5.1 三张（ω-t 图、摆杆两极限位置、ω-t 折线图）；5.2 八张（双滑轮、球滚斜坡、皮带双轮、旋转圆锥、圆盘点 P、两人圆盘、轴/绳/盘、圆盘点 X/Y）；5.3 二十张（受力杆、六边形平台、Q2 四个 τ-F₁ 选项图、Q3 四个力臂选项图、三力梁、四力杆、俯视杆、墙/缆/杆、六辐条轮、Q9 杆图与四个 τ-θ 选项图）。
- 表格题 3 道：5.1 Q1（Time/Angular speed/Direction，题干前 `"before"`）、5.2 Q6（Angular/Tangential 对比，题干后 `"after"`）、5.3 Q1（Distance/Angle 组合，题干后）。均用 `table_choices()`。
- 裁图：用 `crop_figure.py --spec` 批量；首轮 31 张中 17 张触边，按结构 JSON 的 overlay 集群 + 探针图重定框后 **全部 T0 B0 L0 R0**。要点：5.3 Q2/Q3/Q9 选项图的正确答案分别是 D/C/B，均 `degreen` 抹绿；砍选项字母用 x0≥100；Q2/Q9 的 Torque/τ_net 标签是图片块，y0 必须放到 70 左右才不会切掉。
- 校验：本机无 node，`check_katex.mjs` 本轮未能运行；改用 `compile_preview.py` 真编译 27 题 15 页，LaTeX 错误 **0**，逐页看过（含三张表、全部选项图）；pytest 全通过（100%，exit 0）；浏览器抽查 AP1 显示 234 题、Unit 5 三节各 9 题，5.1 Q2 与 5.3 Q2 插图 200 加载、无 broken、无 KaTeX 错误。
- 原文瑕疵保留：5.2 Q9 “moves a distance of $s$ of over a time interval $t$”、5.2 Q1 “without know the mass”。
- 验证用服务（8010，临时 `QB_REQUIRE_LOGIN=0`）已停止。Unit 4 + Unit 5 全部改动已本地提交：`6f8f428 Import AP Physics 1 unit 4 and unit 5 topic questions`（176 files, 5037 insertions），未 push。

## 第三部分：2026-12-25 记录

### 修复 PDF 导出中图表全部横向居中（含 FRQ 小问图片）

- 用户反馈输出 PDF 后图表摆放位置不对，应全部横向居中（问卷确认：图/表全都居中；题号与图文上下顺序保持现状）。随后又反馈 FRQ 小问图片仍居左，要求确保全部居中。
- 诊断：`server/latex.py` 里题干导图、题干表格、宽选项表格已用 `\begin{center}` 居中；未居中的路径有——选项图（`_choices_latex` 的 has_img 分支）、题干中间插图（49 处）、free-response 小问插图（192 处）、窄选项表格（`_choices_table_latex` 短表分支）。
- 关键教训（两次踩坑）：
  1. `{\centering <img>\par}` 会强制结束段落、拆裂 enumerate / 选项网格，破坏分页。
  2. `\hfill <img> \hfill` 虽不结束段落，但行尾 `\hfill` 会被 TeX 的 `\unskip` 吃掉，两侧胶水不对称，图片偏移；且在 `frqpart`（1cm 缩进、可嵌套）里中心偏移到 312/326/340（页面中心 298）。
- 最终方案（仅 `server/latex.py`）：
  1. preamble 定义 `\makeatletter\newcommand{\cfig}[1]{\hspace*{-\@totalleftmargin}\makebox[\textwidth]{#1}}\makeatother`——用负 `\@totalleftmargin` 抵消 enumerate/frqpart 缩进，在完整 `\textwidth` 内居中，与 `\begin{center}` 图对齐，且不结束段落、不加额外垂直间距。
  2. `center_loose_figures(tex)`：逐行对未在 `center` 内、非 `\newcommand` 的 `\includegraphics` 包 `\cfig{...}`；接入 `build_document` 与 `question_tex` 两处返回（覆盖所有 PDF 导出入口：export_pdf / export_latex / 预览窗格 / 草稿编译）。
  3. `_choices_table_latex` 短表分支由左对齐改为 `{\centering <tabular>\par}`（不引入 `center` 环境的额外 `\topsep`）。
- 验证：150 道 FRQ 全部图片 x 中心精确=298（页面正文栏中心）、0 错误、0 Overfull；全库 1266 题 `verify_fullbank.py` 编译 ok、0 引擎错误、108 页，269 张图全量 x 中心统计仅 3 处「偏移」经渲染确认为矢量图内部绘制留白而非图片盒子偏移；`pytest` **320 passed**。
- 备注：题库现已扩充到 1266 题（`4.*` 共 183 题，含 4.0 及 PQ 题），不再是早前的 207 题。改动未提交。

### 工作记录合并与 git 历史补录

- 应用户要求，将全部工作记录合并进单一文档 `.workbuddy/memory/WORKLOG.md`（按时间顺序：git 历史总览 → 本会话详细日志 → 2026-12-25 记录），不再分散。
- 通过阅读 `git log` 把「不是由我进行的」全部 60 个提交（作者 hxdanke / WorkBuddy，2026-10-08 ~ 2026-12-24）按时间顺序补录；归属判定：本会话提交为 `01a32b5`、`61794eb`、`6f8f428`（均 2026-12-10），其余 60 个均非本会话所作。
- 当前 AP1 题库 1266 题（Topic Questions 360 + Practice Questions 906；mcq 1116 / frq 150），即为这段历史累积的结果。

### 将 memory 与 skills 纳入 git 并提交本地

- 原 `.gitignore` 的 `.workbuddy/` 忽略了整个目录，导致 memory / skills 文档都未纳入版本管理。改为 `.workbuddy/*` + `!.workbuddy/memory/` + `!.workbuddy/skills/`，放行这两者、继续忽略 2.5G 的 `.workbuddy/tmp/` 与 `__pycache__`。
- 纳入 git 的文档：`WORKLOG.md`；`ap-scoring-guide-import` 全部 12 个文件（SKILL.md、references/、scripts/）。
- 本地提交 `47ea1b0 Track project memory and import skill; centre all PDF figures`（15 文件、1927 行；含 `server/latex.py` 图表居中修复），工作区干净，未 push。

### 修复 PDF 导出中的异常转行与缺标点

- 用户反馈：输出 PDF 时「有些文字预览正确为同一段，但 PDF 里却转行了，还有缺标点符号的情况」。
- 两个根因（均在 `server/latex.py`）：
  1. **缺标点 / 吞字**：`tex_safe()` 只处理数学定界符，正文里裸 `%` 未转义，LaTeX 把它当注释符吃掉行尾全部内容（含标点甚至整句）。全库 13 处裸 `%`，涉及 8 道题——例如 `90% of Earth's (where Earth's radius is approximately 6370 km).` 只印出 `90`；`20%, 40%, 60% and 80%...` 只剩 `20`，标点与后半句全部丢失；`(A) 16% (B) 40%...` 变成 `(A) 16 (B) 40...`。
  2. **预览同一段、PDF 转行**：题库文本用 `\n\n` 既表示真分段，也表示 PDF 抽取时把行内公式单独成框产生的换行。HTML 预览把 `\n\n` 折叠为空格（看起来是一段），LaTeX 把 `\n\n` 当 `\par`（把行内公式拆成独立行）。典型：`...find the following equation on the Internet.\n\n$F_{air}=Crv^{2}$,\n\nwhere...` 被拆成三行。
- 修复（仅 `server/latex.py` 的 `tex_safe` 链路，覆盖 stem / choices / answer / solution / frq_parts / 表格所有文本字段）：
  1. 新增 `RE_RAW_PERCENT` 在 `tex_safe` 入口把裸 `%` 转义为 `\%`（正文与数学都覆盖，已转义的 `\%` 不动）。
  2. 新增 `_fix_inline_breaks()`：仅当 `\n\n` 紧邻一个「带尾随 `,` / `;` / `:` 的行内 `$...$` 公式」时，把该 `\n\n` 折叠为单个空格；真正的段落分隔（公式后句号 + 新句、solution 推导步骤、列表项、显示公式）一律保留。全库共合并 128 处。
  3. `_tighten_punct` 的 `RE_PUNCT_AFTER_MATH` 改为 `\s*` 并输出 `$\nobreak<标点>`，避免合并段落后公式后标点被挤到下一行行首。
- 验证：全库生成 tex 裸 `%` 归零；AP1 全库 1266 题真编译 798 页、0 引擎错误；`90% of Earth's...`、`(99.4% of)`、`20%, 40%, 60% and 80%`、`(A) 16% (B) 40% (C) 60% (D) 84%`、`84%, of the` 等标点全部恢复；视觉确认 parachutes 题的 `Internet. $F_{air}=Crv^{2}$, where...` 连成一段、逗号紧跟公式；旧库 `verify_fullbank.py` 0 错误；`pytest` **320 passed**。前端预览读原始题库数据、不受 `\%` 与 `_fix_inline_breaks` 影响，预览与 PDF 现一致。
- 改动未提交。

### 统一 FRQ 二级编号为括号字母形式 `(a)`

- 用户反馈：原题里部分题号的二级编号是 `a.`（字母+点）形式，有的是 `(a)`（括号字母）形式，要求全部统一为括号里字母的形式，并更新 skills 文档。
- 诊断：`a.`/`b.`/`a. i` 来自 7 个 FRQ Practice 导入文件（`data/imports/ap1-uXp-X.0.json`），共 32 题 181 个 label（126 个 `a.` + 55 个 `a. i`），连同 solution 正文里 66 处 `Part (a.).` / `Part (a. i).` 脏引用；其余 553 个用裸字母 `a`（渲染为 `(a)`）。
- 修复（数据层 + 渲染层 + 文档三层统一）：
  1. `.workbuddy/tmp/normalize_part_labels.py` 规范化 `data/banks/ap1/bank.json` 与 7 个 imports：label `a.` → `a`、`a. i` → `a i`；正文 `Part (a.).` → `Part (a).`、`Part (a. i).` → `Part (a)(i).`、`Part a..` → `Part (a).`。共 362 个 label + 26 个字段正文（66 处引用）。按原生缩进重存（bank indent=1、imports indent=2）避免格式噪音。
  2. `server/latex.py` 的 `_frq_part_kind` / `_frq_label_text` 与 `web/js/render.js` 的 `frqPartKind`：对残留 `a.` 也归一为 `letter` `(a)`，作双保险；前后端 `a`/`a.` 均输出 `(a)`、`(a)(i)`，一致。
  3. skills 文档 `references/frq-import.md` §4、`references/payload-schema.md`、`SKILL.md`：明确字母二级编号一律存裸字母 `a`（渲染 `(a)`）、不用 `a.`；子项 `a i`；正文引用 `Part (a).` / `Part (a)(i).`；保留 `Part A` / `1.` 等其它方案。
- 验证：全库 1266 题 `a.` label 0、脏 `Part` 引用 0；前后端 `_frq_part_kind`/`frqPartKind` 对 10 种 label 输出完全一致；`pytest` **320 passed**；全库真编译 0 错误；抽查 AP1-U1-1.0-PQ1、AP1-U3-3.0-PQ20 的 PDF，`(a)`–`(e)`、`i.`/`ii.`、`(a)(i)`、`Part (a).` 全部正确、无 `a.` 残留。
- 一并提交会话开始前遗留的合法改动：`AP1-U2-2.0-PQ1` stem 纯量 `$C$`→`C`（含 stem_blocks 清空）与 `data/media/ap1_u1_10_pq5.png` 裁图及其侧车。

## 第四部分：2026-12-30 记录

### 调整 PDF 段落间距（段距加大、段内行距不变）

- 用户反馈：输出的 PDF 排版需要调整——相邻段落之间增加一点空间，但同一段内行与行之间保持当前间距。
- 诊断：原先 `\setlength{\parskip}{0pt}`，问题列表与 `frqpart` 列表的 `parsep` 也都是 `0pt`，段与段之间仅有基线间距（约 13.6pt），与段内行距完全相同；段落边界只靠换行勉强区分。
- 修改（仅 `server/latex.py`）：
  1. 新增 `PARAGRAPH_GAP = "6pt"`，preamble 的 `\parskip` 与 `frqpart` 的 `\parsep` 都用 `@@PARAGRAPH_GAP@@` 占位符（`_preamble` 里替换）。
  2. 问题列表 `ITEMS_BEGIN` 与 `_items_begin` 的 `parsep` 从 `0pt` 改为 `PARAGRAPH_GAP`；`ITEMS_CHOICE_GRID` 保持 `parsep=0pt`（选项与图之间不动）。
  3. 未改 `\baselineskip` / 行距设置；选项列表的 `itemsep`、题目间的 `itemsep=8pt` 等均保持原样。
- 验证：样例 PDF 实测相邻段基线差由 13.6pt → 19.5pt（+6pt），段内换行仍为 13.5–13.6pt；选项间距未变（17.5pt）；答案→解析间距由 29.4pt → 35.4pt（+6pt）。全库 1266 题编译 0 错误（798 → 867 页，增量来自段距），`pytest` **320 passed**。

### 确认日志纳管 + 默认提交约定

- 确认 `.workbuddy/memory/WORKLOG.md` 与 `.workbuddy/skills/ap-scoring-guide-import/` 全部已在 git 索引中（`git ls-files` 可查）；`.gitignore` 为 `.workbuddy/*` + 放行 `memory/`、`skills/`。
- 用户约定：**此后默认只要有改动（工作日志或项目任意文件），即提交本地 git**（只 commit，不 push，除非明确要求）。已写入 `.workbuddy/memory/MEMORY.md` 与用户级记忆。
- 本次一并提交：段落间距改动（`server/latex.py`）、`WORKLOG.md`、`data/media/` 中 `ap1_u1_10_pq*` 的裁图及其侧车、新增 `MEMORY.md`。

### 段落间距再加大：19.5pt → 25.5pt

- 用户要求：相邻段落基线差从 19.5pt 继续调到 25.5pt，段内行距保持当前不变（即比当前多 6pt）。
- 修改：`server/latex.py` 中 `PARAGRAPH_GAP` 由 `"6pt"` 改为 `"12pt"`（preamble `\parskip`、`\parsep` 与题目/小问列表的 `parsep` 均随该常量；选项网格 `ITEMS_CHOICE_GRID` 仍为 `0pt`，未动 `\baselineskip`）。
- 验证（实测 PDF 基线坐标）：
  - FRQ 小问间基线差 19.5pt → **25.5pt**；同一小问内换行仍为 13.5–13.6pt。
  - 题目列表内多段题干（AP1-U1-1.2-PQ3 的 I./II./III. 三行）基线差 **25.5pt**，段内 13.5–13.6pt。
  - 选项间 17.5pt 不变；答案/解析区块内部行距 13.5–13.6pt 不变。
  - 全库 1266 题编译 **0 错误**（无答案解析版 644 页，77s）；`pytest` 全部通过（320 passed）。

## 第五部分：2026-12-30 组卷 PDF 分页规则

### FRQ 单独成页 + MCQ 自动填空页 + 组卷页面同步

- 用户规则：生成 PDF 时，FRQ 每题单独开新页；MCQ 组卷时若当前页剩余空间能塞下后面的某题，自动将该题提前至此，并在组卷页面同步该调整、告知用户；FRQ 不适用该规则。
- 实现（`server/latex.py`）：
  1. 将原 `build_document` 拆成 `ordered_questions` → `make_blocks` → `_BlockEmitter`；`emit_item` 支持 `keep`（`\samepage` 包裹，段落间补 `\nopagebreak[4]`，解决多段题干仍能断页的问题）。`_items_begin` 支持显式 `start=N`，不再依赖 enumitem `resume` 的组内局部状态。
  2. 新增 `\qbpagebreak` 宏（`\par\ifdim\pagetotal>\z@\newpage\fi`，避免自然分页后再断出现空白页）；每个 FRQ 前后断页，FRQ 独立成页（可跨页）。
  3. 新增 `plan_paper()`：先用探针编译（`_measure_blocks`，`\setbox` 逐块测量高度并写 `qbheights.txt`，同时读出 `\textheight` 与说明文字高度），再按 MCQ 连续段运行贪心分页 `_plan_run`：当前题放不下时从后续题中找第一道能放进剩余空间的 MCQ 提前（记录 move）；FRQ 固定不动、跨段不前瞻。
  4. 可单页容纳的 MCQ 块标记 `samepage=True`（`PAGE_SAFETY=4pt`），超高块保持可断页避免溢出；`build_document(..., page_plan=...)` 按计划顺序输出。
- 服务端（`server/main.py`）：`/api/export/pdf` 先 `plan_paper`，以 `page_plan` 构建文档；成功响应头 `X-Paper-Adjust`（URL 编码 JSON：`order` 全部题 id + `moves` 每题 `id/ids/before/from/to`）；无引擎仍走原 501 `no-engine` 分支。
- 前端：
  - `web/js/api.js` 的 `exportPdf` 解码 `X-Paper-Adjust` 并返回；
  - `web/js/compose.js` 新增 `applyAdjustment()`：按 `order` 重排选择列表、给被前移的卡片加 `moved` 样式与 `moved up` 标签，状态栏显示告知文案（如 “To fill page space, N question(s) moved up: … Compose list updated.”）；无 move 但主题排序改变时也提示已同步打印顺序；
  - `web/css/app.css`：`.qcard.moved` 左边框 + `.tag-moved`。
- 测试：新增 `tests/test_paper_layout.py`（FRQ 断页、`_plan_run` 贪心/首页容量、`plan_paper` 重排与 moves/FRQ 不跨段/超高块、文档顺序、前后端契约）；`pytest` 共 **332 passed**；全库 1266 题编译 0 错误（704 页，FRQ 断页 158 处：150 道 FRQ + 首题无前置断页等）。
- 端到端验证：临时库 3 题（长/中/短段）调用 `/api/export/pdf`：响应头含 `order=["AP1-Q1","AP1-Q3","AP1-Q2"]`、`moves=[Q3 before Q2]`；PDF 第 1 页为 Q1+提前的 Q3，第 2 页 Q2（整题不拆分）。

### MCQ 选项排版：表格左对齐 + 固定列网格 + 长选项对齐

- 用户要求：选项表格不再居中，左对齐到题目文字位置；非表格选项（短选项）按固定列对齐，四选项为 1/2/5/6/9/10/13/14 cm（标签/内容），五选项前三个一行、后两个一行；长选项标签左对齐题干文字开头、内容在选项开头后 1 cm。
- 修改（`server/latex.py`）：
  1. `_choices_table_latex`：短表和宽表都去掉 `\centering` / `center`，改 `\noindent` 起表；表格 spec 两端加 `@{}` 去掉外侧 `\tabcolsep`，使表格左缘与题干文字齐平。
  2. 新增 `CHOICE_COL_LABEL="1cm"`、`CHOICE_COL_CONTENT="3cm"`、`CHOICE_GRID_COLS`（`@{}p{1cm}@{}p{3cm}` ×3 + `@{}p{1cm}@{}p{3.3cm}@{}`，共 16.3cm，匹配题干内容宽 16.345cm）与 `CHOICE_GRID_WIDTH_PT`；短选项判定由字符数 `INLINE_CHOICE_MAX=34` 改为按估算宽度 ≤3 cm 列宽（`_choice_fits_grid`）。`_choices_grid_latex` 生成 `tabular[t]`：每行 4 列（标签 1cm + 内容 3cm，4cm 节距），5 个选项拆 3+2；行间 `\\[2pt]`。
  3. 长选项列表：`leftmargin=1cm,labelwidth=1cm,labelsep=0pt,align=left,itemsep=2pt,topsep=2pt`（标签贴题干起点，内容 +1cm）；带图选项 `ITEMS_CHOICE_GRID` 同步改为同样两列。
  4. 删除不再使用的 `INLINE_CHOICE_MAX` 常量。
- 验证：合成 4 选项（2 N/4 N/6 N/8 N）与 5 选项（2–8 m/s）编译后渲染核对：4 选项一行位于题干起点与 1/5/9/13 cm；5 选项第一行 A/B/C、第二行 D/E 对齐前两列；长选项标签与题干起点同 x（80.2pt），内容 +1cm；选项表格左缘 x=80.2pt 与题干文字一致、无居中；选项行距/竖向间距与原版一致（5 选项双行后到下一题 32.6pt，普通 33.4pt）。
- 测试：新增 `tests/test_choice_layout.py`（9 项）；更新 `tests/test_stem_tables.py` 的“无茎干表格”断言（短选项网格本身是 tabular，改为检查无带线 `|c|c|` 表格/`\hline`）。全量 `pytest` **341 passed**；全库 1266 题编译 0 错误（702 页，0 overfull）。

### 图片选项分档排版 + 页边距保护 + 去掉文档开头空页

- 用户要求：
  1. 选项内容是图片时：四个选项一行放得下则沿用原方式（4 个/行，5 个 3+2）；放不下但每行两个放得下则第一行 A（1cm 标签, 2cm 内容）B（9cm, 10cm），第二行 C/D 同，第三行 E（如有）；仍放不下才每个选项一行。
  2. 判断是否把后一题提前到前一页时，必须保证前一页底部页边距与顶部页边距相当，不能把页边距挤没。
  3. 文档最前面不能有空白页。
- 根因：`emit_item` 对前置图选项用 `{\samepage ... \begin{enumerate}...\end{enumerate}}` 包裹整块，`\samepage` 同时把列表的 end penalty 设为无穷，导致后续所有块之间都不能分页、全部挤到一页溢出（首块超高时整页后移，留下空白第 1 页；后续块溢出也把底部页边距挤掉）。
- 修改（`server/latex.py`）：
  1. 前置图块的 `keep` 不再包整段：前置图/表后插入 `\nopagebreak[4]` 只把图与本题绑定，`\item` 仍用 `{\samepage ... \par}` 防止题内断页，块间恢复可正常分页。
  2. 导言区新增 `\newlength{\qboptline}\setlength{\qboptline}{\dimexpr\textwidth-2cm\relax}`（旧单列选项列表中的行宽）；选项图 `width=x\linewidth` 改写为 `width=x\qboptline`，放进固定宽表格单元后物理尺寸不变。载入 `array` 包以使用 `m{}` 列。`center_loose_figures` 跳过含 `&` 的表格行。
  3. 新增 `IMAGE_GRID_4_COLS`（`m{1cm}`/`m{3cm}` 交替，位置 1/2/5/6/9/10/13/14cm）、`IMAGE_GRID_2_COLS`（`m{1cm}/m{7cm}` 交替，位置 1/2 与 9/10cm）、`IMAGE_TIER4_MAX_CM=3.0`、`IMAGE_TIER2_MAX_CM=7.0` 与 `_choices_figures_latex()`：纯图片选项按最宽图分档 4 个/行（5 个拆 3+2）→2 个/行（A/B、C/D、E）→返回 None 回退原单列；混合文字+图片或宽度超限走单列；标签在 `m` 列中与图垂直居中。
  4. `_plan_run` 的容量判定统一减去 `PAGE_SAFETY`（首页容量同样处理），保证自动前移的题目不会挤占页底页边距。
  5. `\qbpagebreak` 空页判断由 `\ifdim\pagetotal>\z@` 改为 `\ifdim\pagegoal<\maxdimen`（页面未放入 box 前 pagegoal 保持 maxdimen，避免残余 glue 导致空页）。
- 验证：
  - 图片选项实测 PDF 坐标：4 个/行标签 x≈1/5/9/13cm（相对文字左边距），2 个/行标签 x≈1/9cm（即 1/2 与 9/10cm 列），5 个小图 3+2、5 个中图 3 行（E 单独第 3 行），图宽与旧版一致；0 overfull。
  - 全库 1266 题编译 0 错误、0 overfull（681 页）。随机/混合文档逐页栅格检测：无空白页，无任何页面底部留白 < 49pt（顶部约 53.5pt，即底/顶视觉页边距一致），原 3 题导出（首题带前置图）不再出现开头空页。
  - 测试：`tests/test_choice_layout.py` 新增 7 项图片分档/回退/不居中包裹测试；`tests/test_paper_layout.py` 新增底部安全余量与前置图不整块 samepage 测试；全量 `pytest` **350 passed**。

### 页边距与段落间距调整（2026-12-30 下午）

- 用户要求：PDF 段落间距调回 19.5 pt（即 `PARAGRAPH_GAP = "6pt"`）；页边距改为上下各 2.5 cm、左右各 2.0 cm。
- 修改（`server/latex.py`）：
  1. `PARAGRAPH_GAP` 由 `"12pt"` 改回 `"6pt"`（preamble `\parskip`/`\parsep`、题目与小问列表 `parsep` 同步；选项网格 `parsep` 仍 0）。
  2. geometry 改为 `left=2.0cm,right=2.0cm,top=2.5cm,bottom=2.5cm`；实测 `\textwidth=483.7pt`（17.0 cm）、`\textheight=702.8pt`。
  3. 文本宽度收窄后同步收紧选项网格：`CHOICE_GRID_COLS` 最后一列 3.3cm→2.9cm（总宽 15.9cm ≤ 题目内容宽 16.0cm），`CHOICE_GRID_WIDTH_PT` 按 2.9cm 计算；`IMAGE_GRID_4_COLS` 最后一列 3.3cm→2.9cm、`IMAGE_TIER4_MAX_CM=2.9`；`IMAGE_GRID_2_COLS` 第二内容列 7cm→6.9cm、`IMAGE_TIER2_MAX_CM=6.9`；`OPTION_LINE_WIDTH_PT=426.79`（新 `\qboptline=\textwidth-2cm`）；`TEXT_WIDTH=17.0*28.4528`。
- 验证：实测段落基线差 19.5–19.6pt、段内行距不变；PDF 渲染 ink 左边距 57.5pt（目标 2.0cm=56.9pt）、顶边距 74.0pt（目标 2.5cm=70.9pt，含字身上留白）；图片选项分档样例编译 0 overfull；全库 1266 题编译 0 错误、0 overfull（657 页）；`pytest` 350 passed。

### 题目内 tab 字符渲染：AP1-U8-8.0-PQ2 (d) 勾选项分隔

- 用户反馈：导出 PDF 后 AP1-U8-8.0-PQ2 的 (d) 小问勾选选项（Increases / Decreases / Remains the same）挤在一起；要求分隔改用 tab character 而非空格。
- 原因：数据中用连续空格分隔，LaTeX 与 HTML 都会把多个空格折叠为一个，导致选项几乎连在一起；且 TeX 本身也把 tab 当普通空格。
- 修改：
  1. 数据：`data/banks/ap1/bank.json` 与 `data/imports/ap1-u8p-8.0.json` 中该题 (d) prompt 的两个分隔改为真正的 tab 字符（JSON `\t`），其余题目未动。
  2. `server/latex.py`：新增 `TAB_SPACE = "2em"`；`tex_safe` 的 prose 分支把 `\t` 替换为 `\hspace{2em}`，PDF 中形成明显间距（数学区不受影响）。
  3. `web/js/render.js`：`renderTextRuns` 将 tab 输出为 `<span class="qtab"></span>`；`web/css/app.css` 新增 `.qtab { display: inline-block; width: 2em; }`，预览与 PDF 间距一致。
- 验证：目标题编译渲染后 (d) 三个勾选项间隔清晰（2em ≈ 0.78 cm）；新增 `tests/test_math_punctuation.py` 的 `TabSeparatorTest`（tex_safe 转换 + 该题 prompt 含 tab）与前端契约测试；全量 `pytest` 352 passed；全库 1266 题编译 0 错误、0 overfull（657 页）。

### 其余 FRQ 勾选项同样改为 tab 分隔

- 用户要求：查找其他 FRQ 题目中类似情况（一行内多个勾选选项用连续空格分隔），同样改用 tab character。
- 排查：遍历 `data/banks/*/bank.json` 的 `frq_parts[].prompt`，ap1 共 52 行含「2 个以上下划线填空组 + 连续 2 个以上空格」（ap2、apc-em 无）；其中 50 行为勾选选项行，2 行为 `Vertical axis: ___ Horizontal axis: ___` 双标签行，均为空格折叠导致挤在一起的情况。另有 4 处 `$T_h=...\quad$` 已用 `\quad`、`AP1-U8-8.0-PQ2 (d)` 上次已改，均未动。
- 修改：`data/banks/ap1/bank.json`（31 题 52 行）与对应 `data/imports/ap1-u{2..8}p-*.json` 7 个文件（31 题 52 行，与题库一致）中，将每个选项间的连续空格改为 `\t`；JSON 以 `ensure_ascii=False`、原缩进（bank 1 / imports 2）重写，diff 仅涉及这些 prompt 行。
- 渲染沿用现有机制：`tex_safe` 将 prose 中的 tab 转为 `\hspace{2em}`（含数学公式后的 tab 正常），前端 `renderTextRuns` 转为 `<span class="qtab">`（2em）。
- 验证：受影响 32 题（含此前 1 题）合并编译 0 错误、0 overfull（45 页）；抽查 AP1-U6-6.0-PQ7 的 Net torque/Angular momentum/Rotational kinetic energy 选项行与 AP1-U2-2.0-PQ11 (c)(ii) 的 Vertical/Horizontal axis 行，间距清晰；全库 1266 题编译 0 错误、0 overfull（657 页，`\hspace{2em}` 91 处）；`tests/test_math_punctuation.py` 新增 `test_every_checkbox_prompt_separates_its_options_with_tabs` 防回归，全量 `pytest` **354 passed**。

### 规则固化到 skill：FRQ 单行选项必须用 tab 分隔

- 用户要求：该规则写入 skills 文档，后续任何课程新录入的类似 FRQ 题目都须遵守。
- 更新 `.workbuddy/skills/ap-scoring-guide-import/`：
  - `SKILL.md`：Guardrails 新增「FRQ: options/checkboxes on one line are tab-separated」，Step 2 的 FRQ 说明也指向该规则。
  - `references/frq-import.md` §6：原「四个空格」改为 **literal tab character**（JSON 中 `\t`），说明 PDF 渲染为 `\hspace{2em}`、预览为 `qtab` 2em 间隔；`Vertical axis` / `Horizontal axis` 双标签行同样适用；附示例与 checker 行为。
  - `references/payload-schema.md`：`pre`/`prompt` 字段说明补充同一规则（所有课程适用）。
  - `scripts/check_payload.py`：新增 `space_separated_options()`，检查 `stem`、`group_stem` 与 `frq_parts` 的 `pre`/`prompt` 中「2 个以上下划线填空组 + 连续空格」的行并报错要求改用 tab。
- 验证：用人为改回空格的临时 payload 测试，checker 能报出 `Q7: options separated by spaces in 'frq_parts.prompt' (use a tab character)`；全部 90 个 imports 跑一遍无该规则违例（仅剩 2 处既有无关问题：taxonomy 文件缺 `topic`、`ap1-u1p-1.0.json` 一张图触边）；`pytest` **354 passed**。

### AP1-U8-8.0-PQ8 竖管插图缩小 + 图片查看器增加“按印刷宽度缩放”

- 用户要求（2026-12-31）：
  1. AP1-U8-8.0-PQ8 图太大：PDF 中图里非角标文字要与题目正文字号差不多；图里无文字则保持原尺寸；只改这一题，不排查其他题。
  2. 题库图片查看/裁切工具里增加手动等比例缩放（实际改变图的大小，非查看缩放），可拖动缩放并提供百分比输入框；缩放不改变图片分辨率（像素不动）。
- 1) PQ8 图宽：`ap1_u8_80_pq8.png`（487×1519，原 0.36\linewidth，排在题干前，按 \textwidth 显示约 173pt 宽、541pt 高）。测得图内 F 帽高 47px、mg 的 m 35px；正文 11pt 渲染帽高约 7.74pt、x-height 约 5.1pt。取印刷宽度 **0.16\linewidth**（约 77pt 宽、240pt 高）：F 帽高 ≈7.4pt（比正文帽高小 4%），m ≈5.5pt（比正文 x-height 大 9%），视觉上与非角标文字一致；b/c 两张图（0.7\linewidth）复测已约 10.8–11pt，未动。同步修改 `data/banks/ap1/bank.json` 与 `data/imports/ap1-u8p-8.0.json` 的 stem 宽度与 `images[].width`。
- 2) 图片宽度缩放（\includegraphics 的 width fraction；改的是题库 LaTeX，不重采样图片）：
  - `server/imaging.py`：模块说明补充印刷宽度；新增 `MIN_WIDTH=0.01`/`MAX_WIDTH=1.0`、`rewrite_width()`（按文件名匹配 `\includegraphics[width=..]`，缺 width 时插入）、`_set_in_question()`（递归重写题干/选项/小问 pre/prompt/group_stem 等所有含图字符串，并同步 `images[].width` 与 `stem_blocks[].width`）、`width_info()`、`set_width()`（按当前课程 bank 生效，保存后返回 references/questions；未放置则 404）。`meta(rel, course_id)` 增加 `width`、`width_references`。
  - `server/main.py`：`GET /api/images/meta` 增加 `course` 查询参数；新增 `POST /api/images/width`（`WidthBody{path,width}`、`course` 查询参数），记录活动 `image.width`。
  - 前端：`web/js/api.js` 的 `imageMeta` 带 course，新增 `setImageWidth()`；`web/js/imageview.js` 工具栏新增 `Width [range 1–100] [number] % of line` 控件：拖动滑块实时更新数字，松开（change）或输入框 Enter/change 时保存；保存成功更新预览图 `img.style.width`、提示 `Figure width set to N% of the line (pixels unchanged)` 并触发 `bank:changed`；失败回滚。`web/css/app.css` 新增 `.iv-width-box/.iv-range/.iv-width-input` 样式；`web/js/browse.js` 的 `reload()` 在选中题仍存在时用新数据重绘详情，避免缩放后打开旧 LaTeX 覆盖回去。
- 测试：`tests/test_images_api.py` 新增 `ImageWidthApiTest`（meta 宽度/引用数、改写全部引用且不动其他图、像素文件与尺寸不变、跨课程隔离、范围钳制、未放置 404、stem_blocks 同步、活动日志）；`tests/test_frontend_contract.py` 新增 `FigureWidthFrontendTest`（range + number 输入、API 端点、CSS）。全量 `pytest` **366 passed**；实测真实题库 meta 返回 `width=0.16, references=1`；PQ8 单独编译 0 错误，图占位 77.1×240.5pt。

### 图片查看器：预览缩放步长 10% / 默认 100% / 实寸变化同步预览

- 用户要求（2026-12-31）：预览比例每次调整 10%；打开默认预览 100%；调整图片实际尺寸时预览同步改变大小。
- 实现（`web/js/imageview.js`）：
  - `ZOOM_STEP = 0.1`：`+`/`-` 按钮、键盘 `+`/`-`（及 `=`/`_`）改为 `zoomStep(±1)`，以 10 个百分点为一级（如 100%→110%→120%）；滚轮和双指仍为连续缩放。
  - 打开图片后用 `defaultView()` 代替 `fit()`：预览缩放固定 100%，整图居中；`Fit` 按钮仍可按裁剪框自适应（按印刷宽度比例折算）。
  - 预览尺寸 = `state.scale * (state.width / state.baseWidth)`（`viewScale()`）：记录打开时的 `baseWidth` 与已保存的 `committedWidth`；拖动宽度滑块/输入百分比时 `previewWidth()` 围绕舞台中心按比例实时缩放预览，松开/回车 `commitWidth()` 保存成功后保持该比例，失败回滚到已保存宽度并恢复预览大小；裁剪框、拖动平移和裁剪手柄均使用折算后的有效比例。
- 测试：`tests/test_frontend_contract.py` 的 `FigureWidthFrontendTest` 新增 2 条（10% 步长/默认 100%/`defaultView`；`viewScale` 与 `previewWidth` 同步）。全量 `pytest` **368 passed**。

### 全库排查同类“图内文字大于正文”问题并按印刷宽度缩小

- 用户要求（2026-12-31）：继续查找之前类似的图片尺寸问题并修正（沿用 PQ8 的判据：图内非角标文字与正文 11pt 字号相近；图内无文字不动）。
- 排查方法：对 AP1 题库全部 1473 个 `\includegraphics` 引用（1454 个唯一图片）做像素连通域分析，取文字笔画高度的高分位值作为图内主文字的大写高度，按印刷宽度（题干/FRQ = 482pt 正文行宽，纯选项图 = 426.79pt `\qboptline`）折算成 PDF 中的实际 pt，与正文 11pt 的大写高度 ~7.7pt 比较。设定“超过 10pt（比正文大 30% 以上）”为明显偏大；无文字图片不参与。
- 修正：命中 48 题 / 67 处引用 / 66 个唯一图片文件，按 `新宽度 = 旧宽度 × 7.7 / 实测大写高度` 计算并四舍五入到 0.01（下限 0.05）。同步改写 `data/banks/ap1/bank.json`（110 处字符串/`images[].width`）与 23 个 `data/imports/*.json`（72 处）；不重采样像素、不改分辨率。修改后复测：全库图内文字折算高度均 < 10pt（>=10pt 为 0），无 `overfull`。
- 校验：49 道涉及题合并编译 PDF 成功（0 overfull，日志中的 Fontconfig 提示为环境噪声）；全量 `pytest` **368 passed**。

### 写入 skills：图片尺寸识别与修正方法流程

- 新增 `.workbuddy/skills/ap-scoring-guide-import/references/figure-sizing.md`：记录“图内文字与正文 11pt 相近”的判据、印刷几何（题干/FRQ 17cm≈482pt，纯选项图 `\qboptline` 15cm=426.79pt，正文 cap≈7.7pt）、全库排查流程（枚举 `\includegraphics` 引用并记录 field path；Pillow 连通域 + 字形筛选 + 90 分位字高；`cap_pt` 换算；≥10pt 判定；`new = old × 7.7 / cap_pt` 并同步 bank、`images[].width` 与 imports；不重采样像素）、复测/编译/测试验证，以及常见坑（选项基准宽度、用当前宽度而非源 DPI、组件筛选、裁剪与缩放区别）。
- `SKILL.md`：第 3 步“Crop figures”补充尺寸检查指引；Guardrails 新增“Figure labels print at body size”；Bundled resources 增加 `figure-sizing.md`。
- `references/figure-cropping.md`：补充“裁剪不改变印刷尺寸，字号偏大见 figure-sizing.md”的交叉引用。
