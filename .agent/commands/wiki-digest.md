# Wiki Digest

把一篇文章、论文或长文摄入 Karpathy 式 LLM Wiki。每次调用只处理一个来源。

这不是普通摘要命令，也不是「一篇来源生成一篇 Wiki 文章」的发布器。目标是：

```text
完整来源
  → immutable raw
  → 理解来源中的知识增量
  → 更新相关的主题总结、概念页、比较页或综合页
  → 维护交叉链接、来源关系与矛盾记录
  → lint
  → 精确提交并推送
```

## 首要原则

执行前必须读取并遵循：

```text
.cursor/skills/karpathy-llm-wiki/SKILL.md
```

如果 command 与 skill 存在冲突，以本 command 中更具体的 ingest 流程和人工确认门为准。

必须坚持 Karpathy LLM Wiki 的三层结构：

- `raw/`：完整、忠实、不可修改的来源层，是事实依据。
- `_wiki/`：LLM 维护的知识层，按概念和主题组织，不按来源机械组织。
- schema / command：规定摄入、查询、维护和验证行为。

**新来源必须立即编译进 Wiki。** 周期任务适合做 semantic lint 和健康检查，不应成为正常 ingest 的替代品。

## 输入

用户可以提供以下任一种来源：

- URL
- 本地 Markdown、纯文本、HTML 或 PDF 文件
- 直接粘贴的正文

推荐调用形式：

```text
/wiki-digest <URL、文件路径或粘贴正文>
```

如果没有提供来源，先询问用户。来源身份不唯一时，最多给出 3 个候选并等待确认，不要猜测。

## 语言约定

- `raw/` 永远保持来源原语言和原意，不翻译，不用摘要替代原文。
- `_wiki/` 页面以中文为主。
- 人名、论文标题、模型名、数据集名、方法名、产品名、API、代码和命令保留英文。
- 已有 Wiki 页使用其他语言时，更新前先判断是否应该保持页面现有语言；不要在同一段落中无规则混写。
- command 的交互、review plan 和最终汇报全部使用中文。

## 仓库约定

默认站点根目录：

```text
syt-nju.github.io/
```

关键路径：

```text
raw/<topic>/<published-date>-<slug>.md
_wiki/<topic>/<slug>.md
_data/wiki_topics.yml
wiki-log.md
```

现有 Jekyll 页面会从 `_data/wiki_topics.yml` 和 `_wiki/` 自动生成 Wiki 索引和搜索数据，不要为了新增文章手改 `_pages/wiki.md` 或 `_pages/wiki-search.json`。

## 页面角色约定

- `overview.md` 是 topic 的**问题地图**：写核心问题、稳定主张、主要分歧、边界与通往深层页面的阅读路径。
- `overview.md` 不是论文列表、系统清单、时间线，也不是每次 ingest 粘贴系统摘要的地方。
- 概念页围绕一个概念、机制或设计维度跨来源综合。
- 比较页 / disputed 页负责方法对比或保留冲突主张与证据。
- 系统页是必要的，但只是二级入口：当某个命名系统、框架、benchmark 或 artifact 会被反复引用，且其架构、协议或实验细节需要作为证据锚点时，可以创建系统页。
- 不要为了每一篇来源默认创建系统页；如果知识能自然进入概念页、比较页或 disputed 区域，就不要新建系统页。
- 页面切分必须对应**领域共同问题**，而不是当前来源的章节、实验或默认实现。单篇里的细节常常只是该文的局部关心点。
- 每次 ingest 都要重新检查现有页面设计：可以合并、拆分或重命名，而不是默认只加新页。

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

- 自动选择最匹配的现有 topic，并在 review plan 中说明理由。
- 如果需要新增 topic，必须先向用户确认 topic 的 slug、中文标题和描述。
- 不要为了容纳一篇来源创建过窄的 topic。
- 一个来源可以影响多个 topic 下的 Wiki 页面，但 raw 只放在主要 topic 下。

### 4. 处理重复与版本

如果发现相同 URL、相同标题或高度相似来源：

