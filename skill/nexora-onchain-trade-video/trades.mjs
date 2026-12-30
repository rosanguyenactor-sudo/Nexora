// Reads one wallet's trades of one token from Solana RPC and checks them.
// Only token <-> SOL swaps count. SOL that the wallet sends out or receives between trades is ignored.
//
//   node trades.mjs <dexscreener pair> <wallet> [--out trades.json]
//
// Prints JSON: token, mint, summary and `trades`, ready to paste into data.js.
// In `trades`, solBefore/solAfter are the TRADE balance: the wallet's SOL before the first trade, then
// moved only by each trade's own SOL change. walletSolBefore/walletSolAfter are the raw on-chain balances (native + wSOL).
// Exits 1 with { error } when the trades cannot be verified, the position is still open (more than a dust remainder), or the result is a loss.
import { createHash } from 'node:crypto'
import { writeFileSync } from 'node:fs'

// ---- associated token account address (no packages needed) ----
const B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
const unb58 = s => { let n = 0n; for (const c of s) n = n * 58n + BigInt(B58.indexOf(c)); const b = []; while (n > 0n) { b.unshift(Number(n & 255n)); n >>= 8n } for (const c of s) { if (c !== '1') break; b.unshift(0) } return Buffer.from(b) }
const b58 = buf => { let n = BigInt('0x' + (buf.toString('hex') || '0')), s = ''; while (n > 0n) { s = B58[Number(n % 58n)] + s; n /= 58n } for (const x of buf) { if (x) break; s = '1' + s } return s }
const P = 2n ** 255n - 19n, mod = a => ((a % P) + P) % P
const pow = (b, e) => { let r = 1n; b = mod(b); while (e > 0n) { if (e & 1n) r = r * b % P; b = b * b % P; e >>= 1n } return r }
function onCurve(bytes) { // ed25519 point decompression test
  const y = BigInt('0x' + Buffer.from(bytes).reverse().toString('hex')) & ((1n << 255n) - 1n)
  if (y >= P) return false
  const d = mod(-121665n * pow(121666n, P - 2n)), u = mod(y * y - 1n), v = mod(d * y * y + 1n)
  const x = mod(u * pow(v, 3n) * pow(u * pow(v, 7n), (P - 5n) / 8n)), vx2 = mod(v * x * x)
  return vx2 === u || vx2 === mod(-u)
}
function associated(owner, mintAddr, tokenProgram) {
  const ATA = unb58('ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL')
  for (let bump = 255; bump >= 0; bump--) {
    const h = createHash('sha256').update(Buffer.concat([unb58(owner), unb58(tokenProgram), unb58(mintAddr), Buffer.from([bump]), ATA, Buffer.from('ProgramDerivedAddress')])).digest()
    if (!onCurve(h)) return b58(h)
  }
}

const args = process.argv.slice(2), outAt = args.indexOf('--out'), out = outAt >= 0 ? args.splice(outAt, 2)[1] : null
const [pair, wallet] = args
const RPC = 'https://api.mainnet-beta.solana.com', WSOL = 'So11111111111111111111111111111111111111112'
const sleep = ms => new Promise(r => setTimeout(r, ms))
const fail = error => { console.log(JSON.stringify({ error })); process.exit(1) }
if (!pair || !wallet) fail('usage: node trades.mjs <dexscreener pair> <wallet> [--out file]')

async function get(url) {
  for (let i = 0; i < 8; i++) { const r = await fetch(url); if (r.status === 429) { await sleep(5000 * (i + 1)); continue } return r.json() }
  fail('DexScreener keeps answering 429')
}
async function rpc(method, params) {
  for (let i = 0; i < 10; i++) {
    const r = await fetch(RPC, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }) })
    if (r.status === 429) { await sleep(3000 * (i + 1)); continue }
    const j = await r.json(); if (j.error) fail(`${method}: ${JSON.stringify(j.error)}`); return j.result
  }
  fail(`${method}: RPC keeps answering 429`)
}

const p = (await get(`https://api.dexscreener.com/latest/dex/pairs/solana/${pair}`)).pairs?.[0]
if (!p) fail('pair not found on DexScreener')
if (p.quoteToken.address !== WSOL && p.baseToken.address !== WSOL) fail(`pair is not against SOL (quote ${p.quoteToken.symbol}): no SOL PnL`)
const token = p.baseToken.address === WSOL ? p.quoteToken : p.baseToken, mint = token.address

// The wallet's open token accounts, plus its associated token account even if it was closed after selling:
// a closed account keeps its signature history.
const program = (await rpc('getAccountInfo', [mint, { encoding: 'base64' }]))?.value?.owner
if (!program) fail('mint not found')
const accounts = [...new Set([...(await rpc('getTokenAccountsByOwner', [wallet, { mint }, { encoding: 'jsonParsed' }])).value.map(a => a.pubkey), associated(wallet, mint, program)])]
const sigs = new Set()
for (const a of accounts) for (const s of await rpc('getSignaturesForAddress', [a, { limit: 1000 }])) if (!s.err) sigs.add(s.signature)

