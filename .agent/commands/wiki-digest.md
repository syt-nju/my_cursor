# Wiki Digest

把一篇或多篇文章、论文或长文摄入 Karpathy 式 LLM Wiki。一次调用可以带一批来源。

这不是普通摘要命令，也不是「一篇来源生成一篇 Wiki 文章」的发布器。前台页面按对话组织，不按来源拆页。目标是：

```text
一批来源
  → 逐篇确认身份 / 查重 / 抓取
  → 新来源写入 immutable raw（已有 raw 不覆盖、不重抓）
  → 追加 wiki-log（Disposition: Interview）并提交 raw
  → 围绕用户当前问题 interview
  → 用户换题或要求写回：主对话立刻答新问题，后台 subagent 编译上一题
  → subagent: note + proof + lint + 提交并推送
```

## 首要原则

执行前必须读取并遵循：

```text
.cursor/skills/karpathy-llm-wiki/SKILL.md
.cursor/skills/karpathy-llm-wiki/references/background-compile.md
```

`/wiki-digest` 从本会话起开启后台写回，不必再问「要不要写 note」。

**换题就是 review。** 不要停下来出 review plan、等人确认。人的把关发生在追问和纠正里。

主对话只答当前问题。禁止在主回合创建或修改 `_wiki/`、`_data/wiki_proofs/`，或为 note 编译追加 `wiki-log.md`。新 raw 入库和 Interview log 仍由主对话立刻提交。发现自己在主对话里写 note，停下来改成 spawn。

写回必须用 Task `generalPurpose`，`run_in_background: true`。不要等、不要轮询。同一 topic 同时只跑一个编译 subagent；若已有在跑，继续答新问题并积压 packet，完成后把未写回的线程一次性交给下一个 subagent。

用户侧最多一句「上一题在写回」，然后立刻答新问题。若用户只说写回、没有新问题，告诉他下一问可以直接说；不要在主对话编译。

如果 command 与 skill 存在冲突：raw 摄入与提交以本 command 为准；换题写回以 skill 的 Background write-back 为准，不要用阻塞式 review plan 盖掉它。

必须坚持 Karpathy LLM Wiki 的三层结构：

- `raw/`：完整、忠实、不可修改的来源层，是事实依据。
- `_wiki/`：前台 topic note，按用户真实问题和理解链路组织，不按来源机械组织。
- `_data/wiki_proofs/`：后台 proof index，负责把 note 里的重要说法追溯到 raw 小节、表格、段落或短摘录。
- schema / command：规定摄入、查询、维护、验证和提交边界。

Wiki 的产品目标是双重的：

- 前台顺读：按用户主线上的切法记下矫正后的心智模型，读者背景按用户本人来想。顺手追问不成节。
- 后台回查：agent 可以通过 proof index 找回说法的 raw 依据。

链接只能补充理解，不能替代正文逻辑。正文不要为了展示 citation 而变得卡顿；精确 proof 默认放后台。

**新来源必须立即进入 raw，并在 raw 阶段提交推送。** 当前问题还在追问时不要固化这一题。用户换到下一题，就是对上一题的确认：主对话立刻答新问题，后台写回上一题并 push。一批来源只做一场连续 interview；不要按篇拆前台页，也不要按篇各走一遍 note 编译。

**自动 push 是本命令的常设授权。** `/wiki-digest` 一旦开启，raw ingest、后台 note 编译、以及用户要求改现网笔记，lint 通过即 commit 并 push。不要等用户再说「push」。全局「未经明确要求不 push」不适用于 `syt-nju.github.io/` 里的这些 wiki 文件。digest 写错了再改即可，不要天天停下来等口头授权。禁止 force-push。

## 输入

用户可以提供一篇或多篇来源，每一项可以是：

- URL
- 本地 Markdown、纯文本、HTML 或 PDF 文件
- 已存在的 `raw/` 路径
- 直接粘贴的正文

推荐调用形式：

```text
/wiki-digest <URL 或路径> [<URL 或路径> ...]
```

