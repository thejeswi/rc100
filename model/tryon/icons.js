import { POST } from './post-icons.js';
// 24x24 line pictograms. Stroke uses currentColor.
const P = {
  fit_rack: 'M3 8h18M6 8l5 12M12 8l-1 12M18 8l-7 12M3 8v3',
  fit_panniers: 'M5 9h14l1 11H4zM7 9V6h10v3M9 9v11M15 9v11',
  fit_lowrider: 'M12 3v6M5 9h14l-3 6H8zM12 9v11M10 20h4',
  fit_mudguards: 'M3 16a9 9 0 0 1 17-4M12 21a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM12 16l7 4',
  clipguard: 'M4 18C5 11 10 6 18 5M18 3v5M12 7l2 4',
  lock: 'M6 11h12v9H6zM9 11V7a3 3 0 0 1 6 0v4M12 15v2',
  cage: 'M8 4h8M9 4v3l-1 2v11h8V9l-1-2V4M8 12h8M8 16h8',
  phone: 'M8 3h8v18H8zM11 18h2M4 8v8M20 8v8',
  headlight: 'M4 8h7l4-2v12l-4-2H4zM18 9l3-1M18 12h3M18 15l3 1',
  taillight: 'M8 5h8v14H8zM8 10h8M8 14h8M4 9l-2-1M4 15l-2 1M20 9l2-1M20 15l2 1',
  Wheels: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM12 3v7M12 14v7M3 12h7M14 12h7',
  'Chain and gears': 'M7 15a3 3 0 0 1 0-6h4M7 9h4a3 3 0 0 1 0 6H9M17 9a3 3 0 0 1 0 6h-4M17 15h-4a3 3 0 0 1 0-6h2',
  Cranks: 'M9 15a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM9 10l9 8M15 20h7',
  Brakes: 'M5 20v-7a7 7 0 0 1 14 0v7M5 17h4M15 17h4M12 6V3',
  Cables: 'M3 3v6M3 6h5a4 4 0 0 1 4 4v4a4 4 0 0 0 4 4h5M21 15v6',
  Shifters: 'M3 9c4 0 6 1 9-1l3-4 4 2v4l-3 2c0 4 0 6 2 9M3 14h9l4-2',
  Handlebar: 'M8 5h7a5 5 0 0 1 0 12H9M8 5v3',
  Saddle: 'M3 8c4-2 8 1 18-1-1 4-7 3-10 4-3 1-7 1-8-3zM12 11v9M9 20h6',
  Fork: 'M12 2v6M8 21v-9c0-3 8-3 8 0v9',
  Accessories: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM8 12h8M12 8v8',
  fold: 'M9 5l7 7-7 7',
  on: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM8 12h8M12 8v8',
  off: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM8 12h8',
};
export function icon(name, cls = 'ic') {
  const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  if (POST[name]) { s.setAttribute('class', cls + ' fill'); s.innerHTML = POST[name]; return s; }
  s.setAttribute('class', cls); const p = document.createElementNS(NS, 'path'); p.setAttribute('d', P[name] ?? P.Accessories); s.append(p); return s;
}
