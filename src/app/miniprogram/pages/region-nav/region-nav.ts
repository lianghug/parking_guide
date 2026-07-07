import { ParkingAPI } from "../../utils/api";

// ========================= 类型 =========================
interface Point { x: number; y: number }
interface Slot { slot_id: string; polygon: number[][]; occupied: boolean }
interface MapRegion { polygon: number[][]; [key: string]: any }
interface MapNode { id: string | number; x: number; y: number; type: string; edges?: Array<{ to: string | number }>; [key: string]: any }
interface MapData { image_size: { width: number; height: number }; regions: MapRegion[]; nodes: MapNode[] }
interface NavData { instructions: string[]; path: Point[]; end_point?: Point }

// ========================= 页面 =========================
Page({
  data: {
    mapData: null as MapData | null,
    slots: [] as Slot[],
    navData: null as NavData | null,
    slotId: "",
    instructions: [] as string[]
  },

  /* 私有状态 */
  _world: null as { scale: number; ox: number; oy: number; cw: number; ch: number } | null,
  _canvasNode: null as any,
  _ctx: null as any,
  _dpr: 1,
  _animOffset: 0,
  _timer: null as number | null,
  _tsX: 0, _tsY: 0, _tsOx: 0, _tsOy: 0,
  _ready: false,
  _pendingId: "",

  /* =====================================================
   * 生命周期
   * ===================================================== */
  onLoad(opts: { slotId?: string }) {
    this._pendingId = opts.slotId || "";
    this._ready = false;
  },

  onReady() {
    // 用 nextTick 确保 WXML 全部渲染后再查 canvas
    wx.nextTick(() => {
      this.initCanvas();
    });
  },

  onUnload() {
    this.stopTimer();
    this._ready = false;
  },

  /* =====================================================
   * Canvas 初始化 — 用 fields({node,size})，最可靠
   * ===================================================== */
  initCanvas() {
    if (this._ready) return;
    this._ready = true;

    const query = wx.createSelectorQuery().in(this);
    // fields 同时返回 node 和 CSS 尺寸，不依赖 boundingClientRect
    query.select("#navCanvas").fields({ node: true, size: true });
    query.exec(res => {
      const info = res[0];
      if (!info || !info.node || !info.width || !info.height) {
        // 重试
        this._ready = false;
        setTimeout(() => this.initCanvas(), 150);
        return;
      }

      const canvas = info.node;
      const dpr = wx.getSystemInfoSync().pixelRatio || 1;
      const cw = info.width;
      const ch = info.height;

      console.log("[nav] canvas size:", { cw, ch, dpr });

      this._dpr = dpr;
      canvas.width  = Math.round(cw * dpr);
      canvas.height = Math.round(ch * dpr);

      this._canvasNode = canvas;
      this._ctx = canvas.getContext("2d");
      this._world = { scale: 1, ox: 0, oy: 0, cw, ch };

      this.setData({ slotId: this._pendingId });
      this.loadAll();
    });
  },

  /* =====================================================
   * 数据加载
   * ===================================================== */
  async loadAll() {
    try {
      const [mapData, slotsRes] = await Promise.all([
        ParkingAPI.getMap(),
        ParkingAPI.getSlots()
      ]);
      this.setData({ mapData: mapData as MapData, slots: slotsRes.slots || [] });
      this.calcWorld();
      this.loadNav();
    } catch (e) {
      console.error("[nav] loadAll:", e);
    }
  },

  /* ---------- 居中全图 ---------- */
  calcWorld() {
    const { mapData } = this.data;
    const w = this._world;
    if (!w || !mapData) return;

    const iw = mapData.image_size.width;
    const ih = mapData.image_size.height;
    if (!iw || !ih) return;

    const s = Math.min(w.cw / iw, w.ch / ih);
    w.scale = s;
    w.ox = (w.cw - iw * s) / 2;
    w.oy = (w.ch - ih * s) / 2;

    console.log("[nav] world:", { cw: w.cw, ch: w.ch, s, ox: w.ox, oy: w.oy });
  },

  /* ---------- 导航 ---------- */
  async loadNav() {
    if (!this.data.slotId) return;
    try {
      const nav = await ParkingAPI.getNavigation(this.data.slotId);
      this.setData({ navData: nav.data as NavData, instructions: nav.data.instructions || [] });
      this.startLoop();
    } catch (e) {
      console.error("[nav] loadNav:", e);
    }
  },

  /* =====================================================
   * 渲染循环
   * ===================================================== */
  startLoop() {
    this.stopTimer();
    const tick = () => {
      if (!this._world || !this._ctx) { this._timer = setTimeout(tick, 50); return; }
      this._animOffset = (this._animOffset + 2) % 1000;
      this.draw();
      this._timer = setTimeout(tick, 30);
    };
    tick();
  },

  stopTimer() {
    if (this._timer != null) { clearTimeout(this._timer); this._timer = null; }
  },

  draw() {
    const { mapData, slots, navData } = this.data;
    const ctx = this._ctx, w = this._world;
    if (!mapData || !ctx || !w) return;

    ctx.setTransform(this._dpr, 0, 0, this._dpr, 0, 0);
    ctx.clearRect(0, 0, w.cw, w.ch);

    const { scale: s, ox, oy } = w;

    this._drawRegions(ctx, mapData.regions, s, ox, oy);
    this._drawRoads  (ctx, mapData.nodes,   s, ox, oy);
    this._drawNodes  (ctx, mapData.nodes,   s, ox, oy);
    this._drawSlots  (ctx, slots,            s, ox, oy);
    if (navData?.path?.length) this._drawPath(ctx, navData, s, ox, oy);
  },

  /* ---------- 绘制函数 ---------- */
  _drawRegions(ctx: any, rs: MapRegion[], s: number, ox: number, oy: number) {
    rs.forEach(r => {
      if (!r.polygon?.length) return;
      ctx.beginPath();
      r.polygon.forEach((p, i) => { const x = p[0]*s+ox, y = p[1]*s+oy; i ? ctx.lineTo(x,y) : ctx.moveTo(x,y); });
      ctx.closePath();
      ctx.fillStyle = "rgba(0,120,255,0.1)"; ctx.fill();
      ctx.strokeStyle = "#0078FF"; ctx.lineWidth = 1.5; ctx.stroke();
    });
  },

  _drawSlots(ctx: any, ss: Slot[], s: number, ox: number, oy: number) {
    ss.forEach(sl => {
      if (!sl.polygon?.length) return;
      const tgt = sl.slot_id === this.data.slotId;
      ctx.beginPath();
      sl.polygon.forEach((p,i) => { const x = p[0]*s+ox, y = p[1]*s+oy; i ? ctx.lineTo(x,y) : ctx.moveTo(x,y); });
      ctx.closePath();
      ctx.fillStyle = tgt ? "rgba(255,255,0,0.4)" : sl.occupied ? "rgba(255,0,0,0.15)" : "rgba(0,255,0,0.15)";
      ctx.fill();
      ctx.strokeStyle = tgt ? "#FFD600" : sl.occupied ? "#F00" : "#0C0";
      ctx.lineWidth = tgt ? 2.5 : 1; ctx.stroke();
    });
  },

  _drawRoads(ctx: any, ns: MapNode[], s: number, ox: number, oy: number) {
    ns.forEach(n => {
      n.edges?.forEach(e => {
        const t = ns.find(x => x.id === e.to); if (!t) return;
        ctx.beginPath();
        ctx.moveTo(n.x*s+ox, n.y*s+oy); ctx.lineTo(t.x*s+ox, t.y*s+oy);
        ctx.strokeStyle = "#6CF"; ctx.lineWidth = 1; ctx.stroke();
      });
    });
  },

  _drawNodes(ctx: any, ns: MapNode[], s: number, ox: number, oy: number) {
    ns.forEach(n => {
      ctx.beginPath();
      ctx.arc(n.x*s+ox, n.y*s+oy, 4, 0, Math.PI*2);
      ctx.fillStyle = n.type === "entry" ? "#0C0" : n.type === "exit" ? "#F33" : "#FA0";
      ctx.fill();
    });
  },

  _drawPath(ctx: any, nav: NavData, s: number, ox: number, oy: number) {
    const { path, end_point: ep } = nav, off = this._animOffset;
    ctx.save();

    // 主线
    ctx.shadowColor = "#0F0"; ctx.shadowBlur = 8;
    ctx.beginPath(); ctx.strokeStyle = "#0C8"; ctx.lineWidth = 3;
    path.forEach((p,i) => { const x = p.x*s+ox, y = p.y*s+oy; i ? ctx.lineTo(x,y) : ctx.moveTo(x,y); });
    ctx.stroke(); ctx.shadowBlur = 0;

    // 虚线
    if (ep) {
      const L = path[path.length-1];
      ctx.beginPath(); ctx.setLineDash([6,6]); ctx.strokeStyle = "#0F8"; ctx.lineWidth = 2;
      ctx.moveTo(L.x*s+ox, L.y*s+oy); ctx.lineTo(ep.x*s+ox, ep.y*s+oy);
      ctx.stroke(); ctx.setLineDash([]);
    }

    // 箭头
    for (let i=0; i<path.length-1; i++) {
      const a=path[i], b=path[i+1], x1=a.x*s+ox, y1=a.y*s+oy, x2=b.x*s+ox, y2=b.y*s+oy;
      const dx=x2-x1, dy=y2-y1, len=Math.hypot(dx,dy); if (len<1) continue;
      for (let d=off%40; d<len; d+=40) { const t=d/len; this._arrow(ctx, x1+dx*t, y1+dy*t, Math.atan2(dy,dx)); }
    }

    // 端点
    this._dot(ctx, path[0].x*s+ox, path[0].y*s+oy, "#0F0", 7);
    if (ep) this._dot(ctx, ep.x*s+ox, ep.y*s+oy, "#F00", 7);

    ctx.restore();
  },

  _arrow(ctx: any, x: number, y: number, a: number) {
    ctx.save(); ctx.translate(x,y); ctx.rotate(a);
    ctx.beginPath(); ctx.moveTo(0,0); ctx.lineTo(-6,-3); ctx.lineTo(-6,3); ctx.closePath();
    ctx.fillStyle = "#0C8"; ctx.fill(); ctx.restore();
  },

  _dot(ctx: any, x: number, y: number, c: string, r: number) {
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI*2); ctx.fillStyle = c; ctx.fill();
  },

  /* =====================================================
   * 触摸拖动
   * ===================================================== */
  onTouchStart(e: WechatMiniprogram.TouchEvent) {
    const t = e.touches[0]; this._tsX = t.clientX; this._tsY = t.clientY;
    if (this._world) { this._tsOx = this._world.ox; this._tsOy = this._world.oy; }
  },
  onTouchMove(e: WechatMiniprogram.TouchEvent) {
    const w = this._world; if (!w || !this.data.mapData) return;
    const t = e.touches[0];
    const dx = t.clientX - this._tsX, dy = t.clientY - this._tsY;
    const iw = this.data.mapData.image_size.width * w.scale;
    const ih = this.data.mapData.image_size.height * w.scale;
    w.ox = Math.max(w.cw - iw, Math.min(0, this._tsOx + dx));
    w.oy = Math.max(w.ch - ih, Math.min(0, this._tsOy + dy));
  },
  onTouchEnd() {},

  /* =====================================================
   * 按钮
   * ===================================================== */
  onRefreshNav() {
    if (!this._world || !this.data.mapData) { setTimeout(() => this.onRefreshNav(), 100); return; }
    this.calcWorld();
    this.loadNav();
  }
});