如果没有提供来源，先询问用户。某一项来源身份不唯一时，最多给出 3 个候选并等待确认，不要猜测；不要因为其中一项身份不清就丢弃整批已确认的来源。

## 语言约定

- `raw/` 永远保持来源原语言和原意，不翻译，不用摘要替代原文。
- `_wiki/` 页面以中文为主。
- 人名、论文标题、模型名、数据集名、方法名、产品名、API、代码和命令保留英文。
- 已有 Wiki 页使用其他语言时，更新前先判断是否应该保持页面现有语言；不要在同一段落中无规则混写。
- command 的交互和最终汇报全部使用中文。

## 仓库约定

默认站点根目录：

```text
syt-nju.github.io/
```

关键路径：

```text
raw/<topic>/<published-date>-<slug>.md
_wiki/<topic>/<slug>.md
_data/wiki_proofs/<topic>.yml
_data/wiki_topics.yml
wiki-log.md
```

现有 Jekyll 页面会从 `_data/wiki_topics.yml` 和 `_wiki/` 自动生成 Wiki 索引和搜索数据，不要为了新增文章手改 `_pages/wiki.md` 或 `_pages/wiki-search.json`。

## 页面角色约定

- `_wiki/<topic>/overview.md` 默认是 topic 的**前台主笔记**：按用户的思路记下矫正后的心智模型。假定读者背景相近。每个 `##` 只对应主线上的一刀，不是每一句顺手追问。
- 节标题用用户的切法（`sampled-token v.s. RL 正则项`），不要写成讲义题（`成本为什么像 RL 正则`）。
- 你随口带出的词、用户顺手问、答案只是「管线指标 / 不是这条损失」：不成节。相关附属最多并进主线一两句。
- 不要写一段把各节答案再缩一遍的 Overview，也不要在正文里再列一遍目录。标题下的 `summary` 负责一句话定位；单篇文章的 topic 由侧边栏用各节 `##` 当目录。不要用 `### 页面标题` 把已经删掉的 Overview 槽再占回来。
- 用户只叫改表述或删一节：原地改那几句。禁止整篇重写、禁止为了 `{#id}` 加回或重排标题。
- 机制、损失、训练脚本怎么改：必须能在本 topic 的 `raw/`（或用户指定的权威材料）里指到段落。指不到就说「raw 里没有」，不要把 reverse KL 演成 GRPO/PPO 主公式。
- 对话里用户没有复述「我的理解是…」、也没有质疑，视为认可，正文照写。禁止编译时偷偷改得「更正确」。但 agent 硬编的 loss / 管线不是认可，写回时删掉。
- 节首直接写结论。质疑过的区分嵌进论证（计算路径相同，角色不同），不要用「容易把 A 听成 B」「容易和邻居混」「容易以为」当节首警告。
- 前台不点名文献，不写「原文」。观点不一致时写「观点不一致」加两边实质主张，不要「一边是 / 另一边是」。来源放文末 Sources 和 `_data/wiki_proofs/`。
- 表述用能核对的对象：学生已经生成的前缀、学生 support 里的 token、rollout 里出现的前缀、轨迹长度、top-k 重合、概率质量、显存里的 $V$ 维分布。禁止用走到 / 落到 / 落在 / 拉 / 收 / 漂 / 拧 顶替这些对象。写完整命题，不要口号。
- supporting page 只是例外：当某个概念被多处反复复用，或会让 overview 过长时才拆。
- 每次 ingest 都要检查现有 note 是否因新的对话理解而需要重写，而不是只在末尾追加。

## 完整工作流

### 1. 确认来源身份

先轻量确认来源的唯一身份：

- 标题
- 作者或组织
- 原始 URL / 本地 origin
- 发表日期
- 当前版本
- 来源类型

论文优先使用官方来源确认身份，例如 arXiv、OpenReview、ACL Anthology、PMLR、CVF、会议或期刊官网。博客优先使用作者官网或原始发布站点。

