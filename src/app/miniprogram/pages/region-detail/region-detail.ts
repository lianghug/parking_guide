// region-detail.ts — 从 API 获取区域真实车位数据
import { ParkingAPI, SlotsResponse } from "../../utils/api";

interface SlotInfo {
  id: string;
  status: "free" | "occupied";
}

interface RegionDetailPageData {
  regionName: string;
  total: number;
  occupied: number;
  free: number;
  recommendList: string[];
  allSlots: SlotInfo[];
  loading: boolean;
}

Page<RegionDetailPageData, any>({
  data: {
    regionName: "",
    total: 0,
    occupied: 0,
    free: 0,
    recommendList: [],
    allSlots: [],
    loading: false,
  },

  onLoad(options: { regionName?: string }) {
    const regionName = options.regionName || "";
    this.setData({ regionName });
    if (regionName) {
      this.loadSlots(regionName);
      this.fetchRecommend(regionName);
    }
  },

  // ============================================================
  // 从 /api/parking/slots?region=X 获取该区域的真实车位数据
  // ============================================================
  async loadSlots(regionName: string) {
    this.setData({ loading: true });
    try {
      const res: SlotsResponse = await ParkingAPI.getSlots(regionName);
      const slots = res.slots || [];

      // 直接使用后端返回的真实 slot_id，不拼接
      const allSlots: SlotInfo[] = slots.map(s => ({
        id: s.slot_id,
        status: s.occupied ? "occupied" : "free",
      }));

      const occupied = allSlots.filter(s => s.status === "occupied").length;
      const free = allSlots.filter(s => s.status === "free").length;

      this.setData({
        total: allSlots.length,
        occupied,
        free,
        allSlots,
      });
    } catch (_err) {
      wx.showToast({ title: "车位数据加载失败", icon: "none" });
    } finally {
      this.setData({ loading: false });
    }
  },

  // ============================================================
  // 获取推荐车位
  // ============================================================
  async fetchRecommend(regionName: string) {
    try {
      const rec: string[] = await ParkingAPI.getRecommendedSlots({
        region: regionName,
      });
      // 取前3个，去掉区域前缀的"区"字（如 "A区01" → "A01"）
      const recommendList = rec.slice(0, 3).map(slot =>
        slot.replace("区", "")
      );
      this.setData({ recommendList });
    } catch (_err) {
      // 推荐加载失败不影响主流程
    }
  },

  // ============================================================
  // 跳转到导航页
  // ============================================================
  goToNav(e: any) {
    const slotId =
      e?.currentTarget?.dataset?.slot || this.data.recommendList[0];

    if (!slotId) {
      wx.showToast({ title: "暂无可用车位", icon: "none" });
      return;
    }

    wx.navigateTo({
      url: `/pages/region-nav/region-nav?slotId=${slotId}`,
    });
  },
});
