// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Daniel Sandner
//
// CLIo's own terminal for a web page: what the engine writes (a small part of what a terminal can be asked),
// drawn for games. It stands where xterm.js stood in play.mjs and has the few things of it that page uses
// (cols, rows, write, onData, onResize, onTitleChange, focus, textarea, modes), so either can be put there.
//
// What it does that xterm.js does not:
//   - keys are told when they are let go: it speaks the kitty keyboard protocol, which engine/keys.py asks for,
//     so a key held slides at once instead of after the half second a terminal waits before it repeats;
//   - blocks, half blocks, quadrants and braille are pixels, not letters of a font: whole, at any size, on any
//     device (?dots=solid draws braille as full pixels);
//   - the picture is a texture of cells and one shader: a frame costs the same however much of it changed, and a
//     tube (scan lines, glow, a curved glass: ?crt=1) costs the game nothing;
//   - a gamepad and fingers held on the picture are keys with a down and an up.
//
// What it leaves out: scrolling back, selecting text, right-to-left and joined scripts, and characters two cells
// wide. A page for typing commands is better off with xterm.js; a page for a game with this.

const ESC = "\x1b";
const FONT = '"DejaVu Sans Mono", "Cascadia Mono", "Cascadia Code", Consolas, Menlo, "Liberation Mono", monospace';

// The 16 colours, then the cube and the greys, as every terminal has them.
const BASE = [0x000000, 0xcd3131, 0x0dbc79, 0xe5e510, 0x2472c8, 0xbc3fbc, 0x11a8cd, 0xe5e5e5,
  0x666666, 0xf14c4c, 0x23d18b, 0xf5f543, 0x3b8eea, 0xd670d6, 0x29b8db, 0xffffff];
function indexed(i) {
  if (i < 16) return BASE[i];
  if (i >= 232) { const v = 8 + (i - 232) * 10; return (v << 16) | (v << 8) | v; }
  const c = i - 16, s = [0, 95, 135, 175, 215, 255];
  return (s[(c / 36) | 0] << 16) | (s[((c / 6) | 0) % 6] << 8) | s[c % 6];
}
const hex = (s) => parseInt(String(s).replace("#", ""), 16);

// Characters that are pictures: which of a cell's 2 by 4 parts are lit, as braille numbers them
// (1 8 / 2 16 / 4 32 / 64 128). The kind says how: 1 whole parts, 2 a dot in each.
const L = 1 | 2 | 4 | 64, R = 8 | 16 | 32 | 128, TOP = 1 | 8 | 2 | 16, BOT = 4 | 32 | 64 | 128;
const TL = L & TOP, TR = R & TOP, BL = L & BOT, BR = R & BOT;
const PARTS = new Map([[0x2580, TOP], [0x2584, BOT], [0x2588, 255], [0x258c, L], [0x2590, R], [0x2596, BL], [0x2597, BR],
  [0x2598, TL], [0x2599, TL | BL | BR], [0x259a, TL | BR], [0x259b, TL | TR | BL], [0x259c, TL | TR | BR], [0x259d, TR],
  [0x259e, TR | BL], [0x259f, TR | BL | BR], [0x2582, 64 | 128], [0x2586, 255 & ~(1 | 8)]]);

// ------------------------------------------------------------------ the screen and what is written to it
export class Grid {
  constructor(cols, rows, theme) {
    this.fg0 = hex(theme.foreground);
    this.bg0 = hex(theme.background);
    this.x = this.y = 0;
    this.sx = this.sy = 0;                                  // the cursor saved (ESC 7, and the other screen)
    this.cursor = true;
    this.alt = null;
    this.state = 0;                                         // of the reader: 0 text, 1 ESC, 2 CSI, 3 OSC, 4 OSC then ESC, 5 one to skip
    this.args = "";
    this.plain();
    this.size(cols, rows);
  }
  plain() { this.fg = this.fg0; this.bg = this.bg0; this.bold = this.dim = this.inv = this.under = false; }
  size(cols, rows) {
    const old = this.cell, oc = this.cols, or = this.rows;
    this.cols = cols; this.rows = rows;
    this.cell = new Uint32Array(cols * rows * 4);           // a cell: its character, colour, background, flags
    this.clear(0, cols * rows);
    if (old) {
      const down = Math.max(0, this.y - rows + 1);          // the last lines stay, as in a terminal
      for (let r = 0; r < Math.min(rows, or - down); r++) {
        this.cell.set(old.subarray((r + down) * oc * 4, ((r + down) * oc + Math.min(oc, cols)) * 4), r * cols * 4);
      }
      this.y = Math.min(rows - 1, this.y - down);
      this.x = Math.min(cols - 1, this.x);
    }
    this.dirty = true;
  }
  clear(from, to) {
    const c = this.cell;
    for (let i = from * 4; i < to * 4; i += 4) { c[i] = 32; c[i + 1] = this.fg; c[i + 2] = this.bg; c[i + 3] = 0; }
    this.dirty = true;
  }
  line() {
    if (this.y < this.rows - 1) { this.y++; return; }
    this.cell.copyWithin(0, this.cols * 4);
    this.clear((this.rows - 1) * this.cols, this.rows * this.cols);
  }
  put(code) {
    if (this.x >= this.cols) { this.x = 0; this.line(); }
    const i = (this.y * this.cols + this.x) * 4, c = this.cell;
    let fg = this.fg, bg = this.bg;
    if (this.inv) { const t = fg; fg = bg; bg = t; }
    if (this.dim) fg = ((fg >> 1) & 0x7f7f7f) + ((bg >> 1) & 0x7f7f7f);
    c[i] = code; c[i + 1] = fg; c[i + 2] = bg; c[i + 3] = (this.bold ? 1 : 0) | (this.under ? 2 : 0);
    this.x++;
  }