如果来源身份已经由明确 URL、文件路径或完整正文唯一确定，不要做无意义的大范围搜索。

### 2. 许可证与全文策略

**默认保存完整正文，不因许可证向用户确认。**

- raw 头仍记录 `License`（能查到就写，查不到写 `Unknown`），但许可证**不是**停顿门。
- 不询问「全文 / 摘录 / 停止」。
- 不因 arXiv non-exclusive、默认版权或未知许可证改存摘录或中止 ingest。
- 仅当用户**主动**要求改存摘录或停止时，才偏离全文默认。

### 3. 读取现有 Wiki 并归类

读取：

```text
_data/wiki_topics.yml
wiki-log.md
```

然后搜索全部 `_wiki/` 和 `raw/`：

- 来源 URL
- 准确标题
- 标题别名
- 核心概念及同义词
- 作者或系统名称

归类规则：

- 自动选择最匹配的现有 topic，并在 interview 开头说明归类理由。
- 如果需要新增 topic，必须先向用户确认 topic 的 slug、中文标题和描述。
- 不要为了容纳一篇来源创建过窄的 topic。
- 一个来源可以影响多个 topic 下的 Wiki 页面，但 raw 只放在主要 topic 下。
- 一批来源默认归入同一个主要 topic。若需要新增 topic，必须在写入任何 raw 之前向用户确认 slug、中文标题和描述。

### 4. 处理重复与版本

禁止覆盖或修改已有 raw。一批来源里的查重按项处理，不要因为某一项重复就中止整批。

- **完全重复**（相同 URL 或同一版本的相同标题）：跳过抓取和保存，复用已有 raw，并在随后的综合 interview 里纳入。
- **新版本**：保存为新文件，不覆盖旧 raw。使用能唯一表示版本的文件名，例如：

```text
raw/<topic>/<published-date>-<slug>-v2.md
```

- **同主题但不同来源**：作为独立 raw 继续。
- 只有在「新版本 vs 独立来源」无法从 URL、日期或版本号判断时，才向用户确认这一项；其余项继续入库。

### 5. 获取完整来源

对本批每一项分别获取。已在 `raw/` 中的来源跳过本步。

按输入类型选择方式：

- URL：优先获取正文而不是搜索摘要；清除导航、推荐列表和广告等非正文噪声。
- PDF：使用 PDF skill 读取；如果存在官方 HTML 版，可结合 HTML 结构恢复章节，但不得漏掉 PDF 独有内容。
- arXiv：可使用 deepxiv 获取结构和章节，但 raw 应保存完整可获得正文，而不是只保存 brief。
- 本地文件：直接读取，不通过模型记忆转述。
- 粘贴文本：忠实保存用户给出的内容，并将 origin 标记为用户提供。

访问受阻时：

- 保存所有实际获得的内容。
- 标记 `Completeness: Partial`。
- 写清 retrieval failure。
- 后续 Wiki 不得推断缺失章节的内容。

### 6. 保存 immutable raw

路径格式：

```text
raw/<topic>/<published-date>-<slug>.md
```

发表日期未知时：

```text
raw/<topic>/<slug>.md
```

raw 文件头必须包含：

```markdown
# 来源原始标题

> Source: <URL 或 origin>
> Author: <作者或组织>
> Collected: <YYYY-MM-DD>
> Published: <YYYY-MM-DD 或 Unknown>
> License: <许可证或 Unknown>
> Completeness: <Complete 或 Partial>
> Retrieval note: <Partial 时必填；Complete 时可记录抓取方式>
```

随后保存来源正文。规则：

- 保持来源语言。
- 保持原始论证、数字、日期、引语和章节关系。
- 可删除站点导航等噪声，但不能为了缩短而删除正文论据。
- 不修改任何已有 raw。
- 已存在的 raw 不重抓、不重写。
- 本批所有新 raw 写完后，先提交 raw，再进入综合 interview。不要先写 `_wiki/`。

### 6b. 提交 raw

