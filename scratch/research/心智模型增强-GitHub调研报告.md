# 心智模型增强 GitHub 调研报告

日期：2026-05-10

## 结论摘要

当前项目的“心智模型”问题不是模型数量少，而是缺少工程闭环：模型卡没有触发条件，生成前没有编排节点，生成后没有专门评测，失败后没有定向重写。

GitHub 上可参考的优秀项目给出的共同答案是：

1. 把写作能力拆成多层状态文件，而不是一条长提示词。
2. 把 prompt 变成可测试对象，而不是靠单次体感调参。
3. 每次生成都要有结构化评分和 keep/retry/rewrite 机制。
4. 对“AI 腔、过度解释、节奏重复、角色薄”这类问题做机械检查 + LLM 评审双保险。
5. 优化目标不应是“更会写”，而是“每章是否触发了目标读者体验”。

## 调研对象

### 1. NousResearch/autonovel

地址：https://github.com/NousResearch/autonovel

定位：完整的自动小说生成、修订、排版、插图、音频流水线。

关键机制：

- 五层小说状态：`voice.md`、`world.md`、`characters.md`、`outline.md`、`chapters`，另有 `canon.md` 作为事实真源。
- Foundation 阶段先构建世界、人物、声音、设定，再进入章节生成。
- 每章生成后用 `evaluate.py` 评分；分数低则丢弃重试。
- 评测分两套：机械 slop 检查 + LLM Judge。
- 修订阶段有 adversarial edit、reader panel、brief、rewrite、plateau detection。

对本项目的启发：

- 你的 `赘婿侯门清闲人-Skill.md` 应该拆成“事实层、角色层、心智模型层、章节编排层、评测层”，而不是让一个 Skill 同时承担所有职责。
- “心智模型”应该进入独立的编排产物，类似 `voice.md` 和 `outline.md` 之间的中间层。
- 每章应该有 `mind_model_score`，低于阈值自动重写，而不是只做最终润色。

### 2. promptfoo/promptfoo

地址：https://github.com/promptfoo/promptfoo

定位：LLM prompt、agent、RAG 的自动评测与回归测试工具。

关键机制：

- 用声明式配置批量测试 prompt。
- 支持多模型、多 prompt 版本横向比较。
- 支持 CI/CD，把 LLM 输出当成可回归测试的工程对象。
- 适合做小样本测试集：同一细纲、不同 prompt、不同评分器。

对本项目的启发：

- 建立 10 条“黄金细纲测试集”，每次改心智模型后跑固定用例。
- 指标不要只看主观好坏，要固定化：双轨制有效度、被迫营业感、误会有效度、元宝喜剧存在感、章尾追更力、人物越界率。
- Dify 工作流每次改 prompt 后，应能对比旧版和新版输出，而不是凭单章感觉判断。

### 3. ChainForge

地址：https://github.com/ianarawjo/ChainForge

定位：可视化 prompt 工程与 LLM 响应对比环境。

关键机制：

- 同时测试多组 prompt、模型和参数。
- 用评分函数比较输出质量。
- 可视化 prompt permutations 对结果的影响。

对本项目的启发：

- “心智模型卡”的不同写法应被 A/B 测试，而不是一次性定稿。
- 可以测试三类写法：
  - 标签式：只告诉模型用 M1/M5。
  - 公式式：给触发条件和动作公式。
  - 导演式：输出 scene_plan，再写正文。
- 预期“导演式”最稳定，因为它先规划读者体验，再生成正文。

### 4. DSPy

地址：https://github.com/stanfordnlp/dspy

定位：用程序化模块和优化器替代脆弱手写 prompt。

关键机制：

- 把 LLM 调用拆成模块。
- 用 signature 明确输入输出。
- 用 metric 优化 prompt 或示例。

对本项目的启发：

- Dify 中每个 LLM 节点都应有明确输入输出 schema。
- “心智模型增强”不应该写成散文式系统提示词，而应写成结构化模块：
  - `parse_outline`
  - `select_mind_models`
  - `plan_scene_beats`
  - `draft_chapter`
  - `audit_mind_models`
  - `rewrite_by_brief`
- 每个模块只负责一个判断，减少大 prompt 内部互相抵消。

### 5. Ragas

地址：https://github.com/vibrantlabsai/ragas

定位：LLM/RAG 应用评测与测试集生成。

关键机制：

- 用 objective metrics 评估 LLM 应用。
- 支持测试数据生成。
- 强调 feedback loop。

对本项目的启发：

- RAG 不只要检索“相关”，还要检索后检查是否真的被正文使用。
- 可增加三个指标：
  - `retrieval_usefulness`：检索到的角色/设定是否进入正文。
  - `canon_conflict_rate`：正文是否冲突设定。
  - `mind_model_grounding`：心智模型是否有可见文本证据。

### 6. lechmazur/writing

地址：https://github.com/lechmazur/writing

定位：LLM 创意写作 benchmark。

关键机制：

- 同一组强约束创意元素下，让不同模型写故事。
- 用 pairwise comparison 而非单篇绝对评分。
- 做位置偏差修正和置信区间。

对本项目的启发：

- 心智模型优化不要只让评审模型打 8 分/9 分，容易漂。
- 更可靠的是 pairwise：新版 vs 旧版，同一细纲，评审只回答“哪版更像目标风格、更想追更”。
- 可以对 10 条黄金细纲做双盲对比，得到新版胜率。

### 7. LangGraph

地址：https://github.com/langchain-ai/langgraph

定位：长时、有状态 agent 工作流图。

