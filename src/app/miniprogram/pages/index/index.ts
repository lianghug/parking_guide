import { 
  ParkingAPI, 
  SummaryResponse, 
  RegionsResponse, 
  RegionItem,
  MapResponse
} from "../../utils/api";

interface Region {
  name: string;
  total: number;
  occupied: number;
  free: number;
  freeList: string[];
  recommendList: string[];
}

interface IndexPageData {
  total: number;
  occupied: number;
  free: number;
  carCount: number;
  regions: Region[];
  loading: boolean;
  mapData: MapResponse | null;
}

Page<IndexPageData, any>({
  data: {
    total: 0,
    occupied: 0,
    free: 0,
    carCount: 0,
    regions: [],
    loading: false,
    mapData: null,
  },

  onLoad() {
    this.loadData();
    this.loadMapData();
  },

  async loadData(): Promise<void> {
    this.setData({ loading: true });
    try {
      const summary: SummaryResponse = await ParkingAPI.getSummary();
      const regionsRes: RegionsResponse = await ParkingAPI.getRegions();
      const regions: Region[] = (regionsRes.regions ?? []).map((item: RegionItem) => ({
        name: item.region ?? "未知区",
        total: item.total ?? 0,
        occupied: item.occupied ?? 0,
        free: item.free ?? 0,
        freeList: item.free_slots ?? [],
        recommendList: item.free_slots?.slice(0,2) ?? []
      }));

      this.setData({
        total: summary?.total_slots ?? 0,
        occupied: summary?.occupied_slots ?? 0,
        free: summary?.free_slots ?? 0,
        carCount: summary?.detected_cars ?? 0,
        regions
      });
    } catch (err) {
      wx.showToast({ title: "数据加载失败", icon: "none" });
    } finally {
      this.setData({ loading: false });
    }
  },

  async loadMapData(): Promise<void> {
    try {
      const mapData: MapResponse = await ParkingAPI.getMap();
      this.setData({ mapData });
      wx.nextTick(() => {
        this.drawParkingMap();
      });
    } catch (err) {
      wx.showToast({ title: "地图加载失败", icon: "none" });
    }
  },

  // =========================
  // 地图绘制
  // =========================
  drawParkingMap(): void {
    const { mapData } = this.data;
    if (!mapData) return;

    const query = wx.createSelectorQuery().in(this);
    query
      .select("#parkingCanvas")
      .fields({ node: true, size: true })
      .exec((res) => {
        const canvas = res[0].node;
        const ctx = canvas.getContext("2d");

        const systemInfo = wx.getSystemInfoSync();
        const dpr = systemInfo.pixelRatio;

        const width = res[0].width;
        const height = res[0].height;

        canvas.width = width * dpr;
        canvas.height = height * dpr;

        ctx.scale(dpr, dpr);
        ctx.clearRect(0, 0, width, height);

        const imgW = mapData.image_size.width;
        const imgH = mapData.image_size.height;

        // 等比缩放 + 居中偏移（与 region-nav 一致）
        const scale = Math.min(width / imgW, height / imgH);
        const ox = (width - imgW * scale) / 2;
        const oy = (height - imgH * scale) / 2;

        this.drawRegions(ctx, mapData.regions, scale, ox, oy);
        this.drawRoads(ctx, mapData.nodes, scale, ox, oy);
        this.drawNodes(ctx, mapData.nodes, scale, ox, oy);
      });
  },

  drawRegions(ctx: any, regions: MapResponse["regions"], s: number, ox: number, oy: number): void {
    regions.forEach(region => {
      ctx.beginPath();
      region.polygon.forEach((point, index) => {
        const x = point[0] * s + ox;
        const y = point[1] * s + oy;
        index === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.fillStyle = "rgba(65,105,225,0.2)";
      ctx.fill();
      ctx.strokeStyle = "#4169E1";
      ctx.lineWidth = 2;
      ctx.stroke();

      const xs = region.polygon.map(p => p[0]);
      const ys = region.polygon.map(p => p[1]);
      const centerX = ((Math.min(...xs) + Math.max(...xs)) / 2) * s + ox;
      const centerY = ((Math.min(...ys) + Math.max(...ys)) / 2) * s + oy;

      ctx.fillStyle = "#333";
      ctx.font = "14px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(region.region, centerX, centerY);
    });
  },

  drawRoads(ctx: any, nodes: MapResponse["nodes"], s: number, ox: number, oy: number): void {
    nodes.forEach(node => {
      node.edges?.forEach(edge => {
        const fromNode = node;
        const toNode = nodes.find(n => n.id === edge.to);
        if (!toNode) return;

        const x1 = fromNode.x * s + ox;
        const y1 = fromNode.y * s + oy;
        const x2 = toNode.x * s + ox;
        const y2 = toNode.y * s + oy;

        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.strokeStyle = "#00BFFF";
        ctx.lineWidth = 2;
        ctx.stroke();
      });
    });
  },

  drawNodes(ctx: any, nodes: MapResponse["nodes"], s: number, ox: number, oy: number): void {
    nodes.forEach(node => {
      const x = node.x * s + ox;
      const y = node.y * s + oy;

      ctx.beginPath();
      ctx.arc(x, y, 6, 0, 2*Math.PI);

      ctx.fillStyle = node.type === "entry"
        ? "#00CC00"
        : node.type === "exit"
        ? "#FF3333"
        : node.type === "turn"
        ? "#FFA500"
        : "#999";

      ctx.fill();

      ctx.strokeStyle = "#FFF";
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.fillStyle = "#333";
      ctx.font = "12px sans-serif";

      let label = "";
      if(node.type === "entry") label = "入口";
      else if(node.type === "exit") label = "出口";
      else if(node.type === "turn") label = "转弯";

      ctx.fillText(label, x, y - 12);
    });
  },

  refreshData() {
    this.loadData().finally(() => {
      wx.showToast({ title: "刷新成功", icon: "success" });
    });
  },

  goToRegionDetail(e: WechatMiniprogram.TouchEvent) {
    const region = e.currentTarget.dataset.region as Region;
    wx.navigateTo({
      url: `/pages/region-detail/region-detail?regionName=${region.name}`
    });
  }
});