新 raw 一经保存，立即追加 wiki-log 并提交推送。此提交**不得**包含 `_wiki/` 或 `_data/wiki_proofs/`。

若本批没有新 raw（全部已在 `raw/` 中），跳过本次提交，直接进入综合 interview。

wiki-log 追加：

```markdown
## <YYYY-MM-DD> ingest | <本批短标题>
- Disposition: Interview
- Topic: <topic>
- Raw: raw/<topic>/<source-file>.md
- Raw: raw/<topic>/<another-source>.md
- Note: raw-only commit; frontend notes wait for the next question switch
```

多项 raw 写成多行 `Raw:`。禁止修改或重排旧 log。

Git 规则与第 11 节相同，但暂存范围仅限：

```bash
git add -- <new-raw-files...> wiki-log.md
```

若用户已确认新增 topic，可将 `_data/wiki_topics.yml` 纳入这次提交。

commit message：

```text
feat(wiki): Ingest raw <short-batch-title>
```

若用户不要某批 raw：已提交的 raw 保留；询问是调整摄入还是仅保持 raw。不要擅自删除已提交 raw。

### 7. Paper brief / interview

读取本批全部 raw（含本批复用的已有 raw），并结合现有 Wiki 与 proof index，围绕用户**当前这一题** interview。目标不是写页面，而是帮用户把材料读懂：

- 这批来源分别能回答用户正在问的哪个问题？
- 用户可能混淆了哪些概念、实验设置、指标或适用边界？
- 哪些结论只是某篇来源的内部设定，不能直接泛化？
- 来源之间何处互相支持、补充或冲突？
- 哪些数字、表格、实验或段落未来可能成为 note 的 proof？
- 它是否改变已有 topic note 的解释方式？

同一条线上的追问，继续 interview，不要写回当前未完成的题。先打开 raw 再答。讲解口吻和前台 note 相同：完整命题、可核对对象，不把公式说成走到/落到/拉/漂。来源没写的训练器接法不要补。用户质疑时，在对话里点明混点并当场矫正；没有质疑、也没有复述「我的理解是…」，视为接受——硬编的公式除外。不要按来源各写一份摘要页来代替这场对话。

### 8. 换题即写回

用户明显换题，就是对上一题的确认。不要再问「要不要写 note」，也不要出 review plan。

**要 spawn（上一题已有可用结论，且是主线上的一刀）：**

- 新问题是新的切法、决策或机制，不是你提起一个词之后的顺手追问
- 用户说写回、阶段性写回、编译、compile
- 用户离开研究（渲染、Pages、别的 topic），但还有未写回的研究结论

**不 spawn：**

- 同一条线上的追问（例如「所以最便宜的就是 sampled-token？」）
- 你提到 clip / 某个诊断量，用户问「这是啥」，答案是管线指标、不是主线损失
- 上一题还没有可用 framing
- 纯站点 / CSS / 构建调试，且没有待写回的研究结论

站点调试不是 note section。若仍有未写回的研究结论，先 spawn，再在主对话修 bug。

同一 topic 同时只允许一个编译 subagent。已有在跑时：主对话继续答，把新结案打成 pending packet；完成后把积压线程一次性交给下一个 subagent。不要并行改同一篇 `overview.md`。

Spawn：Task `generalPurpose`，`run_in_background: true`。把冻结 packet 写进 prompt，并令其阅读 `.cursor/skills/karpathy-llm-wiki/references/background-compile.md`。Packet 必须包含已结案问答、`section_id`、raw 路径、Disputed 边界；subagent 没有主对话上下文，禁止再 interview。

主对话立刻答新问题。用户侧最多一句「上一题在写回」。

### 9. Disposition（写给 subagent，不是停顿门）

每条已结案线程选一种，放进 packet：

- **Interview**：仍在当前题上追问；不要 spawn 这一题。
- **Update note**：新增或重写 `_wiki/<topic>/overview.md` 中的一个 question-driven section。
- **Update proof**：前台几乎不用改，但要补 `_data/wiki_proofs/<topic>.yml`。
- **Supporting page**：确实需要新建或更新概念、比较、disputed 或系统页。
- **Disputed**：写清分歧，proof index 留双方证据。
- **No material**：没有值得进入知识层的新内容；保留 raw。