- 展示匹配到的 raw 和 Wiki 页面。
- 说明它是：
  - 完全重复
  - 新版本
  - 同主题但不同来源
- 询问用户是停止、保存新版本并更新知识，还是作为独立来源继续。

禁止覆盖或修改已有 raw。

新版本使用新的稳定文件名，例如：

```text
raw/<topic>/<published-date>-<slug>-v2.md
```

或使用能唯一表示版本的日期 / 版本号。

### 5. 获取完整来源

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
- raw 保存后才进入知识编译阶段。

### 7. 提取知识增量并检查页面设计

读取完整来源，并结合现有 Wiki 回答：

- 来源提出了什么新主张、概念、事实或方法？
- 哪些内容补强现有结论？
- 哪些内容挑战或推翻现有结论？
- 哪些内容只是来源特有细节，应折叠进现有概念页或留在 raw？
- 哪些关联应通过 cross-link 显式建立？

然后做**页面设计检查**，不要按来源目录拆页：

- 轻量对照相邻材料（survey、领域常用分类、已有 Wiki 页、后续工作会沿哪条轴引用本文），判断领域真正反复关心的问题是什么。这是为了定切分，不是把相邻材料一起 ingest。
- 独立成页的标准：后续来源会自然更新这一页。它应是可复用的设计维度、方法比较或争议，而不是本章节、一次实验、默认超参、trick 清单或应用案例。
- 来源的默认实现、操作 recipe、个案实验，默认写成现有概念页里的「操作要点」或证据段。
- 不要为尚未摄入的论文预建空壳。第二篇来源真正需要这条切分时再拆。
- 若现有页面是按更早一篇文章的章节长出来的，这次应考虑合并、拆分或重命名，使地图回到领域问题。

不要按来源章节顺序机械复述。Wiki 的组织单位是知识，不是文档。

### 8. 决定 disposition

必须明确选择一种：

- **New**：创建新的主题总结、概念页、比较页或综合页。
- **Update**：把知识合并进一个或多个现有页面。
- **Disputed**：新来源与现有来源冲突；保留双方主张和来源，不替用户偷偷裁决。
- **No material**：来源没有值得进入知识层的新内容；保留 raw，但不强行创建页面。

一份来源可以同时对不同页面产生不同动作，例如：

```text
总体 disposition: Update
- Update: deep-search/task-synthesis.md
- New: deep-search/answer-hit-time.md
- Disputed: agent-training/sft-vs-rl.md
```

不要默认「一份 raw = 一篇 Wiki 页」。单个来源可能更新多个页面，也可能不创建任何页面。一次 ingest 也可以重构已有页面：把被前一篇带歪的页合并回去，或在新来源证明某维度会被反复引用时才拆开。

### 9. 人工 review gate

完成来源读取、raw 保存、知识增量分析和 disposition 判断后，**停止写入 `_wiki/`**，向用户展示：

```text
来源确认
- 标题
- 作者 / 站点
- 发表时间
- raw 路径
- 完整性与 License 记录（非确认项）

关键知识增量
- 3–7 条最重要的新信息

建议归类
- topic
- 归类理由

建议 disposition
- New / Update / Disputed / No material
- 判断理由

拟修改页面
- 新建：...
- 更新：...
- 合并 / 拆分 / 重命名：...
- 新增交叉链接：...
- 不修改：...

页面设计检查
- 对照过哪些相邻材料（可轻量；不是把它们一起 ingest）
- 每个拟新建页面为什么是领域共同问题，而不是本稿章节
- 本篇哪些细节已折叠进概念页，或推迟到更多来源后再拆
- 现有页面是否因过拟合更早来源而需要重构

Overview 影响检查
- 是否需要更新 overview？默认否
- 如果需要，说明它改变了哪个主题问题、稳定主张、分歧、边界或阅读路径
- 如果只是新增一篇论文或系统摘要，不应更新 overview；改写为概念页、比较页、disputed 页或必要的系统页

风险与待确认
- 与现有结论的冲突
- 证据不足
- 可能的过度拆页或过度合并
- 可能把 overview 写成来源盘点或系统列表
- 可能按来源目录拆页，或为尚未摄入的论文预建空壳
```

