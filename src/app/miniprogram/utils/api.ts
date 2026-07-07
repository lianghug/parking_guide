const BASE_URL = "http://192.168.1.36:5000/api";

// ==============================
// 类型定义
// ==============================
export interface SummaryResponse {
  total_slots: number;
  occupied_slots: number;
  free_slots: number;
  detected_cars: number;
}

export interface RegionItem {
  region: string;
  total: number;
  occupied: number;
  free: number;
  free_slots?: string[];
}

export interface RegionsResponse {
  regions: RegionItem[];
}

// 地图接口类型
export interface MapImageSize {
  width: number;
  height: number;
}

export interface MapEdge {
  to: number;
  direction: "forward" | "backward";
}

export interface MapNode {
  id: number;
  x: number;
  y: number;
  type: string;
  edges?: MapEdge[];
}

export interface MapRegion {
  region: string;
  polygon: number[][];
  slots: string[];
}

export interface MapResponse {
  image_size: MapImageSize;
  nodes: MapNode[];
  regions: MapRegion[];
}

// ==============================
// slots 接口类型
// ==============================
export interface SlotItem {
  slot_id: string;
  region: string;
  polygon: number[][];
  center: { x: number; y: number };
  occupied: boolean;
}

export interface SlotsResponse {
  code: number;
  total: number;
  slots: SlotItem[];
}

// ==============================
// 导航相关
// ==============================
export interface NavPathPoint {
  x: number;
  y: number;
  lat: number;
  lng: number;
}

export interface NavData {
  slotId: string;
  start: number;
  end: number;
  start_point?: { x: number; y: number };
  end_point?: { x: number; y: number };
  distance: number;
  path: NavPathPoint[];
  instructions?: string[];
}

export interface NavResponse {
  code: number;
  data: NavData;
  msg?: string;
}

// ==============================
// GET 请求封装
// ==============================
function request<T>(url: string, params?: Record<string, any>): Promise<T> {
  let query = "";
  if (params) {
    const q = Object.entries(params)
      .filter(([_, value]) => value !== undefined && value !== null)
      .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
      .join("&");
    query = q ? `?${q}` : "";
  }

  return new Promise((resolve, reject) => {
    wx.request({
      url: url + query,
      method: "GET",
      header: { "Content-Type": "application/json" },
      timeout: 5000,
      success(res) {
        resolve(res.data as T);
      },
      fail(err) {
        reject(err);
      },
    });
  });
}

// ==============================
//  Parking API
// ==============================
export const ParkingAPI = {
  getSummary: (): Promise<SummaryResponse> =>
    request<SummaryResponse>(`${BASE_URL}/parking/summary`),

  getRegions: (): Promise<RegionsResponse> =>
    request<RegionsResponse>(`${BASE_URL}/parking/regions`),

  getRecommendedSlots: (params?: { region?: string }): Promise<string[]> =>
    request<string[]>(`${BASE_URL}/parking/recommend`, params),

  getMap: (): Promise<MapResponse> =>
    request<MapResponse>(`${BASE_URL}/parking/map`),

  getNavigation: (slotId: string): Promise<NavResponse> => {
    return request<NavResponse>(`${BASE_URL}/parking/navigation`, {
      slot_id: slotId,
    });
  },

  // ==============================
  // slots 接口
  // ==============================
  getSlots: (region?: string): Promise<SlotsResponse> => {
    const params: Record<string, any> = {};
    if (region) params.region = region;
    return request<SlotsResponse>(`${BASE_URL}/parking/slots`, params);
  },
};