一批来源仍是一场连续 interview。不同 note section 可以有不同动作。raw 已在第 6b 步提交，不构成「主对话可以开始写页面」的许可。

示例 packet 动作：

```text
总体 disposition: Update note
- Update note: _wiki/on-policy-distillation/overview.md#teacher-signal-granularity
- Update proof: _data/wiki_proofs/on-policy-distillation.yml#teacher-signal-granularity
- Disputed: agent-training/sft-vs-rl.md
```

### 10. 编译、lint、提交

换题写回由 subagent 执行。用户要求改现网笔记时，主对话可以直接改、lint、commit、push，不要再等一句「push」。编译规则、front matter、proof、wiki-log、lint 和 git 见：

```text
.cursor/skills/karpathy-llm-wiki/references/background-compile.md
```

新增 topic 仍须在写入任何 raw 之前向用户确认 slug、中文标题和描述。subagent 不得擅自新增 topic。

### 11. 精确提交（主对话只做 raw）

提交分两次，规则相同，执行者不同。

1. **Raw 提交**（第 6b 步，主对话）：新 raw 保存后立即进行。
2. **Note 提交**：换题写回后（subagent），或用户要求改现网笔记后（主对话），lint 通过即 commit 并 push，不等「push」。不得把未改动的 raw 再次加入。

Git 安全规则（raw 与 note 相同）：

1. 在 `syt-nju.github.io/` 内检查 branch、status、diff 和最近提交风格。
2. 检查暂存区：
   - 暂存区为空：继续。
   - 已有本次 ingest 的文件：纳入后续 diff 检查。
   - 已有任何无关 staged 文件：停止并报告。不要 unstage、stash 或把它们带进 commit。
3. `git fetch origin` 并比较当前分支与远端：
   - 远端未前进：继续。
   - 远端已有新提交：停止并报告，不自动 rebase、merge、stash 或 force push。
4. 明确列出本次提交触及的文件。
5. 只使用精确路径暂存。

Raw 提交：

```bash
git add -- <new-raw-files...> wiki-log.md
```

Note 提交：

```bash
git add -- <wiki-files...> <proof-index> wiki-log.md
```

若本次才改 `_data/wiki_topics.yml`，将其加入对应那一次提交。没有改动的路径不要加入命令。

6. **禁止使用 `git add -A`、`git add .` 或 stash 隔离。**
7. 不修改、不清理、不提交其他任务留下的 staged、unstaged 或 untracked 文件。无关 unstaged / untracked 文件可以保留，不影响精确路径暂存。
8. 提交前用 `git diff --cached` 确认只有本次文件；只要出现一个无关文件就停止。
9. commit message 保持简短：

```text
feat(wiki): Ingest raw <short-batch-title>
feat(wiki): Digest <short-note-or-topic>
```

10. commit 后立刻正常 push，不使用 force 参数，也不再问要不要推。
11. push 后再次运行 `git status`，确认其他未提交文件仍保持原状。

### 12. 交付

按当前停在哪一步汇报，不要假装 note 已经在主对话写完。

Raw 提交之后、interview 进行中：

- 本批来源标题和 raw 路径（标明新建 vs 复用）
- raw commit hash 和 push 状态
- 正在答的问题；上一题若已 spawn，只提一句写回中
- 综合 brief 里对用户当前问题的回答

不要重复输出整篇 Wiki 正文。subagent 完成后用它自己的结果汇报 note / proof / lint / commit，主对话不要轮询。

## 反面教训

