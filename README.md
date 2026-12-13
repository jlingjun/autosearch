# AutoSearch — research-question-finder Skill

一个帮助研究者为某个主题找到**有文献依据的研究方向与假设**的 AI skill。本仓库只包含该 skill 本身（`skill/` 目录），可直接放入任何支持 skill 的代理环境中使用。

## 目的

面对一个课题，回答"这个领域还有什么可做的、从这个想法能往下做什么"。它把文献调研变成一条可复现的流水线：自动调研领域、提出可证伪的假设、批判、收集证据、演化、排序，并维护一份跨多次运行的 Markdown 研究笔记，避免重复走已经走过（或已被放弃）的方向。

两条核心原则：

- **滚雪球式检索**：每条新查询都从已检到的论文标题派生，多源并发（arXiv / Semantic Scholar / Crossref），直到论文库不再增长。
- **每个论断都带引用**：没有论文支撑的假设只是观点。

## 流程

完整步骤见 [skill/SKILL.md](skill/SKILL.md)，共 9 步：

1. **加载历史工作** — 检索共享记忆 `research-notes/`，把既有假设分为"已跟进 / 观察中 / 已放弃（勿重复）"三桶。
2. **领域调研** — 关键词检索起步，滚雪球扩展到目标规模，逐篇打分，Top 10 全文精读。
3. **收集上下文** — 产出包含五个部分的 Context Brief，每条事实论断注明来源。
4. **提出假设** — 默认 5 条，每条给出可证伪的论断和理由。
5. **批判** — 对每个假设从五个维度审查并标注严重级别。
6. **收集证据** — 针对假设及其批判派生查询，逐篇打分并判定 支持 / 反驳 / 中立。
7. **演化** — 结合批判与证据改写假设，明确列出改动及原因。
8. **排序** — 按四项加权标准打分，产出排序表。
9. **交付与回写** — 把简报、假设卡片写入本次运行目录，并把索引与检索日志追加到共享记忆。

可选分支：方法形式化（把假设落成可实现的算法）、书面报告、以及用子代理并行执行批判/证据/演化。

## 工具

| 工具 | 用途 |
|---|---|
| `skill/scripts/academic_search.py` | 多源检索：arXiv + Semantic Scholar + Crossref，并发、去重、JSON 输出 |
| `skill/scripts/fetch_paper.py` | 通过 Unpaywall 与出版商页面解析论文 PDF 并提取全文 |
| `skill/references/apis.md` | 原始 API 端点与响应结构（无 shell 环境时直接抓取） |
| `skill/references/*.md` | 各步骤的提示词与流程规范（调研、假设、批判、证据、排序、写作） |
| `skill/assets/notes-template/` | 首次运行时初始化 `research-notes/` 记忆的模板 |

## 灵感来源

该 skill 复现了 [InternAgent](https://github.com/InternScience/InternAgent)（InternScience）的 **discovery pipeline**——一个"想法生成 → 反思 → 演化 → 排序"的多智能体科研发现工作流。skill 将其中的领域调研、假设生成、批判、证据收集、演化与排序各环节的提示词与流程移植为通用工具（`references/` 中的提示词模板原样保留英文），并把 InternAgent 的"记忆"思想落地为纯 Markdown 的研究笔记，使第二次运行总是优于第一次。

## 许可

见 [LICENSE](LICENSE)。
