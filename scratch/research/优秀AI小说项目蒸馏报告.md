# 优秀 AI 写小说项目蒸馏报告

日期：2026-05-10

## 一、已下载并分析的仓库

### 1. `NousResearch/autonovel`

- 本地路径：`scratch/research/repos/autonovel`
- 类型：完整长篇小说自动生成与修订流水线
- 关键文件：
  - `README.md`
  - `PIPELINE.md`
  - `evaluate.py`
  - `draft_chapter.py`
  - `run_pipeline.py`
  - `CRAFT.md`
  - `ANTI-SLOP.md`

### 2. `Narcooo/inkos`

- 本地路径：`scratch/research/repos/inkos`
- 类型：工程化小说创作 Agent 平台，偏中文网文生产
- 关键文件：
  - `README.md`
  - `packages/core/src/pipeline/runner.ts`
  - `packages/core/src/agents/writer-prompts.ts`
  - `packages/core/src/agents/continuity.ts`

### 3. `GOAT-AI-lab/GOAT-Storytelling-Agent`

- 本地路径：`scratch/research/repos/GOAT-Storytelling-Agent`
- 类型：分层规划式长故事生成 Agent
- 关键文件：
  - `README.md`
  - `goat_storytelling_agent/storytelling_agent.py`
  - `goat_storytelling_agent/plan.py`
  - `goat_storytelling_agent/prompts.py`

### 4. `lechmazur/writing`

- 本地路径：`scratch/research/repos/writing`
- 类型：LLM 创意写作 benchmark
- 关键文件：
  - `README.md`

## 二、这几个项目为什么值得学

### `autonovel`：最强在“生成闭环”

它不是单纯“写小说”，而是把小说生产拆成四段：

1. foundation：世界、角色、voice、canon、outline 先搭好
2. drafting：逐章生成
3. revision：审校、删改、读者面板、重写
4. export：排版和导出

最值得学的点：

- 五层状态分离：`voice.md`、`world.md`、`characters.md`、`outline.md`、`chapters`，外加 `canon.md`
- `evaluate.py` 双评测：
  - 机械检查：slop、禁词、句式重复
  - LLM judge：角色、节奏、voice、结构
- 每章不是“生成一次就算了”，而是 `score > threshold` 才保留
- revision 有 plateau detection，不会无穷重写

一句话蒸馏：

> 它把“会不会写”变成了“有没有通过标准化评测”。

### `inkos`：最强在“中文网文工程化”

它最有价值的不是 UI，而是把中文长篇网文写作拆成一条明确管线：

- Planner
- Composer
- Architect
- Writer
- Observer
- Reflector / Settler
- Auditor
- Reviser

最值得学的点：

- 明确的长期记忆层：7 个 truth files + 结构化 JSON state
- 输入治理：`author_intent.md`、`current_focus.md`、`chapter_memo`、`context.json`、`rule-stack.yaml`
- writer prompt 不是一句“大模型你来写”，而是大块创作宪法 + 章节备忘契约 + 长度治理 + 题材规则
- auditor 不是模糊评价，而是 33+ 维度连续性检查
- 明确做了“AI 味”检测、hook ledger、支线停滞、角色弧线平坦、节奏单调检查

一句话蒸馏：

> 它把“写一章”定义为“先编译控制输入，再生成，再审计，再修订”。

### `GOAT-Storytelling-Agent`：最强在“规划层层下钻”

它的生成逻辑很清楚：

1. topic
2. book spec
3. chapter outline
4. scene outline
5. scene writing

最值得学的点：

- 从 topic 先生成结构化 book spec，而不是直接写正文
- chapter 再拆到 scene
- `write_a_scene` 会带着总计划和上一场景上下文写
- 用户可以在任意层级介入：题材、章节、场景都能控制

一句话蒸馏：

> 它证明了“先规划到 scene beat，再写正文”会比一把梭稳定得多。

### `writing` benchmark：最强在“评测方法”

它不靠绝对打分，而靠 pairwise comparison：

- 同一组约束
- 两个模型输出
- evaluator 只判断谁更好
- 最后汇总胜率

最值得学的点：

- 对创意写作来说，“A 比 B 好”通常比“给 A 打 8.2 分”更稳
- 适合做 prompt 版本对比

一句话蒸馏：

> 创作优化最好用对比胜率，而不是单篇印象分。

## 三、这些项目的共同结构

把四个仓库放在一起看，它们虽然实现风格不同，但共享一个骨架：

1. **状态分层**
   - 世界观
   - 角色
   - 规则/文风
   - 大纲
   - 当前章节意图
   - 已生成正文

