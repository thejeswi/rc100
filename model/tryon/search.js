/* Where the upgrade links search. %s becomes the search words. The choice stays on this device. */
export const PROVIDERS = [
  { id: 'google', name: 'Google', url: 'https://www.google.com/search?q=%s' },
  { id: 'shopping', name: 'Google Shopping', url: 'https://www.google.com/search?udm=28&q=%s' },
  { id: 'ddg', name: 'DuckDuckGo', url: 'https://duckduckgo.com/?q=%s' },
  { id: 'bing', name: 'Bing', url: 'https://www.bing.com/search?q=%s' },
  { id: 'stadler', name: 'Zweirad Stadler shop', url: 'https://shop.zweirad-stadler.de/index.php?cl=search&searchparam=%s' },
  { id: 'kleinanzeigen', name: 'Kleinanzeigen (used)', url: 'https://www.kleinanzeigen.de/s-suchanfrage.html?keywords=%s' },
  { id: 'ebay', name: 'eBay.de', url: 'https://www.ebay.de/sch/i.html?_nkw=%s' },
  { id: 'own', name: 'Another site…', url: '' },
];
const KEY = 'rc100_search_v1';
let now = { id: 'google', own: '' };
try { const s = JSON.parse(localStorage.getItem(KEY)); if (PROVIDERS.some(p => p.id === s?.id)) now = { id: s.id, own: String(s.own ?? '') }; } catch {}
export const okOwn = u => { try { return /^https?:$/.test(new URL(u).protocol) && u.includes('%s'); } catch { return false; } };
export const provider = () => ({ ...now });
export function setProvider(id, own = now.own) { now = { id, own: own.trim() }; try { localStorage.setItem(KEY, JSON.stringify(now)); } catch {} }
export function searchUrl(q) { // an unfinished own address falls back to Google
  const p = PROVIDERS.find(p => p.id === now.id), t = p.id !== 'own' ? p.url : okOwn(now.own) ? now.own : PROVIDERS[0].url;
  return t.replaceAll('%s', () => encodeURIComponent(q));
}