  // Everything the engine sends goes through here; `host` is asked for what is not drawing (keys, title, answers).
  write(s, host) {
    const n = s.length;
    let i = 0;
    while (i < n) {
      const c = s.charCodeAt(i);
      if (this.state === 0) {
        if (c >= 32 && c !== 127) {
          if (c >= 0xd800 && c < 0xdc00 && i + 1 < n) { this.put(s.codePointAt(i)); i += 2; continue; }
          if (c !== 0xfe0e && c !== 0xfe0f && c !== 0x200b) this.put(c);
        } else if (c === 27) this.state = 1;
        else if (c === 10) { this.x = 0; this.line(); }     // (a newline returns to the left too)
        else if (c === 13) this.x = 0;
        else if (c === 8) { if (this.x > 0) this.x = Math.min(this.x, this.cols) - 1; }
        else if (c === 9) this.x = Math.min(this.cols - 1, (this.x & ~7) + 8);
        else if (c === 7) host.bell();
        i++;
      } else if (this.state === 2) {                        // the usual one: read it to its end in one go
        let j = i;
        while (j < n) { const d = s.charCodeAt(j); if (d >= 0x40 && d <= 0x7e) break; j++; }
        this.args += s.slice(i, j);
        if (j < n) { this.state = 0; const a = this.args; this.args = ""; this.csi(a, s[j], host); j++; }
        i = j;
      } else if (this.state === 1) {
        this.state = 0;
        if (c === 0x5b) { this.state = 2; this.args = ""; }
        else if (c === 0x5d) { this.state = 3; this.args = ""; }
        else if (c === 0x28 || c === 0x29) this.state = 5;
        else if (c === 0x37) { this.sx = this.x; this.sy = this.y; }
        else if (c === 0x38) { this.x = this.sx; this.y = this.sy; }
        else if (c === 0x63) { this.plain(); this.clear(0, this.cols * this.rows); this.x = this.y = 0; }
        i++;
      } else if (this.state === 3) {
        if (c === 7) { this.state = 0; host.osc(this.args); } else if (c === 27) this.state = 4;
        else if (this.args.length < 4096) this.args += s[i];
        i++;
      } else if (this.state === 4) { this.state = 0; host.osc(this.args); i++; }
      else { this.state = 0; i++; }
    }
    this.dirty = true;
  }

  csi(a, f, host) {
    if (f === "m") return this.sgr(a);
    const lead = a.charCodeAt(0);
    if (lead === 0x3f || lead === 0x3e || lead === 0x3c || lead === 0x3d) return this.mode(a[0], a.slice(1), f, host);
    const p = a === "" ? [] : a.split(";").map((v) => parseInt(v, 10) || 0);
    const one = Math.max(1, p[0] || 1), C = this.cols, R_ = this.rows;
    const to = (v, most) => Math.max(0, Math.min(most - 1, v));
    switch (f) {
      case "H": case "f": this.y = to((p[0] || 1) - 1, R_); this.x = to((p[1] || 1) - 1, C); break;
      case "A": this.y = to(this.y - one, R_); break;
      case "B": this.y = to(this.y + one, R_); break;
      case "C": this.x = to(this.x + one, C); break;
      case "D": this.x = to(Math.min(this.x, C) - one, C); break;
      case "E": this.x = 0; this.y = to(this.y + one, R_); break;
      case "F": this.x = 0; this.y = to(this.y - one, R_); break;
      case "G": this.x = to(one - 1, C); break;
      case "d": this.y = to(one - 1, R_); break;
      case "J": {
        const at = this.y * C + Math.min(this.x, C);
        if (!p[0]) this.clear(at, C * R_); else if (p[0] === 1) this.clear(0, at + 1); else this.clear(0, C * R_);
        break;
      }
      case "K": {
        const row = this.y * C, at = row + Math.min(this.x, C);
        if (!p[0]) this.clear(at, row + C); else if (p[0] === 1) this.clear(row, at + 1); else this.clear(row, row + C);
        break;
      }
      case "X": this.clear(this.y * C + this.x, Math.min(this.y * C + this.x + one, (this.y + 1) * C)); break;
      case "s": this.sx = this.x; this.sy = this.y; break;
      case "u": this.x = this.sx; this.y = this.sy; break;
      case "c": host.answer(ESC + "[?62;22c"); break;
      case "n": if (p[0] === 6) host.answer(`${ESC}[${this.y + 1};${Math.min(C, this.x + 1)}R`); break;
      default: break;
    }
  }

