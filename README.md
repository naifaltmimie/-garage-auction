# مزاد الكراج

The game as it is served at https://garage-auction.vercel.app: the built pages and the four functions they ask. The source is not here.

| | |
|---|---|
| `public/` | the built pages |
| `api/relay.ts` | the way through for a phone whose network blocks the brokers |
| `api/img.ts` | the way through for a photo that cannot be had directly |
| `api/spot.py`, `spot/` | where a number plate hangs on a photo of the game (the detector: `spot/LICENSE-plates.txt`) |
| `api/probe.ts` | what can be reached from the server |

Put online from the branch `live` with `target: production`; a push alone makes a preview.
