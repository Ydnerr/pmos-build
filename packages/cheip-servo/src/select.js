/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

// Text selected by a finger: hold a word, then move to take more. Servo selects
// words for a mouse, on a double click, so that is what a held finger becomes
// (finger.rs). This is the page's side of it: is there text to select under the
// finger, and the page itself must not hear of that double click.
(function (what, x, y) {
  "use strict";
  const KEPT = "__cheipKeptFromPage";
  const MOUSE = [
    "pointerdown", "pointerup", "pointermove", "pointerover", "pointerenter",
    "mousedown", "mouseup", "mousemove", "mouseover", "mouseenter", "click", "dblclick",
  ];
  const selection = window.getSelection();

  function keep(event) {
    event.stopImmediatePropagation();
    // a link would open
    if (event.type.endsWith("click")) event.preventDefault();
  }

  function release() {
    if (!window[KEPT]) return;
    for (const type of MOUSE) window.removeEventListener(type, window[KEPT], true);
    delete window[KEPT];
  }

  // the innermost element under the finger, inside components too
  function elementAt() {
    let found = document.elementFromPoint(x, y);
    while (found && found.shadowRoot) {
      const inner = found.shadowRoot.elementFromPoint(x, y);
      if (!inner || inner === found) break;
      found = inner;
    }
    return found;
  }

  function textUnderFinger() {
    const element = elementAt();
    if (!element || element.isContentEditable) return false;
    if (element.closest("input, textarea, select, button, canvas, video")) return false;
    if (getComputedStyle(element).userSelect === "none") return false;
    const near = (box) =>
      x > box.left - 4 && x < box.right + 4 && y > box.top - 4 && y < box.bottom + 4;
    const texts = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    for (let text, seen = 0; (text = texts.nextNode()) && seen < 400; seen++) {
      if (!text.data.trim()) continue;
      range.selectNodeContents(text);
      if (Array.from(range.getClientRects()).some(near)) return true;
    }
    return false;
  }

  switch (what) {
    case "hold": {
      const zoomed = window.visualViewport;
      if (zoomed) [x, y] = [x + zoomed.offsetLeft, y + zoomed.offsetTop];
      if (!textUnderFinger()) return "";
      release();
      window[KEPT] = keep;
      for (const type of MOUSE) window.addEventListener(type, keep, true);
      return "yes";
    }
    case "release":
      release();
      break;
    case "all":
      selection.selectAllChildren(document.body);
      break;
    case "none":
      selection.removeAllRanges();
      break;
    case "take": {
      const text = String(selection);
      selection.removeAllRanges();
      return text;
    }
  }
  return String(selection);
})