然后明确询问用户是否按该计划继续。

用户没有确认前：

- 不创建或修改 `_wiki/`。
- 不修改 `_data/wiki_topics.yml`，除非用户已经确认新增 topic。
- 不修改 `wiki-log.md`。
- 不 commit，不 push。

如果用户否决：

- 保留已经确认摄入的 raw，但不提交。
- 询问是调整计划、仅保留 raw，还是删除本次尚未提交的 raw。
- 不擅自选择。

### 10. 编译 Wiki

用户确认后，根据计划创建或更新 `_wiki/<topic>/<slug>.md`。

每个页面必须使用合规 front matter：

```yaml
---
title: "..."
topic: <topic-slug>
summary: "适合搜索结果展示的一句话中文摘要"
lang: zh-CN
updated: YYYY-MM-DD
order: <topic 内正整数>
sources:
  - title: "来源标题"
    url: "https://..."
raw:
  - raw/<topic>/<source-file>.md
---
```

知识编译规则：

- 综合所有相关 raw，不只依据本次来源。
- 先保留现有页面中仍被证据支持的内容，再合并新知识。
- 页面按问题、概念、因果关系、方法比较或演进脉络组织。不要按来源章节复制成一组新页面。
- overview 只在主题地图变化时更新：新子问题、新稳定主张、新争议、新边界或新的重要导航关系。不要因为新增来源而在 overview 里追加长段系统摘要。
- 系统页可以创建，但必须说明其作为证据锚点的价值；系统页承载架构、协议、实验数字和可复用细节，不替代概念页或 overview。
- 精确数字、日期和引语必须在页面声明的 raw 文件中逐字可找到。
- 领域术语第一次出现时，必须链到给出定义的 Wiki 页或标题锚点。定义标题使用显式 ID，例如 `{#exposure-bias}`，供 overview 深链。
- 每个重要主张应能识别其来源，尤其是争议结论和相互冲突的结论。稳定主张要同时链到解释它的概念页，以及提出或证实它的原文 URL。文末 `sources` 不能代替正文里的链接。
- 多来源共同支持时，允许综合表达，但不得制造来源都没有提出的新事实。
- 新来源推翻旧结论时，保留历史背景并说明变化，不直接删掉旧来源。
- 冲突内容使用清晰的 `Status: Disputed` 区域，分别写明各方来源和证据。
- 只在知识确实变化时更新 `updated`。
- `summary` 是页面摘要，不是来源摘要。

### 11. 维护知识网络

搜索所有受影响的相关页面：

- 给新页面补充必要的 `See Also`。
- 给已有页面补充有实质价值的反向链接。
- 仅在主题问题地图确实变化时更新 overview；否则更新更具体的 synthesis、概念、比较、disputed 或系统页。
- 避免只创建单向孤立链接。
- 不为了提高链接数量添加语义很弱的 cross-link。

站点的顶层索引和搜索数据由 Jekyll 自动生成。只需要保证：

- topic 已存在于 `_data/wiki_topics.yml`
- 页面 front matter 完整
- 页面路径和 canonical Wiki 链接正确

### 12. 更新 append-only log

在 `wiki-log.md` 末尾追加：

```markdown
## <YYYY-MM-DD> ingest | <来源标题>
- Disposition: <New / Update / Disputed / No material>
- Topic: <topic>
- Raw: raw/<topic>/<source-file>.md
- Created: <新建页面，可多行>
- Updated: <更新页面，可多行>
- Cross-links: <受影响页面，可选>
- Note: <许可证、完整性或冲突说明，可选>
```

禁止修改或重排旧 log。

### 13. 验证

从 workspace 根目录运行：

```bash
python3 .cursor/skills/karpathy-llm-wiki/scripts/lint_wiki.py syt-nju.github.io
```

必须修复：

- front matter 缺失或类型错误
- topic 与目录不匹配
- raw 路径不存在
- 精确数字、日期、引语无法在 raw 中找到
- 内部 Wiki 链接失效

