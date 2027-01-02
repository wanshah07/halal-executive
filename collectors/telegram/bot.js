// The few Telegram Bot API calls the collector needs, with Node's own fetch (2 Jan 2027). It replaces
// node-telegram-bot-api, whose `request` and `form-data` packages carry known holes and get no more fixes.
export default class Bot {
  constructor(token, base = 'https://api.telegram.org') { this.token = token; this.base = base.replace(/\/$/, ''); this.stop = new AbortController() }

  async call(method, params = {}, seconds = 30, signal = null) {
    const limit = AbortSignal.timeout(seconds * 1000)
    let r, j
    try {
      r = await fetch(`${this.base}/bot${this.token}/${method}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(params), signal: signal ? AbortSignal.any([signal, limit]) : limit })
      j = await r.json()
    } catch (e) { throw new Error(`${method}: ${(e.cause && e.cause.code) || e.name}`) } // never the address: it holds the token
    if (!j.ok) { const e = new Error(`${method}: ${j.error_code} ${j.description}`); e.wait = j.parameters && j.parameters.retry_after; throw e }
    return j.result
  }
  getMe() { return this.call('getMe') }
  getChat(id) { return this.call('getChat', { chat_id: id }) }
  deleteWebhook() { return this.call('deleteWebhook') }
  sendMessage(id, text) { return this.call('sendMessage', { chat_id: id, text }) }
  async getFileLink(id) { return `${this.base}/file/bot${this.token}/${(await this.call('getFile', { file_id: id })).file_path}` }

  // One message at a time: Telegram is told a message is done only after it was handled, so a crash loses nothing.
  async listen(onMessage, onError) {
    let offset = 0
    while (!this.stop.signal.aborted) {
      try {
        for (const u of await this.call('getUpdates', { offset, timeout: 30 }, 45, this.stop.signal)) {
          if (u.message) await onMessage(u.message)
          offset = u.update_id + 1
        }
      } catch (e) {
        if (this.stop.signal.aborted) return
        onError(e)
        await new Promise((r) => setTimeout(r, (e.wait || 5) * 1000))
      }
    }
  }
}
