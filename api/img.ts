// Last-resort image relay for players whose network can't reach the listing CDN directly, and same-origin photos for the
// shared picture of a garage. The photo loader only asks here after the light copy and the original both failed.
//
// Two things to know about the source:
// · One photo in five (files named …-GO__…) has a private original: S3 answers 403 to everybody, from anywhere. Its resized
//   copies are public. So a refused original is answered with its largest copy, never with an error.
// · A resized copy is made when first asked for (1 to 3 s), so the first answer may be slow; the edge keeps it afterwards.
export const config = { runtime: 'edge' };

const ALLOW = /^https:\/\/(mimg\d*cdn|postcdn)\.haraj\.com\.sa\/(userfiles\d*\/[\w\-./]+?\.(?:jpe?g|png|webp))(-(?:200|400|700|900)\.webp)?$/i;
const UA = 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36';
const YEAR = 31536000;

/** Where to look, in order, for the photo that was asked for. */
export function placesFor(u: string): string[] {
  const m = ALLOW.exec(u);
  if (!m || m[2].includes('..')) return [];
  const path = m[2], copy = (n: number) => `https://postcdn.haraj.com.sa/${path}-${n}.webp`;
  const list = m[3] ? [u] : path.includes('-GO__') ? [] : [u];
  return [...new Set([...list, ...(m[3] ? [] : [copy(900)]), copy(700)])];
}

const refuse = (text: string, status: number, keep = 0) =>
  new Response(text, {
    status,
    headers: { 'cache-control': keep ? `public, max-age=${keep}, s-maxage=${keep}` : 'no-store', 'access-control-allow-origin': '*' },
  });

export default async function handler(req: Request): Promise<Response> {
  const asked = new URL(req.url).searchParams.get('u') ?? '';
  const places = placesFor(asked);
  if (!places.length) return refuse('unsupported image url', 400);
  let gone = 0, last = 0;
  for (const place of places) {
    // a refused or missing file stays that way: go on to the next place. Anything else may be a hiccup: once more.
    for (let turn = 0; turn < 2; turn++) {
      if (turn) await new Promise((r) => setTimeout(r, 250));
      try {
        const r = await fetch(place, { headers: { 'User-Agent': UA, Accept: 'image/webp,image/*,*/*;q=0.8' }, signal: AbortSignal.timeout(8000) });
        const type = r.headers.get('content-type') ?? '';
        if (r.ok && r.body && type.startsWith('image/')) {
          return new Response(r.body, {
            status: 200,
            headers: {
              'content-type': type,
              // a photo never changes under its name, so phones and the edge may keep it for good
              'cache-control': `public, max-age=${YEAR}, immutable`,
              'vercel-cdn-cache-control': `public, max-age=${YEAR}`,
              'access-control-allow-origin': '*',
              'x-photo-from': place === asked ? 'asked' : 'copy',
            },
          });
        }
        await r.body?.cancel();
        last = r.status;
        if (r.status === 403 || r.status === 404 || r.status === 410) {
          gone++;
          break;
        }
      } catch {
        last = 0;
      }
    }
  }
  // every place says there is no such photo: remember that for an hour instead of asking Haraj again for every phone
  if (gone === places.length) return refuse('no such photo', 404, 3600);
  return last ? refuse(`upstream ${last}`, 502) : refuse('upstream unreachable', 504);
}