  mode(lead, a, f, host) {
    if (f === "u") return host.keyboard(lead, parseInt(a, 10) || 0);
    if (lead !== "?" || (f !== "h" && f !== "l")) return undefined;
    const on = f === "h";
    for (const m of a.split(";")) {
      if (m === "25") this.cursor = on;
      else if (m === "1049" || m === "47" || m === "1047") this.other(on);
      else if (m === "1000" || m === "1002" || m === "1003") host.mouse(on ? m : null);
    }
    this.dirty = true;
    return undefined;
  }
  other(on) {                                              // the second screen, and back to what was there
    if (on && !this.alt) {
      this.alt = { cell: this.cell.slice(), cols: this.cols, rows: this.rows, x: this.x, y: this.y };
      this.plain();
      this.clear(0, this.cols * this.rows);
      this.x = this.y = 0;
    } else if (!on && this.alt) {
      const was = this.alt, now = [this.cols, this.rows];
      this.alt = null;
      this.cell = was.cell; this.cols = was.cols; this.rows = was.rows; this.x = was.x; this.y = was.y;
      if (now[0] !== was.cols || now[1] !== was.rows) this.size(now[0], now[1]);
    }
    this.dirty = true;
  }

  sgr(a) {
    if (a === "" || a === "0") return this.plain();
    let i = 0;
    const n = a.length;
    const next = () => {                                   // the next number (an empty one is 0)
      let v = 0;
      while (i < n) { const c = a.charCodeAt(i++); if (c < 48 || c > 57) break; v = v * 10 + c - 48; }
      return v;
    };
    while (i < n) {
      const v = next();
      if (v === 38 || v === 48) {
        const how = next();
        let c;
        if (how === 2) { const r = next(), g = next(), b = next(); c = (r << 16) | (g << 8) | b; } else c = indexed(next() & 255);
        if (v === 38) this.fg = c; else this.bg = c;
      } else if (v === 0) this.plain();
      else if (v === 39) this.fg = this.fg0;
      else if (v === 49) this.bg = this.bg0;
      else if (v === 1) this.bold = true;
      else if (v === 2) this.dim = true;
      else if (v === 4) this.under = true;
      else if (v === 7) this.inv = true;
      else if (v === 22) this.bold = this.dim = false;
      else if (v === 24) this.under = false;
      else if (v === 27) this.inv = false;
      else if (v >= 30 && v < 38) this.fg = BASE[v - 30];
      else if (v >= 40 && v < 48) this.bg = BASE[v - 40];
      else if (v >= 90 && v < 98) this.fg = BASE[v - 82];
      else if (v >= 100 && v < 108) this.bg = BASE[v - 92];
    }
    return undefined;
  }
  text() {                                                 // what it shows, for tests and for reading aloud
    const out = [];
    for (let r = 0; r < this.rows; r++) {
      let s = "";
      for (let c = 0; c < this.cols; c++) s += String.fromCodePoint(this.cell[(r * this.cols + c) * 4] || 32);
      out.push(s.trimEnd());
    }
    return out.join("\n");
  }
}

// ------------------------------------------------------------------ letters, drawn once each
class Letters {
  constructor(cw, ch, px, side = 1024) {
    this.cw = cw; this.ch = ch; this.px = px; this.side = side;
    this.across = Math.floor(side / cw); this.down = Math.floor(side / ch);
    this.canvas = Object.assign(document.createElement("canvas"), { width: side, height: side });
    this.g = this.canvas.getContext("2d", { willReadFrequently: true });
    this.g.fillStyle = "#fff"; this.g.textBaseline = "alphabetic";
    const m = this.g; m.font = `${px}px ${FONT}`;
    const box = m.measureText("Mgj|");
    const up = box.fontBoundingBoxAscent || px * 0.8, dn = box.fontBoundingBoxDescent || px * 0.2;
    this.base = Math.round((ch - up - dn) / 2 + up);
    this.at = new Map();
    this.n = 1;                                            // 0 is no letter
    this.fresh = true;
  }
  find(code, flags) {
    const key = code * 4 + (flags & 3);
    let i = this.at.get(key);
    if (i !== undefined) return i;
    if (this.n >= this.across * this.down) { this.at.clear(); this.n = 1; this.g.clearRect(0, 0, this.side, this.side); }
    i = this.n++;
    this.at.set(key, i);
    const g = this.g, x = (i % this.across) * this.cw, y = Math.floor(i / this.across) * this.ch, w = this.cw, h = this.ch;
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
    if (code >= 0x2581 && code <= 0x2587) { const k = Math.round(h * (code - 0x2580) / 8); g.fillRect(x, y + h - k, w, k); }
    else if (code >= 0x2589 && code <= 0x258f) g.fillRect(x, y, Math.max(1, Math.round(w * (0x2590 - code) / 8)), h);
    else if (code >= 0x2591 && code <= 0x2593) { g.globalAlpha = [0.25, 0.5, 0.75][code - 0x2591]; g.fillRect(x, y, w, h); }
    else if (code === 0x2500 || code === 0x2501) g.fillRect(x, y + (h >> 1), w, code === 0x2501 ? 2 : 1);
    else if (code === 0x2502 || code === 0x2503) g.fillRect(x + (w >> 1), y, code === 0x2503 ? 2 : 1, h);
    else {
      g.font = `${flags & 1 ? "bold " : ""}${this.px}px ${FONT}`;
      const s = String.fromCodePoint(code), wide = g.measureText(s).width;
      if (wide > w * 1.15) { g.translate(x, 0); g.scale(w / wide, 1); g.fillText(s, 0, y + this.base); g.setTransform(1, 0, 0, 1, 0, 0); }
      else g.fillText(s, x + (w - wide) / 2, y + this.base);
    }
    if (flags & 2) g.fillRect(x, y + this.base + 1, w, 1);
    g.restore();
    this.fresh = true;
    return i;
  }
}

