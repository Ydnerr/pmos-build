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

  // Servo cannot say where a piece of text is, only which element is there. One
  // with text of its own will do: beside its words the double click takes none
  function textUnderFinger() {
    const element = elementAt();
    if (!element || element.isContentEditable) return false;
    if (element.closest("input, textarea, select, button, canvas, video")) return false;
    if (getComputedStyle(element).userSelect === "none") return false;
    return Array.from(element.childNodes).some((node) => node.nodeType === Node.TEXT_NODE && node.data.trim());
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