不得通过删除真实但重要的事实来让 lint 通过。证据不匹配时，回到 raw 或来源核验。

如果新增 topic、页面较多或修改了站点结构，再运行：

```bash
bundle exec jekyll build
```

构建产生的 `_site/`、缓存和 vendor 文件不得进入本次提交。

### 14. 精确提交与推送

用户在 review gate 已经确认计划后，lint 通过即自动提交并推送。

Git 安全规则：

1. 在 `syt-nju.github.io/` 内检查 branch、status、diff 和最近提交风格。
2. 检查暂存区：
   - 暂存区为空：继续。
   - 已有本次 ingest 的文件：纳入后续 diff 检查。
   - 已有任何无关 staged 文件：停止并报告。不要 unstage、stash 或把它们带进 commit。
3. `git fetch origin` 并比较当前分支与远端：
   - 远端未前进：继续。
   - 远端已有新提交：停止并报告，不自动 rebase、merge、stash 或 force push。
4. 明确列出本次 ingest 触及的文件。
5. 只使用精确路径暂存：

```bash
git add -- <raw-file> <wiki-files...> _data/wiki_topics.yml wiki-log.md
```

没有改动的路径不要加入命令。

6. **禁止使用 `git add -A`、`git add .` 或 stash 隔离。**
7. 不修改、不清理、不提交其他任务留下的 staged、unstaged 或 untracked 文件。无关 unstaged / untracked 文件可以保留，不影响精确路径暂存。
8. 提交前用 `git diff --cached` 确认只有本次文件；只要出现一个无关文件就停止。
9. commit message 保持简短，例如：

```text
feat(wiki): Digest <short-source-title>
```

10. commit 后正常 push，不使用 force 参数。
11. push 后再次运行 `git status`，确认其他未提交文件仍保持原状。

### 15. 交付

最终只汇报：

- 来源标题和 raw 路径
- disposition
- 新建 / 更新的 Wiki 页面
- 主要知识变化
- lint / build 结果
- commit hash 和 push 状态
- 保留未动的其他工作区改动

不要重复输出整篇 Wiki 正文。

## 反面教训

1. **只存 raw 等周期任务总结**：这退化成批处理资料库，不是 Karpathy 所说的即时 compounding Wiki。
2. **一份来源固定建一篇页面**：会把 Wiki 变成文章收藏夹；知识应进入概念页、比较页和主题综合页。
3. **用摘要代替 raw 全文**：失去事实依据，后续无法重新编译或核验。
4. **覆盖旧 raw**：破坏 immutable source of truth；新版本必须新增文件。
5. **静默解决冲突**：冲突是知识，不是噪声；必须保留来源和分歧。
6. **每次重写整个 topic overview**：容易造成结论漂移和来源丢失；优先做增量、证据驱动的修改。
7. **未经 review 直接改 Wiki**：Karpathy 的模式要求人负责方向与重点，LLM 负责维护工作。
8. **为许可证停顿或改存摘录**：默认全文入库；License 只作元数据记录。
9. **为了凑页面而强行 New**：没有知识增量就用 `No material`。
10. **把无关改动一起 commit**：只能精确暂存本次 ingest 文件，不能碰其他未提交工作。
11. **把 overview 写成论文 / 系统列表**：overview 是 topic 的问题地图；系统页是证据锚点，不能反过来支配 overview。
12. **默认一篇来源生成一个系统页**：系统页有必要，但必须有复用价值；否则知识应进入概念页、比较页、disputed 页或现有综合页。
13. **按来源目录拆页**：单篇的章节、默认实现、一次实验或应用案例往往不是领域共同问题；应折叠进概念页，而不是升格为与核心比较平级的页面。
14. **为尚未摄入的论文预建空壳**：等第二篇来源真正需要这条切分时再拆。
15. **只加新页、不回头改地图**：新来源可能证明旧切分过拟合更早一篇文章；ingest 时应考虑合并、拆分或重命名。
16. **overview 里术语不解释、主张不链原文**：读者点不开 exposure bias 这类词，文末 sources 也代替不了正文里的概念页 + 原文双链。