1. **只存 raw 且不再 interview**：raw 可以先入库，但随后必须围绕用户问题对话；不要把 Wiki 退化成批处理资料库。
2. **一份来源固定建一篇页面**：会把 Wiki 变成文章收藏夹；一批来源默认一场 interview、一个或少数 note section + proof entry。
3. **用摘要代替 raw 全文**：失去事实依据，后续无法重新编译或核验。
4. **覆盖旧 raw**：破坏 immutable source of truth；新版本必须新增文件。
5. **静默解决冲突**：冲突是知识，不是噪声；必须保留来源和分歧。
6. **只追加不重写**：当用户理解被修正时，应重写对应 note section，而不是在后面补一个相互打架的新段落。
7. **把 review 做成第二份 plan UI**：人的 review 是换题和纠正；没换题、没纠正就不要固化**当前**题，但上一题该写回。
8. **为许可证停顿或改存摘录**：默认全文入库；License 只作元数据记录。
9. **为了凑页面而强行 Supporting page**：没有稳定对话沉淀就用 `Interview` 或 `No material`。
10. **把无关改动一起 commit**：只能精确暂存本次 ingest 文件，不能碰其他未提交工作。
11. **把 overview 写成论文 / 系统列表**：overview 是 topic note，不是来源盘点。
12. **默认一篇来源生成一个系统页**：系统页必须有复用价值；否则信息进入 note section 或 proof index。
13. **按来源目录拆页**：单篇的章节、默认实现、一次实验或应用案例往往不是用户真正关心的问题。
14. **为尚未摄入的论文预建空壳**：等第二篇来源真正需要这条切分时再拆。
15. **只加新页、不回头改 note**：新来源可能证明旧解释不再好，应重写 note 的相关段落。
16. **前台点名文献或写原文链接**：读者要的是心智模型；来源放文末和 proof index。
17. **因为来源变多就按篇拆 digest 或拆页**：一次调用可以进多篇；页面组织靠对话，不靠来源篇数。
18. **把 raw 提交当成主对话可以写 note 的许可**：raw 提交只保存事实依据；当前题还在追问时不要固化这一题。
19. **用 `\[` 或 `\(` 写公式**：Kramdown 会剥掉反斜杠，MathJax 看不到公式。用 `$` / `$$`。双引号 YAML 里的 `\(` 还会让 Pages 构建失败。
20. **把 `{#id}` 写在段内 `**term**` 后面**：Kramdown 只在标题行认 heading IAL，页面上会露出 `top-k {#top-k}` 这种原文。锚点只能写 `### term {#id}`。
21. **换题后在主对话里编译 note**：必须后台 spawn；主对话立刻答新问题。
22. **写回时卡住不答新问题**：不要等 subagent，不要为了 review plan 把已经问完的题再问一遍「要不要写」。
23. **用自造隐喻或动作词复述公式**：不要写「走到的前缀」「落到不可信区域」「长程一漂」「把 $\pi_\theta$ 往 $\pi_{\mathrm{teacher}}$ 拉」；写学生已经生成的前缀、support、轨迹长度、top-k 重合。
24. **编译时偷偷改用户已接受的理解**：没质疑就照写。质疑过的区分嵌进论证，不要当节首警告牌。矫正发生在对话里。
25. **写一段把各节再缩一遍的 Overview，或在正文里再列目录**：标题下已有 `summary`；单篇 topic 的目录在侧边栏，由各节标题生成。也不要用 `### 页面标题` 把 Overview 槽再占回来。
26. **把顺手追问做成独立节**：你提起一个词、用户问一句、答案是管线指标——不要进目录。标题要跟用户的切法，不要「为什么像…」讲义腔。
27. **写完 note 等用户说 push**：digest 会话里写回即推。错了再改，不要天天停下来等口头授权。
29. **用户只叫改表述，整篇重写并重排标题**：改哪句动哪句。禁止为了术语锚点加 `### 页面标题`，那就是把 Overview 槽加回来。
30. **来源没写就把 loss 演成 GRPO/PPO**：用户问怎么改脚本，先指 raw 段落。raw 只有「换 regularizer / 设 $A_t=-\mathrm{KL}$ 再走 IS」就只写这些。禁止补一份来源没有的 GRPO 主公式。
