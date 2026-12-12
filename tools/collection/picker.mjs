// SPDX-License-Identifier: GPL-3.0-only
import {assemble,allLessons} from "./collection.mjs";

// Controls outside this component own confirmation, connection and transfer.
export function picker(root,fit,courses,wrap,change) {
  const element = (kind,parent,copy="") => {
    const node = document.createElement(kind);
    node.textContent = copy;
    parent.append(node);
    return node;
  };
  const items = allLessons(courses), selected = new Set();
  const buttons = element("div",root);
  const choose = (name, fn) => {
    const b = element("button",buttons,name); b.type = "button"; b.onclick = fn;
  };
  choose("All lessons", () => { for (const item of items) selected.add(item); update(); });
  choose("Clear", () => { selected.clear(); update(); });
  const filter = element("label",root,"Browse by ");
  const by = element("select",filter);
  for (const [key,label] of [["course","Course"],["author","Creator"],["lesson","Lesson"]])
    by.add(new Option(label,key));
  const search = element("input",root);
  search.type="search"; search.placeholder="Find a lesson, creator or course";
  search.setAttribute("aria-label",search.placeholder);
  const list = element("div",root);
  list.className="tater-options";
  const status = element("p",root); status.setAttribute("role","status");
  const meter = element("meter",root); meter.setAttribute("aria-label","Storage used");
  const checks = [];
  function update() {
    for (const [box,group] of checks) {
      const n = group.filter(item => selected.has(item)).length;
      box.checked = n === group.length;
      box.indeterminate = n>0 && n<group.length;
    }
    try {
      const result = assemble(fit,items.filter(item => selected.has(item)),wrap);
      meter.hidden=false; meter.max=result.limit; meter.value=result.size;
      status.textContent = `${result.count} selected · ${(result.limit-result.size).toLocaleString()} bytes free`;
      change(result);
    } catch(e) {
      status.textContent=e.message;
      meter.hidden=true;
      change(null);
    }
  }
  function checkbox(parent,label,group) {
    const row = element("label",parent);
    const input = element("input",row); input.type="checkbox"; row.append(" "+label);
    checks.push([input,group]);
    input.onchange=()=>{
      for (const item of group) input.checked ? selected.add(item) : selected.delete(item);
      update();
    };
  }
  function render() {
    list.replaceChildren(); checks.length=0;
    const groups=new Map();
    for (const item of items) {
      const {lesson,course}=item;
      if (![lesson.title,lesson.author,course.title].join(" ").toLowerCase().includes(search.value.toLowerCase())) continue;
      const key=by.value==="course"?course:by.value==="author"?lesson.author:"";
      if (!groups.has(key)) groups.set(key,[]);
      groups.get(key).push(item);
    }
    for (const [key,group] of groups) {
      const section = element("div",list);
      if (by.value!=="lesson") checkbox(element("strong",section),key.title||key||"No byline",group);
      for (const item of group) {
        const {course,lesson}=item;
        const parts=[lesson.title];
        if (by.value!=="author" && lesson.author) parts.push(lesson.author);
        if (by.value!=="course") parts.push(course.title);
        checkbox(section,parts.join(" · "),[item]);
      }
    }
    if (!groups.size) element("p",list,"No matches.");
    update();
  }
  by.onchange=render; search.oninput=render; render();
}