关键机制：

- 状态持久化。
- human-in-the-loop。
- 可观测执行路径。
- 适合长流程、多阶段 agent。

对本项目的启发：

- 当前 Dify 能跑 MVP，但如果后续要做长篇连续生成，必须有状态：
  - 已揭示信息
  - 伏笔账本
  - 角色好感度
  - 已用过的章尾钩子
  - 近期重复笑点
  - 心智模型使用频率
- 没有状态，模型会重复“误会、宠物、神吐槽”的同一种用法。

## 对当前项目的诊断

当前 `赘婿侯门清闲人-Skill.md` 的强项：

- 人物时间轴清楚。
- 防幻觉约束强。
- 角色白名单可执行。
- 第一卷细纲锚点较明确。
- 有基础的心智模型列表。

短板：

- 心智模型只是“标签”，不是“可执行动作”。
- 没有按章节类型选择模型的策略。
- 没有生成前的 scene beat 编排。
- 没有模型生效评测。
- Dify 工作流仍混有 `沈清舟/萧红玉` 旧项目硬编码。
- 纠偏润色节点会改句子，但很难修结构。

## 优化方案

### 方案 A：最小可落地版

适合继续用 Dify。

新增 2 个节点：

1. `章节心智编排`
2. `心智模型审校`

流程变为：

```text
细纲解析
→ 设定检索
→ 人物白名单
→ 章节心智编排
→ 正文生成
→ 心智模型审校
→ 定向纠偏重写
→ 最终输出
```

`章节心智编排` 输出：

```json
{
  "reader_effect": "本章要让读者觉得男主越想躲越被推上台",
  "primary_model": "M1 双轨制男主",
  "secondary_models": ["M5 误会导致型幽默", "M4 宠物喜剧工具"],
  "scene_beats": [
    {
      "scene": "布庄消息扩散",
      "required_effect": "外人恭维，顾长风表面淡定，内心崩溃",
      "visible_evidence": ["短句应付", "内心OS", "牛壮添乱"]
    }
  ],
  "ending_hook": "顾长风刚想躲，新麻烦进门"
}
```

`心智模型审校` 输出：

```json
{
  "mind_model_score": 7.2,
  "failed_models": [
    {
      "model": "M5 误会导致型幽默",
      "problem": "误会只有一句旁白，没有升级过程",
      "fix": "增加商会成员误以为顾长风要借侯府压价的对话"
    }
  ],
  "rewrite_brief": [
    "保留剧情主线",
    "重写第二场，让误会有建立、升级、打断",
    "结尾改成可见动作，不要纯心理"
  ]
}
```

### 方案 B：工程增强版

适合在 Dify 外加本地脚本。

新增：

- `eval_cases/`：10 条黄金细纲。
- `eval_outputs/`：保存每次生成结果。
- `mind_model_eval.py`：机械检查 + LLM Judge。
- `prompt_versions/`：保存不同心智模型提示词版本。

核心指标：

```text
role_whitelist_pass: true/false
forbidden_name_count: number
dialogue_density: %
os_count: number
mind_model_score: 0-10
reader_hook_score: 0-10
ai_slop_count: number
setting_conflict_count: number
```

优化方法：

- 每次改 prompt，跑 10 条细纲。
- 新版平均分必须超过旧版，且人物越界不能增加。
- 对同一细纲做 A/B pairwise。

### 方案 C：长篇自动化版

适合后续做真正的“小说蒸馏系统”。

借鉴 autonovel，把项目拆成状态文件：

```text
canon.md              事实真源
characters.md         角色卡
timeline.md           出场时间轴
mind_models.md        心智模型卡
chapter_state.json    当前章节状态
foreshadowing.md      伏笔账本
hook_ledger.md        章尾钩子账本
style_guardrails.md   风格与禁忌
eval_cases/           回归测试集
```

每章生成后回写：

- 新增事实
- 角色关系变化
- 已用笑点
- 已揭示信息
- 伏笔新增/回收
- 本章使用的心智模型

这样才能避免长篇后期模型遗忘、重复、提前泄密。

## 推荐路线

优先做方案 A，再补方案 B。

原因：

- 你现在最大痛点是“心智模型不生效”，不是缺完整自动小说系统。
- Dify 当前结构已经有解析、检索、生成、纠偏，插两个节点成本最低。
- 先用第2章、第3章、第4章做连续测试，能很快看出增强是否有效。

第一步必须先修旧项目污染：

- `Dify_MVP_工作流配置.yaml` 中 `沈清舟/萧红玉` 硬编码要替换为当前项目变量。
- 人物 core list 改成从 Skill/白名单传入，不要写死。

第二步扩写 `心智模型速查表`：

- 每个模型改成模型卡。
- 每张卡包含触发条件、文本证据、失败症状、纠偏动作。

第三步增加 `章节心智编排`：

- 不直接让模型写。
- 先让模型决定本章读者体验和场景 beat。

第四步增加 `心智模型审校`：

- 专门检查模型是否生效。
- 输出 rewrite brief，再交给纠偏重写。

## 最小验收标准

用第2章细纲连续生成 3 次，新版必须满足：

1. 无未授权实名人物。
2. 每版都有可见的双轨制反差。
3. 每版都有一个完整误会链：建立、升级、打断或暂缓揭示。
4. 元宝不是摆设，必须制造一次可见小事故。
5. 结尾不是纯心理，不是谜语人，而是新麻烦进门或命令落下。
6. 读者评分中“追更意愿”不低于 7/10。

