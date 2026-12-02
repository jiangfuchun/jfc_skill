# jfc_skill

JFC Claude Code 技能仓库 — 为 Claude Code 提供专业化的行业研究、市场复盘与翻译能力。

## 技能列表

| Skill | 描述 | 触发关键词 |
|-------|------|-----------|
| **company-research** | 上市公司深度研报引擎。整合 8 大经典方法论（波特五力、护城河、杜邦分解、估值矩阵、SWOT、ESG、管理层评估、行业生命周期），生成结构化的 HTML 研报 | `公司研报` `深度研究` `分析公司` `写研报` `equity research` `股票分析` `上市公司研报` |
| **industry-research** | 行业深度研报引擎。输入一个行业名词，自动完成全行业研究分析 — 涵盖产业链拆解、全球竞争格局、龙头公司分析、A 股标的扫描、投资价值评估，输出精美 HTML 研报 | `行业研报` `industry research` `行业深度研究` `产业链分析` `行业分析` `行业报告` |
| **translate-bilingual** | 中英对照翻译工具。将英文内容（支持本地文件、URL、粘贴文本）逐段翻译为中文，生成双栏对照 HTML 页面，支持代码块、Mermaid 流程图、公式等元素的保留 | `翻译` `translate` `双栏` `中英对照` `bilingual` `英译中` `en2zh` |
| **limit-up-down** | A 股涨停/跌停复盘与连板高度分析引擎。采集涨停池、跌停池、炸板池与昨日涨停表现，计算连板梯队、封板率、炸板率、晋级率、赚钱效应，定位情绪周期，并按连板高度给出分层、带风控条件的研究建议，输出 HTML 复盘报告 | `涨停复盘` `跌停分析` `连板` `打板` `晋级率` `封板率` `炸板率` `情绪周期` `龙头` `高标` |

## 安装方法

### 方式一：直接克隆（推荐）

```bash
# 克隆仓库到本地
git clone https://github.com/jiangfuchun/jfc_skill.git ~/.claude/skills/

# 或在 Claude Code 中直接使用 /skill 命令加载
# Claude Code → Settings → Skills → Add → 选择对应 skill 目录
```

### 方式二：按需安装单个 Skill

将对应 Skill 目录放置在 Claude Code 的 skills 加载路径中：

```bash
# 安装 company-research
cp -r company-research ~/.claude/skills/

# 安装 industry-research
cp -r industry-research ~/.claude/skills/

# 安装 translate-bilingual
cp -r translate-bilingual ~/.claude/skills/

# 安装 limit-up-down
cp -r limit-up-down ~/.claude/skills/
```

### 方式三：在 Claude Code 项目配置中引用

在项目的 `.claude/settings.json` 中添加 skills 路径：

```json
{
  "skills": {
    "paths": ["/path/to/jfc_skill/company-research", "/path/to/jfc_skill/industry-research", "/path/to/jfc_skill/translate-bilingual", "/path/to/jfc_skill/limit-up-down"]
  }
}
```

### 使用方式

安装完成后，在 Claude Code 会话中直接输入对应触发关键词即可自动调用对应的 Skill。例如：

- 「**帮我看一下特斯拉的深度研报**」→ 触发 `company-research`
- 「**写一份液冷行业的深度报告**」→ 触发 `industry-research`
- 「**把这个文档翻译成中英对照**」→ 触发 `translate-bilingual`
- 「**复盘一下今天的涨停和连板**」→ 触发 `limit-up-down`

安装完成后运行 `claude --version` 确认版本。

## 语法示例

### company-research

```
/company-research 特斯拉
/company-research 600519
/company-research 腾讯控股
/company-research NVDA
/company-research 比亚迪 深度研究
```

> 支持股票代码、公司中英文名。输入后自动搜索采集信息 → 行业定位 → 五力/护城河/财务分析 → 估值 → 输出 HTML 研报。

### industry-research

```
/industry-research 液冷
/industry-research AI芯片
/industry-research 人形机器人
/industry-research 光伏
/industry-research 储能
/industry-research solid-state battery
```

> 输入一个行业名词，自动完成：信息采集 → S 曲线定位 → 产业链拆解 → 竞争格局 → 龙头分析 → A 股标的扫描 → 估值 → SWOT → 输出 HTML 研报。

### translate-bilingual

```
# 翻译 URL 内容
/translate-bilingual https://example.com/article

# 翻译本地文件
/translate-bilingual ./docs/whitepaper.md

# 翻译粘贴文本
/translate-bilingual <粘贴的英文内容>
```

> 支持三种输入方式：URL、本地文件路径、直接粘贴文本。输出双栏对照的 HTML 文件，代码块/公式/Mermaid 流程图保持原样不翻译。

### limit-up-down

```
# 复盘最近交易日
/limit-up-down

# 复盘指定交易日
/limit-up-down 2026-12-02

# 按连板高度分析
/limit-up-down 今天的涨停连板梯队和晋级率
```

> 默认分析最近交易日。输出包含市场全景、连板梯队、封板率/炸板率、晋级率、赚钱效应、跌停结构、情绪周期定位，以及按连板高度分层的条件式研究建议和次日推演。数据采集脚本使用 Python 3 标准库，无需安装依赖；也可手动粘贴行情数据。

## 作者

本仓库由 **jiangfuchun** 创建并维护，负责 `company-research`、`industry-research`、`translate-bilingual`、`limit-up-down` 四个 Skill 的设计与实现。

- GitHub: [@jiangfuchun](https://github.com/jiangfuchun)
- 项目地址: [jiangfuchun/jfc_skill](https://github.com/jiangfuchun/jfc_skill)

## 注意事项

本仓库提供的 `company-research`、`industry-research`、`limit-up-down` 等 Skill 是**金融分析工具**，用于辅助研究和学习，生成的研报、估值、复盘结论与策略框架均由 AI 基于公开信息整理，仅供研究参考，**不构成任何投资建议、要约或承诺**，也不构成买卖任何证券、基金或其他金融产品的推荐。

### 投资风险提示

> **市场有风险，投资需谨慎。**

- 股票、基金等金融产品价格波动较大，过往业绩不代表未来表现，投资可能造成本金损失。
- 本工具的输出不针对任何特定投资者的财务状况、投资目标或风险承受能力，不应作为投资决策的唯一依据。
- 请在使用前咨询具备相应资质的专业机构或持牌人员，独立判断并自行承担全部投资决策风险。

### 免责声明

- 本工具及其输出不保证信息的准确性、完整性和及时性，数据可能存在延迟、遗漏或错误，请以官方披露和权威数据源为准。
- 作者与贡献者不对因使用本工具或其输出而导致的任何直接或间接损失承担责任。
- 本仓库为开源项目，与任何证券公司、基金公司或金融机构无隶属或代理关系。

### 合规提示

本仓库不提供证券投资咨询服务。任何涉及证券投资咨询的需求，应通过具备中国证监会认可资质的持牌机构进行。
