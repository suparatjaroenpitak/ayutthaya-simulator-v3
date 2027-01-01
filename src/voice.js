// Talking to the friends in the room while a key or a button is held. The sound goes straight from computer to computer (WebRTC);
// the database only carries the few lines with which two computers find each other. Nothing is recorded.
// There is no relay server (those cost money): behind some company or mobile networks two players cannot hear each other, and the list of players says so.
const ICE = [{ urls: ['stun:stun.l.google.com:19302', 'stun:stun.cloudflare.com:3478'] }];
const WHY = { NotAllowedError: 'ยังไม่ได้อนุญาตให้ใช้ไมค์ เปิดสิทธิ์ไมโครโฟนของเว็บนี้ในเบราว์เซอร์แล้วลองใหม่', NotFoundError: 'ไม่พบไมโครโฟนในเครื่องนี้', NotReadableError: 'ไมโครโฟนกำลังถูกแอปอื่นใช้อยู่' };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export class Voice {
  /** me(): own id; send(to, text); say(text): a line for the player; on(talking): tell the others; changed(): the state of somebody changed. */
  constructor(o) { Object.assign(this, o); this.peers = new Map(); this.muted = new Set(); this.track = null; this.want = this.live = false; }

  static get able() { return !!(window.RTCPeerConnection && navigator.mediaDevices?.getUserMedia); }

  /** Somebody is in the room. Of two players the one with the smaller id calls. */
  open(id) { if (!window.RTCPeerConnection || this.peers.has(id)) return; if (this.me() < id) this.call(id); else this.make(id); }

  make(id, n = 0) {
    this.close(id);
    const pc = new RTCPeerConnection({ iceServers: ICE }), el = new Audio(), p = { pc, el, n, state: 'wait' };
    el.autoplay = true; el.playsInline = true; el.muted = this.muted.has(id); this.peers.set(id, p);
    pc.ontrack = (e) => { el.srcObject = new MediaStream([e.track]); el.play().catch(() => { p.still = true; }); };
    pc.onconnectionstatechange = () => {
      if (this.peers.get(id) !== p) return;
      const s = pc.connectionState; p.state = s === 'connected' ? 'on' : s === 'failed' ? 'off' : 'wait'; if (s === 'connected') { p.n = 0; try { const q = p.tr.sender.getParameters(); if (q.encodings?.[0]) { q.encodings[0].maxBitrate = 24000; p.tr.sender.setParameters(q).catch(() => {}); } } catch { /* stays at the usual quality */ } }
      this.changed();
      if (s === 'failed' && this.me() < id && p.n < 4) setTimeout(() => { if (this.peers.get(id) === p) this.call(id, p.n + 1); }, 2000 * (p.n + 1));
    };
    return p;
  }

  /** All addresses are sent at once: one message each way is enough. */
  async gathered(pc) { for (let i = 0; i < 25 && pc.iceGatheringState !== 'complete'; i++) await wait(100); return pc.localDescription.sdp; }

  async call(id, n) {
    const p = this.make(id, n), now = () => this.peers.get(id) === p;
    if (!n) await wait(Math.min(2400, (this.peers.size - 1) * 120));      // a full room: one after the other
    if (!now()) return;
    try {
      p.tr = p.pc.addTransceiver(this.live && this.track ? this.track : 'audio', { direction: 'sendrecv' }); p.id = Math.random().toString(36).slice(2, 10);
      await p.pc.setLocalDescription(await p.pc.createOffer());
      const sdp = await this.gathered(p.pc);
      if (now()) await this.send(id, JSON.stringify({ i: p.id, k: 'offer', sdp }));
    } catch (e) { if (now()) { console.warn(e); p.state = 'off'; this.changed(); } }
  }

  async got(id, text) {
    let m; try { m = JSON.parse(text); } catch { return; }
    if (!m || typeof m.sdp !== 'string' || typeof m.i !== 'string' || !window.RTCPeerConnection) return;
    let p = this.peers.get(id);
    try {
      if (m.k === 'answer') { if (p?.id === m.i && p.pc.signalingState === 'have-local-offer') await p.pc.setRemoteDescription({ type: 'answer', sdp: m.sdp }); return; }
      if (m.k !== 'offer' || this.me() < id) return;
      p = this.make(id); const now = () => this.peers.get(id) === p;
      await p.pc.setRemoteDescription({ type: 'offer', sdp: m.sdp });
      p.tr = p.pc.getTransceivers()[0]; if (!p.tr) return;
      p.tr.direction = 'sendrecv'; if (this.live && this.track) await p.tr.sender.replaceTrack(this.track);
      await p.pc.setLocalDescription(await p.pc.createAnswer());
      const sdp = await this.gathered(p.pc);
      if (now()) await this.send(id, JSON.stringify({ i: m.i, k: 'answer', sdp }));
    } catch (e) { console.warn(e); }
  }

  close(id) { const p = this.peers.get(id); if (!p) return; this.peers.delete(id); p.pc.onconnectionstatechange = p.pc.ontrack = null; p.pc.close(); p.el.srcObject = null; }

  state(id) { return this.peers.get(id)?.state ?? 'off'; }

  mute(id) { const m = !this.muted.has(id); if (m) this.muted.add(id); else this.muted.delete(id); const p = this.peers.get(id); if (p) p.el.muted = m; return m; }

  /** The key or button goes down and up. The browser asks for the microphone the first time only. */
  async talk(on) {
    this.want = on; clearTimeout(this.rest);
    if (!on && this.track) this.rest = setTimeout(() => { if (!this.want) { this.track?.stop(); this.track = null; } }, 25000);      // an open microphone keeps a phone busy (echo and noise filters) even in silence
    if (on) for (const p of this.peers.values()) if (p.still) { p.still = false; p.el.play().catch(() => { p.still = true; }); }      // some browsers only play after a touch
    if (!on) { if (this.track) this.track.enabled = false; this.show(false); return; }
    if (!Voice.able) { this.say('เบราว์เซอร์นี้ใช้ไมค์ไม่ได้'); return; }
    if (!this.track || this.track.readyState === 'ended') {
      if (this.asking) return;
      this.asking = true;
      try {
        const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }), t = s.getAudioTracks()[0];
        if (this.gone) { t.stop(); return; }
        t.enabled = false; this.track = t;
        if (!this.want) this.say('ไมค์พร้อมแล้ว กดค้างเพื่อพูด');
      } catch (e) { this.say(WHY[e?.name] ?? 'เปิดไมค์ไม่ได้'); this.want = false; } finally { this.asking = false; }
    }
    if (this.want && this.track) { this.track.enabled = true; this.show(true); }
  }

  /** Nothing at all is sent while nobody speaks: with nineteen friends even silence would be a lot. */
  show(v) { if (this.live === v) return; this.live = v; for (const p of this.peers.values()) p.tr?.sender.replaceTrack(v ? this.track : null).catch(() => {}); this.on(v); }

  /** Leaving the room: the microphone is switched off completely. */
  end() { this.gone = true; clearTimeout(this.rest); for (const k of [...this.peers.keys()]) this.close(k); this.track?.stop(); this.track = null; this.want = this.live = false; }
}
