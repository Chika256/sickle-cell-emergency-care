// Draws the charts from data.js, which ingest/build.py writes.
"use strict";

const { trend, index, age, deprivation, audits } = window.STORY;
const count = d3.format(",");
const share = (value) => `${Math.round(value * 100)}%`;
const startOf = (row) => Number(row.year.slice(0, 4));
const yearName = (start) => `${start}-${String(start + 1).slice(2)}`;

const byCode = (rows, code) => rows.filter((d) => d.code === code);

const NAMES = { D57: "Sickle cell", E84: "Cystic fibrosis", ALL: "All patients", "D57.0": "Sickle cell crisis" };
const COLOURS = {
  D57: "var(--emergency)",
  "D57.0": "var(--emergency)",
  E84: "var(--cystic)",
  ALL: "var(--everyone)",
};

function legend(entries, kind = "lines") {
  const box = document.createElement("div");
  box.className = `legend ${kind}`;
  for (const [name, colour] of entries) {
    const item = document.createElement("span");
    item.textContent = name;
    item.style.setProperty("--key", colour);
    box.append(item);
  }
  return box;
}

// Redraws a chart when its container changes width.
function draw(id, entries, kind, label, make) {
  const box = document.getElementById(id);
  const plot = document.createElement("div");
  box.append(legend(entries, kind), plot);
  let width = 0;
  new ResizeObserver(() => {
    if (Math.floor(box.clientWidth) === width) return;
    width = Math.floor(box.clientWidth);
    const svg = make(width);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", label);
    plot.replaceChildren(svg);
  }).observe(box);
}

const STYLE = { background: "transparent", color: "var(--ink-2)", fontSize: "13px", fontFamily: "inherit" };
const TIP = { fill: "var(--page)", stroke: "var(--axis)", fontSize: 13, textPadding: 10, lineHeight: 1.35 };

// Lines over the years, named at their ends, with one tooltip that lists every line.
function lines({ width, height, series, max, format, grid }) {
  const long = series.flatMap((s) => s.rows.map((row) => ({ x: startOf(row), y: row[s.field], s })));
  const last = d3.max(long, (d) => d.x);
  const ends = long.filter((d) => d.x === last);
  const years = d3.groups(long, (d) => d.x).map(([x, rows]) => ({ x, rows, y: d3.max(rows, (d) => d.y) }));
  const every = width < 480 ? 4 : 3;
  return Plot.plot({
    width,
    height,
    marginLeft: 46,
    marginRight: 112,
    marginBottom: 32,
    style: STYLE,
    x: { domain: [2012, last], ticks: d3.range(2012, last + 1, every), tickFormat: yearName, label: null, tickSize: 0 },
    y: { domain: [0, max], ticks: grid, tickFormat: count, label: null, tickSize: 0 },
    marks: [
      Plot.gridY({ ticks: grid, stroke: "var(--rule)", strokeOpacity: 1 }),
      Plot.ruleY([0], { stroke: "var(--axis)" }),
      Plot.ruleX(years, Plot.pointerX({ x: "x", stroke: "var(--axis)" })),
      ...series.map((s) =>
        Plot.line(long.filter((d) => d.s === s), {
          x: "x", y: "y", stroke: s.colour, strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round",
        })),
      Plot.dot(ends, { x: "x", y: "y", r: 4, fill: (d) => d.s.colour, stroke: "var(--page)", strokeWidth: 2 }),
      ...ends.map((d) =>
        Plot.text([d], {
          x: "x", y: "y", dx: 10, dy: d.s.nudge ?? 0, textAnchor: "start", fill: "var(--ink)",
          text: () => `${d.s.short} ${format(d.y)}`,
        })),
      Plot.tip(years, Plot.pointerX({
        x: "x", y: "y", ...TIP,
        title: (d) => [yearName(d.x), ...d.rows.map((r) => `${format(r.y)}  ${r.s.name}`)].join("\n"),
      })),
    ],
    color: { type: "identity" },
  });
}