// ------------------------------------------------------------------ drawing: one shader over a texture of cells
const VERT = `#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID<<1)&2), float(gl_VertexID&2)); gl_Position = vec4(p*2.0-1.0, 0.0, 1.0); }`;
const FRAG = `#version 300 es
precision highp float; precision highp int; precision highp usampler2D;
uniform usampler2D cells; uniform sampler2D letters;
uniform vec2 size, cell; uniform ivec2 grid; uniform int across; uniform ivec2 cursor; uniform float tube, dots; uniform vec3 blank;
out vec4 o;
vec3 rgb(uint c){ return vec3(float((c>>16u)&255u), float((c>>8u)&255u), float(c&255u))/255.0; }
vec3 at(vec2 p){
  ivec2 c = ivec2(floor(p/cell));
  if (c.x<0||c.y<0||c.x>=grid.x||c.y>=grid.y) return blank;
  uvec4 t = texelFetch(cells, c, 0);
  vec3 fg = rgb(t.y), bg = rgb(t.z);
  vec2 in_ = p - vec2(c)*cell;
  float a = 0.0; uint kind = t.w>>8u;
  if (kind==1u||kind==2u){
    vec2 part = in_/cell*vec2(2.0,4.0); ivec2 q = ivec2(clamp(floor(part), vec2(0.0), vec2(1.0,3.0)));
    uint bit = q.y==3 ? (q.x==0?64u:128u) : (1u<<uint(q.y+q.x*3));
    a = (t.x&bit)!=0u ? 1.0 : 0.0;
    if (kind==2u && dots<0.5){ vec2 d = (fract(part)-0.5)*cell/vec2(2.0,4.0); float r = min(cell.x/4.0, cell.y/8.0)*0.86;
      a *= clamp(r-length(d)+0.5, 0.0, 1.0); }
  } else if (t.x!=0u){
    int i = int(t.x); ivec2 g = ivec2(i%across, i/across);
    a = texelFetch(letters, g*ivec2(cell)+ivec2(in_), 0).a;
  }
  vec3 col = mix(bg, fg, a);
  if (c==cursor && in_.y>cell.y-3.0) col = fg;
  return col;
}
void main(){
  vec2 p = vec2(gl_FragCoord.x, size.y-gl_FragCoord.y);
  if (tube<0.5){ o = vec4(at(p),1.0); return; }
  vec2 u = p/size*2.0-1.0; u *= 1.0+0.018*dot(u.yx,u.yx)*vec2(1.0,1.3); p = (u*0.5+0.5)*size;
  if (abs(u.x)>1.0||abs(u.y)>1.0){ o = vec4(0.0,0.0,0.0,1.0); return; }
  vec3 c = at(p); vec2 s = cell*vec2(0.5,0.25);
  vec3 g = at(p+vec2(s.x,0.0))+at(p-vec2(s.x,0.0))+at(p+vec2(0.0,s.y))+at(p-vec2(0.0,s.y));
  c = c*0.92 + g*0.075;
  float k = max(2.0, cell.y/8.0); c *= 0.80+0.20*step(0.5, fract(p.y/k*0.5));
  c *= 1.0-0.28*dot(u,u)*0.5;
  o = vec4(c*1.12,1.0);
}`;

