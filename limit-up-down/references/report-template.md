# HTML 复盘报告模板

生成报告时使用下面的骨架和样式。要求：

- **单文件、内联 CSS、无外部依赖**，双击即可在浏览器打开。
- 文件名：`A股涨停复盘_YYYYMMDD.html`。
- 所有 `{{占位符}}` 替换为实际内容；没有数据的单元格写“待补充”，不要留空。
- 盘中运行时，在顶部加一条 `.alert-yellow` 提示“盘中快照，非最终数据”。
- 报告底部必须有免责声明。
- 表格在手机端可横向滚动；不要为了塞内容缩小到不可读。

## 1. 页面骨架

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>A股涨停复盘 · {{DATE}}</title>
  <style>
    /* 见下方样式 */
  </style>
</head>
<body>
  <header class="hero">
    <div class="hero-badge">A股短线复盘</div>
    <h1>涨停跌停复盘 <span class="grad">{{DATE}}</span></h1>
    <p class="hero-sub">{{ONE_LINE_SUMMARY}}</p>
    <p class="hero-meta">
      数据采集：{{GENERATED_AT}}（北京时间）｜口径：{{SESSION_NOTE}}｜数据源：{{SOURCES}}
    </p>
    <div class="kpi-row">
      <div class="kpi"><div class="kpi-num">{{ZT_COUNT}}</div><div class="kpi-label">涨停家数</div></div>
      <div class="kpi"><div class="kpi-num">{{DT_COUNT}}</div><div class="kpi-label">跌停家数</div></div>
      <div class="kpi"><div class="kpi-num">{{MAX_HEIGHT}}</div><div class="kpi-label">最高连板</div></div>
      <div class="kpi"><div class="kpi-num">{{TEMPERATURE}}</div><div class="kpi-label">情绪温度 / 100</div></div>
    </div>
  </header>

  <main class="container">
    <!-- 盘中才加；收盘报告删除此块 -->
    <div class="alert alert-yellow">
      <strong>盘中快照：</strong>当前为 15:00 前数据，封板率、炸板率、晋级率仍会变化，收盘后需复核。
    </div>

    <section class="card">
      <h2><span class="icon">📊</span>一、市场全景</h2>
      <p class="lead">{{MARKET_SUMMARY}}</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>指标</th><th class="num">数值</th><th>解读</th></tr></thead>
          <tbody>
            <tr><td>涨停 / 炸板 / 跌停</td><td class="num">{{ZT}} / {{ZB}} / {{DT}}</td><td>{{...}}</td></tr>
            <tr><td>封板率 / 炸板率</td><td class="num">{{SEAL_RATE}} / {{BREAK_RATE}}</td><td>{{...}}</td></tr>
            <tr><td>最高连板</td><td class="num">{{MAX_HEIGHT}} 板</td><td>{{...}}</td></tr>
            <tr><td>1进2 / 连板晋级率</td><td class="num">{{P1}} / {{P2}}</td><td>{{...}}</td></tr>
            <tr><td>昨日涨停今日平均涨幅</td><td class="num">{{YST_AVG}}</td><td>{{...}}</td></tr>
          </tbody>
        </table>
      </div>
      <h3>分板统计</h3>
      <p class="lead">顶层封板率/炸板率/晋级率/温度为全市场混算；分板判断以下表为准。</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>板块</th><th class="num">涨停</th><th class="num">炸板</th><th class="num">跌停</th><th class="num">封板率</th><th class="num">炸板率</th><th class="num">最高板</th><th class="num">昨涨停晋级率</th></tr></thead>
          <tbody>
            <tr><td>主板</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td></tr>
            <tr><td>创业板</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td></tr>
            <tr><td>科创板</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td></tr>
            <tr><td>北交所</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td><td class="num">{{...}}</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2><span class="icon">🪜</span>二、连板梯队</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>高度</th><th class="num">家数</th><th>个股</th><th>质量备注</th></tr></thead>
          <tbody>
            <tr><td><span class="tag tag-hot">{{N}}板</span></td><td class="num">{{COUNT}}</td><td>{{STOCKS}}</td><td>{{NOTE}}</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2><span class="icon">🔥</span>三、高标与封单</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>名称</th><th>代码</th><th class="num">连板</th><th class="num">封单</th><th class="num">封成比</th><th>首封</th><th class="num">换手</th><th>板型/原因</th></tr></thead>
          <tbody>
            <tr><td>{{NAME}}</td><td>{{CODE}}</td><td class="num">{{BOARDS}}</td><td class="num">{{SEAL}}</td><td class="num">{{SEAL_RATIO}}</td><td>{{FIRST_SEAL}}</td><td class="num">{{TURNOVER}}</td><td>{{REASON}}</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2><span class="icon">📈</span>四、晋级率与赚钱效应</h2>
      <div class="grid-2">
        <div class="mini-card">
          <h3>晋级率</h3>
          <p>{{PROMOTION_TEXT}}</p>
        </div>
        <div class="mini-card">
          <h3>昨日涨停今日表现</h3>
          <p>{{YESTERDAY_TEXT}}</p>
        </div>
      </div>
    </section>

    <section class="card">
      <h2><span class="icon">🧊</span>五、跌停与炸板</h2>
      <p>{{DT_ZB_TEXT}}</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>名称</th><th class="num">连续跌停</th><th class="num">跌幅</th><th class="num">封单</th><th>原因/备注</th></tr></thead>
          <tbody><tr><td>{{NAME}}</td><td class="num">{{DAYS}}</td><td class="num">{{PCT}}</td><td class="num">{{SEAL}}</td><td>{{NOTE}}</td></tr></tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2><span class="icon">🧭</span>六、板块分布</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>板块/题材</th><th class="num">涨停数</th><th class="num">跌停数</th><th>代表个股</th></tr></thead>
          <tbody><tr><td>{{SECTOR}}</td><td class="num">{{ZT}}</td><td class="num">{{DT}}</td><td>{{STOCKS}}</td></tr></tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2><span class="icon">🌡️</span>七、情绪周期定位</h2>
      <p><span class="tag tag-ok">{{PHASE}}</span> {{PHASE_REASON}}</p>
      <div class="alert alert-green"><strong>结论：</strong>{{CYCLE_CONCLUSION}}</div>
    </section>

    <section class="card">
      <h2><span class="icon">🎯</span>八、按连板高度分层建议</h2>
      <div class="alert alert-red">
        <strong>风险提示：</strong>以下为研究框架和示例仓位，不构成投资建议，不推荐具体股票；请按自身风险承受能力调整。
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>高度</th><th>角色</th><th>建议</th><th>触发条件</th><th>失效/退出</th><th class="num">仓位示例</th></tr></thead>
          <tbody>
            <tr><td>1板</td><td>试错</td><td>观察/小仓试错</td><td>{{...}}</td><td>{{...}}</td><td class="num">≤10%</td></tr>
            <tr><td>2板</td><td>确认</td><td>谨慎参与</td><td>{{...}}</td><td>{{...}}</td><td class="num">≤15%</td></tr>
            <tr><td>3板</td><td>分水岭</td><td>分歧转一致再参与</td><td>{{...}}</td><td>{{...}}</td><td class="num">≤20%</td></tr>
            <tr><td>4–5板</td><td>高位</td><td>只做龙头/减仓</td><td>{{...}}</td><td>{{...}}</td><td class="num">≤10%</td></tr>
            <tr><td>6板+</td><td>妖股</td><td>不新开仓</td><td>{{...}}</td><td>{{...}}</td><td class="num">≤5%</td></tr>
            <tr><td>断板/跌停</td><td>退潮</td><td>回避</td><td>—</td><td>等企稳</td><td class="num">0</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2><span class="icon">🔭</span>九、次日推演与观察清单</h2>
      <div class="grid-3">
        <div class="mini-card"><h3>乐观</h3><p>{{...}}</p></div>
        <div class="mini-card"><h3>中性</h3><p>{{...}}</p></div>
        <div class="mini-card"><h3>悲观</h3><p>{{...}}</p></div>
      </div>
      <h3>观察清单（非买入清单）</h3>
      <ul class="checklist">
        <li>最高标竞价与开盘 15 分钟走势</li>
        <li>1进2、2进3 晋级率</li>
        <li>炸板率、跌停家数、成交额</li>
        <li>主线板块是否有新首板/中军/龙头</li>
        <li>监管、停牌、减持、业绩预告等事件</li>
      </ul>
    </section>

    <section class="card data-note">
      <h2><span class="icon">📝</span>十、数据说明与免责声明</h2>
      <p>{{DATA_NOTES}}</p>
      <p class="disclaimer">
        本报告基于公开行情数据的机械化统计与研究框架，仅供学习、研究和复盘参考，不构成任何投资建议、要约或承诺，也不构成买卖任何证券、基金或其他金融产品的推荐。市场有风险，投资需谨慎；过往表现不代表未来收益。用户应独立判断并自行承担全部投资决策风险。
      </p>
    </section>
  </main>
