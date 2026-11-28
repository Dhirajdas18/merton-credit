(() => {
  const D = JSON.parse(document.getElementById("mdd-charts").textContent);
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const base = (x, y, extra = {}) => Object.assign({ margin: { l: 56, r: 16, t: 8, b: 64 },
    paper_bgcolor: css("--surface"), plot_bgcolor: css("--surface"), font: { color: css("--text-2"), size: 12 },
    xaxis: Object.assign({ gridcolor: css("--grid") }, x), yaxis: Object.assign({ gridcolor: css("--grid") }, y),
    legend: { orientation: "h", y: -0.38, yanchor: "top" } }, extra);
  const cfg = { displaylogo: false, responsive: true };
  function draw() {
    const names = { vol: "Share volatility", dd_merton: "Merton distance", dd_naive: "Naive distance",
                    dd: "Drawdown", log_e: "Smaller market value", mom: "Weak momentum" };
    const keys = Object.keys(names).sort((a, b) => D.auc[a] - D.auc[b]);
    Plotly.react("c-auc", [{ type: "bar", orientation: "h", y: keys.map((k) => names[k]), x: keys.map((k) => D.auc[k]),
      marker: { color: keys.map((k) => k.startsWith("dd_") ? css("--accent-2") : css("--accent")) },
      hovertemplate: "%{y}: AUC %{x:.3f}<extra></extra>" }],
      base({ title: "AUC alone (0.5 = coin flip)", range: [0.45, 0.75] }, { automargin: true }, { showlegend: false }), cfg);
    const m = Object.keys(D.path).map(Number).sort((a, b) => a - b);
    Plotly.react("c-path", [
      { x: m, y: m.map((k) => D.path[k]), mode: "lines", name: "collapse firms (median)", line: { color: css("--accent-2"), width: 2 },
        hovertemplate: "month %{x}: %{y:.2f}<extra></extra>" },
      { x: [m[0], m[m.length - 1]], y: [D.ctl, D.ctl], mode: "lines", name: "control firms (median)", line: { color: css("--accent"), width: 2 },
        hovertemplate: "controls: %{y:.2f}<extra></extra>" },
      { x: [m[0], m[m.length - 1]], y: [1.5, 1.5], mode: "lines", name: "alarm level 1.5", line: { color: css("--muted"), dash: "dash", width: 1 },
        hoverinfo: "skip" }],
      base({ title: "Months from the start of the fall", zeroline: true }, { title: "Distance to default", rangemode: "tozero" }), cfg);
    const kn = Object.keys(D.kinds);
    Plotly.react("c-kinds", [
      { type: "bar", name: "distance to default", x: kn, y: kn.map((k) => D.kinds[k].dd), marker: { color: css("--accent-2") },
        hovertemplate: "%{x}: %{y:.3f}<extra>distance</extra>" },
      { type: "bar", name: "share volatility", x: kn, y: kn.map((k) => D.kinds[k].vol), marker: { color: css("--accent") },
        hovertemplate: "%{x}: %{y:.3f}<extra>volatility</extra>" }],
      base({}, { title: "AUC against controls", range: [0.3, 1] }, { barmode: "group" }), cfg);
    const colors = [css("--accent"), css("--accent-2"), css("--green"), css("--violet")];
    Plotly.react("c-book", Object.entries(D.growth).map(([k, v], i) => ({ x: v.d, y: v.g, mode: "lines", name: k,
      line: { color: colors[i], width: 2, dash: i === 1 ? "dot" : "solid" },
      hovertemplate: "%{x}: ₹%{y:.2f}<extra>" + k + "</extra>" })),
      base({ title: "" }, { title: "Growth of ₹1 (log scale)", type: "log" }), cfg);
  }
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", draw);
  draw();
})();
