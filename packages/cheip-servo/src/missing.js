// Calls that pages count on and Servo 0.9 lacks. A script stops at one that does not
// exist, or goes in circles: GitHub's front page tried element.animate() 1200 times in
// five seconds. Here nothing moves, but everything ends when it should have.
(() => {
  const add = (to, all) => {
    for (const [name, what] of Object.entries(Object.getOwnPropertyDescriptors(all))) if (!(name in to)) Object.defineProperty(to, name, what);
  };
  const live = new Set();

  class Animation extends EventTarget {
    playState = "idle";
    playbackRate = 1;
    currentTime = null;
    #timer;
    #settle;
    #undo;
    constructor(target, frames, options) {
      super();
      const timing = { delay: 0, endDelay: 0, duration: 0, iterations: 1, fill: "auto", ...(typeof options === "number" ? { duration: options } : options) };
      const endTime = timing.delay + (+timing.duration || 0) * timing.iterations + timing.endDelay || 0;
      this.id = timing.id ?? "";
      this.ready = Promise.resolve(this);
      this.effect = { target, getTiming: () => timing, getComputedTiming: () => ({ ...timing, endTime }), getKeyframes: () => (Array.isArray(frames) ? frames : [frames ?? {}]) };
      this.#renew();
    }
    #renew() {
      this.finished = new Promise((resolve, reject) => (this.#settle = { resolve, reject }));
      this.finished.catch(() => {});
    }
    #tell(playState, currentTime, what) {
      clearTimeout(this.#timer);
      Object.assign(this, { playState, currentTime });
      live[playState === "running" || playState === "paused" ? "add" : "delete"](this);
      if (!what) return;
      const event = Object.assign(new Event(what), { currentTime });
      this["on" + what]?.(event);
      this.dispatchEvent(event);
    }
    play() {
      if (this.playState === "running") return;
      if (this.playState === "finished") this.#renew();
      this.#tell("running", 0);
      const { endTime } = this.effect.getComputedTiming();
      if (endTime < 2 ** 31) this.#timer = setTimeout(() => this.finish(), endTime);
    }
    pause() {
      this.#tell("paused", this.currentTime ?? 0);
    }
    reverse() {
      this.play();
    }
    finish() {
      const { endTime, fill, pseudoElement } = this.effect.getComputedTiming();
      this.#settle.resolve(this);
      this.#tell("finished", endTime, "finish");
      // most scripts now set the last styles themselves, and cancel
      if (/forwards|both/.test(fill) && !pseudoElement) setTimeout(() => this.playState === "finished" && this.commitStyles());
    }
    commitStyles() {
      const { style } = this.effect.target;
      const { offset, easing, composite, ...last } = this.effect.getKeyframes().at(-1);
      this.#undo ??= Object.fromEntries(Object.keys(last).map((name) => [name, style[name]]));
      for (const name in last) style[name] = [last[name]].flat().at(-1);
    }
    cancel() {
      if (this.playState === "idle") return;
      if (this.playState === "finished") Object.assign(this.effect.target.style, this.#undo);
      else this.#settle.reject(new DOMException("Cancelled", "AbortError"));
      this.#undo = undefined;
      this.#renew();
      this.#tell("idle", null, "cancel");
    }
    persist() {}
    updatePlaybackRate() {}
  }

  add(window, {
    ontouchstart: null, // how scripts find out about a touch screen
    requestIdleCallback: (work) => setTimeout(() => work({ didTimeout: false, timeRemaining: () => 30 }), 1),
    cancelIdleCallback: (id) => clearTimeout(id),
  });
  add(Navigator.prototype, { maxTouchPoints: 5 });
  add(Document.prototype, { getAnimations: () => [...live] });
  add(Element.prototype, {
    animate(...how) {
      const animation = new Animation(this, ...how);
      animation.play();
      return animation;
    },
    getAnimations(options) {
      return [...live].filter(({ effect: { target } }) => target === this || (options?.subtree && this.contains(target)));
    },
    checkVisibility() {
      return this.getClientRects().length > 0;
    },
  });
})();
