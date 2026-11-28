"use strict";

const data = JSON.parse(document.getElementById("study-data").textContent);
const byId = id => document.getElementById(id);
const comparison = data.comparison;
const storageKey = "bnoc-study-" + data.schemaVersion + ":" + location.pathname + ":" + data.reference;
if (comparison) document.body.classList.add("study-comparison");
const roles = ["primary", "english", "original"];
const wordIds = data.primer[0].items.map(item => item.id);
const sentence = data.primer.find(stage => stage.kind === "sentence").items[0];
const historyCards = data.history.map((record, index) => ({
  id: index === 0 ? "history" : "history-" + record.id, label: record.scope === "historical" ? "역사 자료" : "본문의 장면과 장르", record,
}));
const common = [
  ...data.primer.map((stage, index) => ({
    id: index === 0 ? "words" : "first-" + stage.kind, label: "처음 읽기 · " + data.units[stage.kind], stage,
  })),
  ...historyCards,
  ...(comparison ? [
    {id: "compare", label: "세 전통 함께 읽기", record: comparison.intro},
    ...data.primer.map(stage => ({
      id: "reread-" + stage.kind, label: "다시 읽기 · " + data.units[stage.kind], stage, reread: true,
      title: "다시 읽기 · " + data.units[stage.kind],
    })),
    ...Object.entries(comparison.phases).flatMap(([phase, cards]) => cards.map(record => ({
      id: phase + "-" + record.id, label: data.phases[phase], record, phase,
    }))),
  ] : [{id: "courses", label: "교단 코스", title: "어느 전통으로 완주할까요?"}]),
];
const courseTracks = new Map(data.courses.map(course => [course.id, [
  ...course.intro.map((record, index) => ({id: index === 0 ? course.id : course.id + "-intro-" + (index + 1),
    label: course.name + " · " + data.scopes[record.scope], record, course})),
  ...data.primer.map(stage => ({id: course.id + "-reread-" + stage.kind,
    label: course.name + " · 다시 읽기 · " + data.units[stage.kind], stage, course})),
  ...Object.entries(course.phases).flatMap(([phase, cards]) => cards.map(record => ({
    id: course.id + "-" + phase + "-" + record.id, label: course.name + " · " + data.phases[phase], record, course, phase,
  }))),
]]));
const allPages = new Map([...common, ...Array.from(courseTracks.values()).flat()].map(page => [page.id, page]));
const notes = new Map(data.history.map(record => [record.id, record]));
const firstItems = new Map(data.primer.flatMap(stage => stage.items.map(item => [item.id, item])));

let saved = {last: "words", courses: {}, words: [], answers: []};
try {
  const raw = JSON.parse(localStorage.getItem(storageKey) || "{}");
  saved.last = allPages.has(raw.last) ? raw.last : "words";
  saved.words = Array.isArray(raw.words) ? wordIds.filter(id => raw.words.includes(id)) : [];
  saved.answers = Array.isArray(raw.answers) ? data.primer.map(stage => stage.kind).filter(key => raw.answers.includes(key)) : [];
  for (const [key, track] of courseTracks) {
    if (track.some(page => page.id === raw.courses?.[key])) saved.courses[key] = raw.courses[key];
  }
} catch {
  // A fresh session can read the whole course when browser storage is unavailable.
}

const modal = byId("sheet");
let page;
let afterRead;
let sheetTrigger;

function el(tag, value, cls) {
  const node = document.createElement(tag);
  if (typeof value === "string") node.textContent = value;
  if (cls) node.className = cls;
  return node;
}

function action(label, run, className) {
  const button = el("button", label, className);
  button.type = "button";
  button.addEventListener("click", () => run(button));
  return button;
}

function prose(text) {
  return el("p", text, "prose");
}

function sourceLinks(ids) {
  const nav = el("div", null, "sources");
  nav.hidden = !ids.length;
  for (const key of new Set(ids)) {
    const source = data.sources[key];
    const link = el("a", source.title + " · " + source.locator);
    link.href = source.url;
    link.dataset.sourceId = key;
    nav.append(link);
  }
  return nav;
}

function foreign(node, language) {
  node.lang = language === "he-arc" ? "he" : language;
  node.dir = ["he", "he-arc", "arc"].includes(language) ? "rtl" : "ltr";
}


function verseSource(label, key) {
  const link = el("a", label, "verse-source");
  link.href = data.sources[key].url;
  link.dataset.sourceId = key;
  return link;
}

function excerpt(part) {
  const group = el("div", null, "verse-line");
  const cue = part.summary ? " · 풀이" : "";
  group.append(verseSource(part.name + " · " + part.address + cue, part.sourceId));
  const text = prose(part.text);
  foreign(text, part.language);
  group.append(text);
  return group;
}

