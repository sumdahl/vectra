// The `pm` API. shim.c calls this function with the input as JSON, runs the script, then calls the returned function for the output.
// It keeps its own copies of what it needs, so that a script can't break the output by changing a built-in.
(function (inputText) {
  "use strict";
  const { parse, stringify } = JSON;
  const { isArray } = Array;
  const { keys } = Object;
  const text = String;
  const input = parse(inputText);
  const MAX_LINES = 1000, MAX_LINE = 10000, MAX_TESTS = 10000;
  const out = { tests: [], logs: [], changes: [], error: null, request: null };

  const cut = (s) => (s.length > MAX_LINE ? s.slice(0, MAX_LINE) + "..." : s);
  function show(v) {
    if (typeof v === "string") return stringify(v);
    if (typeof v === "function") return "a function";
    if (v instanceof Error) return text(v);
    try { const s = stringify(v); return s === undefined ? text(v) : s; } catch { return text(v); }
  }

  // ---- Checks, as in chai
  function same(a, b, seen = []) {
    if (Object.is(a, b)) return true;
    if (typeof a !== "object" || typeof b !== "object" || !a || !b) return false;
    const kind = typeOf(a);
    if (kind !== typeOf(b)) return false;
    if (["date", "number", "string", "boolean", "bigint", "symbol"].includes(kind)) return Object.is(a.valueOf(), b.valueOf());
    if (kind === "regexp") return text(a) === text(b);
    // Nothing can look into these, so only the same one is equal.
    if (["promise", "weakmap", "weakset", "weakref"].includes(kind)) return false;
    if (kind === "error") return a.name === b.name && a.message === b.message && a.code === b.code;
    if (kind === "arraybuffer") return same(new Uint8Array(a), new Uint8Array(b));
    if (seen.some(([x, y]) => x === a && y === b)) return true;
    const next = [...seen, [a, b]];
    if (kind === "map" || kind === "set") {
      const left = [...b];
      return a.size === b.size && [...a].every((x) => { const i = left.findIndex((y) => same(x, y, next)); if (i >= 0) left.splice(i, 1); return i >= 0; });
    }
    if (isArray(a)) return a.length === b.length && Array.from(a).every((x, i) => same(x, b[i], next));
    const names = allKeys(a), others = new Set(allKeys(b));
    return names.length === others.size && names.every((k) => others.has(k) && same(a[k], b[k], next));
  }
  // As chai does, also those of the prototype.
  function allKeys(o) {
    const names = Object.getOwnPropertySymbols(o).filter((s) => Object.prototype.propertyIsEnumerable.call(o, s));
    for (const name in o) names.push(name);
    return names;
  }
  function typeOf(v) {
    if (v === null) return "null";
    if (isArray(v)) return "array";
    return Object.prototype.toString.call(v).slice(8, -1).toLowerCase();
  }
  class AssertionError extends Error { get name() { return "AssertionError"; } }
  const WORDS = new Set("to be been is that which and has have with at of same but does still also".split(" "));

  function expect(value, note) {
    const flags = { not: false, deep: false, any: false, own: false, nested: false };
    let subject = value;
    let self;
    const check = (ok, what) => {
      if (ok === flags.not) throw new AssertionError(cut((note ? note + ": " : "") + `expected ${show(subject)}${flags.not ? " not" : ""} ${what}`));
      return self;
    };
    const equal = (a, b) => (flags.deep ? same(a, b) : a === b);
    const size = () => {
      const n = subject instanceof Map || subject instanceof Set ? subject.size : subject?.length;
      if (typeof n !== "number") throw new AssertionError(`expected ${show(subject)} to have a length`);
      return n;
    };
    const number = (ok, what) => {
      if (typeof subject !== "number" && !(subject instanceof Date)) throw new AssertionError(`expected ${show(subject)} to be a number or a date`);
      return check(ok, what);
    };
    const includes = (item) => {
      let ok;
      if (typeof subject === "string") ok = subject.includes(item);
      else if (isArray(subject)) ok = subject.some((x) => equal(x, item));
      else if (subject instanceof Set) ok = [...subject].some((x) => equal(x, item));
      else if (subject && typeof subject === "object") ok = keys(item).every((k) => equal(subject[k], item[k]));
      else throw new AssertionError(`expected ${show(subject)} to be a text, a list or an object`);
      return check(ok, `to include ${show(item)}`);
    };
    const at = (path) => path.split(/[.[\]]+/).filter(Boolean).reduce((v, k) => v?.[k], subject);
    const property = (name, ...expected) => {
      const has = flags.nested ? at(name) !== undefined : subject != null && (flags.own ? Object.hasOwn(subject, name) : name in Object(subject));
      const found = flags.nested ? at(name) : subject?.[name];
      if (expected.length) return check(has && equal(found, expected[0]), `to have property ${show(name)} with ${show(expected[0])}, found ${show(found)}`);
      check(has, `to have property ${show(name)}`);
      subject = found;
      return self;
    };
    const lengthOf = (n) => check(size() === n, `to have length ${n}, found ${size()}`);
    const kind = (name) => check(typeOf(subject) === name.toLowerCase(), `to be a ${name}, found ${typeOf(subject)}`);
    const hasKeys = (...names) => {
      const wanted = isArray(names[0]) ? names[0] : names;
      const found = keys(subject);
      const ok = flags.any ? wanted.some((k) => found.includes(k)) : wanted.every((k) => found.includes(k)) && (flags.contains || wanted.length === found.length);
      return check(ok, `to have keys ${show(wanted)}, found ${show(found)}`);
    };
    const throws = (wanted, message) => {
      let error, threw = false;
      try { subject(); } catch (e) { error = e; threw = true; }
      const pattern = typeof wanted === "function" ? message : wanted;
      let ok = threw && (typeof wanted === "function" ? error instanceof wanted : !(wanted instanceof Error) || error === wanted);
      if (ok && typeof pattern === "string") ok = text(error?.message).includes(pattern);
      if (ok && pattern instanceof RegExp) ok = pattern.test(text(error?.message));
      check(ok, `to throw${wanted ? " " + show(wanted) : ""}`);
      subject = error;
      return self;
    };
    const response = (what) => {
      if (subject?.[RESPONSE] !== true) throw new AssertionError(`${what} is only for pm.response`);
      return subject;
    };
    const methods = {
      equal: (v) => check(equal(subject, v), `to equal ${show(v)}`),
      eql: (v) => check(same(subject, v), `to deeply equal ${show(v)}`),
      above: (n) => number(subject > n, `to be above ${show(n)}`),
      least: (n) => number(subject >= n, `to be at least ${show(n)}`),
      below: (n) => number(subject < n, `to be below ${show(n)}`),
      most: (n) => number(subject <= n, `to be at most ${show(n)}`),
      within: (a, b) => number(subject >= a && subject <= b, `to be within ${show(a)} and ${show(b)}`),
      closeTo: (n, d) => number(Math.abs(subject - n) <= d, `to be within ${d} of ${n}`),
      property, ownProperty: (...a) => { flags.own = true; return property(...a); },
      match: (r) => check(r.test(subject), `to match ${r}`),
      string: (s) => check(typeof subject === "string" && subject.includes(s), `to contain ${show(s)}`),
      members: (list) => {
        const left = [...subject];
        const all = list.every((x) => { const i = left.findIndex((y) => equal(y, x)); if (i >= 0) left.splice(i, 1); return i >= 0; });
        return check(all && (flags.contains || left.length === 0), `to have the members ${show(list)}`);
      },
      keys: hasKeys, key: hasKeys,
      oneOf: (list) => check(list.some((x) => equal(subject, x)), `to be one of ${show(list)}`),
      throw: throws,
      satisfy: (f) => check(!!f(subject), "to satisfy the function"),
      instanceof: (c) => check(subject instanceof c, `to be an instance of ${c.name}`),
      respondTo: (name) => check(typeof subject?.[name] === "function", `to have the method ${show(name)}`),
      status: (s) => { const r = response("status"); return check(typeof s === "number" ? r.code === s : r.status === s, `to have status ${show(s)}, found ${r.code} ${r.status}`); },
      header: (name, ...v) => {
        const found = response("header").headers.get(name);
        return check(found !== undefined && (!v.length || found === v[0]), `to have header ${show(name)}${v.length ? " with " + show(v[0]) : ""}, found ${show(found)}`);
      },
      jsonBody: (...a) => {
        const body = response("jsonBody").json();
        if (!a.length) return check(true, "to have a JSON body");
        const path = typeof a[0] === "string" ? a[0].split(/[.[\]]+/).filter(Boolean).reduce((v, k) => v?.[k], body) : body;
        const ok = typeof a[0] !== "string" ? same(body, a[0]) : a.length > 1 ? same(path, a[1]) : path !== undefined;
        return check(ok, `to have the JSON body ${a.map(show).join(" with ")}`);
      },
      body: (...a) => {
        const body = response("body").text();
        return check(!a.length ? body !== "" : a[0] instanceof RegExp ? a[0].test(body) : body === a[0], `to have the body ${a.map(show).join("")}`);
      },
    };
    const alias = { equals: "equal", eq: "equal", eqls: "eql", gt: "above", greaterThan: "above", gte: "least", greaterThanOrEqual: "least", lt: "below", lessThan: "below", lte: "most", lessThanOrEqual: "most", approximately: "closeTo", haveOwnProperty: "ownProperty", matches: "match", throws: "throw", Throw: "throw", satisfies: "satisfy", instanceOf: "instanceof" };
    const code = (low, high, what) => () => { const c = response(what).code; return check(c >= low && c <= high, `to be ${what}, found status ${c}`); };
    const facts = {
      ok: () => (subject?.[RESPONSE] === true ? code(200, 299, "ok")() : check(!!subject, "to be truthy")),
      true: () => check(subject === true, "to be true"),
      false: () => check(subject === false, "to be false"),
      null: () => check(subject === null, "to be null"),
      undefined: () => check(subject === undefined, "to be undefined"),
      NaN: () => check(Number.isNaN(subject), "to be NaN"),
      exist: () => check(subject != null, "to exist"),
      empty: () => check((typeof subject === "object" && subject && !isArray(subject) && !(subject instanceof Map || subject instanceof Set) ? keys(subject).length : size()) === 0, "to be empty"),
      json: () => { let ok = true; try { response("json").json(); } catch { ok = false; } return check(ok, "to be JSON"); },
      withBody: () => check(response("withBody").text() !== "", "to have a body"),
      info: code(100, 199, "info"), success: code(200, 299, "success"), redirection: code(300, 399, "redirection"),
      clientError: code(400, 499, "clientError"), serverError: code(500, 599, "serverError"), error: code(400, 599, "error"),
      accepted: code(202, 202, "accepted"), badRequest: code(400, 400, "badRequest"), unauthorized: code(401, 401, "unauthorized"),
      forbidden: code(403, 403, "forbidden"), notFound: code(404, 404, "notFound"), rateLimited: code(429, 429, "rateLimited"),
    };
    // These are both a word and a check: `.a("string")`, `.include(1)` and `.include.members([1])`, `.length(2)` and `.length.above(1)`.
    const both = {
      a: () => kind, an: () => kind,
      include: () => { flags.contains = true; return includes; }, contain: () => { flags.contains = true; return includes; },
      includes: () => includes, contains: () => includes,
      length: () => { const n = size(); return Object.assign((x) => lengthOf(x), { [CHAIN]: () => { subject = n; } }); },
      lengthOf: () => { const n = size(); return Object.assign((x) => lengthOf(x), { [CHAIN]: () => { subject = n; } }); },
    };
    const get = (_, name) => {
      if (typeof name === "symbol" || name === "then" || name === "toJSON") return undefined;
      if (WORDS.has(name)) return self;
      if (name === "not") { flags.not = !flags.not; return self; }
      if (name === "deep" || name === "any" || name === "own" || name === "nested") { flags[name] = true; return self; }
      if (name === "all") return self;
      if (Object.hasOwn(facts, name)) return facts[name]();
      const method = Object.hasOwn(alias, name) ? alias[name] : name;
      if (Object.hasOwn(methods, method)) return methods[method];
      if (Object.hasOwn(both, name)) {
        const call = both[name]();
        return new Proxy(call, { get: (f, next) => { if (f[CHAIN]) f[CHAIN](); return get(null, next); } });
      }
      throw new Error(`Vectra doesn't know the check "${text(name)}"`);
    };
    self = new Proxy({}, { get });
    return self;
  }
  const RESPONSE = Symbol("response"), CHAIN = Symbol("chain");
  expect.fail = (message) => { throw new AssertionError(message === undefined ? "expect.fail()" : text(message)); };

  // ---- Variables
  const scopes = { global: new Map(), collection: new Map(), environment: new Map(), data: new Map(), local: new Map() };
  for (const scope of keys(scopes)) for (const { name, value } of input.variables[scope]) scopes[scope].set(name, value);
  const asText = (v) => (typeof v === "string" ? v : typeof v === "object" && v !== null ? stringify(v) : text(v));
  function change(scope, name, value) {
    if (value === undefined) scopes[scope].delete(name); else scopes[scope].set(name, value);
    const i = out.changes.findIndex((c) => c.scope === scope && c.name === name);
    if (i >= 0) out.changes.splice(i, 1);
    out.changes.push({ scope, name, value: value === undefined ? null : value });
  }
  const look = (name) => { for (const s of ["local", "data", "environment", "collection", "global"]) if (scopes[s].has(name)) return scopes[s].get(name); };
  // Dynamic variables, such as {{$guid}}. Blood chooses in the same way in dynamic.blood, and the first lines of the words say how to read them.
  const lists = new Map((input.dynamic?.words ?? "").split("\n").filter((l) => /^\$?\w+: /.test(l)).map((l) => { const at = l.indexOf(": "); return [l.slice(0, at), l.slice(at + 2).split("|")]; }));
  const seed = input.dynamic?.seed ?? [];
  const { floor } = Math;
  const now = Date.now;
  // sfc32
  function roll() {
    const [a, b, c, d] = seed, t = (((a + b) | 0) + d) | 0;
    seed[3] = (d + 1) | 0;
    seed[0] = b ^ (b >>> 9);
    seed[1] = (c + (c << 3)) | 0;
    seed[2] = (((c << 21) | (c >>> 11)) + t) | 0;
    return (t >>> 0) / 4294967296;
  }
  // The first ones of similar seeds are similar.
  if (seed.length) for (let i = 0; i < 12; i++) roll();
  const below = (n) => floor(roll() * n);
  const choice = (name) => { const list = lists.get(name); return list[below(list.length)].replace(/<([^>]+)>/g, (_, part) => madeOf(part)); };
  function madeOf(part) {
    if (part === "seconds") return text(floor(now() / 1000));
    if (part === "iso") return new Date(now()).toISOString();
    if (part === "line") return "\n";
    const range = /^(day)?(-?\d+)\.\.(-?\d+)$/.exec(part);
    if (range && range[1]) {
      const [, day, date, month, year, time] = /^(\w+), (\d+) (\w+) (\d+) (\S+)/.exec(new Date(now() + range[2] * 86400000 + below((range[3] - range[2]) * 86400) * 1000).toUTCString());
      return `${day} ${month} ${date} ${year} ${time} GMT+0000 (Coordinated Universal Time)`;
    }
    if (range) return text(+range[2] + below(range[3] - range[2] + 1));
    if (part.endsWith("x97")) { const n = parseInt(part); return text(below(floor(10 ** n / 97)) * 97).padStart(n, "0"); }
    const [, times, name] = /^(?:(\d+)\*)?(.+)$/.exec(part);
    let made = "";
    for (let i = 0; i < +(times ?? 1); i++) made += choice(name);
    return made;
  }
  const dynamic = (name) => (name[0] === "$" && lists.has(name) ? choice(name) : undefined);
  const fill = (s, get) => text(s).replace(/\{\{([^{}]+)\}\}/g, (all, name) => { const v = get(name.trim()) ?? dynamic(name.trim()); return v === undefined ? all : v; });
  function scopeApi(scope) {
    const map = scopes[scope];
    return Object.freeze({
      get: (name) => map.get(text(name)), has: (name) => map.has(text(name)),
      set: (name, value) => change(scope, text(name), asText(value)), unset: (name) => change(scope, text(name), undefined),
      clear: () => { for (const name of [...map.keys()]) change(scope, name, undefined); },
      toObject: () => Object.fromEntries(map), replaceIn: (s) => fill(s, (n) => map.get(n)),
    });
  }
  const environment = scopeApi("environment"), collectionVariables = scopeApi("collection"), globals = scopeApi("global");
  const variables = Object.freeze({
    get: (name) => look(text(name)), has: (name) => look(text(name)) !== undefined,
    set: (name, value) => change("local", text(name), asText(value)), unset: (name) => change("local", text(name), undefined),
    toObject: () => Object.fromEntries([...scopes.global, ...scopes.collection, ...scopes.environment, ...scopes.data, ...scopes.local]), replaceIn: (s) => fill(s, look),
  });

  const iterationData = Object.freeze({ get: (name) => scopes.data.get(text(name)), has: (name) => scopes.data.has(text(name)), toObject: () => Object.fromEntries(scopes.data) });

  // ---- Request and response
  const matches = (name) => (h) => h.name.toLowerCase() === text(name).toLowerCase();
  const named = (h) => ({ key: h.name, value: h.value });
  function headersApi(list, canChange) {
    const pair = (a, b) => (typeof a === "object" ? { name: text(a.key ?? a.name), value: asText(a.value ?? "") } : { name: text(a), value: asText(b) });
    const api = {
      get: (name) => list.find(matches(name))?.value, has: (name) => list.some(matches(name)),
      all: () => list.map(named), each: (f) => list.map(named).forEach(f), count: () => list.length,
      one: (name) => { const h = list.find(matches(name)); return h && named(h); },
      toObject: () => Object.fromEntries(list.map((h) => [h.name, h.value])),
    };
    if (canChange) {
      const remove = (name) => { for (let i = list.length - 1; i >= 0; i--) if (matches(name)(list[i])) list.splice(i, 1); };
      api.add = (a, b) => { list.push(pair(a, b)); };
      api.upsert = (a, b) => { const h = pair(a, b); remove(h.name); list.push(h); };
      api.remove = remove;
    }
    return Object.freeze(api);
  }
  const sent = input.request;
  const editable = input.phase === "prerequest";
  const before = stringify(sent);
  const request = {
    get method() { return sent.method; }, set method(v) { sent.method = text(v); },
    get url() { return Object.freeze({ toString: () => sent.url, getHost: () => /^(?:[a-z+.-]+:\/\/)?(?:[^@/?#]*@)?([^:/?#]*)/i.exec(sent.url)[1], getPath: () => /^(?:[a-z+.-]+:\/\/)?[^/?#]*([^?#]*)/i.exec(sent.url)[1] || "/" }); },
    set url(v) { sent.url = text(v); },
    headers: headersApi(sent.headers, editable),
    get body() {
      return { mode: "raw", get raw() { return sent.body; }, set raw(v) { sent.body = text(v); }, toString: () => sent.body,
        update: (b) => { sent.body = typeof b === "string" ? b : text(b.raw ?? ""); } };
    },
    set body(v) { sent.body = typeof v === "string" ? v : text(v?.raw ?? ""); },
    addHeader: (h) => request.headers.add(h), removeHeader: (name) => request.headers.remove(name),
  };
  let response;
  if (input.response) {
    const r = input.response;
    let parsed;
    response = {
      [RESPONSE]: true, code: r.code, status: r.status, responseTime: r.time_ms, responseSize: r.size, headers: headersApi(r.headers, false),
      text: () => r.body,
      json: () => { if (!parsed) { try { parsed = { value: parse(r.body) }; } catch (e) { throw new Error(`the response body isn't JSON: ${e.message}`); } } return parsed.value; },
      reason: () => r.status,
    };
    Object.defineProperties(response, { to: { get: () => expect(response) }, toJSON: { value: () => `the response with status ${r.code}` } });
  }

  // ---- Tests and output
  function test(name, body) {
    if (out.tests.length >= MAX_TESTS) throw new Error(`a script can have at most ${MAX_TESTS} tests`);
    const result = { name: cut(text(name)), passed: false, skipped: false, message: "it didn't finish" };
    out.tests.push(result);
    let ended = false;
    // Only the first `done` counts, but an error that is thrown after it still fails the test.
    const done = (e, failed) => { if (ended && !failed) return; ended = true; result.passed = !failed; result.message = failed ? cut(e instanceof Error ? e.message : text(e)) : ""; };
    try {
      // A function with a parameter calls it when it is ready, as in Postman.
      if (typeof body !== "function") done(null, false);
      else if (body.length > 0) body((e) => { if (!ended) done(e, e !== undefined && e !== null); });
      else {
        const returned = body();
        if (typeof returned?.then === "function") returned.then(() => done(null, false), (e) => done(e, true)); else done(null, false);
      }
    } catch (e) { done(e, true); }
    return pm;
  }
  test.skip = (name) => { out.tests.push({ name: cut(text(name)), passed: true, skipped: true, message: "" }); return pm; };
  const log = (level) => (...args) => {
    if (out.logs.length < MAX_LINES) out.logs.push({ level, text: cut(args.map((a) => (typeof a === "string" ? a : show(a))).join(" ")) });
    else if (out.logs.length === MAX_LINES) out.logs.push({ level: "warn", text: `Only the first ${MAX_LINES} lines are kept` });
  };
  const missing = (what) => () => { throw new Error(`Vectra doesn't support ${what} yet`); };
  const pm = {
    test, expect, environment, collectionVariables, globals, variables, iterationData, request, response,
    info: Object.freeze({ eventName: input.phase === "prerequest" ? "prerequest" : "test", iteration: input.iteration - 1, iterationCount: input.iterations, requestName: input.name }),
    sendRequest: missing("pm.sendRequest"), visualizer: { set: missing("pm.visualizer") }, cookies: { get: missing("pm.cookies"), jar: missing("pm.cookies") },
  };
  const define = (name, value) => Object.defineProperty(globalThis, name, { value, writable: true, configurable: true });
  define("pm", pm);
  // What scripts were written with before there was `pm`.
  define("postman", Object.freeze({
    getEnvironmentVariable: environment.get, setEnvironmentVariable: environment.set, clearEnvironmentVariable: environment.unset, clearEnvironmentVariables: environment.clear,
    getGlobalVariable: globals.get, setGlobalVariable: globals.set, clearGlobalVariable: globals.unset, clearGlobalVariables: globals.clear,
    setNextRequest: missing("postman.setNextRequest"),
  }));
  define("console", { log: log("log"), info: log("info"), warn: log("warn"), error: log("error"), debug: log("log") });
  define("require", (name) => { throw new Error(`Vectra has no modules, so require(${show(name)}) doesn't work`); });
  define("setTimeout", missing("setTimeout"));

  return function finish(error) {
    if (error !== undefined) {
      const at = /script:(\d+)/.exec(text(error?.stack ?? ""));
      out.error = { message: cut(error instanceof Error ? `${error.name}: ${error.message}` : error === null ? "the script ran out of memory, or threw null" : show(error)), line: at ? Number(at[1]) : 0 };
    }
    if (editable && stringify(sent) !== before) out.request = sent;
    return stringify(out);
  };
})