class GlPainter {
  constructor(canvas) {
    const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, powerPreference: "low-power" });
    if (!gl) throw new Error("no WebGL 2");
    this.gl = gl; this.canvas = canvas;
    const make = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const p = this.p = gl.createProgram();
    gl.attachShader(p, make(gl.VERTEX_SHADER, VERT)); gl.attachShader(p, make(gl.FRAGMENT_SHADER, FRAG)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    gl.useProgram(p); gl.bindVertexArray(gl.createVertexArray());
    this.u = Object.fromEntries(["cells", "letters", "size", "cell", "grid", "across", "cursor", "tube", "dots", "blank"].map((n) => [n, gl.getUniformLocation(p, n)]));
    const tex = (unit) => {
      const t = gl.createTexture();
      gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t);
      for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
      for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
      return t;
    };
    tex(0); tex(1);
    gl.uniform1i(this.u.cells, 0); gl.uniform1i(this.u.letters, 1);
    this.w = this.h = 0;
  }
  draw(grid, letters, look) {
    const gl = this.gl, { cols, rows, cell } = grid, n = cols * rows * 4;
    if (!this.out || this.out.length !== n) this.out = new Uint32Array(n);
    const out = this.out;
    for (let i = 0; i < n; i += 4) {
      const code = cell[i];
      out[i + 1] = cell[i + 1]; out[i + 2] = cell[i + 2];
      let kind = 0, x = 0;
      if (code === 32 && !(cell[i + 3] & 2)) x = 0;
      else if (code >= 0x2800 && code <= 0x28ff) { kind = 2; x = code & 255; }
      else {
        const part = code >= 0x2580 && code < 0x25a0 ? PARTS.get(code) : undefined;
        if (part !== undefined) { kind = 1; x = part; } else x = letters.find(code, cell[i + 3]);
      }
      out[i] = x; out[i + 3] = kind << 8;
    }
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.activeTexture(gl.TEXTURE1);
    if (letters.fresh) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, letters.canvas); letters.fresh = false; }
    gl.activeTexture(gl.TEXTURE0);
    if (this.w !== cols || this.h !== rows) {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32UI, cols, rows, 0, gl.RGBA_INTEGER, gl.UNSIGNED_INT, out);
      this.w = cols; this.h = rows;
    } else gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, cols, rows, gl.RGBA_INTEGER, gl.UNSIGNED_INT, out);
    const u = this.u;
    gl.uniform2f(u.size, this.canvas.width, this.canvas.height); gl.uniform2f(u.cell, letters.cw, letters.ch);
    gl.uniform2i(u.grid, cols, rows); gl.uniform1i(u.across, letters.across);
    gl.uniform2i(u.cursor, grid.cursor ? Math.min(grid.x, cols - 1) : -1, grid.y);
    gl.uniform1f(u.tube, look.crt ? 1 : 0); gl.uniform1f(u.dots, look.dots === "solid" ? 1 : 0);
    gl.uniform3f(u.blank, ((grid.bg0 >> 16) & 255) / 255, ((grid.bg0 >> 8) & 255) / 255, (grid.bg0 & 255) / 255);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}

class PlainPainter {                                         // where there is no WebGL 2: only the cells that changed
  constructor(canvas) { this.canvas = canvas; this.g = canvas.getContext("2d", { alpha: false }); this.was = null; }
  draw(grid, letters, look) {
    const g = this.g, { cols, rows, cell } = grid, cw = letters.cw, ch = letters.ch;
    const css = (c) => "#" + c.toString(16).padStart(6, "0");
    const key = [cols, rows, cw, ch, look.dots].join();
    if (this.key !== key) { this.key = key; this.was = new Uint32Array(cols * rows * 4); this.cur = -1; g.fillStyle = css(grid.bg0); g.fillRect(0, 0, this.canvas.width, this.canvas.height); }
    const was = this.was, cur = grid.cursor ? grid.y * cols + Math.min(grid.x, cols - 1) : -1, w2 = cw / 2, h4 = ch / 4;
    for (let k = 0, i = 0; k < cols * rows; k++, i += 4) {
      if (cell[i] === was[i] && cell[i + 1] === was[i + 1] && cell[i + 2] === was[i + 2] && cell[i + 3] === was[i + 3] && k !== cur && k !== this.cur) continue;
      const x = (k % cols) * cw, y = ((k / cols) | 0) * ch, code = cell[i];
      g.fillStyle = css(cell[i + 2]); g.fillRect(x, y, cw, ch);
      if (code !== 32) {
        g.fillStyle = css(cell[i + 1]);
        const dot = code >= 0x2800 && code <= 0x28ff, part = dot ? code & 255 : PARTS.get(code);
        if (part !== undefined) {
          const in_ = dot && look.dots !== "solid" ? Math.max(1, Math.round(w2 * 0.2)) : 0;
          for (let r = 0; r < 4; r++) for (let c = 0; c < 2; c++) {
            if (!(part & (r === 3 ? (c ? 128 : 64) : 1 << (r + c * 3)))) continue;
            const xa = x + Math.round(c * w2) + in_, xb = x + Math.round((c + 1) * w2) - in_, ya = y + Math.round(r * h4) + in_, yb = y + Math.round((r + 1) * h4) - in_;
            g.fillRect(xa, ya, Math.max(1, xb - xa), Math.max(1, yb - ya));
          }
        } else {
          const n = letters.find(code, cell[i + 3]), t = this.tint(letters, n, cell[i + 1]);
          g.drawImage(t, x, y);
        }
      }
      if (k === cur) { g.fillStyle = css(cell[i + 1]); g.fillRect(x, y + ch - 2, cw, 2); }
    }
    was.set(cell); this.cur = cur;
  }
  tint(letters, n, fg) {
    if (this.of !== letters || !this.done || this.done.size > 4000) { this.of = letters; this.done = new Map(); }
    const key = n * 16777216 + fg;
    let c = this.done.get(key);
    if (!c) {
      c = Object.assign(document.createElement("canvas"), { width: letters.cw, height: letters.ch });
      const g = c.getContext("2d");
      g.drawImage(letters.canvas, -(n % letters.across) * letters.cw, -Math.floor(n / letters.across) * letters.ch);
      g.globalCompositeOperation = "source-in"; g.fillStyle = "#" + fg.toString(16).padStart(6, "0"); g.fillRect(0, 0, c.width, c.height);
      this.done.set(key, c);
    }
    return c;
  }
}