function rows(item) {
  const section = el("div", null, "verse-rows");
  for (const row of item.rows) {
    const block = el("div", null, "verse-line");
    block.dataset.role = row.role;
    const caption = [row.name, row.address].filter(Boolean).join(" · ");
    if (row.parts.length) {
      block.append(verseSource(caption, row.parts[0].sourceId));
      const parts = row.parts.map(part => part.text);
      const label = row.parts[0].summary ? "풀이 · " : "";
      const line = prose(label + parts.join(" … "));
      foreign(line, row.language);
      block.append(line);
    } else {
      block.append(el("p", caption, "verse-label"), prose(row.reason));
    }
    section.append(block);
  }
  return section;
}

function related(item) {
  const section = el("section", null, "reading");
  section.hidden = !(item.relation || item.scopeNote);
  if (item.relation) {
    section.append(el("h3", data.relations[item.relation.type]), prose(item.relation.reason));
    section.append(...item.related.map(excerpt));
  } else if (item.scopeNote) {
    section.append(el("h3", "교차 본문을 찾아본 범위"), prose(item.scopeNote));
  }
  return section;
}

function earlier(refs, course) {
  const group = el("section", null, "early-refs");
  group.append(el("h3", "앞서 읽은 근거"));
  const records = new Map(notes);
  for (const record of course?.intro || []) records.set(record.id, record);
  for (const cards of Object.values(course?.phases || {})) {
    for (const record of cards) records.set(record.id, record);
  }
  if (comparison) {
    records.set("compare", comparison.intro);
    for (const cards of Object.values(comparison.phases)) {
      for (const record of cards) records.set(record.id, record);
    }
  }
  for (const id of refs) {
    const card = records.get(id);
    const item = firstItems.get(id);
    const disclosure = el("details");
    disclosure.append(el("summary", (card || item).title));
    if (card) {
      disclosure.append(...card.body.map(prose), ...(card.related || []).map(excerpt), sourceLinks(card.sourceIds || []));
    } else {
      disclosure.append(rows(item), prose(item.first), related(item), sourceLinks(item.sourceIds));
    }
    group.append(disclosure);
  }
  return group;
}

function openSheet(title, content, trigger, doneLabel = "읽던 카드로 돌아가기", onDone) {
  sheetTrigger = trigger;
  afterRead = onDone;
  modal.returnValue = "close";
  byId("sheet-title").textContent = title;
  byId("sheet-content").replaceChildren(...content);
  byId("sheet-done").textContent = doneLabel;
  modal.showModal();
  modal.scrollTop = 0;
  byId("sheet-title").focus({preventScroll: true});
}

modal.addEventListener("close", () => {
  if (modal.returnValue === "done") afterRead?.();
  if (sheetTrigger?.isConnected) sheetTrigger.focus({preventScroll: true});
  afterRead = undefined;
  sheetTrigger = undefined;
});

function comparisonParts(record, inDialog = false) {
  const sections = [];
  const main = el("div", null, "comparison-meaning");
  main.append(...record.body.map(prose));
  sections.push(main);
  if (record.traditions?.length) {
    const wrap = el("section", null, "comparison-wrap");
    wrap.append(el(inDialog ? "h3" : "h2", "전통별 설명", "comparison-heading"));
    const grid = el("div", null, "comparison-grid");
    for (const branch of record.traditions) {
      const lane = el("section", null, "comparison-lane");
      lane.dataset.tradition = branch.id;
      lane.append(el(inDialog ? "h4" : "h3", comparison.traditions[branch.id]));
      if (branch.body) {
        lane.append(...branch.body.map(prose), sourceLinks(branch.sourceIds));
      } else {
        lane.append(prose(branch.reason));
      }
      grid.append(lane);
    }
    wrap.append(grid);
    sections.push(wrap);
  }
  if (record.takeaway) {
    const conclusion = el("div", null, "comparison-takeaway");
    conclusion.append(...record.takeaway.map(prose));
    sections.push(conclusion);
  }
  for (const example of record.examples || []) {
    const scene = el("section", null, "comparison-example");
    scene.append(el(inDialog ? "h3" : "h2", example.title), ...example.body.map(prose));
    sections.push(scene);
  }
  sections.push(sourceLinks(record.sourceIds || []));
  return sections;
}