</body>
</html>
```

## 2. 样式

```css
:root {
  --bg: #f5f5f7;
  --card: #ffffff;
  --text: #1d1d1f;
  --muted: #6e6e73;
  --line: #e5e5ea;
  --hero1: #0f1729;
  --hero2: #1a2744;
  --hero3: #0d2b4e;
  --cyan: #00bcd4;
  --green: #2e7d32;
  --red: #c62828;
  --orange: #e65100;
  --radius: 16px;
  --shadow: 0 1px 3px rgba(0,0,0,.06);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
  line-height: 1.7;
  -webkit-font-smoothing: antialiased;
}
.hero {
  background: linear-gradient(135deg, var(--hero1), var(--hero2) 55%, var(--hero3));
  color: #fff;
  padding: 56px 24px 40px;
  text-align: center;
  position: relative;
  overflow: hidden;
}
.hero::after {
  content: "";
  position: absolute;
  left: 0; right: 0; bottom: 0;
  height: 3px;
  background: linear-gradient(90deg, #00e5ff, #7c5cfc, #ff6b6b);
}
.hero-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 999px;
  background: rgba(255,255,255,.08);
  color: rgba(255,255,255,.72);
  font-size: .78rem;
  letter-spacing: .08em;
}
.hero h1 { margin: 14px 0 8px; font-size: 2.2rem; letter-spacing: -.02em; }
.hero h1 .grad {
  background: linear-gradient(135deg, #00e5ff, #7c5cfc);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.hero-sub { margin: 0 auto; max-width: 760px; color: rgba(255,255,255,.78); }
.hero-meta { margin: 12px 0 0; color: rgba(255,255,255,.5); font-size: .8rem; }
.kpi-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  max-width: 880px;
  margin: 28px auto 0;
}
.kpi {
  background: rgba(255,255,255,.06);
  border: 1px solid rgba(255,255,255,.10);
  border-radius: 12px;
  padding: 14px 10px;
}
.kpi-num { font-size: 1.5rem; font-weight: 700; color: #fff; }
.kpi-label { font-size: .76rem; color: rgba(255,255,255,.55); margin-top: 2px; }
.container { max-width: 1080px; margin: -20px auto 48px; padding: 0 16px; position: relative; }
.card {
  background: var(--card);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
  padding: 28px 32px;
  margin-bottom: 18px;
}
.card h2 { font-size: 1.2rem; margin: 0 0 16px; display: flex; align-items: center; gap: 8px; }
.card h3 { font-size: 1rem; margin: 18px 0 8px; }
.icon { font-size: 1.1rem; }
.lead { color: var(--muted); margin: 0 0 14px; }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: .88rem; min-width: 620px; }
th {
  text-align: left;
  background: #f5f5f7;
  color: var(--muted);
  font-size: .74rem;
  font-weight: 600;
  letter-spacing: .04em;
  padding: 10px 12px;
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
}
td { padding: 10px 12px; border-bottom: 1px solid #f0f0f2; vertical-align: top; }
tr:hover td { background: #fafafa; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: .76rem;
  font-weight: 600;
  white-space: nowrap;
}
.tag-hot { background: #e8f5e9; color: var(--green); }
.tag-warn { background: #fce4ec; color: var(--red); }
.tag-ok { background: #e3f2fd; color: #1565c0; }
.tag-mute { background: #f5f5f7; color: #86868b; }
.alert { border-radius: 10px; padding: 12px 16px; margin: 0 0 18px; font-size: .9rem; }
.alert-yellow { border-left: 4px solid #f5a623; background: #fff8e1; color: #6d4c00; }
.alert-red { border-left: 4px solid #ef5350; background: #ffebee; color: #b71c1c; }
.alert-green { border-left: 4px solid #4caf50; background: #e8f5e9; color: var(--green); }
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.mini-card { background: #fafafa; border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px; }
.mini-card h3 { margin: 0 0 6px; font-size: .95rem; }
.mini-card p { margin: 0; color: var(--muted); font-size: .88rem; }
.checklist { margin: 8px 0 0; padding-left: 20px; color: var(--muted); }
.checklist li { margin: 4px 0; }
.data-note p { color: var(--muted); font-size: .85rem; }
.disclaimer {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px dashed var(--line);
  color: #86868b;
  font-size: .8rem;
}
@media (max-width: 768px) {
  .hero { padding: 40px 16px 32px; }
  .hero h1 { font-size: 1.6rem; }
  .kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .card { padding: 20px 16px; }
  .grid-2, .grid-3 { grid-template-columns: 1fr; }
}
```

## 3. 内容填写要求

- Hero 的一句话总结必须包含“温度 + 周期 + 主线 + 高度”四个要素，例如：“情绪偏热、主线算力、最高 6 板，但高标封单弱，注意分歧。”
- KPI 四格：涨停家数、跌停家数、最高连板、情绪温度。没有温度数据时写“待补充”。
- 市场全景表至少包含：涨停/炸板/跌停、封板率/炸板率、最高连板、1进2/连板晋级率、昨日涨停今日平均涨幅；并给出分板统计表（`metrics.by_board`：主板/创业板/科创板/北交所的涨停、炸板、跌停、封板率、炸板率、最高板、晋级率）。顶层混算值要注明“全市场混算”。
- 跌停 0 家时，表中写“0（接口口径）”，正文和第十节写“不据此断言无亏钱效应，未交叉验证”。
- 连板梯队表按高度从高到低；1 板个股很多时列前 15 只 + “等 N 只”。
- 高标表最多列 10 只；封单统一用“亿”或“万”，并在表头注明。
- 晋级率表按“昨日 N 板 → 今日 N+1 板”分行；合计行写整体晋级率。
- 跌停表按连续跌停天数、封单排序；跌停原因不确定时写“待补充”，不要猜。
- 板块表按涨停数降序；最多 10–15 个板块。
- 情绪周期段落必须写“温度水平 + 边际变化 + 结构质量 + 阶段判断”，不能只写“偏热”。
- 分层建议表必须每行都有触发条件、失效/退出、仓位示例。
- 次日推演必须给三种情景和观察清单，观察清单不是买入清单。
- 数据说明写清：数据源、字段口径、盘中/收盘、缺失项、指数日期是否一致。
- 免责声明不能删。

## 4. 视觉检查

- 桌面端 1080px 宽是否整齐；手机端 375px 宽是否可读。
- 表格是否横向滚动而不是溢出。
- 颜色语义一致：绿=机会/正向，红=风险/负向，蓝=中性/观察，灰=辅助。
- 没有外部图片、字体、JS 依赖。
- 打印时表格不被截断（可选：`@media print { .card { box-shadow: none; } }`）。