// ------------------------------------------------------------------ keys
const NAMED = { ArrowUp: "A", ArrowDown: "B", ArrowRight: "C", ArrowLeft: "D", Home: "H", End: "F" };
const TILDE = { Insert: 2, Delete: 3, PageUp: 5, PageDown: 6 };
const CODES = { Escape: 27, Enter: 13, Tab: 9, Backspace: 127, " ": 32 };
const LEGACY = { Escape: ESC, Enter: "\r", Tab: "\t", Backspace: "\x7f", " ": " " };
const PLAY = new Set([...Object.keys(NAMED), ...Object.keys(TILDE), ...Object.keys(CODES)]);
const FNS = { F1: "OP", F2: "OQ", F3: "OR", F4: "OS", F5: "[15~", F6: "[17~", F7: "[18~", F8: "[19~", F9: "[20~", F10: "[21~", F12: "[24~" };

export function encodeKey(key, kind, mods, kitty) {          // kind: 1 pressed, 2 repeated, 3 let go; null: nothing to send
  const m = 1 + (mods.shift ? 1 : 0) + (mods.alt ? 2 : 0) + (mods.ctrl ? 4 : 0);
  if (kitty) {
    const tail = kind === 1 ? (m > 1 ? `;${m}` : "") : `;${m}:${kind}`;
    if (NAMED[key]) return `${ESC}[${tail ? "1" + tail : ""}${NAMED[key]}`;
    if (TILDE[key]) return `${ESC}[${TILDE[key]}${tail}~`;
    const code = CODES[key] || (key.length <= 2 && [...key].length === 1 ? key.toLowerCase().codePointAt(0) : 0);
    if (code) return `${ESC}[${mods.shift && !CODES[key] && key.toLowerCase() === key ? key.codePointAt(0) : code}${tail}u`;
    return FNS[key] && kind !== 3 ? ESC + FNS[key] : null;
  }
  if (kind === 3) return null;
  if (NAMED[key]) return m > 1 ? `${ESC}[1;${m}${NAMED[key]}` : `${ESC}[${NAMED[key]}`;
  if (TILDE[key]) return `${ESC}[${TILDE[key]}~`;
  if (key === "Tab" && mods.shift) return ESC + "[Z";
  if (LEGACY[key]) return (mods.alt ? ESC : "") + LEGACY[key];
  if (FNS[key]) return ESC + FNS[key];
  if ([...key].length !== 1) return null;
  if (mods.ctrl) { const c = key.toUpperCase().charCodeAt(0); return c >= 64 && c < 96 ? String.fromCharCode(c & 31) : null; }
  return (mods.alt ? ESC : "") + key;
}

// ------------------------------------------------------------------ the terminal
export class ClioTerminal {
  constructor(options = {}) {
    this.options = Object.assign({ fontSize: 15, theme: { background: "#0b0b10", foreground: "#d6ecff" }, crt: false, dots: "round", painter: "auto" }, options);
    this.grid = new Grid(80, 24, this.options.theme);
    this.on = { data: [], resize: [], title: [] };
    this.oscs = new Map();                                  // what the page does for a program (52: the clipboard), as xterm.js has it
    this.parser = { registerOscHandler: (n, f) => { this.oscs.set(n, f); return { dispose: () => this.oscs.delete(n) }; } };
    this.kitty = [];                                       // the keyboard as programs asked for it, one on another
    this.tracking = null;
    this.held = new Set();
    this.stats = { frames: 0, write: 0, draw: 0 };
    const self = this;
    this.modes = { get mouseTrackingMode() { return self.tracking ? "vt200" : "none"; } };
  }
  get cols() { return this.grid.cols; }
  get rows() { return this.grid.rows; }
  onData(f) { this.on.data.push(f); }
  onResize(f) { this.on.resize.push(f); }
  onTitleChange(f) { this.on.title.push(f); }
  loadAddon() {}
  clearTextureAtlas() {}
  send(text) { if (text) for (const f of this.on.data) f(text); }
  text() { return this.grid.text(); }

  // what the grid asks of its host
  bell() {}
  answer(text) { this.send(text); }
  osc(text) {
    const m = /^(\d+);(.*)$/s.exec(text);
    if (!m) return;
    if (m[1] === "0" || m[1] === "2") for (const f of this.on.title) f(m[2]);
    else if (this.oscs.has(+m[1])) this.oscs.get(+m[1])(m[2]);
  }
  keyboard(lead, n) {
    if (lead === ">") this.kitty.push(n);
    else if (lead === "<") this.kitty.splice(-(n || 1));
    else if (lead === "=") this.kitty[Math.max(0, this.kitty.length - 1)] = n;
    else if (lead === "?") this.answer(`${ESC}[?${this.kitty.at(-1) || 0}u`);
  }
  mouse(how) { this.tracking = how; }