function readItem(item, trigger) {
  const deeper = page.course?.reread[item.id];
  const reviewed = comparison?.reread[item.id];
  const first = el("section", null, "reading");
  first.append(el("h3", "처음 확인한 뜻"), prose(item.first));
  const nodes = [rows(item)];
  if (reviewed && page.reread) {
    nodes.push(...comparisonParts(reviewed, true), related(item), earlier(reviewed.from),
               sourceLinks(item.sourceIds));
    const recap = el("details", null, "note-disclosure");
    recap.append(el("summary", "처음 읽은 설명"), prose(item.first));
    nodes.push(recap);
  } else if (deeper) {
    if (item.relation || item.scopeNote) {
      const compare = el("details", null, "note-disclosure");
      const label = item.relation ? data.relations[item.relation.type] + " · " + item.related[0].address : "확인한 교차 본문 범위";
      compare.append(el("summary", label), related(item));
      nodes.push(compare);
    }
    const reading = el("section", null, "reading");
    reading.append(el("h3", "다시 읽어 보이는 점"), prose(deeper.insight));
    const today = el("section", null, "today");
    today.append(el("h3", "오늘의 장면"), prose(deeper.today.scene), prose(deeper.today.reading),
                 prose(deeper.today.boundary));
    const recap = el("details", null, "note-disclosure");
    recap.append(el("summary", "처음 확인한 뜻 다시 보기"), prose(item.first), sourceLinks(item.sourceIds));
    nodes.push(reading, today, recap, earlier(deeper.from, page.course), sourceLinks(deeper.sourceIds || []));
  } else {
    nodes.push(related(item), first, sourceLinks(item.sourceIds));
  }
  const wordGate = page.id === "words";
  openSheet(item.title, nodes, trigger, wordGate ? "확인하고 본문으로" : undefined, wordGate ? () => {
    if (!saved.words.includes(item.id)) saved.words.push(item.id);
    trigger.classList.add("reviewed");
    trigger.setAttribute("aria-label", trigger.textContent + " · 확인함");
    save();
    updatePager();
  } : undefined);
}

function visibleVerse(item, row, text) {
  const control = action(text, button => readItem(item, button));
  control.setAttribute("aria-haspopup", "dialog");
  foreign(control, row.language);
  if (page.id === "words" && saved.words.includes(item.id)) {
    control.classList.add("reviewed");
    control.setAttribute("aria-label", text + " · 확인함");
  }
  return control;
}

function lexemes(stage) {
  const grid = el("div", null, "verse-rows");
  const rolesAvailable = page.course || page.reread ? roles : ["primary"];
  if (stage.kind === "word") {
    for (const role of rolesAvailable) {
      const line = el("div", null, "verse");
      line.dataset.role = role;
      const matches = stage.items.flatMap(item => item.rows.filter(row => row.role === role && row.parts.length)
        .flatMap(row => row.parts.map(part => ({item, row, part}))));
      const baseOrder = [...new Set(stage.items.flatMap(item => item.rows.map(row => row.baseId)))];
      matches.sort((a, b) => baseOrder.indexOf(a.row.baseId) - baseOrder.indexOf(b.row.baseId) ||
        (a.part.start ?? 0) - (b.part.start ?? 0));
      if (matches.length && matches.every(match => match.row.language === matches[0].row.language)) {
        foreign(line, matches[0].row.language);
      }
      for (const match of matches) line.append(visibleVerse(match.item, match.row, match.part.text));
      if (line.childElementCount) {
        grid.append(el("p", matches[0].row.name, "verse-label"), line);
      }
    }
  } else {
    const items = el("div", null, "items");
    for (const item of stage.items) {
      const relatedAddresses = [...new Set(item.related.map(part => part.address))].join(" · ");
      const type = item.relation ? data.relations[item.relation.type] : "";
      const btn = action(item.title, trigger => readItem(item, trigger));
      btn.setAttribute("aria-haspopup", "dialog");
      const cue = [type, relatedAddresses].filter(Boolean).join(" · ");
      if (cue) btn.append(el("span", cue, "item-cue"));
      items.append(btn);
    }
    grid.append(items);
  }
  return grid;
}

function quiz(stage) {
  const card = el("section", null, "quiz");
  const question = stage.quiz;
  const choices = el("div", null, "choices");
  const reply = el("p", null, "answer");
  reply.setAttribute("role", "status");
  reply.hidden = true;
  function mark() {
    reply.hidden = false;
    reply.textContent = question.explanation;
    for (const [index, button] of Array.from(choices.children).entries()) {
      button.disabled = true;
      if (index === question.correct) button.classList.add("right");
    }
  }
  question.choices.forEach((label, index) => choices.append(action(label, () => {
    if (index !== question.correct) {
      reply.hidden = false;
      reply.textContent = question.hint;
      return;
    }
    if (!saved.answers.includes(stage.kind)) saved.answers.push(stage.kind);
    mark();
    save();
    updatePager();
    byId("next").focus();
  })));
  if (saved.answers.includes(stage.kind)) mark();
  card.append(el("h3", question.question), choices, reply);
  return card;
}

