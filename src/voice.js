// Talking to the friends in the room while a key or a button is held. The sound goes straight from computer to computer (WebRTC);
// the database only carries the few lines with which two computers find each other. Nothing is recorded.
// In the game a voice carries as far as in the street: loud beside each other, weaker with every metre, and nothing is even sent to somebody far away. In the lobby all hear all.
// There is no relay server (those cost money): behind some company or mobile networks two players cannot hear each other, and the list of players says so.
const ICE = [{ urls: ['stun:stun.l.google.com:19302', 'stun:stun.cloudflare.com:3478'] }];
const WHY = { NotAllowedError: 'ยังไม่ได้อนุญาตให้ใช้ไมค์ เปิดสิทธิ์ไมโครโฟนของเว็บนี้ในเบราว์เซอร์แล้วลองใหม่', NotFoundError: 'ไม่พบไมโครโฟนในเครื่องนี้', NotReadableError: 'ไมโครโฟนกำลังถูกแอปอื่นใช้อยู่' };
/** How loud somebody d metres away is heard (0..1), and up to where the voice is sent: a little further, so that it is there already when two walk towards each other. */
export const FAR = 40, SEND = 50, loud = (d) => (d < 4 ? 1 : d < FAR ? (1 - (d - 4) / (FAR - 4)) ** 1.6 : 0);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export class Voice {
  /** me(): own id; send(to, text); say(text): a line for the player; on(talking): tell the others; sound: the sound of the game; touch: a phone or tablet; far(id): metres to somebody (0 in the lobby, Infinity: cannot be heard); changed(): the state of somebody changed. */
  constructor(o) { Object.assign(this, o); this.peers = new Map(); this.muted = new Set(); this.track = null; this.want = this.live = false; }

  static get able() { return !!(window.RTCPeerConnection && navigator.mediaDevices?.getUserMedia); }

  /** Somebody is in the room. Of two players the one with the smaller id calls. */
  open(id) { if (!window.RTCPeerConnection || this.peers.has(id)) return; if (this.me() < id) this.call(id); else this.make(id); }

  make(id, n = 0) {
    this.close(id);
    const pc = new RTCPeerConnection({ iceServers: ICE }), el = new Audio(), p = { pc, el, n, state: 'wait' };
    el.autoplay = true; el.playsInline = true; this.peers.set(id, p); this.hear(id, p);
    pc.ontrack = (e) => { el.srcObject = p.stream = new MediaStream([e.track]); el.play().catch(() => { p.still = true; }); };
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
      p.tr = p.pc.addTransceiver('audio', { direction: 'sendrecv' }); this.tune(); p.id = Math.random().toString(36).slice(2, 10);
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
      p.tr.direction = 'sendrecv'; this.tune();
      await p.pc.setLocalDescription(await p.pc.createAnswer());
      const sdp = await this.gathered(p.pc);
      if (now()) await this.send(id, JSON.stringify({ i: m.i, k: 'answer', sdp }));
    } catch (e) { console.warn(e); }
  }

  close(id) { const p = this.peers.get(id); if (!p) return; this.peers.delete(id); p.pc.onconnectionstatechange = p.pc.ontrack = null; p.pc.close(); p.knob?.end(); p.el.srcObject = null; }

  state(id) { return this.peers.get(id)?.state ?? 'off'; }

  mute(id) { const m = !this.muted.has(id); if (m) this.muted.add(id); else this.muted.delete(id); const p = this.peers.get(id); if (p) this.hear(id, p); return m; }

  /** The volume of one friend. The voice runs through the sound of the game; the <audio> element, which a browser needs to keep the stream going, is silent then and only speaks when the game has no sound. */
  hear(id, p) {
    const v = this.muted.has(id) ? 0 : loud(this.far(id)) * (this.live && this.touch ? .4 : 1);       // a phone that is being spoken into: less of the others goes back into it
    if (p.stream && !p.knob) try { p.knob = this.sound.voice(p.stream); } catch (e) { console.warn(e); }
    const m = v < .01 || !!(p.knob && this.sound.c.state === 'running');
    if (p.v !== v) { p.v = v; p.knob?.set(v * 1.5); p.el.volume = v; } else if (p.was !== p.knob) p.knob?.set(v * 1.5);
    p.was = p.knob; if (p.el.muted !== m) p.el.muted = m;
  }

  /** Every frame: volumes by distance, and the microphone only to those who are close enough. */
  tune() {
    this.near = 0; this.sound.awake(); this.sound.quiet(this.live ? .35 : this.heard ? .6 : 1);
    for (const [id, p] of this.peers) {
      this.hear(id, p); const d = this.far(id), t = this.live && d < SEND ? this.track : null; if (d < FAR) this.near++;
      if (p.tr && (p.out ?? null) !== t) { p.out = t; p.tr.sender.replaceTrack(t).catch(() => {}); }
    }
  }

  /** With its echo filter on, a phone goes into the mode of a telephone call: the game moves to the small speaker at the ear or falls silent (AudioManagerAndroid in Chromium). So phones do without it: only who holds the button sends, and everything else is turned down meanwhile.
   *  The key or button goes down and up. The browser asks for the microphone the first time only. */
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
        const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: !this.touch, noiseSuppression: true, autoGainControl: true } }), t = s.getAudioTracks()[0];
        if (this.gone) { t.stop(); return; }
        t.enabled = false; this.track = t; this.sound.start();
        if (!this.want) this.say('ไมค์พร้อมแล้ว กดค้างเพื่อพูด');
      } catch (e) { this.say(WHY[e?.name] ?? 'เปิดไมค์ไม่ได้'); this.want = false; } finally { this.asking = false; }
    }
    if (this.want && this.track) { this.track.enabled = true; this.show(true); }
  }

  /** Nothing at all is sent while nobody speaks: with nineteen friends even silence would be a lot. */
  show(v) { if (this.live === v) return; this.live = v; this.tune(); this.on(v); }

  /** Leaving the room: the microphone is switched off completely. */
  end() { this.gone = true; clearTimeout(this.rest); for (const k of [...this.peers.keys()]) this.close(k); this.track?.stop(); this.track = null; this.want = this.live = false; this.sound.quiet(1); }
}