// Two columns side by side in each group: one condition and all patients.
function columns({ width, rows, group, groups, code, axis }) {
  // Bars are at most 24px wide, 2px apart, and centred in their group.
  const slot = (width - 40) / groups.length / 2;
  const outer = Math.max(3, slot - 25);
  return Plot.plot({
    width,
    height: 270,
    marginLeft: 40,
    marginRight: 0,
    marginBottom: 46,
    style: STYLE,
    fx: { domain: groups, label: null, padding: 0 },
    x: { domain: [code, "ALL"], axis: null, padding: 0 },
    y: { domain: [0, d3.max(rows, (d) => d.share)], ticks: 5, nice: true, tickFormat: share, label: null, tickSize: 0 },
    color: { type: "identity" },
    marks: [
      Plot.gridY({ ticks: 5, stroke: "var(--rule)", strokeOpacity: 1 }),
      Plot.axisFx({ anchor: "bottom", label: axis, labelAnchor: "center", labelArrow: "none", labelOffset: 40, tickSize: 0 }),
      ...[code, "ALL"].map((bar) =>
        Plot.barY(byCode(rows, bar), {
          fx: group, x: "code", y: "share", fill: COLOURS[bar], ry1: 4,
          insetLeft: bar === "ALL" ? 1 : outer,
          insetRight: bar === "ALL" ? outer : 1,
        })),
      Plot.ruleY([0], { stroke: "var(--axis)" }),
      Plot.tip(rows, Plot.pointerX({
        fx: group, x: "code", y: "share", ...TIP,
        title: (d) => `${share(d.share)}  ${NAMES[d.code]}\n${count(d.episodes)} episodes`,
      })),
    ],
  });
}

// One dot per hospital check, stacked in four wide bands.
const BANDS = ["0 to 25%", "26 to 50%", "51 to 75%", "Over 75%"];
const GROUPS = ["Adults", "Children", "Both or not stated"];
function dots(width) {
  const cell = width / BANDS.length;
  const step = Math.min(24, (cell - 12) / 4);
  const across = 4;
  const heading = 30;
  let top = 0;
  const tops = GROUPS.map((group) => {
    const start = top;
    const most = d3.max(BANDS, (_, i) => audits.filter((d) => d.patients === group && d.band === i + 1).length);
    top += heading + Math.ceil(most / across) * step + 34;
    return start;
  });
  const placed = GROUPS.flatMap((group, g) => BANDS.flatMap((_, b) =>
    audits.filter((d) => d.patients === group && d.band === b + 1).map((d, i) => ({
      ...d,
      x: b * cell + step / 2 + (i % across) * step,
      y: tops[g] + heading + step / 2 + Math.floor(i / across) * step,
    }))));
  const totals = GROUPS.flatMap((group, g) => BANDS.map((_, b) => {
    const cellDots = placed.filter((d) => d.patients === group && d.band === b + 1);
    return { x: b * cell, y: (d3.max(cellDots, (d) => d.y) ?? tops[g] + heading - step / 2) + step / 2 + 11, n: cellDots.length };
  }));
  return Plot.plot({
    width,
    height: top + 26,
    margin: 0,
    marginTop: 26,
    style: STYLE,
    x: { type: "identity", axis: null },
    y: { type: "identity", axis: null },
    marks: [
      Plot.text(BANDS.map((name, i) => ({ name, x: i * cell })), {
        x: "x", y: 10, text: "name", textAnchor: "start", fill: "var(--ink-2)",
      }),
      Plot.ruleY(tops, { y: (d) => d + 24, x1: 0, x2: width, stroke: "var(--rule)" }),
      Plot.text(GROUPS.map((name, i) => ({ name, y: tops[i] + 38 })), {
        x: 0, y: "y", text: "name", textAnchor: "start", fill: "var(--ink)", fontWeight: 600,
      }),
      Plot.dot(placed, {
        x: "x", y: (d) => d.y + 24, r: step / 2 - 2, fill: "var(--emergency)",
      }),
      Plot.text(totals.filter((d) => d.n), {
        x: "x", y: (d) => d.y + 24, dx: 2, text: (d) => String(d.n), textAnchor: "start", fill: "var(--ink)",
      }),
      Plot.tip(placed, Plot.pointer({
        x: "x", y: (d) => d.y + 24, ...TIP, maxRadius: 30, lineWidth: 18,
        title: (d) => [
          `${d.shown}  in time`, d.trust, ...(d.period === "Not stated" ? [] : [d.period]), ...(d.note ? [d.note] : []),
        ].join("\n"),
      })),
    ],
  });
}

// The same figures as a table, for screen readers and anyone who prefers one.
function table(id, headings, rows) {
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = "Show the figures as a table";
  const scroll = document.createElement("div");
  scroll.className = "scroll";
  scroll.tabIndex = 0;
  const element = scroll.appendChild(document.createElement("table"));
  const head = element.createTHead().insertRow();
  for (const heading of headings) {
    const cell = head.appendChild(document.createElement("th"));
    cell.scope = "col";
    cell.textContent = heading;
  }
  const body = element.createTBody();
  for (const row of rows) {
    const line = body.insertRow();
    for (const value of row) line.insertCell().append(value);
  }
  details.append(summary, scroll);
  document.getElementById(id).append(details);
}