function chooseCourse(root) {
  root.append(prose(data.case));
  const list = el("div", null, "course-list");
  for (const course of data.courses) {
    const option = el("section", null, "course-option");
    option.append(el("h2", course.name), el("p", course.intro[0].title));
    const controls = el("div", null, "row-actions");
    const resume = saved.courses[course.id];
    if (resume && resume !== course.id) {
      controls.append(action(course.name + " 이어 읽기", () => navigate(resume), "primary"));
    }
    controls.append(action(course.name + " 처음부터", () => navigate(course.id), resume ? "" : "primary"));
    option.append(controls);
    list.append(option);
  }
  root.append(list);
}

function readingCard(root, record) {
  if (comparison && record.traditions) {
    root.append(...comparisonParts(record));
    if (record.from) root.append(earlier(record.from));
    if (page.phase === "application") {
      const link = el("a", "누가 무엇을 청했는지 다시 읽기", "toc-link");
      link.href = "#reread-sentence";
      root.append(link);
    }
    return;
  }
  root.append(...record.body.map(prose));
  if (record.related) root.append(...record.related.map(excerpt));
  if (record.cases) {
    const situations = el("div", null, "situations");
    for (const scene of record.cases) {
      const row = el("section");
      row.append(el("h3", scene.condition), prose(scene.action), prose(scene.reason));
      situations.append(row);
    }
    root.append(situations);
  }
  if (record.from) root.append(earlier(record.from, page.course));
  root.append(sourceLinks(record.sourceIds));
  if (page.phase === "application") {
    const link = el("a", "원구절로 돌아가기", "toc-link");
    link.href = "#" + page.course.id + "-reread-sentence";
    root.append(link);
  }
}

function ready(current) {
  if (current.id === "words") return wordIds.every(id => saved.words.includes(id)) &&
    (!current.stage.quiz || saved.answers.includes(current.stage.kind));
  return !current.stage?.quiz || Boolean(current.course || current.reread) || saved.answers.includes(current.stage.kind);
}

function updatePager() {
  const track = page.course ? courseTracks.get(page.course.id) : common;
  const index = track.indexOf(page);
  byId("prev").disabled = index === 0 && !page.course;
  byId("next").hidden = page.id === "courses";
  byId("next").disabled = !ready(page);
  byId("next").textContent = index === track.length - 1 ? (comparison ? "처음으로" : "교단 코스 보기") :
    track[index + 1].id === "history" ? "역사와 문맥 읽기" :
    track[index + 1].id === "compare" ? "세 전통 함께 읽기" :
    track[index + 1].id === "courses" ? "교단 코스 선택" : "다음";
  byId("status").textContent = page.id === "words" ? "단어 " + saved.words.length + " / " + wordIds.length + " 확인" :
    !ready(page) ? "본문에서 근거를 찾아 하나를 골라 보세요." : "";
}

function showReference() {
  const bar = byId("current-passage");
  bar.hidden = page.id === "words";
  if (bar.hidden) return;
  const primary = sentence.rows.filter(row => row.role === "primary");
  const visible = comparison ? primary : primary.slice(0, 1);
  bar.replaceChildren(...visible.flatMap(row => {
    const label = row.parts[0].summary ? "풀이 · " : "";
    const text = label + row.parts.map(part => part.text).join(" … ");
    return [el("p", row.address, "verse-label"), prose(text)];
  }));
  const open = action("세 판본 열기", trigger => readItem(sentence, trigger));
  open.setAttribute("aria-haspopup", "dialog");
  bar.append(open);
}

function renderPage(focus = true) {
  const root = byId("activity");
  const track = page.course ? courseTracks.get(page.course.id) : common;
  const stage = page.stage;
  const index = track.indexOf(page) + 1;
  root.replaceChildren();
  byId("card").dataset.unit = stage?.kind || page.phase || "";
  byId("chapter").textContent = page.label;
  byId("position").textContent = index + " / " + track.length;
  byId("progress").max = track.length;
  byId("progress").value = index;
  byId("title").textContent = page.title || page.record?.title || (stage && (page.course ? "다시 읽기 · " + data.units[stage.kind] : stage.title));
  if (page.id === "courses") {
    chooseCourse(root);
  } else if (stage) {
    if (comparison && page.id === "words") {
      const reading = el("section", null, "opening-passage");
      reading.append(rows(sentence));
      root.append(prose(data.case), reading);
    }
    const question = page.reread ? (stage.rereadLead || "다시 읽고 싶은 표현을 누르세요.") : page.course ? stage.title.replace(/[?.!]$/, "") + (stage.title.endsWith("?") ? "? " : ". ") + "표현을 눌러 다시 읽어 보세요." :
      stage.kind === "word" ? "본문의 표현을 눌러 영어와 원전에서 어떻게 쓰였는지 확인하세요." : "";
    if (question) root.append(prose(question));
    root.append(lexemes(stage));
    if (!page.course && !page.reread && stage.quiz) root.append(quiz(stage));
  } else {
    readingCard(root, page.record);
  }
  showReference();
  updatePager();
  if (focus) {
    byId("title").focus({preventScroll: true});
    window.scrollTo(0, 0);
  }
}

