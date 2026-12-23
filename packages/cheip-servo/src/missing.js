// What pages take for granted and Servo 0.9 does not have. This runs before any
// script of the page, and adds only what is not there. A script that calls
// something that does not exist stops, and some never do: the front page of
// GitHub calls element.animate() for every picture, fails, throws a part of the
// page away and builds it again, 1200 times in five seconds.
(() => {
  "use strict";
  const add = (to, all) => {
    if (!to) return;
    for (const [name, what] of Object.entries(Object.getOwnPropertyDescriptors(all))) {
      if (!(name in to)) Object.defineProperty(to, name, { ...what, enumerable: true, configurable: true });
    }
  };

  // ---- element.animate() ----
  // Nothing moves. What a script waits for happens when it would have: the
  // promise, the event, and the styles that stay when the animation has ended.
  // The styles of every step of every element are more than a small phone has
  // time for, and nobody misses a picture that does not fade in.
  const unended = new Set();
  const inCss = (name) =>
    name === "cssFloat" ? "float" : name.startsWith("--") ? name : name.replace(/[A-Z]/g, (letter) => "-" + letter.toLowerCase());

  class KeyframeEffect {
    #frames;
    #timing = { delay: 0, endDelay: 0, fill: "auto", iterationStart: 0, iterations: 1, duration: "auto", direction: "normal", easing: "linear" };
    constructor(target, frames, options) {
      this.target = target ?? null;
      this.setKeyframes(frames);
      this.updateTiming(typeof options === "number" ? { duration: options } : options);
      this.pseudoElement = options?.pseudoElement ?? null;
      this.composite = options?.composite ?? "replace";
    }
    setKeyframes(frames) {
      if (frames && !Array.isArray(frames) && typeof frames[Symbol.iterator] !== "function") {
        // { opacity: [0, 1] }: each property with its values
        const lists = Object.entries(frames).map(([name, value]) => [name, Array.isArray(value) ? value : [value]]);
        const count = Math.max(0, ...lists.map(([, list]) => list.length));
        frames = Array.from({ length: count }, (_, i) =>
          Object.fromEntries(lists.filter(([, list]) => list.length + i >= count).map(([name, list]) => [name, list[list.length - count + i]])));
      }
      this.#frames = [...(frames ?? [])].map((frame) => ({ ...frame }));
    }
    getKeyframes() {
      const last = Math.max(this.#frames.length - 1, 1);
      return this.#frames.map((frame, i) => ({ offset: null, easing: "linear", composite: "auto", ...frame, computedOffset: frame.offset ?? i / last }));
    }
    updateTiming(timing) {
      for (const name in this.#timing) if (timing?.[name] !== undefined) this.#timing[name] = timing[name];
    }
    getTiming() {
      return { ...this.#timing };
    }
    getComputedTiming() {
      const { duration, iterations, delay, endDelay } = this.#timing;
      const once = Number(duration) || 0;
      const active = once && iterations ? once * iterations : 0;
      return { ...this.#timing, duration: once, activeDuration: active, endTime: Math.max(0, delay + active + endDelay), localTime: null, progress: null, currentIteration: null };
    }
  }

  class Animation extends EventTarget {
    id = "";
    effect;
    timeline;
    onfinish = null;
    oncancel = null;
    onremove = null;
    replaceState = "active";
    pending = false;
    #rate = 1;
    #state = "idle";
    // where it is: at a time that stands still, or since a time that does not
    #held = null;
    #since = null;
    #alarm = 0;
    #ready;
    #finished;
    #settle;
    #before = null;

    constructor(effect = null, timeline = document.timeline) {
      super();
      this.effect = effect;
      this.timeline = timeline ?? null;
      this.#again();
      this.#ready = Promise.resolve(this);
    }
    #again() {
      this.#finished = new Promise((resolve, reject) => (this.#settle = { resolve, reject }));
      this.#finished.catch(() => {});
    }
    get #end() {
      return this.effect?.getComputedTiming().endTime ?? 0;
    }
    get playState() {
      return this.#state;
    }
    get ready() {
      return this.#ready;
    }
    get finished() {
      return this.#finished;
    }
    get playbackRate() {
      return this.#rate;
    }
    set playbackRate(rate) {
      this.updatePlaybackRate(rate);
    }
    get currentTime() {
      if (this.#since === null) return this.#held;
      const now = (performance.now() - this.#since) * this.#rate;
      return this.#rate < 0 ? Math.max(0, now) : Math.min(this.#end, now);
    }
    set currentTime(time) {
      if (time === null) return;
      const runs = this.#state === "running" || this.#state === "finished";
      this.#hold(time);
      if (runs) this.#run();
      else if (this.#state === "idle") this.#state = "paused";
    }
    get startTime() {
      return this.#since;
    }
    set startTime(time) {
      if (time === null) return this.pause();
      this.currentTime = (performance.now() - time) * this.#rate;
      this.play();
    }
    #hold(time) {
      clearTimeout(this.#alarm);
      this.#held = time;
      this.#since = null;
    }
    #run() {
      const at = this.#held ?? 0;
      this.#since = this.#rate ? performance.now() - at / this.#rate : null;
      this.#state = "running";
      unended.add(this);
      const left = this.#rate > 0 ? (this.#end - at) / this.#rate : this.#rate < 0 ? at / -this.#rate : Infinity;
      clearTimeout(this.#alarm);
      if (left < 2 ** 31) this.#alarm = setTimeout(() => this.#done(), Math.max(0, left));
    }
    play() {
      if (this.#state === "running") return;
      if (this.#state === "finished") this.#again();
      let at = this.currentTime;
      if (at === null || (this.#rate >= 0 && (at < 0 || at >= this.#end))) at = this.#rate < 0 ? this.#end : 0;
      else if (this.#rate < 0 && at <= 0) at = this.#end;
      this.#hold(at);
      this.#run();
    }
    pause() {
      if (this.#state === "paused") return;
      this.#hold(this.currentTime ?? 0);
      this.#state = "paused";
      unended.add(this);
    }
    reverse() {
      this.updatePlaybackRate(-this.#rate);
      this.play();
    }
    updatePlaybackRate(rate) {
      const at = this.currentTime;
      this.#rate = rate;
      if (this.#state !== "running") return;
      this.#hold(at);
      this.#run();
    }
    finish() {
      if (this.#rate === 0 || this.#end === Infinity) throw new DOMException("This animation has no end", "InvalidStateError");
      this.#hold(this.#rate < 0 ? 0 : this.#end);
      this.#done();
    }
    #done() {
      this.#hold(this.#rate < 0 ? 0 : this.#end);
      this.#state = "finished";
      unended.delete(this);
      this.#settle.resolve(this);
      this.#tell("finish");
      // most scripts set the last styles themselves by now, and cancel it
      setTimeout(() => this.#state === "finished" && this.#stay());
    }
    // fill: "forwards" keeps the last styles, until the animation is cancelled
    #stay() {
      const { fill, direction, iterations } = this.effect?.getTiming() ?? {};
      if ((fill !== "forwards" && fill !== "both") || this.#before || this.effect.pseudoElement) return;
      const frames = this.effect.getKeyframes();
      const back = (direction === "reverse" || (direction === "alternate" && iterations % 2 === 0)) !== this.#rate < 0;
      const { offset, computedOffset, easing, composite, ...styles } = frames.at(back ? 0 : -1) ?? {};
      const style = this.effect.target?.style;
      if (!style) return;
      this.#before = Object.entries(styles).map(([name, value]) => {
        name = inCss(name);
        const before = style.getPropertyValue(name);
        style.setProperty(name, value);
        return [name, before, style.getPropertyValue(name)];
      });
    }
    cancel() {
      if (this.#state === "idle") return;
      const ended = this.#state === "finished";
      this.#hold(null);
      this.#state = "idle";
      unended.delete(this);
      for (const [name, before, ours] of this.#before ?? []) {
        const style = this.effect.target.style;
        if (style.getPropertyValue(name) === ours) style.setProperty(name, before);
      }
      this.#before = null;
      if (!ended) {
        this.#settle.reject(new DOMException("The animation was cancelled", "AbortError"));
        this.#tell("cancel");
      }
      this.#again();
    }
    commitStyles() {
      this.#stay();
      this.#before = null;
    }
    persist() {
      this.replaceState = "persisted";
    }
    #tell(what) {
      const event = new Event(what);
      Object.defineProperty(event, "currentTime", { value: what === "finish" ? this.currentTime : null });
      const handler = this["on" + what];
      if (typeof handler === "function") {
        try {
          handler.call(this, event);
        } catch (error) {
          reportError(error);
        }
      }
      this.dispatchEvent(event);
    }
  }

  add(window, { Animation, KeyframeEffect });
  add(Element.prototype, {
    animate(frames, options) {
      const animation = new Animation(new KeyframeEffect(this, frames, options), options?.timeline);
      if (options?.id) animation.id = options.id;
      animation.play();
      return animation;
    },
    getAnimations(options) {
      return [...unended].filter(({ effect }) => effect?.target === this || (options?.subtree && effect?.target && this.contains(effect.target)));
    },
    checkVisibility(options) {
      if (!this.isConnected || !this.getClientRects().length) return false;
      if ((options?.visibilityProperty || options?.checkVisibilityCSS) && getComputedStyle(this).visibility !== "visible") return false;
      if (options?.opacityProperty || options?.checkOpacity) {
        for (let at = this; at; at = at.parentElement) if (getComputedStyle(at).opacity === "0") return false;
      }
      return true;
    },
  });
  add(Document.prototype, {
    getAnimations() {
      return [...unended];
    },
  });

  // ---- the finger ----
  // Touch events are there, but scripts look for these to know about it
  add(Navigator.prototype, {
    get maxTouchPoints() {
      return 5;
    },
  });
  for (const name of ["touchstart", "touchmove", "touchend", "touchcancel"]) {
    const given = new WeakMap();
    const handler = {
      get ["on" + name]() {
        return given.get(this ?? window)?.handler ?? null;
      },
      set ["on" + name](handler) {
        const on = this ?? window;
        const before = given.get(on);
        if (before) on.removeEventListener(name, before.listener);
        if (typeof handler !== "function") return void given.delete(on);
        const listener = (event) => {
          if (handler.call(on, event) === false) event.preventDefault();
        };
        on.addEventListener(name, listener);
        given.set(on, { handler, listener });
      },
    };
    for (const to of [HTMLElement.prototype, SVGElement.prototype, Document.prototype, window]) add(to, handler);
  }

  // ---- the rest ----
  add(window, {
    requestIdleCallback(work, options) {
      return setTimeout(() => {
        const began = performance.now();
        work({ didTimeout: false, timeRemaining: () => Math.max(0, 50 - (performance.now() - began)) });
      }, 1);
    },
    cancelIdleCallback(id) {
      clearTimeout(id);
    },
  });
})();