2. **生成前规划**
   - 不是拿 outline 直接写
   - 而是先编译出本章该写什么、不能写什么、该兑现什么

3. **生成后评测**
   - 连续性
   - 角色一致性
   - hook/伏笔
   - AI 腔
   - 节奏
   - 结构完整度

4. **失败后重写**
   - 不是通用润色
   - 而是带着审计意见重写具体问题段

5. **回归与对比**
   - 固定测试集
   - 固定评测器
   - 新旧版本对比

## 四、对你当前项目最有价值的蒸馏

你现在的项目核心不是“没有心智模型”，而是“心智模型没有进入工程闭环”。

当前状态大致是：

- 有 `Skill`
- 有大纲
- 有人物时间轴
- 有 Dify 工作流
- 有心智模型列表

但缺的是：

1. 心智模型没有单独状态层
2. 生成前没有“本章体验编排”
3. 生成后没有“心智模型是否生效”的专门审校
4. 没有固定测试集回归

### 可直接迁移的 6 个设计

#### 1. 新增 `mind_models.md`

不要把心智模型继续塞在 Skill 的表格里。

拆成独立文件，每个模型写成卡片：

- 适用场景
- 触发条件
- 必须出现的文本证据
- 禁止写法
- 常见失败症状
- 纠偏方式

这一步对应 `autonovel` 的 `voice.md` + `CRAFT.md`，也对应 `inkos` 的 writer constitution。

#### 2. 新增“章节心智编排”节点

借 GOAT 的思路，在正文生成前先生成：

- 本章主体验
- 主模型
- 副模型
- scene beats
- 本章必须出现的可见证据
- 章尾应该落在哪种钩子

输出结构化 JSON，而不是直接给正文模型一大段说明。

#### 3. 新增“心智模型审校”节点

借 `autonovel/evaluate.py` 和 `inkos/continuity.ts`：

专门检查：

- 双轨制是否真的有“外表 vs 内心”反差
- 误会是否形成了建立/升级/打断
- 宠物是否真的承担场景功能
- 章尾是否产生追更欲

这一步不要和最终润色混在一起。

#### 4. 把“文风”和“结构”分开评

现在最容易犯的错是：

- 用“去 AI 味”来替代“剧情更有效”

要拆成两类：

- 结构指标：
  - 本章是否推进目标
  - 人物是否越界
  - hook 是否兑现
  - 读者期待是否被延迟或满足

- 表达指标：
  - AI 腔
  - 重复句式
  - 群体反应模板
  - 段落机械平均

#### 5. 建立固定测试集

借 `writing` benchmark 和 `promptfoo` 思路：

选 8-12 条典型细纲，覆盖：

- 日常过渡章
- 初遇暧昧章
- 误会喜剧章
- 商战/权谋章
- 危机转折章

每次改 prompt 或心智模型卡，都跑一遍。

#### 6. 用 pairwise，不要只用主观打分

同一条细纲，跑：

- 旧版 prompt
- 新版 prompt

让评审器只回答：

- 哪一版更想让人追更
- 哪一版主角更鲜活
- 哪一版误会更自然
- 哪一版更不像 AI 拼装

这比“新版 8.4 分，旧版 8.1 分”更可信。

## 五、我建议你下一步怎么改

优先顺序如下：

1. 先整理当前本地系统的状态分层
   - `角色/设定/大纲/心智模型/章节目标/评测`

2. 新建 `mind_models.md`
   - 把现有“心智模型速查表”升级成模型卡

3. 在 Dify 或本地流程中新增 `章节心智编排`
   - 先规划体验，再写正文

4. 新增 `心智模型审校`
   - 把“是否好看”拆成可检查项

5. 做 10 条黄金细纲回归集
   - 每次改都跑

6. 最后再调“去 AI 味”
   - 这一步应该在结构稳定后做

## 六、最终蒸馏结论

### 最值得学的不是“谁写得更像人”

而是：

> 如何把小说创作拆成可控输入、可测中间态、可审计输出、可回滚修订的工程系统。

### 四个项目各自最值得抄的部分

- `autonovel`：评分阈值 + revision loop
- `inkos`：输入治理 + truth files + 中文网文审计维度
- `GOAT-Storytelling-Agent`：scene 级规划
- `writing`：pairwise benchmark

### 对你这个项目最该做的不是继续堆提示词

而是把“心智模型”升级成：

- 一份独立状态文件
- 一个生成前编排节点
- 一个生成后审校节点
- 一套固定回归测试

这样它才会从“作者心得列表”变成“可执行的写作操作系统”。