const rows = []
for (const sig of sigs) { // each signature once, so no trade is counted twice
  const tx = await rpc('getTransaction', [sig, { encoding: 'jsonParsed', maxSupportedTransactionVersion: 1 }]); await sleep(350)
  const keys = tx.transaction.message.accountKeys.map(k => k.pubkey ?? k), w = keys.indexOf(wallet), m = tx.meta
  const held = (list, mt) => (list ?? []).filter(b => b.owner === wallet && b.mint === mt).reduce((s, b) => s + Number(b.uiTokenAmount.uiAmountString ?? 0), 0)
  const native = w < 0 ? 0 : (m.postBalances[w] - m.preBalances[w]) / 1e9
  // SOL in the wallet's own wSOL accounts, read from their lamports: the token balance misses SOL that was sent
  // there but not synced yet (syncNative), so a buy paid from it would look free.
  const own = new Set([...(m.preTokenBalances ?? []), ...(m.postTokenBalances ?? [])].filter(b => b.owner === wallet && b.mint === WSOL).map(b => b.accountIndex))
  const wrapped = bal => [...own].reduce((s, i) => s + bal[i], 0) / 1e9
  const wsol = wrapped(m.postBalances) - wrapped(m.preBalances)
  const dTok = held(m.postTokenBalances, mint) - held(m.preTokenBalances, mint), dSol = native + wsol
  if (Math.abs(dTok) < 1e-9) continue // opening or closing the token account, nothing traded
  const side = dTok > 0 && dSol < 0 ? 'buy' : dTok < 0 && dSol > 0 ? 'sell' : null
  if (!side) fail(`token ${dTok > 0 ? 'received' : 'sent'} without a SOL swap in ${sig}: tokens moved by transfer, PnL cannot be verified`)
  rows.push({ side, time: tx.blockTime, sig, sol: dSol, tokenAfter: held(m.postTokenBalances, mint), walletSolBefore: w < 0 ? null : m.preBalances[w] / 1e9 + wrapped(m.preBalances), walletSolAfter: w < 0 ? null : m.postBalances[w] / 1e9 + wrapped(m.postBalances) })
}
rows.sort((a, b) => a.time - b.time)
if (!rows.length) fail('wallet has no trades of this token')
if (rows[0].side !== 'buy') fail('first trade is a sell: the tokens came from somewhere else')
// A tiny leftover (<= 0.1% of the largest amount ever held) is dust from the final sell, not an open position.
// PnL below counts only SOL from actual swaps, so ignoring the unsold dust never changes the reported figures.
const peakToken = Math.max(...rows.map(r => r.tokenAfter)), dustLimit = Math.max(peakToken * 1e-3, 1e-6)
if (rows.at(-1).tokenAfter > dustLimit) fail(`position still open: ${rows.at(-1).tokenAfter} ${token.symbol} held (dust limit ${dustLimit})`)

let bal = rows[0].walletSolBefore
const trades = rows.map(r => { const solBefore = bal; bal += r.sol; return { side: r.side, time: r.time, sig: r.sig, solBefore: +solBefore.toFixed(9), solAfter: +bal.toFixed(9), tokenAfter: r.tokenAfter, beatAfter: r.tokenAfter, walletSolBefore: r.walletSolBefore, walletSolAfter: r.walletSolAfter } })
const totalBuy = -rows.filter(r => r.side === 'buy').reduce((s, r) => s + r.sol, 0), totalSell = rows.filter(r => r.side === 'sell').reduce((s, r) => s + r.sol, 0), pnl = totalSell - totalBuy
// Two independent sums must agree: SELL - BUY, and the trade balance from start to end.
if (Math.abs(pnl - (trades.at(-1).solAfter - trades[0].solBefore)) > 1e-6) fail('internal check failed: sums disagree')
const result = { token: token.symbol, name: token.name, mint, pair, wallet, summary: { buys: rows.filter(r => r.side === 'buy').length, sells: rows.filter(r => r.side === 'sell').length, totalBuy: +totalBuy.toFixed(6), totalSell: +totalSell.toFixed(6), pnl: +pnl.toFixed(6), roi: +(pnl / totalBuy).toFixed(4), walletSolChange: +(rows.at(-1).walletSolAfter - rows[0].walletSolBefore).toFixed(6), note: 'PnL counts only token<->SOL swaps; SOL moved in or out between trades is ignored' }, trades }
if (pnl <= 0) { console.log(JSON.stringify({ ...result, error: 'net result is a loss' })); process.exit(1) }
if (out) writeFileSync(out, JSON.stringify(result, null, 2))
console.log(JSON.stringify(result))