  open(box) {
    this.box = box;
    const canvas = this.canvas = document.createElement("canvas");
    canvas.style.cssText = "display:block;margin:0 auto;touch-action:none;outline:none";
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", "The game's screen");
    const area = this.textarea = document.createElement("textarea");
    area.style.cssText = "position:absolute;left:0;top:0;width:1px;height:1px;opacity:0;border:0;padding:0;resize:none";
    for (const [k, v] of [["autocapitalize", "off"], ["autocomplete", "off"], ["autocorrect", "off"], ["spellcheck", "false"], ["aria-label", "Keys for the game"]]) area.setAttribute(k, v);
    if (getComputedStyle(box).position === "static") box.style.position = "relative";
    box.append(area, canvas);
    if (this.options.painter !== "plain") {
      try { this.painter = new GlPainter(canvas); } catch (err) { this.why = String(err.message || err); }
    }
    if (!this.painter) {
      if (this.why) { const c = canvas.cloneNode(); canvas.replaceWith(c); this.canvas = c; }
      this.painter = new PlainPainter(this.canvas);
    }
    this.canvas.addEventListener("webglcontextlost", (e) => {      // a phone took the GPU back: go on without it
      e.preventDefault();
      const c = this.canvas.cloneNode();
      this.canvas.replaceWith(c); this.canvas = c; this.painter = new PlainPainter(c);
      this.pointers(); this.fit(true);
    });
    this.fit(true);
    box.addEventListener("mousedown", (e) => {             // a click keeps the keys here (the page would take the focus away)
      e.preventDefault();
      if (!matchMedia("(pointer: coarse)").matches) this.focus();
    });
    this.keys(area);
    this.pointers();
    this.pads();
  }
  focus() { this.textarea && this.textarea.focus({ preventScroll: true }); }

  fit(force = false) {                                      // as many cells as the box holds, each a whole number of pixels
    const dpr = window.devicePixelRatio || 1, cs = getComputedStyle(this.box);
    const bw = this.box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const bh = this.box.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    if (bw < 20 || bh < 20) return;
    const px = Math.max(6, Math.round(this.options.fontSize * dpr));
    // a cell twice as high as wide, and even both ways where it can be: half blocks and braille are then square pixels
    let cw = Math.max(4, Math.round(px * 0.6));
    if (cw % 2) cw += cw * this.cols * 1.0 < bw * dpr ? 1 : -1;
    const ch = cw * 2;
    const cols = Math.max(20, Math.floor(bw * dpr / cw)), rows = Math.max(8, Math.floor(bh * dpr / ch));
    const same = this.letters && this.letters.cw === cw && this.letters.ch === ch;
    if (!same) this.letters = new Letters(cw, ch, Math.min(px, Math.round(cw / 0.6)));
    if (!force && same && cols === this.cols && rows === this.rows) return;
    const c = this.canvas;
    c.width = cols * cw; c.height = rows * ch;
    c.style.width = `${c.width / dpr}px`; c.style.height = `${c.height / dpr}px`;
    if (cols !== this.cols || rows !== this.rows) { this.grid.size(cols, rows); for (const f of this.on.resize) f({ cols, rows }); }
    this.grid.dirty = true;
    this.soon();
  }

  write(text) {
    const t = performance.now();
    this.grid.write(text, this);
    this.stats.write += performance.now() - t;
    this.soon();
  }
  soon() {
    if (this.waiting || !this.painter) return;
    this.waiting = true;
    requestAnimationFrame(() => {
      this.waiting = false;
      if (!this.grid.dirty) return;
      this.grid.dirty = false;
      const t = performance.now();
      this.painter.draw(this.grid, this.letters, this.options);
      this.stats.draw += performance.now() - t;
      this.stats.frames++;
    });
  }
  look(more) { Object.assign(this.options, more); this.grid.dirty = true; this.soon(); }

