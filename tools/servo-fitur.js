// Yang sudah ada di semua browser sejak 2023-2025 dan dianggap ada oleh situs: mana yang tidak ada di sini
(() => {
  const ada = {
    'struktur': ['structuredClone', 'queueMicrotask', 'requestIdleCallback', 'cancelIdleCallback', 'reportError', 'BroadcastChannel', 'MessageChannel', 'Worker', 'SharedWorker', 'WebSocket', 'EventSource', 'TextDecoder', 'TextDecoderStream', 'TextEncoderStream', 'CompressionStream', 'DecompressionStream', 'ReadableStream', 'WritableStream', 'TransformStream', 'ReadableStreamDefaultReader', 'AbortController', 'FormData', 'Headers', 'Request', 'Response', 'FileReader', 'Blob', 'File', 'URLPattern', 'WebAssembly', 'indexedDB', 'localStorage', 'sessionStorage', 'caches', 'Notification', 'Animation', 'KeyframeEffect', 'DOMRect', 'DOMMatrix', 'DOMPoint', 'DOMParser', 'XMLSerializer', 'ImageData', 'createImageBitmap', 'OffscreenCanvas', 'Path2D', 'AudioContext', 'MediaRecorder', 'MediaSource', 'RTCPeerConnection', 'speechSynthesis', 'VisualViewport', 'visualViewport', 'ResizeObserver', 'IntersectionObserver', 'MutationObserver', 'PerformanceObserver', 'ReportingObserver', 'CustomElementRegistry', 'ElementInternals', 'ShadowRoot', 'CSSStyleSheet', 'FontFace', 'Highlight', 'TrustedTypePolicyFactory', 'PointerEvent', 'TouchEvent', 'DragEvent', 'DataTransfer', 'ClipboardItem', 'ClipboardEvent', 'CompositionEvent', 'InputEvent', 'KeyboardEvent', 'WheelEvent', 'ToggleEvent', 'SubmitEvent', 'HashChangeEvent', 'PopStateEvent', 'StorageEvent', 'ErrorEvent', 'PromiseRejectionEvent', 'AnimationEvent', 'TransitionEvent', 'FocusEvent', 'BeforeUnloadEvent', 'PageTransitionEvent', 'SecurityPolicyViolationEvent', 'FormDataEvent', 'getSelection', 'Selection', 'Range', 'StaticRange', 'AbstractRange', 'NodeIterator', 'TreeWalker', 'scheduler', 'cookieStore', 'isSecureContext', 'crossOriginIsolated', 'origin', 'customElements', 'matchMedia', 'getComputedStyle', 'PublicKeyCredential', 'CredentialsContainer', 'Credential', 'HTMLDialogElement', 'HTMLDetailsElement', 'HTMLTemplateElement', 'HTMLSlotElement', 'HTMLPictureElement', 'HTMLDataListElement', 'HTMLOutputElement', 'HTMLMeterElement', 'HTMLProgressElement', 'HTMLTrackElement', 'SVGElement', 'SVGSVGElement', 'SVGPathElement', 'SVGGeometryElement', 'MathMLElement', 'WeakRef', 'FinalizationRegistry', 'SharedArrayBuffer', 'Atomics', 'BigInt', 'Iterator', 'trustedTypes', 'navigation', 'NavigateEvent', 'launchQueue', 'MediaQueryList', 'MediaQueryListEvent', 'MediaMetadata', 'PerformanceNavigationTiming', 'PerformanceResourceTiming', 'PerformanceMark', 'PerformanceEventTiming', 'LargestContentfulPaint', 'LayoutShift', 'TaskAttributionTiming'],
    'navigator': ['clipboard', 'sendBeacon', 'locks', 'permissions', 'storage', 'serviceWorker', 'mediaDevices', 'mediaSession', 'credentials', 'share', 'canShare', 'vibrate', 'userAgentData', 'connection', 'onLine', 'language', 'languages', 'hardwareConcurrency', 'deviceMemory', 'maxTouchPoints', 'cookieEnabled', 'doNotTrack', 'webdriver', 'wakeLock', 'getBattery', 'geolocation', 'pdfViewerEnabled', 'plugins', 'mimeTypes', 'userActivation', 'platform', 'vendor'],
    'document': ['adoptedStyleSheets', 'fonts', 'startViewTransition', 'getAnimations', 'timeline', 'activeElement', 'elementFromPoint', 'elementsFromPoint', 'caretPositionFromPoint', 'caretRangeFromPoint', 'execCommand', 'queryCommandSupported', 'hasFocus', 'visibilityState', 'hidden', 'fullscreenElement', 'fullscreenEnabled', 'exitFullscreen', 'pictureInPictureEnabled', 'scrollingElement', 'createTreeWalker', 'createNodeIterator', 'createRange', 'importNode', 'adoptNode', 'prerendering', 'wasDiscarded', 'featurePolicy', 'currentScript', 'designMode', 'getSelection', 'styleSheets', 'images', 'forms', 'links', 'scripts', 'replaceChildren', 'append', 'prepend', 'evaluate', 'hasStorageAccess', 'requestStorageAccess', 'onvisibilitychange', 'pointerLockElement', 'exitPointerLock', 'rootElement'],
    'Element.prototype': ['animate', 'getAnimations', 'attachShadow', 'closest', 'matches', 'toggleAttribute', 'getAttributeNames', 'insertAdjacentElement', 'insertAdjacentHTML', 'replaceChildren', 'replaceWith', 'before', 'after', 'append', 'prepend', 'remove', 'scrollIntoView', 'scrollIntoViewIfNeeded', 'scroll', 'scrollTo', 'scrollBy', 'checkVisibility', 'computedStyleMap', 'setPointerCapture', 'releasePointerCapture', 'hasPointerCapture', 'requestFullscreen', 'requestPointerLock', 'getHTML', 'setHTMLUnsafe', 'part', 'slot', 'assignedSlot', 'shadowRoot', 'ariaLabel', 'ariaExpanded', 'ariaHidden', 'role', 'ariaControlsElements', 'ariaActiveDescendantElement', 'getClientRects', 'getBoundingClientRect', 'scrollTop', 'scrollLeft', 'scrollWidth', 'scrollHeight', 'clientTop', 'currentCSSZoom', 'moveBefore', 'innerHTML', 'outerHTML', 'classList', 'onfullscreenchange'],
    'HTMLElement.prototype': ['showPopover', 'hidePopover', 'togglePopover', 'popover', 'inert', 'dataset', 'focus', 'blur', 'click', 'attachInternals', 'innerText', 'outerText', 'contentEditable', 'isContentEditable', 'enterKeyHint', 'inputMode', 'spellcheck', 'autocapitalize', 'autofocus', 'nonce', 'offsetParent', 'offsetTop', 'accessKey', 'draggable', 'hidden', 'lang', 'dir', 'title', 'translate', 'tabIndex', 'style', 'virtualKeyboardPolicy', 'onpointerdown', 'onpointerup', 'ontouchstart', 'onscrollend', 'onbeforetoggle', 'ontoggle', 'onanimationend', 'ontransitionend', 'onbeforeinput', 'oninput', 'onpaste', 'oncopy', 'onsecuritypolicyviolation', 'onslotchange', 'onwheel', 'onauxclick', 'ongotpointercapture'],
    'HTMLDialogElement.prototype': ['show', 'showModal', 'close', 'returnValue', 'open', 'requestClose'],
    'HTMLFormElement.prototype': ['requestSubmit', 'reportValidity', 'checkValidity', 'elements', 'submit', 'reset'],
    'HTMLInputElement.prototype': ['showPicker', 'setSelectionRange', 'setRangeText', 'selectionStart', 'files', 'webkitdirectory', 'webkitEntries', 'valueAsDate', 'valueAsNumber', 'stepUp', 'labels', 'validity', 'setCustomValidity', 'list', 'popoverTargetElement', 'capture'],
    'HTMLTextAreaElement.prototype': ['setSelectionRange', 'setRangeText', 'selectionStart', 'textLength', 'labels'],
    'HTMLImageElement.prototype': ['decode', 'decoding', 'loading', 'currentSrc', 'fetchPriority', 'complete', 'naturalWidth', 'srcset', 'sizes'],
    'HTMLIFrameElement.prototype': ['allow', 'loading', 'srcdoc', 'referrerPolicy', 'sandbox', 'credentialless'],
    'HTMLLinkElement.prototype': ['relList', 'fetchPriority', 'as', 'blocking', 'imageSrcset', 'sheet', 'disabled'],
    'HTMLScriptElement.prototype': ['noModule', 'async', 'fetchPriority', 'integrity', 'blocking'],
    'HTMLCanvasElement.prototype': ['toBlob', 'toDataURL', 'transferControlToOffscreen', 'captureStream', 'getContext'],
    'CanvasRenderingContext2D.prototype': ['roundRect', 'reset', 'conicGradient', 'createConicGradient', 'filter', 'letterSpacing', 'fontKerning', 'textRendering', 'isContextLost', 'getTransform', 'measureText', 'drawFocusIfNeeded', 'ellipse', 'setLineDash', 'direction', 'imageSmoothingQuality'],
    'HTMLMediaElement.prototype': ['play', 'pause', 'canPlayType', 'setSinkId', 'captureStream', 'buffered', 'textTracks', 'disableRemotePlayback', 'preservesPitch', 'requestVideoFrameCallback'],
    'HTMLVideoElement.prototype': ['requestVideoFrameCallback', 'requestPictureInPicture', 'getVideoPlaybackQuality', 'playsInline', 'poster', 'disablePictureInPicture'],
    'HTMLSlotElement.prototype': ['assignedNodes', 'assignedElements', 'assign'],
    'HTMLTemplateElement.prototype': ['content', 'shadowRootMode', 'shadowRootDelegatesFocus'],
    'ShadowRoot.prototype': ['adoptedStyleSheets', 'delegatesFocus', 'mode', 'host', 'innerHTML', 'getHTML', 'setHTMLUnsafe', 'activeElement', 'elementFromPoint', 'styleSheets', 'fullscreenElement', 'getAnimations', 'pointerLockElement', 'slotAssignment', 'getSelection'],
    'Node.prototype': ['isConnected', 'getRootNode', 'compareDocumentPosition', 'contains', 'isEqualNode', 'textContent', 'normalize'],
    'SVGGeometryElement.prototype': ['getTotalLength', 'getPointAtLength', 'isPointInFill'],
    'SVGGraphicsElement.prototype': ['getBBox', 'getCTM', 'getScreenCTM', 'transform'],
    'SVGElement.prototype': ['focus', 'blur', 'dataset', 'className', 'ownerSVGElement', 'viewportElement', 'tabIndex', 'style', 'nonce', 'onclick'],
    'CSSStyleSheet.prototype': ['replace', 'replaceSync', 'insertRule', 'deleteRule', 'cssRules', 'addRule'],
    'CSSStyleDeclaration.prototype': ['setProperty', 'getPropertyValue', 'removeProperty', 'cssText', 'getPropertyPriority'],
    'CSS': ['supports', 'escape', 'registerProperty', 'px', 'percent', 'highlights', 'paintWorklet'],
    'Range.prototype': ['getBoundingClientRect', 'getClientRects', 'createContextualFragment', 'cloneRange', 'intersectsNode', 'comparePoint', 'surroundContents'],
    'Selection.prototype': ['getComposedRanges', 'modify', 'setBaseAndExtent', 'collapse', 'extend', 'selectAllChildren', 'containsNode', 'direction', 'empty'],
    'Event.prototype': ['composedPath', 'cancelBubble', 'returnValue', 'isTrusted', 'timeStamp'],
    'PointerEvent.prototype': ['getCoalescedEvents', 'getPredictedEvents', 'pointerId', 'pressure', 'tangentialPressure', 'altitudeAngle', 'isPrimary', 'persistentDeviceId'],
    'KeyboardEvent.prototype': ['getModifierState', 'isComposing', 'code', 'key', 'location'],
    'DataTransfer.prototype': ['items', 'files', 'types', 'setDragImage', 'getData', 'dropEffect'],
    'DataTransferItem.prototype': ['getAsFile', 'getAsString', 'webkitGetAsEntry'],
    'IntersectionObserver.prototype': ['observe', 'takeRecords', 'root', 'thresholds', 'rootMargin', 'scrollMargin'],
    'ResizeObserverEntry.prototype': ['borderBoxSize', 'contentBoxSize', 'devicePixelContentBoxSize', 'contentRect'],
    'Performance.prototype': ['now', 'mark', 'measure', 'getEntries', 'getEntriesByType', 'getEntriesByName', 'timeOrigin', 'timing', 'navigation', 'memory', 'eventCounts', 'clearMarks', 'setResourceTimingBufferSize', 'toJSON', 'clearResourceTimings'],
    'History.prototype': ['scrollRestoration', 'pushState', 'state'],
    'Location.prototype': [],
    'Storage.prototype': ['key', 'clear'],
    'Blob.prototype': ['arrayBuffer', 'text', 'stream', 'bytes'],
    'Response.prototype': ['body', 'bytes', 'blob', 'formData', 'clone', 'arrayBuffer'],
    'Request.prototype': ['signal', 'keepalive', 'duplex', 'priority', 'body', 'formData'],
    'Response': ['json', 'error', 'redirect'],
    'ReadableStream.prototype': ['getReader', 'pipeThrough', 'pipeTo', 'tee', 'cancel', 'values'],
    'ReadableStream': ['from'],
    'AbortSignal': ['timeout', 'any', 'abort'],
    'AbortSignal.prototype': ['throwIfAborted', 'reason'],
    'URL': ['createObjectURL', 'revokeObjectURL', 'canParse', 'parse'],
    'URLSearchParams.prototype': ['size', 'has', 'delete'],
    'FormData.prototype': ['entries', 'has', 'set'],
    'Headers.prototype': ['getSetCookie', 'entries'],
    'XMLHttpRequest.prototype': ['upload', 'overrideMimeType', 'responseURL', 'response', 'withCredentials', 'timeout'],
    'crypto': ['subtle', 'randomUUID', 'getRandomValues'],
    'FontFaceSet.prototype': ['ready', 'load', 'check', 'add', 'status', 'forEach'],
    'Intl': ['Segmenter', 'ListFormat', 'RelativeTimeFormat', 'PluralRules', 'DisplayNames', 'DateTimeFormat', 'NumberFormat', 'Collator', 'Locale', 'supportedValuesOf', 'getCanonicalLocales', 'DurationFormat'],
    'Array.prototype': ['at', 'findLast', 'findLastIndex', 'flat', 'toSorted', 'toReversed', 'toSpliced', 'with', 'includes'],
    'Array': ['fromAsync'],
    'Object': ['groupBy', 'hasOwn', 'fromEntries'],
    'Map': ['groupBy'],
    'Map.prototype': ['getOrInsert', 'getOrInsertComputed'],
    'Set.prototype': ['union', 'intersection', 'difference', 'isSubsetOf'],
    'Promise': ['withResolvers', 'try', 'any', 'allSettled'],
    'String.prototype': ['replaceAll', 'at', 'isWellFormed', 'toWellFormed', 'matchAll'],
    'RegExp': ['escape'],
    'Error': ['captureStackTrace', 'isError'],
    'ArrayBuffer.prototype': ['transfer', 'resize'],
    'Uint8Array.prototype': ['toBase64', 'toHex'],
    'Math': ['sumPrecise', 'f16round'],
    'Atomics': ['waitAsync'],
    'WebAssembly': ['compileStreaming', 'instantiateStreaming', 'Exception', 'JSTag'],
    'Symbol': ['asyncIterator', 'dispose', 'asyncDispose'],
  };
  const tak = [];
  for (const [induk, nama] of Object.entries(ada)) {
    let o;
    try { o = induk === 'struktur' ? globalThis : (0, eval)(induk); } catch { }
    if (o === undefined || o === null) { tak.push(induk + ' (semuanya)'); continue; }
    const hilang = nama.filter(n => { try { return !(n in Object(o)) && Object(o)[n] === undefined; } catch { return false; } });
    if (hilang.length) tak.push(induk + ': ' + hilang.join(', '));
  }
  const css = {
    'display': ['grid', 'flow-root', 'contents', 'inline-grid', 'subgrid'], 'position': ['sticky'], 'width': ['fit-content', 'min-content', 'max-content', 'stretch', '10dvh', '10svw', '10cqw', 'calc(1px * sin(1))', 'min(1px, 2px)', 'clamp(1px, 2px, 3px)', 'round(1px, 2px)'], 'aspect-ratio': ['1 / 2'], 'gap': ['1px'], 'inset': ['0'], 'color': ['oklch(50% 0.1 20)', 'color-mix(in srgb, red, blue)', 'light-dark(red, blue)', 'rgb(from red r g b)', 'color(display-p3 1 0 0)', 'lab(50% 1 1)'],
    'background-image': ['conic-gradient(red, blue)', 'image-set(url(a) 1x)', 'linear-gradient(in oklch, red, blue)', 'cross-fade(url(a), url(b))'], 'background-clip': ['text'], '-webkit-background-clip': ['text'], '-webkit-text-fill-color': ['red'], '-webkit-line-clamp': ['3'], '-webkit-mask-image': ['url(a)'], 'mask-image': ['linear-gradient(red, blue)'], 'mask-composite': ['exclude'], 'clip-path': ['inset(1px)', 'polygon(0 0, 1px 1px, 0 1px)', 'path("M0 0")', 'circle(5px)'], 'backdrop-filter': ['blur(2px)'], 'filter': ['blur(2px)', 'drop-shadow(1px 1px 1px red)', 'brightness(1.1)'], 'mix-blend-mode': ['multiply'], 'isolation': ['isolate'], 'object-fit': ['cover'], 'object-position': ['1px 1px'],
    'overflow': ['clip', 'auto hidden'], 'overflow-clip-margin': ['1px'], 'overscroll-behavior': ['contain'], 'scroll-snap-type': ['x mandatory'], 'scroll-behavior': ['smooth'], 'scroll-margin-top': ['1px'], 'scroll-padding-top': ['1px'], 'scrollbar-width': ['none'], 'scrollbar-gutter': ['stable'], 'scrollbar-color': ['red blue'], 'touch-action': ['none', 'pan-y'], 'user-select': ['none'], '-webkit-user-select': ['none'], 'pointer-events': ['none'], 'will-change': ['transform'], 'contain': ['content', 'layout paint'], 'content-visibility': ['auto'], 'contain-intrinsic-size': ['1px'], 'container-type': ['inline-size'], 'resize': ['vertical'], 'appearance': ['none'], 'accent-color': ['red'], 'caret-color': ['red'], 'color-scheme': ['dark'], 'field-sizing': ['content'], 'interactivity': ['inert'],
    'transform': ['translate3d(1px, 1px, 1px)', 'perspective(1px)'], 'translate': ['1px'], 'rotate': ['1deg'], 'scale': ['1.1'], 'transform-box': ['fill-box'], 'transform-style': ['preserve-3d'], 'backface-visibility': ['hidden'], 'perspective': ['1px'], 'offset-path': ['path("M0 0")'], 'transition-behavior': ['allow-discrete'], 'transition-timing-function': ['linear(0, 1)', 'steps(2)'], 'animation-timeline': ['scroll()', 'view()'], 'animation-composition': ['add'], 'animation-range': ['entry'], 'view-transition-name': ['a'], 'zoom': ['1.1'],
    'font-variation-settings': ['"wght" 500'], 'font-feature-settings': ['"liga" 0'], 'font-variant-numeric': ['tabular-nums'], 'font-display': [], 'font-synthesis': ['none'], 'font-optical-sizing': ['auto'], 'font-size-adjust': ['0.5'], 'font-palette': ['dark'], 'text-wrap': ['balance', 'pretty', 'nowrap'], 'text-wrap-style': ['balance'], 'white-space-collapse': ['preserve'], 'white-space': ['break-spaces'], 'overflow-wrap': ['anywhere'], 'word-break': ['keep-all', 'break-word'], 'line-break': ['anywhere'], 'hyphens': ['auto'], 'hyphenate-character': ['"-"'], 'text-underline-offset': ['1px'], 'text-decoration-thickness': ['1px'], 'text-decoration-skip-ink': ['none'], 'text-overflow': ['ellipsis', '"x"'], 'text-box-trim': ['trim-both'], 'text-size-adjust': ['none'], '-webkit-text-size-adjust': ['100%'], '-webkit-text-stroke': ['1px red'], 'text-emphasis': ['dot'], 'text-orientation': ['mixed'], 'writing-mode': ['vertical-rl'], 'direction': ['rtl'], 'unicode-bidi': ['isolate'], 'tab-size': ['4'], 'line-clamp': ['2'], 'initial-letter': ['2'], 'hanging-punctuation': ['first'], 'quotes': ['auto'], 'list-style-type': ['"x"', 'disclosure-open'], 'counter-set': ['a 1'], 'columns': ['2'], 'column-count': ['2'], 'break-inside': ['avoid'], 'orphans': ['2'], 'float': ['inline-start'], 'clear': ['inline-end'], 'shape-outside': ['circle(5px)'], 'border-image': ['url(a) 1'], 'border-collapse': ['collapse'], 'box-decoration-break': ['clone'], 'outline-offset': ['1px'], 'margin-inline': ['1px'], 'padding-block': ['1px'], 'inline-size': ['1px'], 'border-start-start-radius': ['1px'], 'inset-inline': ['1px'], 'justify-items': ['center'], 'place-items': ['center'], 'place-content': ['center'], 'align-content': ['space-evenly'], 'grid-template-columns': ['subgrid', 'repeat(auto-fit, minmax(1px, 1fr))', 'masonry'], 'grid-template-areas': ['"a b"'], 'order': ['1'], 'anchor-name': ['--a'], 'position-anchor': ['--a'], 'position-area': ['top'], 'position-try-fallbacks': ['flip-block'], 'fill': ['red'], 'stroke-dasharray': ['1 2'], 'paint-order': ['stroke'], 'd': ['path("M0 0")'], 'x': ['1px'], 'r': ['1px'], 'vector-effect': ['non-scaling-stroke'], 'dominant-baseline': ['middle'], 'text-anchor': ['middle'], 'image-rendering': ['pixelated'], 'image-orientation': ['none'], 'print-color-adjust': ['exact'], 'forced-color-adjust': ['none'], 'all': ['unset', 'revert', 'revert-layer'], 'cursor': ['grab', 'pointer'],
  };
  const gaya = [];
  for (const [p, nilai] of Object.entries(css)) for (const n of nilai) if (!CSS.supports(p, n)) gaya.push(`${p}: ${n}`);
  const pilih = [':has(a)', ':is(a)', ':where(a)', ':focus-visible', ':focus-within', ':not(a, b)', ':nth-child(1 of a)', ':dir(ltr)', ':lang(en)', ':modal', ':popover-open', ':open', ':user-invalid', ':user-valid', ':placeholder-shown', ':autofill', ':-webkit-autofill', ':defined', ':host', ':host(a)', '::slotted(a)', '::part(a)', '::backdrop', '::marker', '::placeholder', '::selection', '::file-selector-button', '::-webkit-scrollbar', '::-webkit-search-cancel-button', '::details-content', ':state(a)', ':fullscreen', ':picture-in-picture', ':target', ':target-within', ':scope', ':empty', ':indeterminate', ':default', ':read-write', ':in-range', ':required', ':link', ':any-link', ':hover', ':active-view-transition', '::view-transition', '::highlight(a)', '::first-letter', '::first-line', '::cue'];
  const takPilih = pilih.filter(s => { try { return !CSS.supports(`selector(${s})`); } catch { return true; } });
  const aturan = [];
  const t = document.createElement('style'); (document.head || document.documentElement).append(t);
  for (const a of ['@media (prefers-reduced-motion: reduce) {}', '@media (width >= 100px) {}', '@media (hover: none) and (pointer: coarse) {}', '@media (prefers-color-scheme: dark) {}', '@supports (display: grid) {}', '@supports selector(:has(a)) {}', '@layer a, b;', '@layer a {}', '@container (min-width: 1px) {}', '@container style(--a: 1) {}', '@property --a { syntax: "<length>"; inherits: false; initial-value: 1px; }', '@font-face { font-family: a; src: url(a); }', '@keyframes a { to { color: red } }', '@scope (a) to (b) {}', '@starting-style {}', '@counter-style a { system: cyclic; symbols: a; }', '@page { margin: 1px }', '@position-try --a {}', '@view-transition { navigation: auto; }', '@font-feature-values a {}', '@font-palette-values --a {}', 'a { & b { color: red } }', 'a { b { color: red } }', 'a { @media (width > 1px) { color: red } }', 'a { width: if(style(--a: 1): 1px; else: 2px) }'])
    try { const n = t.sheet.insertRule(a, 0); if (a.startsWith('a {') && !(t.sheet.cssRules[0].cssRules || []).length && !a.includes('if(')) aturan.push(a); t.sheet.deleteRule(n); } catch (e) { aturan.push(a); }
  t.remove();
  return ['TIDAK ADA', ...tak, 'CSS: ' + gaya.join(' | '), 'PEMILIH: ' + takPilih.join(' '), 'ATURAN: ' + aturan.join(' | ')].join('\n');
})()