function save() {
  try { localStorage.setItem(storageKey, JSON.stringify(saved)); } catch {}
}

function route(key) {
  if (key === "start") return "words";
  if (comparison) {
    if (key === "reread") return "reread-word";
    if (key === "courses") return "compare";
    const old = /^(catholic|presbyterian|lutheran)(?:-(.+))?$/.exec(key);
    if (old) {
      const [, , suffix] = old;
      if (allPages.has(suffix)) return suffix;
      const phase = Object.keys(data.phases).find(name => suffix?.startsWith(name + "-"));
      return phase ? common.find(record => record.phase === phase).id : "compare";
    }
  }
  if (key === "reread") {
    const recent = allPages.get(saved.last)?.course?.id;
    return recent ? recent + "-reread-word" : "courses";
  }
  return allPages.has(key) ? key : saved.last;
}

function navigate(key, {push = true, focus = true} = {}) {
  page = allPages.get(route(key));
  saved.last = page.id;
  if (page.course) saved.courses[page.course.id] = page.id;
  if (push && location.hash !== "#" + page.id) history.pushState(null, "", "#" + page.id);
  save();
  renderPage(focus);
}

function move(step) {
  const track = page.course ? courseTracks.get(page.course.id) : common;
  navigate(track[track.indexOf(page) + step]?.id || (comparison ? "words" : "courses"));
}

function tocLink(record) {
  const link = el("a", record.label + " · " + (record.record?.title || record.stage?.title || record.title), "toc-link");
  link.href = "#" + record.id;
  link.addEventListener("click", event => {
    event.preventDefault();
    const returnTo = sheetTrigger;
    modal.close();
    // Closing the dialog normally returns focus to its trigger. Page navigation moves it to the new title.
    if (returnTo) sheetTrigger = undefined;
    navigate(record.id);
  });
  return link;
}

byId("contents").addEventListener("click", event => {
  const shared = el("div", null, "toc-group");
  shared.append(...common.map(tocLink));
  const nodes = [shared];
  if (page.course) {
    const own = el("div", null, "toc-group");
    own.append(el("h3", page.course.name + " 코스"), ...courseTracks.get(page.course.id).map(tocLink));
    nodes.push(own);
  }
  openSheet("읽기 목차", nodes, event.currentTarget);
});
byId("references").addEventListener("click", event => {
  const nodes = data.credits.map(credit => {
    const group = el("div", null, "reading");
    group.append(prose(credit.label));
    if (credit.license) {
      const link = el("a", credit.license[0]);
      link.href = credit.license[1];
      group.append(link);
    }
    return group;
  });
  openSheet("판본과 출처", [...nodes, sourceLinks(Object.keys(data.sources))], event.currentTarget);
});
byId("concordance").hidden = !data.usage.length;
byId("concordance").addEventListener("click", event => {
  const nodes = data.usage.map(record => {
    const part = el("section", null, "reading");
    const link = el("a", record.corpus + " · 고정 판본");
    link.href = record.url;
    part.append(el("h3", record.lemma + " · " + record.tokens + "회 · " + record.verseCount + "절"),
      prose(record.note), ...record.examples.map(excerpt), link);
    return part;
  });
  openSheet("원전의 다른 용례", nodes, event.currentTarget);
});
const compareLink = byId("course-link");
if (comparison) {
  compareLink.href = "#compare";
  compareLink.textContent = "세 전통";
}
compareLink.addEventListener("click", event => {
  event.preventDefault();
  navigate(comparison ? "compare" : "courses");
});
byId("prev").addEventListener("click", () => move(-1));
byId("next").addEventListener("click", () => move(1));
window.addEventListener("hashchange", () => navigate(location.hash.slice(1), {push: false}));
document.querySelector(".pager").hidden = false;
navigate(location.hash.slice(1), {push: false, focus: false});