  // ---- keys: the keyboard, fingers and a gamepad all come through here
  get events() { return ((this.kitty.at(-1) || 0) & 2) !== 0; }          // whether releases are asked for
  key(name, kind, mods = {}) { this.send(encodeKey(name, kind, mods, this.events)); }
  hold(name) { if (!this.held.has(name)) { this.held.add(name); this.key(name, 1); } }
  release(name) { if (this.held.delete(name)) this.key(name, 3); }
  keys(area) {
    const mods = (e) => ({ shift: e.shiftKey, alt: e.altKey, ctrl: e.ctrlKey });
    const down = new Map();
    area.addEventListener("keydown", (e) => {
      if (e.isComposing || e.metaKey || e.key === "Unidentified" || e.key === "Process") return;
      if (e.ctrlKey && !e.altKey && /^[vrtwn0+=-]$/i.test(e.key)) return;          // the browser's own
      if (e.key === "F11" || e.key === "F12" || e.key === "F5") return;
      const text = encodeKey(e.key, e.repeat ? 2 : 1, mods(e), this.events);
      if (!text) return;
      e.preventDefault();
      down.set(e.code, e.key);
      this.send(text);
    });
    area.addEventListener("keyup", (e) => {
      const key = down.get(e.code) || e.key;
      if (down.delete(e.code) && this.events) { e.preventDefault(); this.send(encodeKey(key, 3, mods(e), true)); }
    });
    const drop = () => { for (const k of down.values()) if (this.events) this.key(k, 3); down.clear(); for (const k of [...this.held]) this.release(k); };
    area.addEventListener("blur", drop);                                          // no key is held in a page nobody looks at
    document.addEventListener("visibilitychange", () => { if (document.hidden) drop(); });
    area.addEventListener("input", () => { const t = area.value; area.value = ""; if (t) this.send(t.replace(/\n/g, "\r")); });   // a phone's keyboard, a paste
    area.addEventListener("paste", (e) => { e.preventDefault(); this.send((e.clipboardData.getData("text") || "").replace(/\r?\n/g, "\r")); });
  }
  cellAt(e) {
    const r = this.canvas.getBoundingClientRect();
    const c = Math.floor((e.clientX - r.left) / r.width * this.cols) + 1, w = Math.floor((e.clientY - r.top) / r.height * this.rows) + 1;
    return [Math.max(1, Math.min(this.cols, c)), Math.max(1, Math.min(this.rows, w))];
  }
  pointers() {
    const c = this.canvas;
    c.addEventListener("pointerdown", (e) => {
      if (!this.tracking) return;
      if (e.pointerType === "touch" && this.tracking === "1000") {       // a finger: down in one place for a moment it
        const t = this.tap = { id: e.pointerId, x: e.clientX, y: e.clientY };    // presses, and is held till it is lifted;
        t.timer = setTimeout(() => {                        // sooner lifted it is a tap; gone elsewhere, a swipe
          if (this.tap !== t || !this.tracking) return;
          this.tap = null;
          const [x, y] = this.cellAt(e);
          this.pressed = { b: 0, id: t.id };
          this.send(`${ESC}[<0;${x};${y}M`);
        }, 90);
        return;
      }
      const [x, y] = this.cellAt(e), b = e.button === 2 ? 2 : e.button === 1 ? 1 : 0;
      this.pressed = { b, id: e.pointerId };
      this.send(`${ESC}[<${b};${x};${y}M`);
    });
    c.addEventListener("pointermove", (e) => {
      const t = this.tap;
      if (t && t.id === e.pointerId && Math.hypot(e.clientX - t.x, e.clientY - t.y) >= 14) { clearTimeout(t.timer); this.tap = null; return; }
      if (this.tracking !== "1002" && this.tracking !== "1003") return;
      if (!this.pressed && this.tracking === "1002") return;
      const [x, y] = this.cellAt(e), k = `${x},${y}`;
      if (k === this.last) return;
      this.last = k;
      this.send(`${ESC}[<${32 + (this.pressed ? this.pressed.b : 3)};${x};${y}M`);
    });
    const up = (e) => {
      const t = this.tap;
      if (t && t.id === e.pointerId) {
        clearTimeout(t.timer);
        this.tap = null;
        if (e.type === "pointerup" && this.tracking) {
          const [x, y] = this.cellAt(e);
          this.send(`${ESC}[<0;${x};${y}M`); this.send(`${ESC}[<0;${x};${y}m`);
        }
        return;
      }
      if (!this.pressed || this.pressed.id !== e.pointerId) return;
      const [x, y] = this.cellAt(e);
      if (this.tracking) this.send(`${ESC}[<${this.pressed.b};${x};${y}m`);
      this.pressed = null;
    };
    c.addEventListener("pointerup", up); c.addEventListener("pointercancel", up);
    c.addEventListener("wheel", (e) => {
      if (!this.tracking) return;
      e.preventDefault();
      const [x, y] = this.cellAt(e);
      this.send(`${ESC}[<${e.deltaY < 0 ? 64 : 65};${x};${y}M`);
    }, { passive: false });
    c.addEventListener("contextmenu", (e) => { if (this.tracking) e.preventDefault(); });
  }
  pads() {                                                  // a gamepad: its cross and stick are arrows, A fires, B Esc, X Tab, Start Enter
    const map = { 0: " ", 1: "Escape", 2: "Tab", 3: "v", 9: "Enter", 12: "ArrowUp", 13: "ArrowDown", 14: "ArrowLeft", 15: "ArrowRight" };
    const was = new Set();
    const look = () => {
      const now = new Set();
      for (const p of navigator.getGamepads ? navigator.getGamepads() : []) {
        if (!p) continue;
        for (const [i, k] of Object.entries(map)) if (p.buttons[i] && p.buttons[i].pressed) now.add(k);
        if (p.axes[0] < -0.5) now.add("ArrowLeft"); if (p.axes[0] > 0.5) now.add("ArrowRight");
        if (p.axes[1] < -0.5) now.add("ArrowUp"); if (p.axes[1] > 0.5) now.add("ArrowDown");
      }
      for (const k of now) if (!was.has(k)) { was.add(k); this.hold(k); }
      for (const k of [...was]) if (!now.has(k)) { was.delete(k); this.release(k); }
      if (this.padsOn) requestAnimationFrame(look);
    };
    window.addEventListener("gamepadconnected", () => { if (!this.padsOn) { this.padsOn = true; look(); } });
    window.addEventListener("gamepaddisconnected", () => { this.padsOn = [...navigator.getGamepads()].some(Boolean); });
  }
}