const sickle = trend.filter((d) => d.code === "D57");

draw(
  "trend",
  [["Planned", "var(--planned)"], ["Emergency", "var(--emergency)"]],
  "lines",
  "Line chart. Planned admissions rose about threefold and emergency admissions by about a third.",
  (width) => lines({
    width,
    height: 360,
    max: 25000,
    grid: [0, 5000, 10000, 15000, 20000, 25000],
    format: count,
    series: [
      { name: "planned", short: "Planned", rows: sickle, field: "elective", colour: "var(--planned)" },
      { name: "emergency", short: "Emergency", rows: sickle, field: "emergency", colour: "var(--emergency)" },
    ],
  }),
);
table(
  "trend-table",
  ["Year", "Emergency", "Planned", "Other", "All admissions"],
  sickle.map((d) => [d.year, count(d.emergency), count(d.elective), count(d.other_method), count(d.admissions)]),
);

const CONDITIONS = ["D57", "ALL", "E84"];
const conditionLegend = CONDITIONS.map((code) => [NAMES[code], COLOURS[code]]);
for (const [id, field, label] of [
  ["index-all", "admissions_index", "all admissions"],
  ["index-emergency", "emergency_index", "emergency admissions"],
]) {
  draw(id, conditionLegend, "lines",
    `Line chart of ${label}. Sickle cell rose most, all patients rose less, cystic fibrosis fell.`,
    (width) => lines({
      width,
      height: 320,
      max: 220,
      grid: [0, 50, 100, 150, 200],
      format: (value) => String(Math.round(value)),
      series: CONDITIONS.map((code) => ({
        name: NAMES[code],
        short: { D57: "Sickle cell", ALL: "All patients", E84: "Cystic f." }[code],
        rows: byCode(index, code), field, colour: COLOURS[code],
        // Two emergency lines end close together, so their labels move apart slightly.
        nudge: field === "emergency_index" ? { D57: -4, ALL: 4 }[code] : 0,
      })),
    }));
}
table(
  "index-table",
  ["Year", ...CONDITIONS.flatMap((code) => [`${NAMES[code]}, all`, `${NAMES[code]}, emergency`])],
  byCode(index, "D57").map((row) => [
    row.year,
    ...CONDITIONS.flatMap((code) => {
      const match = index.find((d) => d.code === code && d.year === row.year);
      return [count(match.admissions), count(match.emergency)];
    }),
  ]),
);

draw("age", [["Sickle cell crisis", COLOURS.D57], ["All patients", COLOURS.ALL]], "bars",
  "Column chart. Crisis care peaks at ages 20 to 29. Care for all patients peaks at 60 and over.",
  (width) => columns({
    width, rows: age, group: "age_group", groups: byCode(age, "ALL").map((d) => d.age_group), code: "D57.0", axis: "Age",
  }));
draw("deprivation", [["Sickle cell", COLOURS.D57], ["All patients", COLOURS.ALL]], "bars",
  "Column chart. Sickle cell care is concentrated in the more deprived areas. All patients are spread evenly.",
  (width) => columns({
    width, rows: deprivation, group: "decile", groups: d3.range(1, 11), code: "D57",
    axis: "Tenths of areas: 1 is most deprived, 10 is least",
  }));
table(
  "people-table",
  ["Group", "Sickle cell", "All patients"],
  [
    ...byCode(age, "ALL").map((d, i) => [`Age ${d.age_group} (crisis)`, share(byCode(age, "D57.0")[i].share), share(d.share)]),
    ...byCode(deprivation, "ALL").map((d, i) => [
      `Area tenth ${d.decile}${{ 1: " (most deprived)", 10: " (least deprived)" }[d.decile] ?? ""}`,
      share(byCode(deprivation, "D57")[i].share), share(d.share),
    ]),
  ],
);

const inBands = (group) => BANDS.map((name, i) =>
  `${audits.filter((d) => d.patients === group && d.band === i + 1).length} at ${name}`).join(", ");
draw("audits", [], "bars",
  `Dot chart. ${GROUPS.map((group) => `${group}: ${inBands(group)}`).join(". ")}.`, dots);
table(
  "audits-table",
  ["Trust", "Patients", "In time", "Date of check", "Note", "Source"],
  audits.map((d) => {
    const link = document.createElement("a");
    link.href = d.source;
    link.textContent = `Page ${d.source.split("=")[1]}`;
    link.setAttribute("aria-label", `${d.trust} review, page ${d.source.split("=")[1]}`);
    return [d.trust, d.patients, d.shown, d.period, d.note, link];
  }),
);
